"""Scores the fitter on photos it did not see.

    .venv\\Scripts\\python.exe -m backend.grammar.holdout [--workers 6]

For every wall with at least two good photos, one photo picked at random is held back, the building is fitted on
the rest, and the result is drawn and compared with the held-back photo. Four results share each photo:

  flat      one colour, the least anything should beat
  v1        the existing fitter. It saw the held-back photos, so the comparison favours it
  free      this fitter with no stored types
  others    this fitter with stored types, but none learned in the same area
  all       this fitter with every stored type
  chance    v1's drawing of some other wall, stretched to this one: the score for being unrelated
  photo     the other photos themselves, straightened: about the best score possible
"""
from __future__ import annotations

import argparse
import json
import random
import time
import zlib
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np

from ..config import CACHE_DIR
from .convert import from_v1
from .draw import draw_wall
from .layout import resolve
from .evidence import parallel, SCALE, View, align, gradients, load_views, register, usable
from .finish import finish, recognised
from .fitter import fit_building, find_floors, fuse, raster
from .library import load_library
from .v1_run import AREAS, load_area

OUT = CACHE_DIR / "grammar" / "holdout.json"
METHODS = ("flat", "chance", "v1", "free", "others", "all", "clean", "final", "photo")


def openings(rgb: np.ndarray) -> np.ndarray:
    """Places clearly darker than the wall around them: mostly glass, loggias and deep shade."""
    gray = cv2.GaussianBlur(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), (0, 0), 1.5).astype(np.float32)
    around = cv2.GaussianBlur(gray, (0, 0), 20)
    return gray < 0.86 * around


def on_canvas(image: np.ndarray, rows: int) -> np.ndarray:
    """The drawing on a wall picture of another height, sharing the ground line."""
    extra = rows - image.shape[0]
    return image[-extra:] if extra <= 0 else np.pad(image, ((extra, 0), (0, 0), (0, 0)), constant_values=170)


def explained(tree: Any) -> Dict[str, float]:
    """All volumes, including borrowed or synthetic cells. Provenance is distinct from camera visibility."""
    from shapely.geometry import box
    area = dict.fromkeys(("library","read","patch","borrowed","generated","inferred","unresolved"),0.)
    for volume in tree.children:
        if volume.level!="volume":
            continue
        for face in volume.children:
            if face.level!="face":
                continue
            remaining = box(0,0,*face.size)
            placed = resolve(face,*face.size)
            patches = [p for p in placed if p.node.params.get("observed_patch")]
            cells = [p for p in placed if p.node.level=="cell"]
            for p in patches+cells:
                origin = p.node.provenance.source
                named = face.params.get("from_preset") or any(face.at(tuple(i for i,_ in p.path[:d])).params.get("from_preset") for d in range(1,len(p.path)+1))
                key = ("patch" if p.node.params.get("observed_patch") else
                       "borrowed" if origin=="borrowed" or face.provenance.source=="borrowed" else
                       "library" if named else "read" if origin=="observed" else origin)
                region = box(p.x0,p.y0,p.x1,p.y1)
                area[key] += remaining.intersection(region).area
                remaining = remaining.difference(region)
            area["unresolved"] += remaining.area
    total = max(1e-6,sum(area.values()))
    return {k:round(v/total,4) for k,v in area.items()}


def compare(image: np.ndarray, view: View) -> Dict[str, float]:
    """Every method may be shifted and stretched slightly to fit the photo, because the camera is never exact."""
    whole = np.ones(image.shape[:2], bool)
    edge, matrix = align(gradients(view.rgb), view.seen, gradients(image), whole)
    size = image.shape[1::-1]
    moved = cv2.warpAffine(image, matrix, size, borderMode=cv2.BORDER_REPLICATE)
    inner = view.seen & (cv2.warpAffine(whole.astype(np.uint8), matrix, size) > 0)
    if inner.sum() < 400:
        return {}
    x, y = (cv2.GaussianBlur(i, (0, 0), 3)[inner].astype(np.float32) for i in (view.rgb, moved))
    gain = np.clip(np.median(x) / max(1.0, float(np.median(y))), 0.7, 1.4)
    a, b = openings(view.rgb)[inner], openings(moved)[inner]
    return {"edge": max(0.0, edge), "color": 1 - min(1.0, float(np.abs(x - gain * y).mean()) / 64), "openings": float(2 * (a & b).sum() / max(1, a.sum() + b.sum()))}


def test_building(job: Tuple[str, str, int]) -> Dict[str, Any]:
    cv2.setNumThreads(1)
    area, name, seed = job
    building = load_area(area)[0][name]
    views = {i: usable(v) for i, v in load_views(area, name).items()}
    pick = random.Random(zlib.crc32(name.encode()) + seed)
    held = {i: pick.choice(v) for i, v in views.items() if len(v) >= 2}
    train = {i: [x for x in v if held.get(i) is not x] for i, v in views.items()}
    out: Dict[str, Any] = {"area": area, "building": name, "walls": [], "origins": {}, "seconds": {}}
    if not held:
        return out
    own = {b for b in load_area(area)[0]}
    local = [n for n, p in load_library().presets.items() if own & set(map(str, p.get("learned_from", [])))]
    strangers = [(b, f) for b in load_area(area)[0].values() for f in b.facades if b.id != name]
    stranger, other = pick.choice(strangers)
    unrelated = draw_wall(stranger, other, 12)[0]
    drawings: Dict[str, Dict[int, np.ndarray]] = {"v1": {}}
    for face in from_v1(building).children[0].children:
        if face.level == "face":
            drawings["v1"][face.params["index"]] = face
    heights, shares = {"v1": building.height}, {}
    for method, options in (("free", {"use_presets": False}), ("others", {"exclude": local}), ("all", {}), ("clean", {"clean": True, "exclude": local})):
        start = time.time()
        tree, fits = fit_building(building, train, **options)
        drawings[method] = {i: f.face for i, f in fits.items()}
        heights[method] = tree.params["height"]
        shares[method] = explained(tree)
        out["origins"][method] = {i: f.origin for i, f in fits.items()}
        out["seconds"][method] = round(time.time() - start, 1)
    # What finish.py would deliver. Terraces are left out: their photos are cut differently.
    out["final"] = "v1" if recognised(building) else "clean"
    drawings["final"], heights["final"] = drawings[out["final"]], heights[out["final"]]
    if out["final"] == "v1":
        drawings["final"] = {f.params["index"]: f for f in finish(building, train)[0].children[0].children if f.level == "face"}
    lengths = {f.index: f.length for f in building.facades}
    for index, view in held.items():
        rest, seen = fuse(register(train[index]))
        row: Dict[str, Any] = {"wall": index}
        for method in METHODS:
            if method == "flat":
                image = np.broadcast_to(np.median(rest[seen], 0), rest.shape).astype(np.uint8)
            elif method == "chance":
                image = cv2.resize(unrelated, view.rgb.shape[1::-1], interpolation=cv2.INTER_AREA)
            elif method == "photo":
                image = np.where(seen[..., None], rest, np.median(rest[seen], 0)).astype(np.uint8)
            else:
                image = on_canvas(raster(drawings[method][index], lengths[index], heights[method]), round(building.height * SCALE))
                if image.shape != view.rgb.shape:
                    image = cv2.resize(image, view.rgb.shape[1::-1])
            row[method] = compare(image, view)
        if all(row[m] for m in METHODS):
            out["walls"].append(row)
    photos = {i: fuse(register(v)) for i, v in views.items() if v}
    blind = find_floors(building.model_copy(update={"levels": None}), photos).count
    out["height"], out["explained"] = heights, shares
    out["floors"] = {"stated": building.levels, "read": blind, "v1": len(building.facades[0].floor_edges_v) - 1}
    return out


def summary(results: List[Dict[str, Any]]) -> str:
    walls = [(r, w) for r in results for w in r["walls"]]
    lines = [f"{len(walls)} held-back photos on {len({r['building'] for r, _ in walls})} buildings", "",
             "method    edges  openings  colour"]
    for method in METHODS:
        cells = [np.mean([w[method][k] for _, w in walls]) for k in ("edge", "openings", "color")]
        lines.append(f"{method:9s} {cells[0]:5.3f}  {cells[1]:8.3f}  {cells[2]:6.3f}")
    lines += ["", "area                 walls  edges: v1 / free / others / all     openings: v1 / free / others / all"]
    for area in AREAS:
        mine = [w for r, w in walls if r["area"] == area]
        if mine:
            row = [np.mean([w[m][k] for w in mine]) for k in ("edge", "openings") for m in ("v1", "free", "others", "all")]
            lines.append(f"{area:20s} {len(mine):5d}  " + "  ".join(f"{v:.3f}" for v in row[:4]) + "      " + "  ".join(f"{v:.3f}" for v in row[4:]))
    for method in ("free", "others", "all"):
        gap = np.array([w[method]["edge"] - w["v1"]["edge"] for _, w in walls])
        rng = np.random.default_rng(0)
        means = [rng.choice(gap, len(gap)).mean() for _ in range(2000)]
        lines.append(f"{method} minus v1, edges: {gap.mean():+.3f} (95% range {np.percentile(means, 2.5):+.3f} to {np.percentile(means, 97.5):+.3f}), better on {(gap > 0).mean():.0%} of walls")
    for method in ("others", "all"):
        kinds = [r["explained"][method] for r in results if r.get("explained")]
        lines.append(f"wall area explained, {method}: " + ", ".join(f"{k} {np.mean([x.get(k,0) for x in kinds]):.0%}" for k in ("library", "read", "patch","borrowed","generated","inferred","unresolved")))
    stated = [r["floors"] for r in results if r.get("floors", {}).get("stated")]
    if stated:
        off = np.array([abs(round(f["stated"]) - f["read"]) for f in stated])
        lines.append(f"floor count read from photos with the OSM value hidden: exact on {(off == 0).sum()} of {len(off)}, within one on {(off <= 1).sum()}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    jobs = [(area, name, args.seed) for area in AREAS for name in load_area(area)[0]]
    results = []
    for _, result in parallel(test_building, jobs, args.workers):
        results.append(result)
        print(result["area"], result["building"], len(result["walls"]), result["seconds"], flush=True)
    results.sort(key=lambda r: (r["area"], r["building"]))
    OUT.write_text(json.dumps(results), encoding="utf-8")
    print(summary(results))


if __name__ == "__main__":
    main()
