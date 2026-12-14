"""Reconstruct architectural roof structures and rooftop details (parapets, bulkheads, chimneys, vents)."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from shapely.geometry import Point, Polygon

from .geometry import camera_basis, effective_camera_params, focal_length_px, project_points
from .models import BuildingPrism, CameraCapture, FacadeElementPlacement
from .segmentation import load_verified_mask

ROOF_PREFIX = "-roof-"


def _footprint_axes(building: BuildingPrism) -> Optional[Tuple[float, float, float, float, float, float, np.ndarray, np.ndarray]]:
    """Return (u_min, u_max, v_min, v_max, length_u, width_v, axis_u, axis_v) of the structural core footprint."""
    fp = building.footprint_local or building.fitted_footprint_local
    if len(fp) < 3 or not building.facades:
        return None
    longest = max(building.facades, key=lambda f: f.length)
    du = np.array([longest.p1[0] - longest.p0[0], longest.p1[1] - longest.p0[1]], dtype=np.float64)
    norm = float(np.linalg.norm(du))
    if norm < 1e-4:
        return None
    axis_u = du / norm
    axis_v = np.array([-axis_u[1], axis_u[0]], dtype=np.float64)
    pts = np.asarray(fp, dtype=np.float64)
    pu = pts @ axis_u
    pv = pts @ axis_v
    u_min, u_max = float(pu.min()), float(pu.max())
    v_min, v_max = float(pv.min()), float(pv.max())
    length_u = max(2.0, u_max - u_min)
    width_v = max(2.0, v_max - v_min)
    return u_min, u_max, v_min, v_max, length_u, width_v, axis_u, axis_v


def _roof_polygon(building: BuildingPrism) -> Optional[Polygon]:
    """Return the valid 2D roof polygon in local (x, z) meters (intersecting fitted & base footprints)."""
    base_pts = building.footprint_local
    fit_pts = building.fitted_footprint_local
    polys = []
    for pts in (fit_pts, base_pts):
        if pts and len(pts) >= 3:
            p = Polygon(pts)
            if not p.is_valid:
                p = p.buffer(0)
            if not p.is_empty and p.area > 1.0:
                polys.append(p)
    if not polys:
        return None
    if len(polys) == 2:
        inter = polys[0].intersection(polys[1])
        if not inter.is_empty and inter.area > 0.35 * polys[1].area:
            return inter
    return polys[0]


def _box_inside_roof(
    roof_poly: Polygon,
    u_min: float,
    v_min: float,
    length_u: float,
    width_v: float,
    axis_u: np.ndarray,
    axis_v: np.ndarray,
    u: float,
    v: float,
    w_m: float,
    d_m: float,
    margin: float = 0.25,
) -> bool:
    """Strictly verify all 4 corners and area of a rooftop box lie inside the actual roof polygon."""
    pu = u_min + u * length_u
    pv = v_min + v * width_v
    rx = pu * axis_u[0] + pv * axis_v[0]
    rz = pu * axis_u[1] + pv * axis_v[1]
    hw = 0.5 * w_m + margin
    hd = 0.5 * d_m + margin
    corners = [
        (rx + sx * hw * axis_u[0] + sz * hd * axis_v[0], rz + sx * hw * axis_u[1] + sz * hd * axis_v[1])
        for sx, sz in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0))
    ]
    return bool(roof_poly.contains(Polygon(corners)))


def _distance_field_uv(
    roof_poly: Polygon,
    u_min: float,
    v_min: float,
    length_u: float,
    width_v: float,
    axis_u: np.ndarray,
    axis_v: np.ndarray,
    res_m: float = 0.5,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rasterize roof_poly in OBB (u, v) space and return (dist_m_grid, u_coords, v_coords)."""
    nu = max(12, min(260, int(round(length_u / res_m))))
    nv = max(12, min(260, int(round(width_v / res_m))))
    us = np.linspace(0.5 / nu, 1.0 - 0.5 / nu, nu)
    vs = np.linspace(0.5 / nv, 1.0 - 0.5 / nv, nv)
    mask = np.zeros((nv, nu), dtype=np.uint8)
    for iv, v in enumerate(vs):
        pv = v_min + v * width_v
        for iu, u in enumerate(us):
            pu = u_min + u * length_u
            rx = pu * axis_u[0] + pv * axis_v[0]
            rz = pu * axis_u[1] + pv * axis_v[1]
            if roof_poly.contains(Point(rx, rz)):
                mask[iv, iu] = 1
    step_m = 0.5 * (length_u / nu + width_v / nv)
    padded = np.pad(mask, 1, mode="constant", constant_values=0)
    dist_m = cv2.distanceTransform(padded, cv2.DIST_L2, 5)[1:-1, 1:-1] * step_m
    return dist_m, us, vs


def _find_safe_uv(
    roof_poly: Polygon,
    dist_m: np.ndarray,
    us: np.ndarray,
    vs: np.ndarray,
    u_min: float,
    v_min: float,
    length_u: float,
    width_v: float,
    axis_u: np.ndarray,
    axis_v: np.ndarray,
    target_u: float,
    target_v: float,
    w_m: float,
    d_m: float,
    margin: float = 0.25,
) -> Optional[Tuple[float, float]]:
    """Return (target_u, target_v) if strictly inside roof_poly, else snap to nearest valid interior cell."""
    if _box_inside_roof(roof_poly, u_min, v_min, length_u, width_v, axis_u, axis_v, target_u, target_v, w_m, d_m, margin):
        return float(target_u), float(target_v)
    req_r = 0.5 * math.hypot(w_m, d_m) * 0.65 + margin
    cand_iv, cand_iu = np.where(dist_m >= max(0.35, min(req_r, float(dist_m.max()) * 0.85)))
    if not len(cand_iv):
        return None
    du_m = (us[cand_iu] - target_u) * length_u
    dv_m = (vs[cand_iv] - target_v) * width_v
    order = np.argsort(du_m * du_m + dv_m * dv_m)
    for idx in order[:40]:
        u_c, v_c = float(us[cand_iu[idx]]), float(vs[cand_iv[idx]])
        if _box_inside_roof(roof_poly, u_min, v_min, length_u, width_v, axis_u, axis_v, u_c, v_c, w_m, d_m, margin):
            return u_c, v_c
    return None


def _select_penthouse_cores(
    roof_poly: Polygon,
    dist_m: np.ndarray,
    us: np.ndarray,
    vs: np.ndarray,
    u_min: float,
    v_min: float,
    length_u: float,
    width_v: float,
    axis_u: np.ndarray,
    axis_v: np.ndarray,
    pw: float,
    pd: float,
) -> List[Tuple[float, float, float, float]]:
    """Select 1..5 strictly contained elevator/stairwell penthouse centers [(u, v, pw, pd), ...].

    Long slabs and large or multi-lobe roofs receive multiple spaced shaft houses; non-convex roofs
    (H/U/L/zigzag) place every core strictly inside solid roof lobes with zero overhang.
    """
    n_cores = max(1, min(5, int(round(max(length_u / 26.0, roof_poly.area / 560.0)))))
    # On compact single-core convex roofs where (0.50, 0.50) fits cleanly, keep exact center!
    if n_cores == 1 and _box_inside_roof(roof_poly, u_min, v_min, length_u, width_v, axis_u, axis_v, 0.50, 0.50, pw + 0.35, pd + 0.35, 0.25):
        return [(0.50, 0.50, pw, pd)]

    # For long rectangular/multi-core roofs, test evenly spaced u-slots first for architectural regularity.
    picked: List[Tuple[float, float, float, float]] = []
    if n_cores >= 2:
        slot_us = np.linspace(0.5 / n_cores, 1.0 - 0.5 / n_cores, n_cores)
        for su in slot_us:
            pos = _find_safe_uv(
                roof_poly, dist_m, us, vs, u_min, v_min, length_u, width_v, axis_u, axis_v,
                float(su), 0.50, pw + 0.35, pd + 0.35, margin=0.25,
            )
            if pos is not None:
                if all(math.hypot((pos[0] - pu) * length_u, (pos[1] - pv) * width_v) >= max(pw + 3.5, 9.0) for pu, pv, _, _ in picked):
                    picked.append((pos[0], pos[1], pw, pd))
    if picked:
        return picked

    # General pole-of-inaccessibility search on non-convex / deeply recessed roofs (H, U, L, zigzag).
    work = dist_m.copy()
    min_sep_m = max(pw + 3.0, min(18.0, length_u / max(n_cores + 0.5, 1.5)))
    nu, nv = len(us), len(vs)
    for _ in range(n_cores):
        best_val = float(work.max())
        if best_val < 1.1:
            break
        iv, iu = np.unravel_index(int(np.argmax(work)), work.shape)
        u_c, v_c = float(us[iu]), float(vs[iv])
        # Shrink penthouse footprint proportionally if the roof lobe is narrow so it NEVER overhangs.
        local_pw, local_pd = pw, pd
        placed = False
        for scale in (1.0, 0.85, 0.72, 0.60, 0.48):
            tw, td = max(2.2, local_pw * scale), max(2.0, local_pd * scale)
            if _box_inside_roof(roof_poly, u_min, v_min, length_u, width_v, axis_u, axis_v, u_c, v_c, tw + 0.35, td + 0.35, 0.20):
                picked.append((u_c, v_c, tw, td))
                placed = True
                break
        # Suppress neighborhood around (u_c, v_c) before searching for additional cores
        du_grid = (us[None, :] - u_c) * length_u
        dv_grid = (vs[:, None] - v_c) * width_v
        work[(du_grid * du_grid + dv_grid * dv_grid) <= min_sep_m * min_sep_m] = 0.0
        if not placed and n_cores == 1:
            break
    return picked


def _measure_observed_bulkhead(
    building: BuildingPrism,
    cameras_by_id: Optional[Dict[str, CameraCapture]],
) -> Optional[Tuple[float, float, List[int]]]:
    """Measure a rooftop elevator/stairwell penthouse protruding above building.height in verified masks."""
    if not cameras_by_id or not building.observing_camera_ids:
        return None
    heights: List[float] = []
    width_fracs: List[float] = []
    shades: List[np.ndarray] = []

    for cid in building.observing_camera_ids:
        cam = cameras_by_id.get(cid)
        if cam is None or not cam.enabled or cam.capture_status != "loaded" or cam.alignment_score < 0.45:
            continue
        mask = load_verified_mask(cam)
        if mask is None:
            continue
        mh, mw = mask.shape[:2]
        params = dict(effective_camera_params(cam), width=float(mw), height=float(mh))
        cam_pos = np.array([params["x"], params["y"], params["z"]], dtype=np.float64)
        forward, right, up = camera_basis(params["yaw"], params["pitch"], params["roll"])
        f_px = focal_length_px(float(mw), params["fov"])
        img = cv2.imread(cam.image_path, cv2.IMREAD_COLOR)

        for fac in building.facades:
            mx = 0.5 * (fac.p0[0] + fac.p1[0])
            mz = 0.5 * (fac.p0[1] + fac.p1[1])
            dx, dz = params["x"] - mx, params["z"] - mz
            dist = math.hypot(dx, dz)
            if dist < 8.0 or dist > 95.0:
                continue
            if (dx * fac.normal[0] + dz * fac.normal[1]) / dist < 0.35:
                continue
            # Probe vertical columns along the center 60% of the eave for roof structures above building.height
            extra_hits = []
            for s in np.linspace(0.20, 0.80, 13):
                wx = fac.p0[0] + s * (fac.p1[0] - fac.p0[0])
                wz = fac.p0[1] + s * (fac.p1[1] - fac.p0[1])
                eave_pt = np.array([[wx, building.height, wz]], dtype=np.float64)
                uv, depth = project_points(eave_pt, params)
                if depth[0] < 2.0:
                    continue
                u = int(round(uv[0, 0]))
                v_eave = int(round(uv[0, 1]))
                if u < 4 or u >= mw - 4 or v_eave <= 10 or v_eave >= mh - 4:
                    continue
                col = mask[:v_eave, max(0, u - 1) : min(mw, u + 2)].mean(axis=1) > 127
                # Count contiguous building pixels extending immediately above v_eave
                run = 0
                for y in range(v_eave - 1, -1, -1):
                    if col[y]:
                        run += 1
                    else:
                        break
                if run < 4:
                    continue
                v_top = v_eave - run
                if v_top <= 3:
                    continue
                ray = forward + ((u - mw * 0.5) / f_px) * right + ((mh * 0.5 - v_top) / f_px) * up
                ray /= np.linalg.norm(ray) + 1e-12
                denom = ray[0] * fac.normal[0] + ray[2] * fac.normal[1]
                if abs(denom) < 1e-5:
                    continue
                t = ((fac.p0[0] - cam_pos[0]) * fac.normal[0] + (fac.p0[1] - cam_pos[2]) * fac.normal[1]) / denom
                if t <= 1.0 or t > 130.0:
                    continue
                rise = float(cam_pos[1] + t * ray[1]) - building.height
                if 1.1 <= rise <= 5.2:
                    extra_hits.append((s, rise, u, (v_top + v_eave) // 2))
            if 2 <= len(extra_hits) <= 8:
                heights.append(float(np.median([x[1] for x in extra_hits])))
                width_fracs.append(max(0.18, min(0.45, extra_hits[-1][0] - extra_hits[0][0] + 0.06)))
                if img is not None:
                    for _, _, ux, vy in extra_hits:
                        bgr = img[max(0, min(mh - 1, vy)), max(0, min(mw - 1, ux))]
                        shades.append(np.array([bgr[2], bgr[1], bgr[0]], dtype=np.float32))
    if not heights:
        return None
    est_h = float(np.clip(np.median(heights), 1.8, 4.4))
    est_frac = float(np.clip(np.median(width_fracs), 0.20, 0.42))
    rgb = np.median(shades, axis=0).round().astype(int).tolist() if shades else None
    return est_h, est_frac, rgb


def _wall_palette(building: BuildingPrism) -> Tuple[List[int], List[int], List[int]]:
    """Derive harmonious (wall, trim, dark_metal) colors from the building's fitted facades."""
    cols = [np.array(f.main_color_rgb, dtype=np.float32) for f in building.facades if f.main_color_rgb]
    base = np.median(cols, axis=0) if cols else np.array([196, 190, 180], dtype=np.float32)
    wall = np.clip(base, 70, 235).round().astype(int).tolist()
    trim = np.clip(base * 0.84, 55, 215).round().astype(int).tolist()
    metal = np.clip(base * 0.48 + np.array([28, 30, 34]), 52, 130).round().astype(int).tolist()
    return wall, trim, metal


def reconstruct_roof_details(
    building: BuildingPrism,
    cameras_by_id: Optional[Dict[str, CameraCapture]] = None,
) -> int:
    """Populate architectural roof details (parapet coping, stairwell/elevator penthouse, chimneys, HVAC/vents).

    Replaces prior auto-generated roof elements while preserving manual roof edits.
    Returns the number of roof elements added.
    """
    axes = _footprint_axes(building)
    if axes is None:
        return 0
    u_min, u_max, v_min, v_max, length_u, width_v, axis_u, axis_v = axes
    if length_u < 6.0 or width_v < 5.0:
        return 0
    roof_poly = _roof_polygon(building)
    if roof_poly is None:
        return 0
    dist_m, us_grid, vs_grid = _distance_field_uv(roof_poly, u_min, v_min, length_u, width_v, axis_u, axis_v)

    # Keep manual roof elements; refresh auto-generated roof details.
    kept = [
        e for e in building.facade_elements
        if not (e.mount == "roof" and ROOF_PREFIX in e.id and e.source != "manual")
    ]
    wall_col, trim_col, metal_col = _wall_palette(building)
    roof_spans = [s for f in building.facades for s in f.roof_spans]
    has_wings = bool(roof_spans)
    floors = max(1, round(building.levels or building.height / 3.2))
    added: List[FacadeElementPlacement] = []

    def add_roof_box(
        slug: str,
        category: str,
        u: float,
        v: float,
        w_m: float,
        d_m: float,
        h_m: float,
        color_rgb: List[int],
        *,
        lift_m: float = 0.0,
        source: str = "inferred",
        conf: float = 0.45,
    ) -> None:
        added.append(
            FacadeElementPlacement(
                id=f"{building.id}{ROOF_PREFIX}{slug}",
                model_id=f"roof-{slug}",
                category=category,
                family="trim",
                mount="roof",
                facade_index=0,
                u=round(float(np.clip(u, 0.01, 0.99)), 4),
                v=round(float(np.clip(v, 0.01, 0.99)), 4),
                width=round(float(w_m), 3),
                height=round(float(h_m), 3),
                depth=round(float(d_m), 3),
                surface_offset_m=round(float(lift_m), 3),
                rectangular=True,
                color_rgb=color_rgb,
                source=source,
                fit_confidence=round(float(conf), 3),
            )
        )

    if has_wings:
        # Pitched / stepped wing-block roof: seat each symmetric chimney on the exact local ridge height at u_pos.
        deck = min(building.height, min(min(s.left_m, s.right_m) - 0.4 for s in roof_spans))
        primary_roof_face = next(
            (f for f in building.facades if f.roof_spans and f.depth_donor_face is None),
            next(f for f in building.facades if f.roof_spans),
        )
        cross_rise = max((pt[1] for pt in primary_roof_face.cross_roof), default=0.0)
        n_stacks = max(2, min(6, int(round(length_u / 18.0))))
        us = np.linspace(0.14, 0.86, n_stacks) if n_stacks > 1 else [0.5]
        for idx, u_pos in enumerate(us):
            local_span = next(
                (s for s in primary_roof_face.roof_spans if s.u0 <= u_pos <= s.u1),
                primary_roof_face.roof_spans[0],
            )
            frac = (u_pos - local_span.u0) / max(local_span.u1 - local_span.u0, 1e-4)
            local_eave = local_span.left_m + frac * (local_span.right_m - local_span.left_m)
            ridge_lift = max(0.0, (local_eave + cross_rise) - deck - 0.35)
            pos = _find_safe_uv(
                roof_poly, dist_m, us_grid, vs_grid, u_min, v_min, length_u, width_v, axis_u, axis_v,
                float(u_pos), 0.50, 1.35, 1.15, margin=0.20,
            )
            if pos is None:
                continue
            cu, cv = pos
            add_roof_box(
                f"chimney-{idx}", "Roof chimney stack", cu, cv,
                1.15, 0.95, 1.35, trim_col, lift_m=ridge_lift,
            )
            add_roof_box(
                f"chimney-cap-{idx}", "Chimney cap", cu, cv,
                1.35, 1.15, 0.16, metal_col, lift_m=ridge_lift + 1.35,
            )
            if idx % 2 == 0 and width_v >= 12.0:
                vpos = _find_safe_uv(
                    roof_poly, dist_m, us_grid, vs_grid, u_min, v_min, length_u, width_v, axis_u, axis_v,
                    cu, 0.36, 0.55, 0.55, margin=0.20,
                )
                if vpos is not None:
                    add_roof_box(
                        f"vent-{idx}", "Roof vent stack", vpos[0], vpos[1],
                        0.55, 0.55, 0.85, metal_col, lift_m=max(0.0, ridge_lift * 0.72),
                    )
    else:
        # Flat-roof apartment block / tower: strictly polygon-contained stairwell/elevator penthouses
        # (supporting multi-core long slabs and non-convex H/U/L/zigzag footprints with zero overhang).
        observed = _measure_observed_bulkhead(building, cameras_by_id)
        if floors >= 4 or building.height >= 12.0 or observed is not None:
            if observed is not None:
                bh, bfrac, bcol = observed
                pent_src, pent_conf = "fitted", 0.70
                pent_col = bcol or wall_col
            else:
                bh = 3.0 if floors >= 8 else 2.4
                bfrac = 0.24
                pent_src, pent_conf = "inferred", 0.45
                pent_col = wall_col
            pw = float(np.clip(length_u * bfrac, 3.6, min(8.2, 0.36 * length_u)))
            pd = float(np.clip(width_v * 0.26, 3.0, min(6.6, 0.36 * width_v)))
            cores = _select_penthouse_cores(
                roof_poly, dist_m, us_grid, vs_grid, u_min, v_min, length_u, width_v, axis_u, axis_v, pw, pd
            )
            for ci, (cu, cv, cw, cd) in enumerate(cores):
                suffix = "" if ci == 0 else f"-{ci + 1}"
                add_roof_box(f"penthouse{suffix}", "Elevator / stairwell penthouse", cu, cv, cw, cd, bh, pent_col, source=pent_src, conf=pent_conf)
                add_roof_box(f"penthouse-cap{suffix}", "Penthouse roof slab", cu, cv, cw + 0.35, cd + 0.35, 0.20, metal_col, lift_m=bh, source=pent_src, conf=pent_conf)
                add_roof_box(f"penthouse-band{suffix}", "Penthouse service louver", cu, cv, cw + 0.08, cd * 0.45, bh * 0.32, metal_col, lift_m=bh * 0.45)

            # Symmetric pair of ventilation / chimney shafts strictly inside the roof polygon
            for side, tag in ((0.26, "l"), (0.74, "r")):
                cpos = _find_safe_uv(
                    roof_poly, dist_m, us_grid, vs_grid, u_min, v_min, length_u, width_v, axis_u, axis_v,
                    side, 0.50, 1.12, 1.02, margin=0.20,
                )
                if cpos is not None:
                    add_roof_box(f"chimney-{tag}", "Roof chimney shaft", cpos[0], cpos[1], 0.95, 0.85, 1.35, trim_col)
                    add_roof_box(f"chimney-cap-{tag}", "Chimney cap", cpos[0], cpos[1], 1.12, 1.02, 0.14, metal_col, lift_m=1.35)

            if width_v >= 12.0:
                for hi, (hu, hv) in enumerate(((0.34, 0.30), (0.66, 0.70)), start=1):
                    hpos = _find_safe_uv(
                        roof_poly, dist_m, us_grid, vs_grid, u_min, v_min, length_u, width_v, axis_u, axis_v,
                        hu, hv, 1.9, 1.25, margin=0.20,
                    )
                    if hpos is not None:
                        add_roof_box(f"hvac-{hi}", "Rooftop mechanical unit", hpos[0], hpos[1], 1.9, 1.25, 0.90, metal_col)
            if floors >= 8 and cores:
                m_u, m_v = cores[0][0], cores[0][1]
                add_roof_box("mast", "Rooftop antenna mast", m_u, m_v, 0.16, 0.16, 2.8, metal_col, lift_m=bh + 0.20)
        else:
            # Low-rise flat roof: twin vent stacks + mechanical unit strictly inside polygon
            for side, tag in ((0.32, "l"), (0.68, "r")):
                vpos = _find_safe_uv(
                    roof_poly, dist_m, us_grid, vs_grid, u_min, v_min, length_u, width_v, axis_u, axis_v,
                    side, 0.50, 0.75, 0.75, margin=0.20,
                )
                if vpos is not None:
                    add_roof_box(f"vent-{tag}", "Roof vent stack", vpos[0], vpos[1], 0.75, 0.75, 0.95, trim_col)
            hpos = _find_safe_uv(
                roof_poly, dist_m, us_grid, vs_grid, u_min, v_min, length_u, width_v, axis_u, axis_v,
                0.50, 0.50, 1.6, 1.1, margin=0.20,
            )
            if hpos is not None:
                add_roof_box("hvac-1", "Rooftop mechanical unit", hpos[0], hpos[1], 1.6, 1.1, 0.75, metal_col)

    building.facade_elements = kept + added
    return len(added)
