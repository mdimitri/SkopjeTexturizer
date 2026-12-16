"""Fit bounded camera corrections from verified ties on the same facade."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import combinations
import math
import os

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix

from .calibration import _render_projected_building_mask
from .facade_visibility import scene_depth, surface_at_pixels, wall_distance
from .geometry import camera_basis, effective_camera_params, focal_length_px, project_points
from .segmentation import load_verified_mask


_PARAMS = ("x", "z", "yaw", "pitch", "roll", "fov")
_ADJUSTMENTS = ("dx", "dz", "d_yaw", "d_pitch", "d_roll", "d_fov")
_LIMITS = np.array([3.0, 3.0, 7.0, 6.0, 3.0, 10.0])


@dataclass
class _Features:
    pixels: np.ndarray
    on_wall: np.ndarray
    descriptors: np.ndarray


@dataclass
class _WallPhoto:
    gray: np.ndarray
    valid: np.ndarray
    params: dict
    height: float


@dataclass
class FacadeTie:
    first: str
    second: str
    first_pixels: np.ndarray
    second_pixels: np.ndarray
    point: np.ndarray
    normal: np.ndarray
    trust: float = 1.0


def _intersect(pixels, params, point, normal):
    origin = np.array([params["x"], params["y"], params["z"]])
    forward, right, up = camera_basis(params["yaw"], params["pitch"], params["roll"])
    focal = focal_length_px(params["width"], params["fov"])
    rays = (forward + (pixels[:, :1] - params["width"] / 2) * right / focal
            + (params["height"] / 2 - pixels[:, 1:]) * up / focal)
    denominator = rays @ normal
    safe = np.where(np.abs(denominator) < 1e-5, np.copysign(1e-5, denominator), denominator)
    depth = ((point - origin) @ normal) / safe
    return origin + rays * depth[:, None], depth


def _features(camera, buildings, scene, max_distance, detector):
    mask = load_verified_mask(camera)
    if mask is None:
        return {}, None, None
    gray = cv2.imread(camera.image_path, cv2.IMREAD_GRAYSCALE)
    if gray is None or gray.shape != mask.shape:
        return {}, None, None
    height, width = gray.shape
    params = dict(effective_camera_params(camera), width=width, height=height)
    max_dim = max(height, width)
    if max_dim > 1024:
        scale = 1024 / max_dim
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        mask = cv2.resize(mask, gray.shape[::-1], interpolation=cv2.INTER_NEAREST)
    inner = cv2.erode(mask, np.ones((7, 7), dtype=np.uint8))
    keypoints, descriptors = detector.detectAndCompute(gray, inner)
    pixels = np.array([key.pt for key in keypoints], dtype=np.float32).reshape(-1, 2)
    if len(pixels):
        pixels *= (width / gray.shape[1], height / gray.shape[0])
    x, y = pixels.T.copy()
    visibility = scene_depth(camera, params, scene, ownership=True)
    out = {}
    for building in buildings:
        for facade in building.facades:
            if wall_distance(facade, params["x"], params["z"]) > max_distance:
                continue
            face = (building.id, facade.index)
            if face not in visibility.surfaces:
                continue
            owned = (surface_at_pixels(visibility, face, x[:, None], y[:, None], width, height).ravel()
                     if len(pixels) >= 8 else np.zeros(len(pixels), dtype=bool))
            feature = None
            point = np.array([facade.p0[0], 0, facade.p0[1]])
            normal = np.array([facade.normal[0], 0, facade.normal[1]])
            tangent = np.array([-normal[2], 0, normal[0]])
            if owned.sum() >= 8:
                hits, depth = _intersect(pixels[owned], params, point, normal)
                local = np.stack(((hits - point) @ tangent, hits[:, 1]), axis=-1)
                valid = (depth > 0.5) & (depth <= max_distance) & (local[:, 0] > 0.08)
                valid &= (local[:, 0] < facade.length - 0.08) & (local[:, 1] > 0.15) & (local[:, 1] < building.height)
                if valid.sum() >= 8:
                    ids = np.flatnonzero(owned)[valid]
                    if len(ids) > 700:
                        ids = np.array(sorted(ids, key=lambda i: keypoints[i].response, reverse=True)[:700])
                        hits, _ = _intersect(pixels[ids], params, point, normal)
                        on_wall = np.stack(((hits - point) @ tangent, hits[:, 1]), axis=-1)
                    else:
                        on_wall = local[valid]
                    feature = _Features(pixels[ids], on_wall, descriptors[ids])
            out[face] = feature
    cam_ctx = (gray, inner, params, visibility)
    return out, params, cam_ctx


def _wall_points(facade, pixels, shape, height):
    rows, cols = shape
    u = (pixels[:, 0] + 0.5) / cols
    v = 1 - (pixels[:, 1] + 0.5) / rows
    return np.column_stack((facade.p0[0] + u * (facade.p1[0] - facade.p0[0]), height * v,
                            facade.p0[1] + u * (facade.p1[1] - facade.p0[1])))


def _rectify(gray, mask, params, scene, face, facade, height, max_distance):
    label = scene.surfaces.get(face)
    if label is None:
        return None
    shape = 144, int(np.clip(round(144 * facade.length / max(height, 2)), 80, 320))
    y, x = np.indices(shape)
    grid = _wall_points(facade, np.column_stack((x.ravel(), y.ravel())), shape, height)
    uv, depth = project_points(grid, params)
    x, y = uv.T.astype(np.float32).reshape(2, *shape)
    valid = surface_at_pixels(scene, face, x, y, params["width"], params["height"])
    valid &= (depth.reshape(shape) > 0.5)
    valid &= np.hypot(grid[:, 0] - params["x"], grid[:, 2] - params["z"]).reshape(shape) <= max_distance
    x *= gray.shape[1] / params["width"]
    y *= gray.shape[0] / params["height"]
    valid &= cv2.remap(mask, x, y, cv2.INTER_NEAREST) > 127
    if valid.sum() < 550:
        return None
    photo = cv2.remap(gray, x, y, cv2.INTER_LINEAR)
    return _WallPhoto(photo, valid, params, height)


def _flow_matches(a, b, facade):
    """Track local corners after rectifying both photos onto the same wall."""
    overlap = cv2.erode((a.valid & b.valid).astype(np.uint8), np.ones((11, 11), dtype=np.uint8))
    if overlap.sum() < 350:
        return None
    points = cv2.goodFeaturesToTrack(a.gray, maxCorners=140, qualityLevel=0.035, minDistance=5,
                                     mask=overlap)
    if points is None or len(points) < 12:
        return None
    found, ok, _ = cv2.calcOpticalFlowPyrLK(a.gray, b.gray, points, None, winSize=(15, 15), maxLevel=2)
    if found is None:
        return None
    back, again, _ = cv2.calcOpticalFlowPyrLK(b.gray, a.gray, found, None, winSize=(15, 15), maxLevel=2)
    if back is None:
        return None
    source, target = points.reshape(-1, 2), found.reshape(-1, 2)
    valid = ok.ravel().astype(bool) & again.ravel().astype(bool) & np.isfinite(target).all(axis=1)
    valid &= np.linalg.norm(back.reshape(-1, 2) - source, axis=1) < 0.8
    valid &= np.linalg.norm(target - source, axis=1) < min(16, 0.12 * a.gray.shape[1])
    good = []
    interior = cv2.erode(b.valid.astype(np.uint8), np.ones((11, 11), dtype=np.uint8))
    for i in np.flatnonzero(valid):
        x, y = np.rint(target[i]).astype(int)
        if not (0 <= x < interior.shape[1] and 0 <= y < interior.shape[0] and interior[y, x]):
            continue
        left = cv2.getRectSubPix(a.gray, (9, 9), tuple(source[i])).astype(np.float32)
        right = cv2.getRectSubPix(b.gray, (9, 9), tuple(target[i])).astype(np.float32)
        left -= left.mean()
        right -= right.mean()
        if (left * right).sum() > 0.83 * max(np.linalg.norm(left) * np.linalg.norm(right), 200):
            good.append(i)
    if len(good) < 12:
        return None
    source, target = source[good], target[good]
    _, inliers = cv2.findHomography(source, target, cv2.RANSAC, 1.6)
    if inliers is None:
        return None
    keep = inliers.ravel() > 0
    if keep.sum() < max(12, 0.7 * len(keep)) or (np.ptp(source[keep], axis=0) < [16, 14]).any():
        return None
    result = []
    for photo, uv in ((a, source[keep]), (b, target[keep])):
        world = _wall_points(facade, uv, photo.gray.shape, photo.height)
        result.append(project_points(world, photo.params)[0])
    return tuple(result)


def _match(first, second, matcher):
    # Narrow the descriptor search to plausible spots on the same physical wall.
    distance = np.linalg.norm(first.on_wall[:, None] - second.on_wall, axis=-1)
    allowed = (distance < 5).astype(np.uint8)

    def ranked(a, b, mask):
        return {items[0].queryIdx: items[0].trainIdx
                for items in matcher.knnMatch(a.descriptors, b.descriptors, k=2, mask=mask)
                if len(items) == 2 and items[0].distance < 0.76 * items[1].distance}

    forward, reverse = ranked(first, second, allowed), ranked(second, first, allowed.T.copy())
    pairs = [(i, j) for i, j in forward.items() if reverse.get(j) == i]
    if len(pairs) < 8:
        return None
    i, j = np.asarray(pairs).T
    _, inliers = cv2.findHomography(first.on_wall[i], second.on_wall[j], cv2.RANSAC, 0.4)
    if inliers is None:
        return None
    keep = inliers.ravel() > 0
    i, j = i[keep], j[keep]
    if len(i) < max(8, len(pairs) * 0.55) or (np.ptp(first.on_wall[i], axis=0) < [0.85, 0.75]).any():
        return None
    # Cap dense repeated patterns and hold back spatially spread feature pairs.
    order = np.lexsort((first.on_wall[i, 1], first.on_wall[i, 0]))
    subset = order[np.linspace(0, len(order) - 1, min(70, len(order)), dtype=int)]
    return first.pixels[i[subset]], second.pixels[j[subset]]


def _residual(tie, poses):
    first, second = poses[tie.first], poses[tie.second]
    from_first, depth_a = _intersect(tie.first_pixels, first, tie.point, tie.normal)
    from_second, depth_b = _intersect(tie.second_pixels, second, tie.point, tie.normal)
    into_second, front_b = project_points(from_first, second)
    into_first, front_a = project_points(from_second, first)
    residual = np.concatenate((into_first - tie.first_pixels, into_second - tie.second_pixels), axis=1)
    valid = (depth_a > 0.3) & (depth_b > 0.3) & (front_a > 0.3) & (front_b > 0.3)
    return np.where(valid[:, None], residual, np.copysign(150.0, residual)).clip(-300, 300)


def _solve_component_ties(params, group, ties, preserve_silhouette):
    """Solve least-squares pose deltas for a single connected component of cameras."""
    counts = {cid: 0 for cid in group}
    for tie in ties:
        counts[tie.first] += len(tie.first_pixels)
        counts[tie.second] += len(tie.first_pixels)
    anchor = max(group, key=lambda cid: (counts[cid], cid))
    offsets = {cid: index * len(_PARAMS) for index, cid in enumerate(sorted(c for c in group if c != anchor))}
    if not offsets:
        return {}, [], []

    def split(tie, holdout):
        held = np.arange(len(tie.first_pixels)) % 5 == 2
        indices = held if holdout else ~held
        return FacadeTie(tie.first, tie.second, tie.first_pixels[indices], tie.second_pixels[indices], tie.point, tie.normal, tie.trust)

    train, test = ([split(tie, held) for tie in ties] for held in (False, True))
    train_size = sum(len(tie.first_pixels) for tie in train)
    test_size = sum(len(tie.first_pixels) for tie in test)
    if train_size < 12 or test_size < 3:
        return {}, train, test

    dimension = len(_PARAMS) * len(offsets)
    limits = np.tile(_LIMITS, len(offsets))
    sparse = lil_matrix((train_size * 4 + dimension, dimension), dtype=np.int8)
    row = 0
    for tie in train:
        end = row + 4 * len(tie.first_pixels)
        for cid in (tie.first, tie.second):
            if cid in offsets:
                start = offsets[cid]
                sparse[row:end, start:start + len(_PARAMS)] = 1
        row = end
    for i in range(dimension):
        sparse[row + i, i] = 1

    def poses(vector):
        adjusted = {cid: params[cid] for cid in group}
        for cid, start in offsets.items():
            deltas = vector[start:start + len(_PARAMS)]
            current = {name: params[cid][name] + delta for name, delta in zip(_PARAMS, deltas)}
            current["fov"] = np.clip(current["fov"], 20.0, 150.0)
            adjusted[cid] = dict(params[cid], **current)
        return adjusted

    def objective(vector):
        current = poses(vector)
        error = np.concatenate([tie.trust * _residual(tie, current).ravel() for tie in train])
        return np.r_[error, 16 * vector / limits]

    solution = least_squares(
        objective, np.zeros(dimension), bounds=(-limits, limits), jac_sparsity=sparse.tocsr(),
        loss="soft_l1", f_scale=5.0, ftol=1e-3, xtol=1e-3, gtol=1e-3, max_nfev=30,
    )
    after = poses(solution.x)
    if preserve_silhouette is not None:
        for cid in offsets:
            proposal = after[cid]
            for fraction in (1.0, 0.7, 0.4, 0.0):
                candidate = dict(params[cid], **{
                    key: params[cid][key] + fraction * (proposal[key] - params[cid][key])
                    for key in _PARAMS
                })
                if fraction == 0 or preserve_silhouette(cid, params[cid], candidate):
                    after[cid] = candidate
                    break
    return {cid: after[cid] for cid in offsets if after[cid] != params[cid]}, train, test


def optimize_facade_ties(params, ties, preserve_silhouette=None):
    """Solve for small pose deltas per connected component and approve on held-out pairs."""
    counts = {cid: 0 for cid in params}
    for tie in ties:
        counts[tie.first] += len(tie.first_pixels)
        counts[tie.second] += len(tie.first_pixels)
    active = [cid for cid, count in counts.items() if count]
    if len(active) < 2:
        return {}, {"pairs": 0}

    # Partition cameras into independent connected components so large neighborhoods
    # don't suffer super-linear Jacobian blowup in a single coupled least_squares call.
    components = []
    remaining = set(active)
    while remaining:
        group = {min(remaining)}
        while True:
            connected = {c for tie in ties if tie.first in group or tie.second in group
                         for c in (tie.first, tie.second)}
            if connected == group:
                break
            group = connected
        components.append(group)
        remaining -= group

    after = params.copy()
    all_train_size = 0
    all_test = []
    for group in components:
        comp_ties = [tie for tie in ties if tie.first in group and tie.second in group]
        comp_updates, comp_train, comp_test = _solve_component_ties(params, group, comp_ties, preserve_silhouette)
        all_train_size += sum(len(t.first_pixels) for t in comp_train)
        all_test.extend(comp_test)
        after.update(comp_updates)

    test_size = sum(len(tie.first_pixels) for tie in all_test)
    stats = {"pairs": all_train_size + test_size, "held_pairs": test_size}
    if all_train_size < 12 or test_size < 3:
        return {}, stats

    def error(current):
        squared = np.concatenate([(np.linalg.norm(_residual(tie, current).reshape(-1, 2), axis=-1))**2 for tie in all_test])
        return float(np.sqrt(np.minimum(squared, 120**2).mean()))

    before_px, after_px = error(params), error(after)
    stats.update(before_px=round(before_px, 2), after_px=round(after_px, 2))
    if not np.isfinite(after_px) or after_px >= before_px * 0.92:
        return {}, stats
    return {cid: after[cid] for cid in active if after[cid] != params[cid]}, stats


def _silhouette_guard(cameras, scene):
    cameras = {cam.id: cam for cam in cameras}
    cache = {}

    def preserve(cid, initial, candidate):
        cam = cameras[cid]
        if cid not in cache:
            mask = load_verified_mask(cam)
            if mask is None:
                cache[cid] = None
            else:
                width, height = (max(32, round(initial[key] * 0.25)) for key in ("width", "height"))
                expected = cv2.resize(mask, (width, height), interpolation=cv2.INTER_AREA) > 127
                nearby = [b for b in scene if b.id in cam.visible_building_ids]
                projected = _render_projected_building_mask(nearby, cam, initial, scale=0.25) > 0
                shared = int((expected & projected).sum())
                cache[cid] = (expected, nearby, shared, int((expected | projected).sum()))
        baseline = cache[cid]
        if baseline is None or baseline[2] < 100:
            return True
        expected, nearby, shared, area = baseline
        projected = _render_projected_building_mask(nearby, cam, candidate, scale=0.25) > 0
        iou = int((expected & projected).sum()) / max(1, int((expected | projected).sum()))
        previous = shared / max(1, area)
        return iou >= previous - min(0.018, previous * 0.055)

    return preserve


def refine_facade_poses(cameras, buildings, scene, max_distance):
    params, by_face, ties, cam_ctxs = {}, {}, [], {}

    def extract_one(cam):
        # Each worker thread uses its own SIFT instance (OpenCV releases the GIL).
        det = cv2.SIFT_create(nfeatures=2200, contrastThreshold=0.02)
        return cam, _features(cam, buildings, scene, max_distance, det)

    workers = min(8, max(1, os.cpu_count() or 4), max(1, len(cameras)))
    if workers > 1 and len(cameras) >= 4:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            extracted = list(pool.map(extract_one, cameras))
    else:
        extracted = [extract_one(cam) for cam in cameras]

    for cam, (features, pose, cam_ctx) in extracted:
        if not features:
            continue
        params[cam.id] = pose
        cam_ctxs[cam.id] = cam_ctx
        for face, feat in features.items():
            by_face.setdefault(face, []).append((cam, feat))

    facades = {(b.id, f.index): (f, b.height) for b in buildings for f in b.facades}
    rect_cache = {}

    def get_wall_photo(cam_id, face):
        key = (cam_id, face)
        if key not in rect_cache:
            gray, inner, pose, visibility = cam_ctxs[cam_id]
            facade, height = facades[face]
            rect_cache[key] = _rectify(gray, inner, pose, visibility, face, facade, height, max_distance)
        return rect_cache[key]

    matcher = cv2.BFMatcher()
    flow_pairs = 0
    for face, items in by_face.items():
        facade, _ = facades[face]
        point = np.array([facade.p0[0], 0, facade.p0[1]])
        normal = np.array([facade.normal[0], 0, facade.normal[1]])
        items.sort(key=lambda item: len(item[1].pixels) if item[1] is not None else 0, reverse=True)
        for (a, first), (b, second) in combinations(items[:8], 2):
            if math.hypot(a.x - b.x, a.z - b.z) < 1.0:
                continue
            match = _match(first, second, matcher) if first is not None and second is not None else None
            trust = 1.0
            if match is None:
                left = get_wall_photo(a.id, face)
                right = get_wall_photo(b.id, face)
                if left is not None and right is not None:
                    match = _flow_matches(left, right, facade)
                    trust = 0.65
                    if match is not None:
                        flow_pairs += len(match[0])
            if match is not None:
                ties.append(FacadeTie(a.id, b.id, *match, point, normal, trust))
    updates, stats = optimize_facade_ties(params, ties, _silhouette_guard(cameras, scene))
    corrections = {}
    for cam in cameras:
        if cam.id in updates:
            base, refined = params[cam.id], updates[cam.id]
            corrections[cam.id] = cam.adjustments.model_copy(update={
                adj: round(getattr(cam.adjustments, adj) + float(refined[param] - base[param]), 4)
                for adj, param in zip(_ADJUSTMENTS, _PARAMS)
            })
    stats.update(cameras=len(corrections), flow_pairs=flow_pairs,
                 matched_facades=len({tuple(tie.point) + tuple(tie.normal) for tie in ties}))
    return corrections, stats
