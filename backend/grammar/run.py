"""Fit the saved areas with the grammar and store the trees.

    .venv\\Scripts\\python.exe -m backend.grammar.run [area ...] [--workers 6] [--with-v1]

Writes ``cache/grammar/fit/<area>.json``: per building its tree, how each wall was decided, and the patches that
no part explained. ``--with-v1`` also lets v1's own result compete for every wall.
"""
from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np

from ..config import CACHE_DIR
from ..models import BuildingPrism
from .evidence import SCALE, load_views, register, usable
from .fitter import cut_to, fit_building, fuse
from .holdout import explained
from .node import Node
from .v1_run import AREAS, load_area
from .volumes import STEP_OUT, fit_stepped, slabs_of, to_prisms

OUT = CACHE_DIR / "grammar" / "fit"


def patch_records(area: str, building: BuildingPrism, tree: Node, fits: Dict[int, Any], views: Dict[int, List[Any]]) -> List[Dict[str, Any]]:
    """Unexplained cells with a small picture of each, for grouping later."""
    out = []
    height = tree.params["height"]
    for index, fit in fits.items():
        if not fit.unexplained:
            continue
        good = register(usable(views[index]))
        rgb, seen = fuse(cut_to(good, building.height, height))
        for p in fit.unexplained:
            rows = rgb.shape[0]
            box = rgb[max(0, round(rows - p["y1"] * SCALE)):round(rows - p["y0"] * SCALE), round(p["x0"] * SCALE):round(p["x1"] * SCALE)]
            if min(box.shape[:2]) < 4:
                continue
            small = cv2.resize(box, (12, 12), interpolation=cv2.INTER_AREA).clip(0, 255).astype(int)
            out.append({"area": area, "building": building.id, "wall": index, "width": round(p["x1"] - p["x0"], 2),
                        "height": round(p["y1"] - p["y0"], 2), "above_ground": round(p["y0"], 2), "error": round(p["error"], 1),
                        "picture": small.reshape(-1, 3).tolist()})
    return out


def run_building(job: Tuple[str, str, bool]) -> Dict[str, Any]:
    cv2.setNumThreads(1)
    area, name, with_v1 = job
    building = load_area(area)[0][name]
    start = time.time()
    slabs = slabs_of(building) if (STEP_OUT / area / f"{name}.json").exists() else []
    if slabs:
        tall = building.model_copy(update={"height": max(s["height"] for s in slabs) + 2.0})
        tree, decided = fit_stepped(tall, load_views(area, name, STEP_OUT), slabs)
        origins = {f"{part}:{i}": f.origin for part, fits in decided.items() for i, f in fits.items()}
        patches: List[Dict[str, Any]] = []
    else:
        views = load_views(area, name)
        tree, fits = fit_building(building, views, seed=building if with_v1 else None)
        origins = {str(i): f.origin for i, f in fits.items()}
        patches = patch_records(area, building, tree, fits, views)
    return {"building": name, "tree": tree.to_dict(), "origins": origins, "patches": patches,
            "explained": explained(tree), "seconds": round(time.time() - start, 1)}


def load_fit(area: str) -> Dict[str, Dict[str, Any]]:
    return {b["building"]: b for b in json.loads((OUT / f"{area}.json").read_text(encoding="utf-8"))}


def prisms(area: str, name: str) -> List[BuildingPrism]:
    """Fitted building ready for the viewer."""
    return to_prisms(Node.from_dict(load_fit(area)[name]["tree"]), load_area(area)[0][name])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("areas", nargs="*")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--with-v1", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    areas = args.areas or list(AREAS)
    jobs = [(a, n, args.with_v1) for a in areas for n in load_area(a)[0]]
    done: Dict[str, List[Dict[str, Any]]] = {a: [] for a in areas}
    with ProcessPoolExecutor(args.workers) as pool:
        for (area, name, _), result in zip(jobs, pool.map(run_building, jobs)):
            done[area].append(result)
            print(area, name, result["seconds"], "s", result["explained"], len(result["patches"]), "patches", flush=True)
    for area, results in done.items():
        (OUT / f"{area}.json").write_text(json.dumps(results), encoding="utf-8")
    every = [r["explained"] for results in done.values() for r in results if any(r["explained"].values())]
    print("mean share of seen wall:", {k: f"{np.mean([e[k] for e in every]):.0%}" for k in every[0]})


if __name__ == "__main__":
    main()
