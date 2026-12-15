"""Measures how closely a grammar tree reproduces a v1 building.

    .venv\\Scripts\\python.exe -m backend.grammar.equivalence [--all]
"""
from __future__ import annotations

import sys
from collections import defaultdict
from typing import Any, Dict, List

import numpy as np
from scipy.spatial import cKDTree

from ..models import BuildingPrism
from .convert import from_v1, to_v1
from .node import dumps, loads


def boxes(building: BuildingPrism) -> Dict[tuple, List[tuple]]:
    """Elements by wall and kind, as (edges, plane and thickness in metres) and colour."""
    lengths = {f.index: f.length for f in building.facades}
    out = defaultdict(list)
    for e in building.facade_elements:
        w, h = (lengths.get(e.facade_index, 1.0), building.height) if e.mount == "facade" else (1.0, 1.0)
        x, y = e.u * w, e.v * h
        out[e.mount, e.facade_index, e.model_id, e.surface_offset_m is None].append((
            (x - e.width / 2, x + e.width / 2, y - e.height / 2, y + e.height / 2, e.surface_offset_m or 0.0, e.depth),
            tuple(e.color_rgb)))
    return out


def wall_grid(building: BuildingPrism, facade: Any, step: float = 0.05) -> np.ndarray:
    """Plane offset and colour of the wall panels on a regular grid."""
    cols, rows = max(2, round(facade.length / step)), max(2, round(building.height / step))
    out = np.full((rows, cols, 4), np.nan)
    for p in facade.pieces:
        a, b = np.ceil(np.array([p.u0, p.u1]) * cols - 0.5).astype(int)
        c, d = np.ceil(np.array([p.v0, p.v1]) * rows - 0.5).astype(int)
        out[max(0, c):d, max(0, a):b] = [p.offset_m, *p.color_rgb]
    return out


def compare(old: BuildingPrism, new: BuildingPrism) -> Dict[str, float]:
    """Largest differences, in centimetres and 0-255 colour levels."""
    result = {"missing": 0, "extra": 0, "edge_cm": 0.0, "color": 0.0, "wall_share": 0.0, "roof_cm": 0.0}
    a, b = boxes(old), boxes(new)
    for key in set(a) | set(b):
        left, right = a.get(key, []), b.get(key, [])
        result["missing"] += max(0, len(left) - len(right))
        result["extra"] += max(0, len(right) - len(left))
        if not left or not right:
            continue
        # Nearest match in both directions; colour only separates parts at the same place.
        p = np.array([(*x, *(v * 1e-5 for v in c)) for x, c in left])
        q = np.array([(*x, *(v * 1e-5 for v in c)) for x, c in right])
        for source, target in ((p, q), (q, p)):
            change = np.abs(source - target[cKDTree(target).query(source, p=np.inf)[1]])
            result["edge_cm"] = max(result["edge_cm"], 100 * float(change[:, :6].max()))
            result["color"] = max(result["color"], 1e5 * float(change[:, 6:].max()))
    differing = total = 0
    for f, g in zip(old.facades, new.facades):
        if f.pieces:
            x, y = wall_grid(old, f), wall_grid(new, g)
            with np.errstate(invalid="ignore"):
                change = np.abs(x - y)
                same = (change[..., 0] <= 0.02) & (change[..., 1:].max(-1) <= 3)
            bad = ~same & ~np.isnan(x[..., 0])
            differing, total = differing + int(bad.sum()), total + bad.size
        if len(f.roof_spans) != len(g.roof_spans):
            result["roof_cm"] = float("inf")
            continue
        for s, t in zip(sorted(f.roof_spans, key=lambda s: s.u0), sorted(g.roof_spans, key=lambda s: s.u0)):
            gaps = [(s.u0 - t.u0) * f.length, (s.u1 - t.u1) * f.length]
            gaps += [getattr(s, k) - getattr(t, k) for k in
                     ("left_m", "right_m", "offset_m", "canopy_m", "overhang_m", "soffit_m")]
            result["roof_cm"] = max(result["roof_cm"], 100 * max(abs(x) for x in gaps))
    result["wall_share"] = 100 * differing / max(1, total)  # percent of wall area that differs
    return result


def passes(r: Dict[str, float]) -> bool:
    return (not r["missing"] and not r["extra"] and r["edge_cm"] <= 2 and r["color"] <= 3 and r["roof_cm"] <= 2
            and r["wall_share"] <= 0.5)


def check(building: BuildingPrism) -> tuple:
    """Tree size and differences after a trip through the tree and its JSON form."""
    tree = from_v1(building)
    return tree.complexity(), compare(building, to_v1(loads(dumps(tree)), building))


def main() -> None:
    from .v1_run import AREAS, load_area, review_buildings
    items = [(area, b) for area, b, _ in review_buildings()]
    if "--all" in sys.argv:
        items = [(area, b) for area in AREAS for b in load_area(area)[0].values()]
    good = 0
    print(f"{'building':36}{'v1 parts':>9}{'in tree':>9}{'missing':>9}{'extra':>7}{'edge cm':>9}{'colour':>8}{'wall %':>8}{'roof cm':>9}")
    for area, building in items:
        parts_in_tree, r = check(building)
        parts = len(building.facade_elements) + sum(len(f.pieces) for f in building.facades)
        good += passes(r)
        print(f"{area + ' ' + building.id[4:]:36}{parts:9}{parts_in_tree:9}{r['missing']:9}{r['extra']:7}"
              f"{r['edge_cm']:9.2f}{r['color']:8.0f}{r['wall_share']:8.2f}{r['roof_cm']:9.2f}{'' if passes(r) else '   <-'}", flush=True)
    print(f"{good} of {len(items)} within 2 cm and 3 colour levels")


if __name__ == "__main__":
    main()
