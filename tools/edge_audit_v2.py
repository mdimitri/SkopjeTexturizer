"""Edge-proxy audit of fitted v2 buildings (no hand labels).

Scores how well projected window/door/balcony outlines line up with the soft
high-pass edge map of the ORIGINAL photos and reports strong edge energy that no
element explains.  Overlay per facade goes to <root>/temp/edge_audit/.

  python tools/edge_audit_v2.py [session names ...] [--root DIR] [--views 2] [--out DIR]

Export files are read from <root>/exports/observed-upgrade/<Session>-osm_<id>.json
and the camera list from <root>/saved_sessions/<Session>.json.  Cameras with an
empty image_path (impossible captures) or without a verified building mask are
ignored everywhere (see backend.facade_edge_proxy_v2.usable_cameras).
"""
from __future__ import annotations

import argparse
import colorsys
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from backend import segmentation  # noqa: E402
from backend.facade_edge_proxy_v2 import (EdgeProxy, project_facade_polygon, robust_summary,  # noqa: E402
                                          usable_cameras)
from backend.facade_reconstructor import _front_views, _load_views  # noqa: E402
from backend.geometry import project_facade_elements, project_points  # noqa: E402
from backend.models import BuildingPrism, CameraCapture  # noqa: E402

SCORED_FAMILIES = ("window", "door", "projection")


def find_root(arg):
    if arg:
        return Path(arg)
    here = HERE.parent
    for cand in [here, *here.parents]:
        if (cand / "saved_sessions").is_dir() and (cand / "exports" / "observed-upgrade").is_dir():
            return cand
    return here


def split_stem(stem):
    session, _, rest = stem.partition("-osm_")
    return session, "osm_" + rest


def wall_grid(facade, height, shape=(18, 24)):
    rows, cols = shape
    u, v = np.meshgrid((np.arange(cols) + 0.5) / cols, 1 - (np.arange(rows) + 0.5) / rows)
    x = facade.p0[0] + u * (facade.p1[0] - facade.p0[0])
    z = facade.p0[1] + u * (facade.p1[1] - facade.p0[1])
    return np.stack((x, v * height, z), -1).reshape(-1, 3)


def rank_view(view, facade, height):
    """(pixels per metre) x (share of the wall the camera really sees)."""
    pts = wall_grid(facade, height)
    uv, depth = project_points(pts, view.params)
    W, H = view.params["width"], view.params["height"]
    inside = (depth > 0.5) & (uv[:, 0] >= 1) & (uv[:, 1] >= 1) & (uv[:, 0] < W - 2) & (uv[:, 1] < H - 2)
    if not inside.any():
        return 0.0, 0.0, 0.0
    xs = uv[:, 0].astype(np.float32)
    ys = uv[:, 1].astype(np.float32)
    sup = cv2.remap(view.support, xs.reshape(-1, 1), ys.reshape(-1, 1), cv2.INTER_LINEAR).ravel()
    share = float((inside & (sup >= 1.5)).mean())
    mid = np.array([[(facade.p0[0] + facade.p1[0]) / 2, height * 0.5, (facade.p0[1] + facade.p1[1]) / 2]])
    left = mid.copy(); right = mid.copy()
    tx, tz = facade.p1[0] - facade.p0[0], facade.p1[1] - facade.p0[1]
    n = math.hypot(tx, tz) or 1.0
    left[0, 0] -= tx / n; left[0, 2] -= tz / n
    right[0, 0] += tx / n; right[0, 2] += tz / n
    a, da = project_points(left, view.params)
    b, db = project_points(right, view.params)
    ppm = float(np.hypot(*(b[0] - a[0]))) if da[0] > 0.5 and db[0] > 0.5 else 0.0
    return ppm * share, ppm, share


def score_color(s):
    if s is None or not np.isfinite(s):
        return 150, 150, 150  # grey: not scored (unseen / behind foliage)
    s = float(np.clip(s, 0, 1))
    r, g, b = colorsys.hsv_to_rgb(0.33 * s, 1.0, 1.0)  # red -> yellow -> green
    return int(b * 255), int(g * 255), int(r * 255)    # BGR


def write_overlay(path, view, proxy, polys, scores, facade_poly, missed_map):
    img = cv2.cvtColor(view.rgb, cv2.COLOR_RGB2BGR).astype(np.float32)
    heat = cv2.applyColorMap((np.clip(proxy.energy, 0, 1) * 255).astype(np.uint8), cv2.COLORMAP_INFERNO).astype(np.float32)
    alpha = np.clip(proxy.energy * 0.9, 0, 0.9)[..., None]
    out = img * 0.5 * (1 - alpha) + heat * alpha
    out[~proxy.observed] *= 0.45   # pixels the camera does not credibly see as building
    if missed_map is not None:
        m = np.clip(missed_map * 1.5, 0, 1)[..., None]
        out = out * (1 - 0.6 * m) + np.array([255, 0, 255], np.float32) * 0.6 * m
    out = out.astype(np.uint8)
    cv2.polylines(out, [np.round(facade_poly).astype(np.int32)], True, (255, 255, 255), 1, cv2.LINE_AA)
    for poly, sc in zip(polys, scores):
        cv2.polylines(out, [np.round(np.asarray(poly)).astype(np.int32)], True, score_color(sc), 2, cv2.LINE_AA)
    x0, y0 = np.floor(facade_poly.min(0)).astype(int) - 40
    x1, y1 = np.ceil(facade_poly.max(0)).astype(int) + 40
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(out.shape[1], x1), min(out.shape[0], y1)
    crop = out[y0:y1, x0:x1]
    if crop.size == 0:
        return False
    if crop.shape[1] > 1400:
        k = 1400 / crop.shape[1]
        crop = cv2.resize(crop, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(path), crop)
    return True


def audit_building(file, root, out_dir, n_views, cam_cache):
    session, bid = split_stem(file.stem)
    sess = json.loads((root / "saved_sessions" / f"{session}.json").read_text(encoding="utf8"))
    if session not in cam_cache:
        raw = [CameraCapture(**c) for c in sess["cameras"]]
        cams = usable_cameras({c.id: c for c in raw})
        cam_cache[session] = (cams, len(raw), len(raw) - len(cams))
    cams, n_raw, n_dropped = cam_cache[session]
    building = BuildingPrism(**json.loads(file.read_text(encoding="utf8")))
    views = _load_views(building, cams, None, {}, 100.0)
    proxies = {}

    def proxy_of(view):
        if view.id not in proxies:
            proxies[view.id] = EdgeProxy(view.rgb, view.support)
        return proxies[view.id]

    elements_by_facade = {}
    for e in building.facade_elements:
        if e.mount == "facade" and e.source == "fitted" and e.family in SCORED_FAMILIES:
            elements_by_facade.setdefault(e.facade_index, []).append(e)
    element_scores = {}   # element id -> list of (combined, vertical, horizontal)
    facade_rows = []
    pooled_missed = []
    for facade in building.facades:
        els = elements_by_facade.get(facade.index, [])
        ranked = []
        for view, _inc in _front_views(facade, views):
            rank, ppm, share = rank_view(view, facade, building.height)
            if rank > 0 and share >= 0.25:
                ranked.append((rank, ppm, share, view))
        ranked.sort(key=lambda r: -r[0])
        chosen = ranked[:n_views]
        if not chosen:
            facade_rows.append((facade.index, len(els), 0, float("nan"), float("nan"), "no usable view"))
            continue
        sub = building.model_copy(update={"facade_elements": els})
        scored_here, missed_vals = {}, []
        overlay_done = False
        for rank, ppm, share, view in chosen:
            proxy = proxy_of(view)
            cam = cams[view.id]
            projected = {p["id"]: p["polygon"] for p in project_facade_elements(sub, cam)}
            fpoly = project_facade_polygon(building, facade, view.params)
            scores = []
            for e in els:
                poly = projected.get(e.id)
                sc = proxy.score_outline(poly) if poly is not None else None
                if sc is not None:
                    scored_here.setdefault(e.id, []).append((sc.combined, sc.vertical, sc.horizontal, sc.seen_fraction * sc.samples))
                scores.append(None if sc is None else sc.combined)
            miss = None
            if fpoly is not None:
                miss = proxy.missed_edge(fpoly, [projected[e.id] for e in els if e.id in projected])
                if np.isfinite(miss.ratio) and miss.strong_mass > 50:
                    missed_vals.append((miss.ratio, miss.strong_mass))
            if not overlay_done and fpoly is not None:
                polys = [projected[e.id] for e in els if e.id in projected]
                sc_list = [scores[i] for i, e in enumerate(els) if e.id in projected]
                name = out_dir / f"{file.stem}_f{facade.index}.jpg"
                overlay_done = write_overlay(name, view, proxy, polys, sc_list, fpoly, miss.missed_map if miss else None)
        for eid, items in scored_here.items():
            w = np.array([i[3] for i in items])
            element_scores[eid] = tuple(float((w * np.array([i[k] for i in items])).sum() / w.sum()) for k in range(3))
        mass = sum(m for _, m in missed_vals)
        fmiss = sum(r * m for r, m in missed_vals) / mass if mass else float("nan")
        if np.isfinite(fmiss):
            pooled_missed.append((fmiss, mass))
        fs = robust_summary([element_scores[e.id][0] for e in els if e.id in element_scores])
        facade_rows.append((facade.index, len(els), fs["n"], fs["median"], fmiss, f"ppm {chosen[0][1]:.0f} seen {chosen[0][2]:.2f}"))
    allc = [v[0] for v in element_scores.values()]
    allv = [v[1] for v in element_scores.values() if np.isfinite(v[1])]
    allh = [v[2] for v in element_scores.values() if np.isfinite(v[2])]
    mass = sum(m for _, m in pooled_missed)
    return {
        "building": f"{session}/{bid}", "cameras_usable": len(cams), "cameras_dropped": n_dropped,
        "elements": len(allc), "combined": robust_summary(allc), "vertical": robust_summary(allv),
        "horizontal": robust_summary(allh),
        "missed": sum(r * m for r, m in pooled_missed) / mass if mass else float("nan"),
        "facades": facade_rows,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sessions", nargs="*", help="session names (default: all)")
    ap.add_argument("--root")
    ap.add_argument("--out")
    ap.add_argument("--views", type=int, default=2)
    args = ap.parse_args(argv)
    root = find_root(args.root)
    if not any(segmentation.MASKS_DIR.glob("*_mask.json")) and (root / "cache" / "masks").is_dir():
        segmentation.MASKS_DIR = root / "cache" / "masks"   # worktree runs share the main checkout's mask cache
    out_dir = Path(args.out) if args.out else root / "temp" / "edge_audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted((root / "exports" / "observed-upgrade").glob("*-osm_*.json"))
    files = [f for f in files if ".holdout" not in f.name
             and (not args.sessions or split_stem(f.stem)[0] in args.sessions)]
    cam_cache, results = {}, []
    print(f"{'building':36s} {'cams':>9s} {'els':>4s} {'edge(med)':>9s} {'edge(tm)':>8s} {'vert':>5s} {'horiz':>5s} {'missed':>6s}")
    for f in files:
        try:
            r = audit_building(f, root, out_dir, args.views, cam_cache)
        except Exception as exc:  # keep auditing the rest
            print(f"{f.stem:36s} FAILED {type(exc).__name__}: {exc}")
            continue
        results.append(r)
        print(f"{r['building']:36s} {r['cameras_usable']:>4d}/{r['cameras_usable'] + r['cameras_dropped']:<4d} {r['elements']:>4d} "
              f"{r['combined']['median']:9.3f} {r['combined']['trimmed_mean']:8.3f} "
              f"{r['vertical']['median']:5.2f} {r['horizontal']['median']:5.2f} {r['missed']:6.3f}", flush=True)
        for idx, n_el, n_sc, med, miss, note in r["facades"]:
            print(f"    facade {idx}: elements {n_el:3d} scored {n_sc:3d} median {med:.3f} missed {miss:.3f}  {note}")
    (out_dir / "summary.json").write_text(json.dumps(results, indent=1, default=float), encoding="utf8")
    print("overlays and summary.json in", out_dir)


if __name__ == "__main__":
    main()
