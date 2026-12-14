"""Triangulate wall features in an OSM facade's metric coordinate system."""

import cv2
import numpy as np


def _features(image, weight):
    mask = cv2.erode((weight > 0).astype(np.uint8), np.ones((7, 7), np.uint8))
    return cv2.SIFT_create(contrastThreshold=.015).detectAndCompute(
        cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), mask)


def _matches(first, second):
    ka, da = first
    kb, db = second
    if min(len(ka), len(kb)) < 2:
        return np.empty((0, 4))
    matcher = cv2.BFMatcher()
    def pairs(a, b):
        return {m.queryIdx: m.trainIdx for m, n in matcher.knnMatch(a, b, k=2)
                if m.distance < .8*n.distance}

    reverse = pairs(db, da)
    points = [(*ka[i].pt, *kb[j].pt) for i, j in pairs(da, db).items() if reverse.get(j) == i]
    return np.unique(np.round(points, 1).reshape(-1, 4), axis=0)


def triangulate(points, a, b, shape, length):
    """Intersect paired rays. Images have already been rectified onto the zero plane."""
    rows, cols = shape
    first, second = points[:, :2], points[:, 2:]
    def slopes(camera, xy):
        u, v, distance = camera
        return (np.array([cols*u, rows*(1-v)]) - xy)/distance

    rate = slopes(a, first) - slopes(b, second)
    separation = second-first
    denom = np.sum(rate**2, axis=1)
    depth = np.sum(rate*separation, axis=1)/np.maximum(denom, 1e-8)
    miss = np.linalg.norm(rate*depth[:, None]-separation, axis=1)
    good = (np.sqrt(denom) >= .16*cols/length) & (miss <= .013*cols)
    good &= (depth > -6) & (depth < min(6, .35*min(a[2], b[2])))
    return np.column_stack((first[:, 0]/cols, first[:, 1]/rows, depth, miss))[good]


def plane_depth(points, minimum=6):
    """Estimate a dominant signed offset, rejecting isolated or single-storey matches."""
    if len(points) < minimum:
        return None
    depth = points[:, 2]
    # Consensus to initialize, then continuous robust location in metres.
    candidates = np.arange(-6, 6.01, .1)
    votes = np.maximum(0, 1-((depth[:, None]-candidates)/.55)**2).sum(0)
    z = candidates[votes.argmax()]
    for _ in range(5):
        weights = np.maximum(0, 1-((depth-z)/.6)**2)**2
        if weights.sum() < 1:
            return None
        z = np.average(depth, weights=weights)
    inliers = points[np.abs(depth-z) < .48]
    if (len(inliers) < max(minimum, .45*len(points)) or np.ptp(inliers[:, 1]) < .14
            or len(np.unique((inliers[:, :2]*32).astype(int), axis=0)) < minimum):
        return None
    return float(z), len(inliers)


def _camera(view, face, height):
    p = view.params
    d = np.array([p["x"], p["z"]])-face.p0
    return (d @ (np.array(face.p1)-face.p0)/face.length**2, p["y"]/height, d @ face.normal)


def measure_profile(face, sections, samples, anchor, height):
    """Find a well-supported camera pair, keeping all offsets in one reference frame."""
    ref = next((s for s in samples if s[1].id == anchor.id), None)
    if ref is None or len(samples) < 2:
        return None
    first = _features(*ref[2:])
    a = _camera(anchor, face, height)
    if len(sections) < 3:
        return None
    left, right = sections[0], sections[1]
    center = max(sections[2:], key=lambda s: s.u1 - s.u0)
    best = None
    for _, view, image, weight in samples:
        if view.id == anchor.id:
            continue
        b = _camera(view, face, height)
        if min(a[2], b[2]) < 5:
            continue
        matches = _matches(first, _features(image, weight))
        points = triangulate(matches, a, b, weight.shape, face.length)
        x = points[:, 0]
        front = plane_depth(points[((left.u0 < x) & (x < left.u1))
                                   | ((right.u0 < x) & (x < right.u1))], 10)
        if front is None:
            continue
        wing = plane_depth(points[(x < left.u0-.018) | (x > right.u1+.018)])
        core = plane_depth(points[(center.u0+.01 < x) & (x < center.u1-.01)], 5)
        if wing and not .3 < front[0]-wing[0] < 6:
            wing = None
        if not wing and not core:
            continue
        count = front[1] + sum(p[1] for p in (wing, core) if p)
        if best is None or count > best["inliers"]:
            best = dict(front=front[0], wing=wing[0] if wing else None,
                        center=core[0] if core else None, inliers=count, cameras=[anchor.id, view.id])
    return best


def _warp_to_plane(image, mask, cam, z_m, xs, ys):
    """Project (xs, ys) on depth plane z_m back onto the z=0 rectified canvas."""
    h, w = mask.shape
    u_c, v_c, d_c = cam
    if d_c <= max(4.0, z_m + 2.0):
        return None, None
    scale = d_c / (d_c - z_m)
    cam_x, cam_y = u_c * w, (1.0 - v_c) * h
    map_x = (cam_x + scale * (xs - cam_x)).astype(np.float32)
    map_y = (cam_y + scale * (ys - cam_y)).astype(np.float32)
    warped_img = cv2.remap(image, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    warped_mask = cv2.remap(
        mask.astype(np.float32), map_x, map_y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0
    ) > 0.5
    inside = (map_x >= 1) & (map_x < w - 2) & (map_y >= 1) & (map_y < h - 2)
    return warped_img, warped_mask & inside


def measure_bay_depths(face, bays, samples, height, offsets=None):
    """Estimate signed metric depth (m) per bay from multi-view parallax consistency.

    Uses dense 2D projective plane-sweep across distinct camera positions (invariant to
    exposure/color changes via normalized high-pass correlation + silhouette overlap).
    Returns {bay_tuple: (depth_m, confidence)} for bays with confident stereo support.
    """
    if offsets is None:
        offsets = np.arange(-5.0, 5.01, 0.5)
    else:
        offsets = np.asarray(offsets, dtype=np.float64)

    # Keep distinct camera locations with valid camera parameters.
    views = []
    for _, view, rgb, mask in samples:
        if not hasattr(view, "params") or not view.params:
            continue
        loc = getattr(view, "location", None) or (view.params["x"], view.params["z"])
        if any(np.hypot(loc[0] - other[0][0], loc[1] - other[0][1]) < 1.5 for other in views):
            continue
        cam = _camera(view, face, height)
        if cam[2] < 6.0:
            continue
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
        hp = gray - cv2.GaussianBlur(gray, (0, 0), 2.5)
        views.append((loc, view, cam, hp, mask.astype(bool)))
    if len(views) < 2:
        return {}

    h, w = views[0][4].shape
    results = {}
    p0 = np.asarray(face.p0, dtype=np.float64)
    along = np.asarray(face.p1, dtype=np.float64) - p0
    min_baseline = np.radians(5.5)

    for lo, hi in bays:
        lo_i, hi_i = max(0, int(lo)), min(w, int(hi))
        if hi_i - lo_i < 16:
            continue
        # Subsample bay grid at stride 2 for speed while preserving edges and roofline.
        gx = np.arange(lo_i + 1, hi_i - 1, 2, dtype=np.float32)
        gy = np.arange(4, h - 2, 2, dtype=np.float32)
        if len(gx) < 6 or len(gy) < 16:
            continue
        xs, ys = np.meshgrid(gx, gy)
        bay_mid = p0 + ((lo_i + hi_i) / (2.0 * w)) * along

        # Select views that actually observe this bay.
        active = []
        for loc, view, cam, hp, mask in views:
            if mask[:, lo_i:hi_i].mean() < 0.14:
                continue
            bearing = float(np.arctan2(loc[0] - bay_mid[0], loc[1] - bay_mid[1]))
            warped = []
            for z in offsets:
                wi, wm = _warp_to_plane(hp, mask, cam, float(z), xs, ys)
                warped.append((wi, wm))
            active.append((bearing, warped))
        if len(active) < 2:
            continue

        scores = np.zeros(len(offsets), dtype=np.float64)
        ncc_sum = np.zeros(len(offsets), dtype=np.float64)
        total_w = np.zeros(len(offsets), dtype=np.float64)
        min_shared = max(60, int(0.08 * xs.size))

        for i in range(len(active)):
            for j in range(i + 1, len(active)):
                ang = abs(active[i][0] - active[j][0])
                if ang > np.pi:
                    ang = 2 * np.pi - ang
                if ang < min_baseline:
                    continue
                pair_w = float(np.sin(min(ang, np.pi / 2)))
                wi_list, wj_list = active[i][1], active[j][1]
                for k, z in enumerate(offsets):
                    img_a, m_a = wi_list[k]
                    img_b, m_b = wj_list[k]
                    if img_a is None or img_b is None:
                        continue
                    both = m_a & m_b
                    n_both = int(both.sum())
                    if n_both < min_shared:
                        continue
                    a_vals = img_a[both]
                    b_vals = img_b[both]
                    a_vals = a_vals - a_vals.mean()
                    b_vals = b_vals - b_vals.mean()
                    denom = float(np.linalg.norm(a_vals) * np.linalg.norm(b_vals))
                    if denom < 1e-3:
                        continue
                    ncc = float(np.dot(a_vals, b_vals) / denom)
                    # Mask IoU locks the roofline silhouette onto the true depth plane.
                    union = int((m_a | m_b).sum())
                    iou = n_both / max(1, union)
                    combined = 0.72 * ncc + 0.28 * iou
                    w_pair = pair_w * np.sqrt(n_both)
                    scores[k] += w_pair * combined
                    ncc_sum[k] += w_pair * ncc
                    total_w[k] += w_pair

        valid_k = total_w > 0
        if not valid_k.any():
            continue
        mean_score = np.where(valid_k, scores / np.maximum(total_w, 1e-8), -1.0)
        mean_ncc = np.where(valid_k, ncc_sum / np.maximum(total_w, 1e-8), -1.0)
        # Gentle preference against extreme depths when scores are nearly tied.
        penalized = mean_score - 0.003 * np.abs(offsets)
        best_k = int(np.argmax(penalized))
        best_score = float(mean_score[best_k])
        best_ncc = float(mean_ncc[best_k])
        zero_k = int(np.argmin(np.abs(offsets)))
        zero_score = float(mean_score[zero_k]) if valid_k[zero_k] else 0.0
        # Require genuine appearance correlation (not just mask overlap from drifted poses).
        if best_score < 0.36 or best_ncc < 0.26:
            continue
        # Parabolic sub-step refinement around the winning plane.
        z_est = float(offsets[best_k])
        if 0 < best_k < len(offsets) - 1 and valid_k[best_k - 1] and valid_k[best_k + 1]:
            y0, y1, y2 = penalized[best_k - 1], penalized[best_k], penalized[best_k + 1]
            denom = y0 - 2 * y1 + y2
            if denom < -1e-6:
                step = float(offsets[1] - offsets[0])
                delta = np.clip(0.5 * (y0 - y2) / denom, -0.5, 0.5)
                z_est = float(offsets[best_k] + delta * step)
        # If non-zero depth doesn't beat zero meaningfully, snap to zero.
        if abs(z_est) > 0.35 and best_score < zero_score + 0.02:
            z_est = 0.0
        results[(lo_i, hi_i)] = (float(np.clip(z_est, -5.0, 5.0)), best_ncc)
    return results

