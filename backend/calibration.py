"""Multi-view building height matching and street-view camera pose/FOV calibration."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from scipy.optimize import minimize

from .geometry import (
    camera_basis,
    effective_camera_params,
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
    return 2.45 * levels <= height <= 4.65 * levels + 2.0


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
        params = effective_camera_params(cam)
        params["width"] = float(mw)
        params["height"] = float(mh)

        cam_pos = np.array([params["x"], params["y"], params["z"]], dtype=np.float64)
        forward, right, up = camera_basis(params["yaw"], params["pitch"], params["roll"])
        f = focal_length_px(float(mw), params["fov"])
        cx = mw * 0.5
        cy = mh * 0.5

        proj = project_building_to_camera(building, cam, override_params=params)
        for f_proj in proj["facades"]:
            fac = building.facades[f_proj["facade_index"]]
            if wall_distance(fac, params["x"], params["z"]) > max_distance:
                continue
            cos_inc = max(0.0, float(f_proj["cos_incidence"]))
            if cos_inc < 0.25:
                continue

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
                col_slice = mask[:, max(0, u - 2) : min(mw, u + 3)]
                col_any = np.mean(col_slice > 127, axis=1) > 0.4
                ys = np.where(col_any)[0]
                if len(ys) < 12:
                    continue
                v_top = int(ys[0])
                # Skip if roofline is clipped at the very top of the image frame
                if v_top <= 3:
                    continue
                if untagged and (image is None or not _sky_above(image, u, v_top)):
                    continue
                # Ensure base is below top
                if v_base <= v_top + 6:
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


def calibrate_camera_pose(
    cam: CameraCapture,
    buildings_by_id: Dict[str, BuildingPrism],
    max_distance: float = 100.0,
) -> Tuple[CameraAdjustments, float]:
    """
    Optimize street-view camera corrections (dx, dz, d_yaw, d_pitch, d_fov)
    so projected 3D OSM building prisms align closely with the YOLO26 building mask
    and image vertical edges.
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

    # Downsample mask to 25% for rapid optimization
    scale = 0.25
    mh, mw = mask.shape[:2]
    sw = max(32, int(round(mw * scale)))
    sh = max(32, int(round(mh * scale)))
    target_mask = (cv2.resize(mask, (sw, sh), interpolation=cv2.INTER_AREA) > 127).astype(np.uint8)
    target_area = int(target_mask.sum())
    if target_area < 25:
        return cam.adjustments, 0.0

    # Distance transform of target mask edges gives smooth gradient for optimizer
    target_edges = cv2.Canny(target_mask * 255, 50, 150)
    edge_dist = cv2.distanceTransform(255 - target_edges, cv2.DIST_L2, 3)
    edge_dist = np.clip(edge_dist, 0.0, 25.0) / 25.0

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
        (-4.5, 4.5),    # dx (m)
        (-4.5, 4.5),    # dz (m)
        (-12.0, 12.0),  # d_yaw (deg)
        (-8.0, 8.0),    # d_pitch (deg)
        (-12.0, 12.0),  # d_fov (deg)
    ]

    def _loss(vec: np.ndarray) -> float:
        dx, dz, dyaw, dpitch, dfov = [float(v) for v in vec]
        p = dict(base_params)
        p["x"] += dx
        p["z"] += dz
        p["yaw"] += dyaw
        p["pitch"] += dpitch
        p["fov"] = max(30.0, min(140.0, p["fov"] + dfov))

        proj_mask = (_render_projected_building_mask(vis_buildings, cam, p, scale=scale) > 127).astype(np.uint8)
        inter = int(np.logical_and(proj_mask, target_mask).sum())
        union = int(np.logical_or(proj_mask, target_mask).sum())
        iou = inter / max(1, union)

        # Boundary chamfer alignment term
        proj_edges = cv2.Canny(proj_mask * 255, 50, 150) > 0
        edge_pen = float(np.mean(edge_dist[proj_edges])) if np.any(proj_edges) else 1.0

        # Mild L2 prior so corrections stay physically plausible
        reg = 0.002 * (dx * dx + dz * dz) + 0.0004 * (dyaw * dyaw + dpitch * dpitch + dfov * dfov)
        return (1.0 - iou) + 0.25 * edge_pen + reg

    res = minimize(
        _loss,
        x0,
        method="Powell",
        bounds=bounds,
        options={"maxiter": 28, "maxfev": 140, "xtol": 0.08, "ftol": 0.002},
    )

    best = res.x if np.isfinite(res.fun) and res.fun < _loss(x0) else x0
    adj = CameraAdjustments(
        dx=round(float(best[0]), 3),
        dy=cam.adjustments.dy,
        dz=round(float(best[1]), 3),
        d_yaw=round(float(best[2]), 3),
        d_pitch=round(float(best[3]), 3),
        d_roll=cam.adjustments.d_roll,
        d_fov=round(float(best[4]), 3),
    )

    # Compute clean final IoU
    p_fin = dict(base_params)
    p_fin["x"] += adj.dx
    p_fin["z"] += adj.dz
    p_fin["yaw"] += adj.d_yaw
    p_fin["pitch"] += adj.d_pitch
    p_fin["fov"] = max(30.0, min(140.0, p_fin["fov"] + adj.d_fov))
    proj_fin = (_render_projected_building_mask(vis_buildings, cam, p_fin, scale=scale) > 127).astype(np.uint8)
    inter = int(np.logical_and(proj_fin, target_mask).sum())
    union = int(np.logical_or(proj_fin, target_mask).sum())
    iou = round(inter / max(1, union), 4)
    return adj, iou
