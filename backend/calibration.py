"""Multi-view building height matching and street-view camera pose/FOV calibration."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from scipy.optimize import minimize
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from .config import MASKS_DIR
from .geometry import (
    LocalProjection,
    build_facades,
    camera_basis,
    effective_camera_params,
    ensure_ccw,
    focal_length_px,
    project_building_to_camera,
    project_points,
)
from .models import BuildingPrism, CameraAdjustments, CameraCapture
from .facade_visibility import wall_distance
from .segmentation import load_verified_mask


def valid_storey_height(building: BuildingPrism, height: float) -> bool:
    """Keep roofline matches compatible with the tagged number of storeys."""
    levels = building.levels
    if not levels or not 1 <= levels <= 35:
        return True
    tag_height = building.tags.get("height")
    if tag_height:
        return 0.8 * building.osm_height <= height <= 1.25 * building.osm_height
    if building.tags.get("building") in ("apartments", "residential"):
        min_per_level = 2.85 if levels >= 8 else (2.72 if levels >= 5 else 2.45)
        return min_per_level * levels <= height <= 3.75 * levels + 1.8
    return 2.45 * levels <= height <= 4.15 * levels + 2.0


def _render_projected_building_mask(
    buildings: List[BuildingPrism],
    cam: CameraCapture,
    params: Dict[str, float],
    scale: float = 0.25,
    height_overrides: Optional[Dict[str, float]] = None,
) -> np.ndarray:
    """Render binary mask of projected 3D OSM building prisms at reduced resolution for fast IoU scoring."""
    w = max(32, int(round(params["width"] * scale)))
    h = max(32, int(round(params["height"] * scale)))
    canvas = np.zeros((h, w), dtype=np.uint8)

    scaled_params = dict(params)
    scaled_params["width"] = float(w)
    scaled_params["height"] = float(h)

    for b in buildings:
        bh = height_overrides.get(b.id, b.height) if height_overrides else b.height
        proj = project_building_to_camera(b, cam, override_params=scaled_params, override_height=bh)
        for fac in proj["facades"]:
            pts = np.round(np.array(fac["polygon"], dtype=np.float32)).astype(np.int32)
            if len(pts) >= 3:
                cv2.fillPoly(canvas, [pts], 255)
    return canvas


def _render_projected_roi_mask(
    buildings: List[BuildingPrism],
    cam: CameraCapture,
    params: Dict[str, float],
    rx0: float,
    ry0: float,
    roi_w: int,
    roi_h: int,
    roi_scale: float,
    height_overrides: Optional[Dict[str, float]] = None,
) -> np.ndarray:
    """Render projected 3D prisms directly into an ROI canvas with sub-pixel (shift=4) precision."""
    canvas = np.zeros((roi_h, roi_w), dtype=np.uint8)
    for b in buildings:
        bh = height_overrides.get(b.id, b.height) if height_overrides else b.height
        proj = project_building_to_camera(b, cam, override_params=params, override_height=bh)
        for fac in proj["facades"]:
            pts = np.asarray(fac["polygon"], dtype=np.float64)
            if len(pts) >= 3:
                shifted = np.column_stack(((pts[:, 0] - rx0) * roi_scale, (pts[:, 1] - ry0) * roi_scale))
                fixed = np.round(shifted * 16.0).astype(np.int32)
                cv2.fillPoly(canvas, [fixed], 255, shift=4)
    return canvas


def _sky_above(image, u, top):
    """Reject foliage and sign edges when the mask ends below the roof."""
    patch = image[max(0, top-20):top-2, max(0,u-6):u+7]
    if not patch.size:
        return False
    blue, green, red = cv2.split(patch.astype(np.float32))
    return np.mean((blue > 125) & (blue >= green-8) & (blue >= red-10)) >= .65


def estimate_building_height_multiview(
    building: BuildingPrism,
    cameras_by_id: Dict[str, CameraCapture],
    min_height_m: float = 3.5,
    max_height_m: float = 85.0,
    *,
    max_distance: float = 100.0,
    buildings_by_id: Optional[Dict[str, BuildingPrism]] = None,
) -> Tuple[float, float]:
    """
    Estimate a building's true height (meters) by intersecting rays from the top roofline
    of the YOLO26 building mask across ALL observing street-view cameras with each visible facade plane.
    Returns (estimated_height_m, confidence_0_to_1).
    """
    estimates: List[float] = []
    weights: List[float] = []
    positions = []
    untagged = not building.levels and not building.tags.get("height")

    for cid in building.observing_camera_ids:
        cam = cameras_by_id.get(cid)
        if cam is None:
            continue
        mask = load_verified_mask(cam)
        if mask is None:
            continue

        mh, mw = mask.shape[:2]
        image = cv2.imread(cam.image_path) if untagged else None
        occ_full, sky_full = _load_semantic_regions(cam, mask > 127, mw, mh)
        has_sem_overlay = bool(np.any(occ_full) or np.any(sky_full))
        params = effective_camera_params(cam)
        params["width"] = float(mw)
        params["height"] = float(mh)

        cam_pos = np.array([params["x"], params["y"], params["z"]], dtype=np.float64)
        forward, right, up = camera_basis(params["yaw"], params["pitch"], params["roll"])
        f = focal_length_px(float(mw), params["fov"])
        cx = mw * 0.5
        cy = mh * 0.5

        proj = project_building_to_camera(building, cam, override_params=params)
        taller_mask = None
        if buildings_by_id:
            taller = [
                buildings_by_id[bid]
                for bid in cam.visible_building_ids
                if bid != building.id and bid in buildings_by_id
                and buildings_by_id[bid].height > max(building.height, building.osm_height) * 1.15
            ]
            if taller:
                taller_mask = _render_projected_building_mask(taller, cam, params, scale=0.5) > 127
        for f_proj in proj["facades"]:
            fac = building.facades[f_proj["facade_index"]]
            if wall_distance(fac, params["x"], params["z"]) > max_distance:
                continue
            cos_inc = max(0.0, float(f_proj["cos_incidence"]))
            if cos_inc < 0.25:
                continue

            poly_uv = np.asarray(f_proj["polygon"], dtype=np.float64)
            proj_w = float(poly_uv[:, 0].max() - poly_uv[:, 0].min()) if len(poly_uv) else 100.0
            proj_h = float(poly_uv[:, 1].max() - poly_uv[:, 1].min()) if len(poly_uv) else 100.0
            half_w = 0 if proj_w < 18.0 else (1 if proj_w < 45.0 else 2)
            min_ys = 5 if proj_h < 28.0 else 12
            min_span = 4 if proj_h < 28.0 else 6

            # Sample columns along the facade base segment p0 -> p1
            n_samples = 11
            for s in np.linspace(0.15, 0.85, n_samples):
                wx = fac.p0[0] + s * (fac.p1[0] - fac.p0[0])
                wz = fac.p0[1] + s * (fac.p1[1] - fac.p0[1])
                base_pt = np.array([[wx, 0.0, wz]], dtype=np.float64)
                uv, depth = project_points(base_pt, params)
                if depth[0] < 1.5:
                    continue
                u = int(round(uv[0, 0]))
                v_base = int(round(uv[0, 1]))
                if u < 4 or u >= mw - 4:
                    continue

                # Scan column u in the building mask to find the topmost building pixel (roofline)
                col_slice = mask[:, max(0, u - half_w) : min(mw, u + half_w + 1)]
                col_any = np.mean(col_slice > 127, axis=1) > 0.4
                ys = np.where(col_any)[0]
                if len(ys) < min_ys:
                    continue
                v_top = int(ys[0])
                # Skip if roofline is clipped at the very top of the image frame
                if v_top <= 3:
                    continue
                # Reject columns where foreground foliage/occluders cap the building mask below the true roof.
                if has_sem_overlay and v_top >= 6:
                    ab_y0, ab_y1 = max(0, v_top - 14), max(1, v_top - 1)
                    ab_x0, ab_x1 = max(0, u - 4), min(mw, u + 5)
                    occ_above = float(np.mean(occ_full[ab_y0:ab_y1, ab_x0:ab_x1]))
                    sky_above_sem = float(np.mean(sky_full[ab_y0:ab_y1, ab_x0:ab_x1]))
                    if occ_above > 0.25 and sky_above_sem < 0.25:
                        continue
                # Skip columns whose topmost building pixel actually belongs to a taller building behind us.
                if taller_mask is not None:
                    tu = min(taller_mask.shape[1] - 1, max(0, int(round(u * 0.5))))
                    tv = min(taller_mask.shape[0] - 1, max(0, int(round(v_top * 0.5))))
                    if taller_mask[tv, tu]:
                        continue
                if untagged and (image is None or not _sky_above(image, u, v_top)):
                    continue
                # Ensure base is below top
                if v_base <= v_top + min_span:
                    continue

                # Cast 3D ray through pixel (u, v_top)
                ray_dir = (
                    forward
                    + ((u - cx) / f) * right
                    + ((cy - v_top) / f) * up
                )
                ray_dir /= (np.linalg.norm(ray_dir) + 1e-12)

                # Intersect ray with vertical facade plane: (P - P0) . normal = 0
                nx, nz = fac.normal[0], fac.normal[1]
                denom = ray_dir[0] * nx + ray_dir[2] * nz
                if abs(denom) < 1e-5:
                    continue
                t = ((fac.p0[0] - cam_pos[0]) * nx + (fac.p0[1] - cam_pos[2]) * nz) / denom
                if t <= 1.0 or t > 140.0:
                    continue

                hit_y = float(cam_pos[1] + t * ray_dir[1])
                if min_height_m <= hit_y <= max_height_m:
                    estimates.append(hit_y)
                    if untagged:
                        positions.append((round(cam.x), round(cam.z)))
                    weights.append(cos_inc / max(5.0, float(depth[0])))

    if not estimates:
        return building.height, 0.0

    arr = np.array(estimates, dtype=np.float64)
    w_arr = np.array(weights, dtype=np.float64)
    # Weighted median for robustness against trees / occlusions / adjacent taller roofs
    order = np.argsort(arr)
    arr_s = arr[order]
    w_s = w_arr[order]
    cum_w = np.cumsum(w_s)
    mid_idx = int(np.searchsorted(cum_w, 0.5 * cum_w[-1]))
    est_h = float(arr_s[min(mid_idx, len(arr_s) - 1)])
    if untagged:
        agreeing = [position for position, h in zip(positions, estimates)
                    if abs(h-est_h) <= max(1.5, .15*est_h)]
        if len(set(agreeing)) < 2 or len(agreeing) < max(4, .5*len(estimates)):
            return building.height, 0.0

    # Confidence from sample count & consistency (low MAD = high confidence)
    mad = float(np.median(np.abs(arr - est_h)))
    spread_score = max(0.0, 1.0 - mad / max(4.0, est_h * 0.25))
    count_score = min(1.0, len(estimates) / 14.0)
    confidence = round(0.55 * spread_score + 0.45 * count_score, 3)

    return round(est_h, 2), confidence


def _load_semantic_regions(
    cam: CameraCapture,
    target_mask: np.ndarray,
    width: int,
    height: int,
) -> Tuple[np.ndarray, np.ndarray]:
    """Return (occluder_mask, sky_mask) from the saved semantic overlay.

    Occluders (trees, cars, poles, people) may sit in front of buildings without penalizing
    a projected prism; sky is a strong negative and its boundary locks rooflines & side edges.
    """
    overlay_path = MASKS_DIR / f"{cam.id}_overlay.png"
    empty = np.zeros((height, width), dtype=bool)
    if not overlay_path.is_file():
        return empty, empty.copy()
    overlay = cv2.imread(str(overlay_path), cv2.IMREAD_UNCHANGED)
    if overlay is None or overlay.ndim != 3 or overlay.shape[2] < 3:
        return empty, empty.copy()
    bgr = overlay[:, :, :3]
    alpha = overlay[:, :, 3] if overlay.shape[2] == 4 else np.full(bgr.shape[:2], 255, dtype=np.uint8)
    sky_colors = (
        (235, 206, 135),  # Cityscapes sky
        (240, 205, 145),  # Heuristic sky
    )
    ground_colors = (
        (128, 64, 128),   # Cityscapes road
        (136, 86, 128),   # Heuristic road
        (232, 35, 244),   # Cityscapes sidewalk
        (152, 251, 152),  # Cityscapes terrain
    )
    sky_full = np.zeros(bgr.shape[:2], dtype=bool)
    for b, g, r in sky_colors:
        sky_full |= (bgr[:, :, 0] == b) & (bgr[:, :, 1] == g) & (bgr[:, :, 2] == r)
    background = (alpha == 0) | sky_full
    for b, g, r in ground_colors:
        background |= (bgr[:, :, 0] == b) & (bgr[:, :, 1] == g) & (bgr[:, :, 2] == r)
    if not np.any(background):
        return empty, empty.copy()
    bg_small = cv2.resize(background.astype(np.uint8) * 255, (width, height), interpolation=cv2.INTER_AREA) > 127
    sky_small = cv2.resize(sky_full.astype(np.uint8) * 255, (width, height), interpolation=cv2.INTER_AREA) > 127
    return (~target_mask) & (~bg_small), sky_small & (~target_mask)


def _load_occluder_mask(
    cam: CameraCapture,
    target_mask: np.ndarray,
    width: int,
    height: int,
) -> np.ndarray:
    """Identify foreground occluders (trees, cars, poles) from the saved semantic overlay."""
    return _load_semantic_regions(cam, target_mask, width, height)[0]


def _occlusion_iou(
    proj_mask: np.ndarray,
    target_mask: np.ndarray,
    bg_mask: np.ndarray,
    occ_mask: np.ndarray,
    sky_mask: Optional[np.ndarray] = None,
) -> float:
    """Occlusion-aware IoU that ignores foreground trees/cars while strongly penalizing sky spill."""
    inter = int(np.logical_and(proj_mask, target_mask).sum())
    fp_bg = int(np.logical_and(proj_mask, bg_mask).sum())
    fp_sky = int(np.logical_and(proj_mask, sky_mask).sum()) if sky_mask is not None else 0
    fp_occ = int(np.logical_and(proj_mask, occ_mask).sum())
    fn = int(np.logical_and(~proj_mask, target_mask).sum())
    # Sky is counted once in fp_bg and weighted +0.3x extra so prisms snap tightly to rooflines
    # without ducking below recessed central roof notches or balcony cutouts.
    return inter / max(1.0, inter + fp_bg + 0.30 * fp_sky + 0.15 * fp_occ + fn)


def calibrate_camera_pose(
    cam: CameraCapture,
    buildings_by_id: Dict[str, BuildingPrism],
    max_distance: float = 100.0,
) -> Tuple[CameraAdjustments, float]:
    """
    Optimize street-view camera corrections (dx, dz, d_yaw, d_pitch, d_fov)
    so projected 3D OSM building prisms align closely with the YOLO26 building mask
    and image vertical edges while tolerating foreground occluders (trees/vehicles).
    Returns (optimized_adjustments, alignment_iou_score).
    """
    mask = load_verified_mask(cam)
    if mask is None:
        return cam.adjustments, 0.0

    params = effective_camera_params(cam)
    vis_buildings = [
        buildings_by_id[bid]
        for bid in cam.visible_building_ids
        if bid in buildings_by_id
        and any(wall_distance(face, params["x"], params["z"]) <= max_distance
                for face in buildings_by_id[bid].facades)
    ]
    if not vis_buildings:
        return cam.adjustments, 0.0

    # Prevent shifting the camera inside any nearby building footprint.
    nearby_polys = [
        Polygon(b.footprint_local).buffer(0.4)
        for b in buildings_by_id.values()
        if len(b.footprint_local) >= 3
        and math.hypot(b.centroid_local[0] - cam.x, b.centroid_local[1] - cam.z) <= 80.0
    ]
    blocked_area = unary_union([p for p in nearby_polys if p.is_valid and not p.is_empty]) if nearby_polys else None

    # Use higher resolution when buildings occupy a small fraction of the frame (distant views).
    mh, mw = mask.shape[:2]
    mask_frac = float(np.mean(mask > 127))
    scale = 0.50 if mask_frac < 0.08 else 0.25
    sw = max(32, int(round(mw * scale)))
    sh = max(32, int(round(mh * scale)))
    target_mask = cv2.resize(mask, (sw, sh), interpolation=cv2.INTER_AREA) > 127
    target_area = int(target_mask.sum())
    if target_area < 25:
        return cam.adjustments, 0.0

    occluder_mask, sky_mask = _load_semantic_regions(cam, target_mask, sw, sh)
    background_mask = (~target_mask) & (~occluder_mask)

    # Distance transform of target mask edges gives smooth gradient for optimizer
    edge_rad = 25.0 * (scale / 0.25)
    target_edges = cv2.Canny(target_mask.astype(np.uint8) * 255, 50, 150)
    edge_dist = cv2.distanceTransform(255 - target_edges, cv2.DIST_L2, 3)
    edge_dist = np.clip(edge_dist, 0.0, edge_rad) / edge_rad

    base_params = {
        "x": cam.x,
        "y": cam.y + cam.adjustments.dy,
        "z": cam.z,
        "yaw": cam.yaw,
        "pitch": cam.pitch,
        "roll": cam.roll + cam.adjustments.d_roll,
        "fov": cam.fov,
        "width": float(mw),
        "height": float(mh),
    }

    # Parameter vector: [dx, dz, d_yaw, d_pitch, d_fov]
    x0 = np.array(
        [
            cam.adjustments.dx,
            cam.adjustments.dz,
            cam.adjustments.d_yaw,
            cam.adjustments.d_pitch,
            cam.adjustments.d_fov,
        ],
        dtype=np.float64,
    )
    bounds = [
        (-12.5, 12.5),  # dx (m) - accommodates residential Street View GPS drift
        (-12.5, 12.5),  # dz (m)
        (-10.0, 10.0),  # d_yaw (deg)
        (-6.0, 6.0),    # d_pitch (deg)
        (-8.0, 8.0),    # d_fov (deg)
    ]

    def _loss(vec: np.ndarray) -> float:
        dx, dz, dyaw, dpitch, dfov = [float(v) for v in vec]
        px = base_params["x"] + dx
        pz = base_params["z"] + dz
        if blocked_area is not None and blocked_area.covers(Point(px, pz)):
            return 5.0
        p = dict(base_params)
        p["x"] = px
        p["z"] = pz
        p["yaw"] += dyaw
        p["pitch"] += dpitch
        p["fov"] = max(30.0, min(140.0, p["fov"] + dfov))

        proj_mask = _render_projected_building_mask(vis_buildings, cam, p, scale=scale) > 127
        iou = _occlusion_iou(proj_mask, target_mask, background_mask, occluder_mask, sky_mask)

        # Boundary chamfer alignment term (ignore edges hidden behind foreground occluders)
        proj_edges = (cv2.Canny(proj_mask.astype(np.uint8) * 255, 50, 150) > 0) & (~occluder_mask)
        edge_pen = float(np.mean(edge_dist[proj_edges])) if np.any(proj_edges) else 0.5

        # Allow GPS translation to resolve real drift while keeping IMU/FOV angles conservative.
        reg = (
            0.0004 * (dx * dx + dz * dz)
            + 0.0012 * (dyaw * dyaw)
            + 0.0030 * (dpitch * dpitch)
            + 0.0020 * (dfov * dfov)
        )
        return (1.0 - iou) + 0.25 * edge_pen + reg

    # Coarse 2D GPS translation search so Powell starts in the global basin even under 8-12m drift.
    coarse_scale = 0.25 if mask_frac < 0.08 else 0.125
    cw = max(24, int(round(mw * coarse_scale)))
    ch = max(24, int(round(mh * coarse_scale)))
    c_target = cv2.resize(mask, (cw, ch), interpolation=cv2.INTER_AREA) > 127
    c_occ = cv2.resize(occluder_mask.astype(np.uint8) * 255, (cw, ch), interpolation=cv2.INTER_AREA) > 127
    c_sky = cv2.resize(sky_mask.astype(np.uint8) * 255, (cw, ch), interpolation=cv2.INTER_AREA) > 127
    c_bg = (~c_target) & (~c_occ)

    best_seed = x0.copy()
    best_coarse = float("inf")
    for gx in (-12.0, -9.0, -6.0, -3.0, 0.0, 3.0, 6.0, 9.0, 12.0):
        for gz in (-12.0, -9.0, -6.0, -3.0, 0.0, 3.0, 6.0, 9.0, 12.0):
            if gx * gx + gz * gz > 13.5 * 13.5:
                continue
            px, pz = base_params["x"] + gx, base_params["z"] + gz
            if blocked_area is not None and blocked_area.covers(Point(px, pz)):
                continue
            p = dict(base_params, x=px, z=pz)
            pm = _render_projected_building_mask(vis_buildings, cam, p, scale=coarse_scale) > 127
            c_iou = _occlusion_iou(pm, c_target, c_bg, c_occ, c_sky)
            c_loss = (1.0 - c_iou) + 0.0004 * (gx * gx + gz * gz)
            if c_loss < best_coarse:
                best_coarse = c_loss
                best_seed = np.array([gx, gz, 0.0, 0.0, 0.0], dtype=np.float64)

    start_vec = best_seed if _loss(best_seed) < _loss(x0) else x0
    res = minimize(
        _loss,
        start_vec,
        method="Powell",
        bounds=bounds,
        options={"maxiter": 28, "maxfev": 160, "xtol": 0.08, "ftol": 0.002},
    )

    candidates = [x0, start_vec]
    if np.isfinite(res.fun):
        candidates.append(res.x)
    best = min(candidates, key=_loss)
    adj = CameraAdjustments(
        dx=round(float(best[0]), 3),
        dy=cam.adjustments.dy,
        dz=round(float(best[1]), 3),
        d_yaw=round(float(best[2]), 3),
        d_pitch=round(float(best[3]), 3),
        d_roll=cam.adjustments.d_roll,
        d_fov=round(float(best[4]), 3),
    )

    # Compute clean final occlusion-aware IoU
    p_fin = dict(base_params)
    p_fin["x"] += adj.dx
    p_fin["z"] += adj.dz
    p_fin["yaw"] += adj.d_yaw
    p_fin["pitch"] += adj.d_pitch
    p_fin["fov"] = max(30.0, min(140.0, p_fin["fov"] + adj.d_fov))
    proj_fin = _render_projected_building_mask(vis_buildings, cam, p_fin, scale=scale) > 127
    iou = round(_occlusion_iou(proj_fin, target_mask, background_mask, occluder_mask, sky_mask), 4)
    return adj, iou


def couple_panorama_poses(
    cameras_by_id: Dict[str, CameraCapture],
    buildings_by_id: Dict[str, BuildingPrism],
    target_cids: Optional[List[str]] = None,
    max_distance: float = 100.0,
) -> List[str]:
    """Pool GPS corrections across screenshots sharing the same panorama sphere (`pano_id`)
    and transfer local street-track GPS priors to weakly aligned, tree-occluded views.
    """
    cids = target_cids if target_cids is not None else list(cameras_by_id.keys())
    calibrated = [
        cameras_by_id[cid]
        for cid in cids
        if cid in cameras_by_id
        and cameras_by_id[cid].enabled
        and cameras_by_id[cid].calibrated
        and cameras_by_id[cid].capture_status == "loaded"
    ]
    if len(calibrated) < 2:
        return []

    updated: List[str] = []

    # 1. Exact shared pano_id consensus: screenshots from the same 360° sphere share one (x, z).
    by_pano: Dict[str, List[CameraCapture]] = {}
    for cam in calibrated:
        if cam.pano_id:
            by_pano.setdefault(cam.pano_id, []).append(cam)
    for group in by_pano.values():
        if len(group) < 2:
            continue
        weights = np.array([max(0.05, float(c.alignment_score)) ** 2 for c in group], dtype=np.float64)
        mean_dx = float(np.average([c.adjustments.dx for c in group], weights=weights))
        mean_dz = float(np.average([c.adjustments.dz for c in group], weights=weights))
        for cam in group:
            if math.hypot(cam.adjustments.dx - mean_dx, cam.adjustments.dz - mean_dz) > 0.35:
                cam.adjustments.dx = round(mean_dx, 3)
                cam.adjustments.dz = round(mean_dz, 3)
                updated.append(cam.id)

    # 2. Street-track prior for heavily occluded views (score < 0.38) using nearby strong views (score >= 0.55).
    strong = [c for c in calibrated if c.alignment_score >= 0.55]
    if not strong:
        return list(dict.fromkeys(updated))
    for cam in calibrated:
        if cam.alignment_score >= 0.38:
            continue
        neighbors = [
            (math.hypot(cam.x - s.x, cam.z - s.z), s)
            for s in strong
            if s.id != cam.id and math.hypot(cam.x - s.x, cam.z - s.z) <= 28.0
        ]
        if not neighbors:
            continue
        w = np.array([s.alignment_score / max(3.0, d) for d, s in neighbors], dtype=np.float64)
        prior_dx = float(np.average([s.adjustments.dx for _, s in neighbors], weights=w))
        prior_dz = float(np.average([s.adjustments.dz for _, s in neighbors], weights=w))
        if math.hypot(cam.adjustments.dx - prior_dx, cam.adjustments.dz - prior_dz) <= 1.2:
            continue
        old_adj, old_score = cam.adjustments.model_copy(), cam.alignment_score
        cam.adjustments.dx = round(prior_dx, 3)
        cam.adjustments.dz = round(prior_dz, 3)
        new_adj, new_score = calibrate_camera_pose(cam, buildings_by_id, max_distance)
        if new_score >= old_score - 0.015:
            cam.adjustments = new_adj
            cam.alignment_score = new_score
            updated.append(cam.id)
        else:
            cam.adjustments = old_adj
            cam.alignment_score = old_score
    return list(dict.fromkeys(updated))


def _transform_footprint_rect(
    base_fp: List[List[float]],
    base_facades,
    cx: float,
    cz: float,
    dn: np.ndarray,
    d_theta_deg: float,
) -> Optional[List[List[float]]]:
    """Shift each of 4 rectangular walls along its outward normal and rotate around centroid."""
    rad = math.radians(d_theta_deg)
    ct, st = math.cos(rad), math.sin(rad)
    normals = []
    offsets = []
    for i, fac in enumerate(base_facades):
        nx0, nz0 = fac.normal[0], fac.normal[1]
        nx = nx0 * ct - nz0 * st
        nz = nx0 * st + nz0 * ct
        px0, pz0 = fac.p0[0] - cx, fac.p0[1] - cz
        rx = px0 * ct - pz0 * st + cx
        rz = px0 * st + pz0 * ct + cz
        c_val = rx * nx + rz * nz + float(dn[i])
        normals.append([nx, nz])
        offsets.append(c_val)
    verts: List[List[float]] = []
    for i in range(4):
        n_prev = normals[(i - 1) % 4]
        n_cur = normals[i]
        mat = np.array([n_prev, n_cur], dtype=np.float64)
        if abs(np.linalg.det(mat)) < 1e-4:
            return None
        pt = np.linalg.solve(mat, np.array([offsets[(i - 1) % 4], offsets[i]], dtype=np.float64))
        verts.append([round(float(pt[0]), 4), round(float(pt[1]), 4)])
    return verts


def _transform_footprint_general(
    base_fp: List[List[float]],
    cx: float,
    cz: float,
    axis_u: np.ndarray,
    axis_v: np.ndarray,
    tx: float,
    tz: float,
    d_theta_deg: float,
    log_su: float,
    log_sv: float,
) -> List[List[float]]:
    """Apply bounded translation, small rotation, and principal-axis scaling to a general polygon."""
    rad = math.radians(d_theta_deg)
    ct, st = math.cos(rad), math.sin(rad)
    su, sv = math.exp(log_su), math.exp(log_sv)
    pts = np.asarray(base_fp, dtype=np.float64) - np.array([cx, cz])
    pu = (pts @ axis_u) * su
    pv = (pts @ axis_v) * sv
    scaled = pu[:, None] * axis_u[None, :] + pv[:, None] * axis_v[None, :]
    rx = scaled[:, 0] * ct - scaled[:, 1] * st + cx + tx
    rz = scaled[:, 0] * st + scaled[:, 1] * ct + cz + tz
    return [[round(float(x), 4), round(float(z), 4)] for x, z in zip(rx, rz)]


def apply_building_footprint(
    building: BuildingPrism,
    footprint_local: List[List[float]],
    projection: Optional[LocalProjection] = None,
) -> None:
    """Update a building's active base footprint while preserving its original OSM trace."""
    if not building.osm_footprint_local:
        building.osm_footprint_local = [list(p) for p in building.footprint_local]
    ccw = ensure_ccw(footprint_local)
    poly = Polygon(ccw)
    building.footprint_local = ccw
    building.centroid_local = [round(float(poly.centroid.x), 3), round(float(poly.centroid.y), 3)]
    building.facades = build_facades(ccw)
    if projection is not None:
        building.footprint_latlon = [list(projection.to_latlon(p[0], p[1])) for p in ccw]


def calibrate_building_footprint(
    building: BuildingPrism,
    cameras_by_id: Dict[str, CameraCapture],
    buildings_by_id: Dict[str, BuildingPrism],
    projection: Optional[LocalProjection] = None,
    max_distance: float = 100.0,
) -> Tuple[bool, float, float]:
    """
    Jointly refine a building's OSM base footprint across all observing calibrated cameras
    using occlusion-aware silhouette IoU and boundary alignment, while preserving topology,
    neighbor non-overlap, and camera clearance.
    Returns (changed, before_iou, after_iou).
    """
    base_fp = ensure_ccw(building.osm_footprint_local or building.footprint_local)
    if len(base_fp) < 3:
        return False, 0.0, 0.0
    base_poly = Polygon(base_fp)
    if not base_poly.is_valid or base_poly.is_empty or base_poly.area < 4.0:
        return False, 0.0, 0.0
    base_area = float(base_poly.area)
    cx, cz = float(base_poly.centroid.x), float(base_poly.centroid.y)
    base_facades = build_facades(base_fp)
    orig_lengths = [f.length for f in base_facades]

    is_rect = len(base_fp) == 4 and all(
        abs(base_facades[i].normal[0] * base_facades[(i - 1) % 4].normal[0]
            + base_facades[i].normal[1] * base_facades[(i - 1) % 4].normal[1]) < 0.18
        for i in range(4)
    )
    longest = max(base_facades, key=lambda f: f.length)
    du_vec = np.array([longest.p1[0] - longest.p0[0], longest.p1[1] - longest.p0[1]], dtype=np.float64)
    axis_u = du_vec / max(float(np.linalg.norm(du_vec)), 1e-6)
    axis_v = np.array([-axis_u[1], axis_u[0]], dtype=np.float64)

    # Precompute neighbor overlap & camera clearance guards.
    other_polys = [
        Polygon(o.footprint_local)
        for o in buildings_by_id.values()
        if o.id != building.id and len(o.footprint_local) >= 3
        and math.hypot(o.centroid_local[0] - cx, o.centroid_local[1] - cz) <= 65.0
    ]
    other_valid = [p for p in other_polys if p.is_valid and not p.is_empty]
    other_union = unary_union(other_valid) if other_valid else None
    initial_overlap = float(base_poly.intersection(other_union).area) if other_union is not None else 0.0

    cam_buffers = []
    for c in cameras_by_id.values():
        if not c.enabled or c.capture_status != "loaded":
            continue
        p = effective_camera_params(c)
        if math.hypot(p["x"] - cx, p["z"] - cz) <= 55.0:
            cam_buffers.append(Point(p["x"], p["z"]).buffer(0.6))
    cam_union = unary_union(cam_buffers) if cam_buffers else None

    # Build cached per-camera scale-adaptive ROI targets (with OTHER buildings pre-rendered once).
    base_prism = building.model_copy(
        update={"footprint_local": base_fp, "facades": base_facades, "centroid_local": [cx, cz]}
    )
    view_records = []
    for cid in building.observing_camera_ids:
        cam = cameras_by_id.get(cid)
        if cam is None or not cam.enabled or cam.capture_status != "loaded":
            continue
        mask = load_verified_mask(cam)
        if mask is None:
            continue
        params = effective_camera_params(cam)
        if not any(wall_distance(f, params["x"], params["z"]) <= max_distance for f in base_facades):
            continue
        mh, mw = mask.shape[:2]
        params["width"] = float(mw)
        params["height"] = float(mh)

        # Estimate full-resolution bounding box first so distant small buildings get supersampled ROIs.
        proj_base = project_building_to_camera(base_prism, cam, override_params=params)
        if not proj_base["facades"]:
            continue
        all_uv = np.vstack([np.asarray(f["polygon"], dtype=np.float64) for f in proj_base["facades"]])
        bx0 = max(0.0, float(all_uv[:, 0].min()))
        bx1 = min(float(mw), float(all_uv[:, 0].max()))
        by0 = max(0.0, float(all_uv[:, 1].min()))
        by1 = min(float(mh), float(all_uv[:, 1].max()))
        raw_w, raw_h = bx1 - bx0, by1 - by0
        span = max(raw_w, raw_h)
        if raw_w < 6.0 or raw_h < 6.0 or span < 12.0:
            continue

        pad_x = max(14.0, 0.34 * raw_w)
        pad_y = max(14.0, 0.34 * raw_h)
        rx0 = int(max(0, math.floor(bx0 - pad_x)))
        rx1 = int(min(mw, math.ceil(bx1 + pad_x)))
        ry0 = int(max(0, math.floor(by0 - pad_y)))
        ry1 = int(min(mh, math.ceil(by1 + pad_y)))
        if rx1 - rx0 < 8 or ry1 - ry0 < 8:
            continue

        # Normalize working resolution to ~140px span whether the building is 8m or 90m away.
        roi_scale = float(np.clip(140.0 / max(span, 1.0), 0.25, 2.5))
        roi_w = max(32, min(320, int(round((rx1 - rx0) * roi_scale))))
        roi_h = max(32, min(320, int(round((ry1 - ry0) * roi_scale))))
        eff_scale = roi_w / max(float(rx1 - rx0), 1.0)
        interp = cv2.INTER_LINEAR if eff_scale >= 1.0 else cv2.INTER_AREA

        full_occ, full_sky = _load_semantic_regions(cam, mask > 127, mw, mh)
        t_roi = cv2.resize(mask[ry0:ry1, rx0:rx1], (roi_w, roi_h), interpolation=interp) > 127
        occ_roi = cv2.resize(full_occ[ry0:ry1, rx0:rx1].astype(np.uint8) * 255, (roi_w, roi_h), interpolation=interp) > 127
        sky_roi = cv2.resize(full_sky[ry0:ry1, rx0:rx1].astype(np.uint8) * 255, (roi_w, roi_h), interpolation=interp) > 127
        bg_roi = (~t_roi) & (~occ_roi)

        other_vis = [
            buildings_by_id[bid]
            for bid in cam.visible_building_ids
            if bid != building.id and bid in buildings_by_id
            and any(wall_distance(face, params["x"], params["z"]) <= max_distance
                    for face in buildings_by_id[bid].facades)
        ]
        other_roi = (
            _render_projected_roi_mask(other_vis, cam, params, rx0, ry0, roi_w, roi_h, eff_scale) > 127
            if other_vis else np.zeros((roi_h, roi_w), dtype=bool)
        )
        self_base = _render_projected_roi_mask([base_prism], cam, params, rx0, ry0, roi_w, roi_h, eff_scale) > 127
        self_area = int(self_base.sum())
        vis_area = int((self_base & (~other_roi)).sum())
        raw_vis_area = vis_area / max(eff_scale * eff_scale, 1e-4)
        if self_area < 40 or raw_vis_area < 120.0:
            continue
        vis_frac = vis_area / max(float(self_area), 1.0)

        working_span = max(raw_w * eff_scale, raw_h * eff_scale)
        edge_rad = max(8.0, min(24.0, 0.14 * working_span))
        t_edges = cv2.Canny(t_roi.astype(np.uint8) * 255, 50, 150)
        e_dist = cv2.distanceTransform(255 - t_edges, cv2.DIST_L2, 3)
        e_dist = np.clip(e_dist, 0.0, edge_rad) / edge_rad

        bearing = math.atan2(params["x"] - cx, params["z"] - cz)
        ray = np.array([params["x"] - cx, params["z"] - cz], dtype=np.float64)
        ray /= max(float(np.linalg.norm(ray)), 1e-6)
        # Bounded pixel support keeps distant side views contributing real parallax alongside close views.
        support_w = min(1.0, math.sqrt(raw_vis_area / 2400.0))
        weight = max(0.25, float(cam.alignment_score or 0.5)) * support_w * (0.35 + 0.65 * vis_frac)
        view_records.append({
            "cam": cam,
            "params": params,
            "rx0": float(rx0),
            "ry0": float(ry0),
            "roi_w": roi_w,
            "roi_h": roi_h,
            "roi_scale": eff_scale,
            "target": t_roi,
            "bg": bg_roi,
            "sky": sky_roi,
            "occ": occ_roi,
            "other": other_roi,
            "edge_dist": e_dist,
            "bearing": bearing,
            "ray": ray,
            "pos": (params["x"], params["z"]),
            "weight": weight,
        })

    if not view_records:
        return False, 0.0, 0.0

    # Measure multi-view angular & spatial baseline to prevent depth-size ambiguity on single views.
    max_ang = 0.0
    max_sep = 0.0
    for i in range(len(view_records)):
        for j in range(i + 1, len(view_records)):
            da = abs(view_records[i]["bearing"] - view_records[j]["bearing"])
            if da > math.pi:
                da = 2.0 * math.pi - da
            max_ang = max(max_ang, da)
            sep = math.hypot(
                view_records[i]["pos"][0] - view_records[j]["pos"][0],
                view_records[i]["pos"][1] - view_records[j]["pos"][1],
            )
            max_sep = max(max_sep, sep)
    multi_view = len(view_records) >= 2 and max_ang >= math.radians(14.0) and max_sep >= 5.0

    # Joint height leeway bounded by valid storey height (decouples height error from footprint depth).
    base_height = float(building.height)
    if building.levels and 1 <= building.levels <= 35:
        h_min = max(3.5, 2.45 * building.levels)
        h_max = min(85.0, 4.65 * building.levels + 2.0)
    else:
        h_min = max(3.5, base_height * 0.72)
        h_max = min(85.0, base_height * 1.35)
    dh_lo = max(-4.5, h_min - base_height)
    dh_hi = min(4.5, h_max - base_height)
    dh_bounds = (dh_lo, dh_hi) if dh_lo < dh_hi else (0.0, 0.0)

    if is_rect:
        # 4-sided rectangle: [dn_0, dn_1, dn_2, dn_3, d_theta, d_height]
        span_02 = min(orig_lengths[1], orig_lengths[3])
        span_13 = min(orig_lengths[0], orig_lengths[2])
        lim_02 = min(4.0, 0.30 * span_02)
        lim_13 = min(4.0, 0.30 * span_13)
        if multi_view:
            bounds = [(-lim_02, lim_02), (-lim_13, lim_13), (-lim_02, lim_02), (-lim_13, lim_13), (-4.5, 4.5), dh_bounds]
        else:
            # Single-view / collinear: only allow lateral walls (nearly perpendicular to view ray) + height.
            mean_ray = np.mean([vr["ray"] for vr in view_records], axis=0)
            mean_ray /= max(float(np.linalg.norm(mean_ray)), 1e-6)
            bounds = []
            for i, fac in enumerate(base_facades):
                lim = min(2.8, lim_02 if i % 2 == 0 else lim_13)
                lateral = abs(fac.normal[0] * mean_ray[0] + fac.normal[1] * mean_ray[1]) < 0.55
                bounds.append((-lim, lim) if lateral else (0.0, 0.0))
            bounds.extend([(0.0, 0.0), dh_bounds])
            if all(lo == hi for lo, hi in bounds[:5]):
                return False, 0.0, 0.0
    else:
        if not multi_view:
            return False, 0.0, 0.0
        # General polygon: [tx, tz, d_theta, log_su, log_sv, d_height]
        bounds = [(-4.0, 4.0), (-4.0, 4.0), (-4.5, 4.5), (-0.18, 0.18), (-0.18, 0.18), dh_bounds]

    def _build_candidate(vec: np.ndarray) -> Optional[Tuple[List[List[float]], List, float]]:
        cand_h = base_height + float(vec[5])
        if not valid_storey_height(building, cand_h):
            return None
        if is_rect:
            fp = _transform_footprint_rect(base_fp, base_facades, cx, cz, vec[:4], float(vec[4]))
        else:
            fp = _transform_footprint_general(
                base_fp, cx, cz, axis_u, axis_v,
                float(vec[0]), float(vec[1]), float(vec[2]), float(vec[3]), float(vec[4]),
            )
        if fp is None:
            return None
        poly = Polygon(fp)
        if not poly.is_valid or poly.is_empty:
            return None
        if not (0.70 * base_area <= poly.area <= 1.32 * base_area):
            return None
        facs = build_facades(fp)
        if len(facs) != len(base_facades):
            return None
        if any(f.length < max(1.0, 0.62 * orig) for f, orig in zip(facs, orig_lengths)):
            return None
        if other_union is not None and float(poly.intersection(other_union).area) > initial_overlap + 0.5:
            return None
        if cam_union is not None and poly.intersects(cam_union):
            return None
        return fp, facs, cand_h

    cauchy_scale = 0.28

    def _eval(vec: np.ndarray) -> Tuple[float, float, List[float]]:
        built = _build_candidate(vec)
        if built is None:
            return 5.0, 0.0, []
        fp, facs, cand_h = built
        cand = building.model_copy(update={"footprint_local": fp, "facades": facs, "height": cand_h})
        total_w = 0.0
        loss_sum = 0.0
        iou_sum = 0.0
        per_view_ious: List[float] = []
        for vr in view_records:
            s_roi = (
                _render_projected_roi_mask(
                    [cand], vr["cam"], vr["params"],
                    vr["rx0"], vr["ry0"], vr["roi_w"], vr["roi_h"], vr["roi_scale"],
                ) > 127
            )
            comb = vr["other"] | s_roi
            iou = _occlusion_iou(comb, vr["target"], vr["bg"], vr["occ"], vr["sky"])
            self_edges = (cv2.Canny(s_roi.astype(np.uint8) * 255, 50, 150) > 0) & (~vr["occ"]) & (~vr["other"])
            edge_pen = float(np.mean(vr["edge_dist"][self_edges])) if np.any(self_edges) else 0.5
            raw_err = (1.0 - iou) + 0.22 * edge_pen
            # Cauchy M-estimator downweights severely occluded or miscalibrated outlier views.
            robust_err = (cauchy_scale ** 2) * math.log1p((raw_err / cauchy_scale) ** 2)
            w = vr["weight"]
            loss_sum += w * robust_err
            iou_sum += w * iou
            total_w += w
            per_view_ious.append(iou)
        dh = float(vec[5])
        if is_rect:
            reg = 0.00035 * float(np.dot(vec[:4], vec[:4])) + 0.0003 * float(vec[4] ** 2) + 0.0002 * (dh * dh)
        else:
            reg = (
                0.0004 * float(vec[0] ** 2 + vec[1] ** 2)
                + 0.0003 * float(vec[2] ** 2)
                + 0.025 * float(vec[3] ** 2 + vec[4] ** 2)
                + 0.0002 * (dh * dh)
            )
        return loss_sum / max(total_w, 1e-6) + reg, iou_sum / max(total_w, 1e-6), per_view_ious

    zero = np.zeros(6, dtype=np.float64)
    base_loss, base_iou, base_view_ious = _eval(zero)

    res = minimize(
        lambda v: _eval(v)[0],
        zero,
        method="Powell",
        bounds=bounds,
        options={"maxiter": 26, "maxfev": 220, "xtol": 0.04, "ftol": 0.0005},
    )
    if not np.isfinite(res.fun):
        return False, round(base_iou, 4), round(base_iou, 4)

    best_vec = np.asarray(res.x, dtype=np.float64)
    after_loss, after_iou, after_view_ious = _eval(best_vec)
    if after_loss >= base_loss - 0.0015 or after_iou < base_iou + 0.015:
        return False, round(base_iou, 4), round(base_iou, 4)

    # Guard against breaking any strong individual camera view to chase another.
    max_w = max(vr["weight"] for vr in view_records)
    for vr, b_iou, a_iou in zip(view_records, base_view_ious, after_view_ious):
        if vr["weight"] >= 0.30 * max_w and a_iou < b_iou - 0.055:
            return False, round(base_iou, 4), round(base_iou, 4)

    built = _build_candidate(best_vec)
    if built is None:
        return False, round(base_iou, 4), round(base_iou, 4)
    apply_building_footprint(building, built[0], projection)
    if abs(built[2] - base_height) >= 0.25 and after_iou >= 0.45:
        building.height = round(built[2], 2)
        building.estimated_height = building.height
    return True, round(base_iou, 4), round(after_iou, 4)
