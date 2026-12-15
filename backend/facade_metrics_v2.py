"""v2 fidelity metrics and 3D render-and-refine of fitted volumes against camera silhouettes."""
from __future__ import annotations

import cv2
import numpy as np

from .calibration import _load_semantic_regions
from .geometry import clip_polygon_near_plane, effective_camera_params, camera_basis, project_points


def silhouette_iou(pred, target):
    pred, target = np.asarray(pred, bool), np.asarray(target, bool)
    union = (pred | target).sum()
    return float((pred & target).sum() / union) if union else 1.0


def edge_agreement(pred_rgb, ref_rgb, mask=None, tol=2):
    """F-score of Canny edges of a render against a photograph within a pixel tolerance."""
    def edges(im):
        return cv2.Canny(cv2.cvtColor(np.asarray(im, np.uint8), cv2.COLOR_RGB2GRAY), 50, 140) > 0
    a, b = edges(pred_rgb), edges(ref_rgb)
    if mask is not None:
        a, b = a & mask, b & mask
    k = np.ones((2 * tol + 1, 2 * tol + 1), np.uint8)
    pa = cv2.dilate(a.astype(np.uint8), k) > 0
    pb = cv2.dilate(b.astype(np.uint8), k) > 0
    p = (a & pb).sum() / max(a.sum(), 1)
    r = (b & pa).sum() / max(b.sum(), 1)
    return float(2 * p * r / max(p + r, 1e-9))


def _lab(rgb):
    arr = np.asarray(rgb, np.float32).reshape(-1, 1, 3) / 255.0
    return cv2.cvtColor(arr, cv2.COLOR_RGB2Lab).reshape(-1, 3).astype(np.float64)


def delta_e2000(rgb1, rgb2):
    """CIEDE2000 between two RGB colours (or equal-length arrays of them); returns mean."""
    l1, l2 = _lab(rgb1), _lab(rgb2)
    L1, a1, b1 = l1.T
    L2, a2, b2 = l2.T
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    cm = 0.5 * (c1 + c2)
    g = 0.5 * (1 - np.sqrt(cm**7 / (cm**7 + 25.0**7)))
    ap1, ap2 = (1 + g) * a1, (1 + g) * a2
    cp1, cp2 = np.hypot(ap1, b1), np.hypot(ap2, b2)
    hp1 = np.degrees(np.arctan2(b1, ap1)) % 360
    hp2 = np.degrees(np.arctan2(b2, ap2)) % 360
    dL, dC = L2 - L1, cp2 - cp1
    dh = hp2 - hp1
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(cp1 * cp2 == 0, 0, dh)
    dH = 2 * np.sqrt(cp1 * cp2) * np.sin(np.radians(dh) / 2)
    Lm, Cm = 0.5 * (L1 + L2), 0.5 * (cp1 + cp2)
    hs = hp1 + hp2
    hm = np.where(np.abs(hp1 - hp2) > 180, (hs + 360) / 2, hs / 2)
    hm = np.where(cp1 * cp2 == 0, hs, hm)
    T = (1 - 0.17 * np.cos(np.radians(hm - 30)) + 0.24 * np.cos(np.radians(2 * hm))
         + 0.32 * np.cos(np.radians(3 * hm + 6)) - 0.20 * np.cos(np.radians(4 * hm - 63)))
    sl = 1 + 0.015 * (Lm - 50) ** 2 / np.sqrt(20 + (Lm - 50) ** 2)
    sc, sh = 1 + 0.045 * Cm, 1 + 0.015 * Cm * T
    rt = (-2 * np.sqrt(Cm**7 / (Cm**7 + 25.0**7))
          * np.sin(np.radians(60 * np.exp(-(((hm - 275) / 25) ** 2)))))
    de = np.sqrt((dL / sl) ** 2 + (dC / sc) ** 2 + (dH / sh) ** 2 + rt * (dC / sc) * (dH / sh))
    return float(de.mean())


def pane_count_error(building, reference_panes=None):
    """Mean fitted panes per window; with reference counts {element_id: n}, mean absolute error."""
    fitted = {e.id: getattr(e, "panes", None) for e in building.facade_elements
              if e.family == "window" and getattr(e, "panes", None) is not None}
    if not reference_panes:
        return float(np.mean(list(fitted.values()))) if fitted else 0.0
    common = [k for k in fitted if k in reference_panes]
    return float(np.mean([abs(fitted[k] - reference_panes[k]) for k in common])) if common else 0.0


def opening_precision_recall(pred_boxes, true_boxes, iou_min=0.4):
    """Greedy IoU matching of (x0,y0,x1,y1) boxes; returns (precision, recall)."""
    def iou(a, b):
        iw = max(0, min(a[2], b[2]) - max(a[0], b[0]))
        ih = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        inter = iw * ih
        u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
        return inter / u if u > 0 else 0.0
    used, tp = set(), 0
    for p in pred_boxes:
        best, bi = 0.0, -1
        for i, t in enumerate(true_boxes):
            if i in used:
                continue
            s = iou(p, t)
            if s > best:
                best, bi = s, i
        if best >= iou_min:
            used.add(bi)
            tp += 1
    return tp / max(len(pred_boxes), 1), tp / max(len(true_boxes), 1)


def unsupported_geometry_ratio(building, min_confidence=0.35):
    """Share of fitted 3D relief records (elements, terraces, voids) lacking photographic support."""
    items = [float(getattr(e, "fit_confidence", 1.0)) for e in building.facade_elements if e.source == "fitted"]
    items += [float(t.confidence) for t in building.v2_terraces]
    items += [float(v.confidence) for v in building.v2_voids]
    return float(np.mean([c < min_confidence for c in items])) if items else 0.0


def balcony_classification_stats(building):
    """Counts of terrace-class (projecting/recessed) versus plain window records."""
    return dict(terraces=len(building.v2_terraces), voids=len(building.v2_voids),
                windows=sum(e.family == "window" for e in building.facade_elements),
                projections=sum(e.family == "projection" for e in building.facade_elements))


def volumes_silhouette(building, params, scale=0.5, tops=None, terrace_depths=None):
    """Rasterise the union of v2 volume prisms (side walls + roof) into camera pixels."""
    w, h = max(32, int(params["width"] * scale)), max(32, int(params["height"] * scale))
    p = dict(params, width=float(w), height=float(h))
    pos = np.array([p["x"], p["y"], p["z"]], float)
    forward = camera_basis(p["yaw"], p["pitch"], p["roll"])[0]
    canvas = np.zeros((h, w), np.uint8)
    for i, vol in enumerate(building.v2_volumes):
        top = tops[i] if tops is not None else vol.top_m
        fp = np.asarray(vol.footprint_local, float)
        n = len(fp)
        polys = [[[x, top, z] for x, z in fp]]
        for k in range(n):
            a, b = fp[k], fp[(k + 1) % n]
            polys.append([[a[0], vol.bottom_m, a[1]], [b[0], vol.bottom_m, b[1]],
                          [b[0], top, b[1]], [a[0], top, a[1]]])
        for poly in polys:
            clipped = clip_polygon_near_plane([np.array(q, float) for q in poly], pos, forward, near=0.3)
            if len(clipped) < 3:
                continue
            uv, _ = project_points(np.stack(clipped), p)
            cv2.fillPoly(canvas, [np.round(uv).astype(np.int32)], 255)
    if terrace_depths is not None:
        faces = {f.index: f for f in building.facades}
        for t, depth in zip(building.v2_terraces, terrace_depths):
            f = faces.get(t.facade_index)
            if f is None or depth <= 0.05:
                continue
            p0, al, nrm = np.asarray(f.p0, float), np.subtract(f.p1, f.p0), np.asarray(f.normal, float)
            a, c = p0 + al * t.u0, p0 + al * t.u1
            lo, hi = t.floor_m - t.slab_thickness_m, t.floor_m + t.parapet_height_m
            quad = [a, c, c + nrm * depth, a + nrm * depth]
            polys = [[[q[0], hi, q[1]] for q in quad]]
            for k in range(4):
                q0, q1 = quad[k], quad[(k + 1) % 4]
                polys.append([[q0[0], lo, q0[1]], [q1[0], lo, q1[1]], [q1[0], hi, q1[1]], [q0[0], hi, q0[1]]])
            for poly in polys:
                clipped = clip_polygon_near_plane([np.array(q, float) for q in poly], pos, forward, near=0.3)
                if len(clipped) >= 3:
                    uv, _ = project_points(np.stack(clipped), p)
                    cv2.fillPoly(canvas, [np.round(uv).astype(np.int32)], 255)
    return canvas > 0


def refine_volume_heights(building, cameras, building_masks=None, steps=(2.0, 1.0, 0.5), limit_m=6.0):
    """Render-and-refine: coordinate descent on each volume top against building silhouettes.

    The target per camera is the building mask outside sky/occluders within a margin around the
    projection of the tallest volume, so neighbours cannot pull heights upward. Changes are only
    kept if they improve mean silhouette IoU, so photographic evidence gates every edit.
    Returns the mean IoU before and after.
    """
    vols = building.v2_volumes
    if len(vols) < 2 and not building_masks:
        pass
    views = []
    for cid in building.observing_camera_ids:
        cam = cameras.get(cid)
        if cam is None:
            continue
        params = effective_camera_params(cam)
        scale = 0.4
        if building_masks and cid in building_masks:
            mask = building_masks[cid]
            mask = cv2.resize(mask.astype(np.uint8), (max(32, int(params["width"] * scale)),
                              max(32, int(params["height"] * scale))), interpolation=cv2.INTER_NEAREST) > 0
        else:
            from .config import MASKS_DIR
            m = cv2.imread(str(MASKS_DIR / f"{cid}_mask.png"), cv2.IMREAD_GRAYSCALE)
            if m is None:
                continue
            mask = cv2.resize(m, (max(32, int(params["width"] * scale)), max(32, int(params["height"] * scale))),
                              interpolation=cv2.INTER_NEAREST) > 127
        views.append((params, scale, mask))
    if not vols or not views:
        return 0.0, 0.0
    base = [v.top_m for v in vols]
    tall = [max(base) + limit_m] * len(vols)
    gate = []
    for params, scale, mask in views:
        region = cv2.dilate(volumes_silhouette(building, params, scale, tall).astype(np.uint8),
                            np.ones((9, 9), np.uint8)) > 0
        gate.append(region)

    def score(tops):
        total = 0.0
        for (params, scale, mask), region in zip(views, gate):
            total += silhouette_iou(volumes_silhouette(building, params, scale, tops), mask & region)
        return total / len(views)

    best_tops, best = list(base), score(base)
    start = best
    for step in steps:
        for i in range(len(best_tops)):
            for delta in (-step, step):
                trial = list(best_tops)
                trial[i] = float(np.clip(trial[i] + delta, max(2.0, base[i] - limit_m), base[i] + limit_m))
                s = score(trial)
                if s > best + 1e-4:
                    best, best_tops = s, trial
    for v, t in zip(vols, best_tops):
        v.top_m = round(t, 3)
    return float(start), float(best)


def volume_silhouette_score(building, cameras, scale=0.4):
    """Mean IoU of the v2 volume union against building masks, gated like refine_volume_heights."""
    from .config import MASKS_DIR
    scores = []
    for cid in building.observing_camera_ids:
        cam = cameras.get(cid)
        m = cv2.imread(str(MASKS_DIR / f"{cid}_mask.png"), cv2.IMREAD_GRAYSCALE) if cam else None
        if m is None or not building.v2_volumes:
            continue
        params = effective_camera_params(cam)
        size = (max(32, int(params["width"] * scale)), max(32, int(params["height"] * scale)))
        mask = cv2.resize(m, size, interpolation=cv2.INTER_NEAREST) > 127
        tall = [max(v.top_m for v in building.v2_volumes) + 6.0] * len(building.v2_volumes)
        region = cv2.dilate(volumes_silhouette(building, params, scale, tall).astype(np.uint8),
                            np.ones((9, 9), np.uint8)) > 0
        scores.append(silhouette_iou(volumes_silhouette(building, params, scale), mask & region))
    return float(np.mean(scores)) if scores else float("nan")


def select_massing(building, cameras, camera_ids=None, penalty=0.0015):
    """Pick the volume decomposition (flat / skyline-only / skyline x orthogonal) whose
    silhouette best matches the photos; extra volumes must earn their keep.

    Skyline bands measured on end faces are noisy, so the orthogonal split is only kept
    when it improves mean IoU by more than a per-volume penalty. Returns (name, score).
    """
    from .facade_shell_v2 import massing_candidates
    ids = list(camera_ids) if camera_ids is not None else None
    saved = building.observing_camera_ids
    best = None
    try:
        if ids is not None:
            building.observing_camera_ids = ids
        for name, vols in massing_candidates(building):
            if not vols:
                continue
            building.v2_volumes = vols
            sc = volume_skyline_score(building, cameras)
            if not np.isfinite(sc):
                continue
            adj = sc - penalty * (len(vols) - 1)
            if best is None or adj > best[0]:
                best = (adj, name, vols, sc)
    finally:
        building.observing_camera_ids = saved
    if best is None:
        return None, float("nan")
    building.v2_volumes = best[2]
    return best[1], best[3]


def volume_skyline_score(building, cameras, scale=0.4):
    """1 - mean top-edge row error (fraction of image height) between volume union and building mask.

    Occlusion by trees/cars only affects the lower silhouette, so the roof line is a much
    more selective signal for height and step decisions than whole-silhouette IoU.
    """
    from .config import MASKS_DIR
    errs = []
    for cid in building.observing_camera_ids:
        cam = cameras.get(cid)
        m = cv2.imread(str(MASKS_DIR / f"{cid}_mask.png"), cv2.IMREAD_GRAYSCALE) if cam else None
        if m is None or not building.v2_volumes:
            continue
        params = effective_camera_params(cam)
        size = (max(32, int(params["width"] * scale)), max(32, int(params["height"] * scale)))
        mask = cv2.resize(m, size, interpolation=cv2.INTER_NEAREST) > 127
        pred = volumes_silhouette(building, params, scale)
        cols = pred.any(0) & mask.any(0)
        if cols.sum() < 8:
            continue
        top_p = pred.argmax(0)[cols].astype(float)
        top_m = mask.argmax(0)[cols].astype(float)
        errs.append(float(np.mean(np.minimum(np.abs(top_p - top_m), 0.25 * size[1])) / size[1]))
    return 1.0 - float(np.mean(errs)) if errs else float("nan")


def refine_terrace_depths(building, cameras, steps=(0.5, 0.25), limit_m=1.0, scale=0.4):
    """Render-and-refine terrace/balcony projection against building silhouettes.

    Coordinate descent on each terrace front_depth (relative to the wall plane offset it was
    measured from); an edit is kept only when mean silhouette IoU improves. Returns (before, after).
    """
    ts = building.v2_terraces
    if not ts or not building.v2_volumes:
        return 0.0, 0.0
    from .config import MASKS_DIR
    views = []
    for cid in building.observing_camera_ids:
        cam = cameras.get(cid)
        m = cv2.imread(str(MASKS_DIR / f"{cid}_mask.png"), cv2.IMREAD_GRAYSCALE) if cam else None
        if m is None:
            continue
        params = effective_camera_params(cam)
        size = (max(32, int(params["width"] * scale)), max(32, int(params["height"] * scale)))
        mask = cv2.resize(m, size, interpolation=cv2.INTER_NEAREST) > 127
        tall = [max(v.top_m for v in building.v2_volumes) + 6.0] * len(building.v2_volumes)
        region = cv2.dilate(volumes_silhouette(building, params, scale, tall,
                            [t.front_depth_m + 1.5 for t in ts]).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        views.append((params, mask & region))
    if not views:
        return 0.0, 0.0

    def score(depths):
        return float(np.mean([silhouette_iou(volumes_silhouette(building, p, scale, None, depths), m)
                              for p, m in views]))
    base = [t.front_depth_m for t in ts]
    best_d, best = list(base), score(base)
    start = best
    for step in steps:
        for i in range(len(ts)):
            for delta in (-step, step):
                trial = list(best_d)
                trial[i] = float(np.clip(trial[i] + delta, max(0.1, base[i] - limit_m), base[i] + limit_m))
                s = score(trial)
                if s > best + 1e-4:
                    best, best_d = s, trial
    for t, d in zip(ts, best_d):
        t.front_depth_m = round(d, 3)
    return start, best
