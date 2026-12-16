"""Terraced buildings: one volume per height, each fitted on its own part of the photos.

The satellite shadow gives the slabs (``satellite.steps``). Every slab becomes a volume node with its own outline,
and ``to_prisms`` turns a tree into one block per volume, which the existing 3D viewer shows as it is.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from ..geometry import build_facades, ensure_ccw
from ..models import BuildingPrism
from .convert import to_v1
from .evidence import OUT, View, register, usable
from .fitter import Floors, WallFit, borrow, cut_to, find_floors, fit_building, fuse
from .node import Node
from .satellite import steps, sun_vector

STEP_OUT = OUT.parent / "evidence_steps"
Part = Tuple[BuildingPrism, Dict[int, Tuple[int, float, float]]]   # slab, and wall -> (parent wall, from u, to u)


def slabs_of(building: BuildingPrism) -> List[Dict[str, float]]:
    return steps(building.footprint_latlon, max(25.0, building.height), building.levels)


def square_cuts(points: np.ndarray, slabs: Sequence[Dict[str, float]]) -> Tuple[np.ndarray, List[Dict[str, float]]]:
    """Direction to cut along, and the slabs measured in it. The shadow gives positions across the sun; buildings step
    square to their long walls, so for a long building the steps are spread over its length in the same proportions."""
    from shapely.geometry import MultiPoint
    sun = sun_vector() / np.hypot(*sun_vector())
    across = np.array([sun[1], -sun[0]])
    box = np.array(MultiPoint(points).minimum_rotated_rectangle.exterior.coords)[:4]
    sides = [box[1] - box[0], box[2] - box[1]]
    long, short = sorted(sides, key=lambda v: -np.hypot(*v))
    axis = long / np.hypot(*long)
    if np.hypot(*long) < 1.3 * np.hypot(*short) or abs(axis @ across) < 0.5:
        return across, list(slabs)
    axis = axis * np.sign(axis @ across)
    ends = (points - points.mean(0)) @ axis
    first, last = slabs[0]["from"], slabs[-1]["to"]
    cuts = [float(np.interp(s["from"], (first, last), (ends.min(), ends.max()))) for s in slabs[1:]]
    edges = [float(ends.min()), *cuts, float(ends.max())]
    out: List[Dict[str, float]] = []
    for slab, low, high in zip(slabs, edges, edges[1:]):
        if high - low >= 3.0:
            out.append({**slab, "from": out[-1]["to"] if out else edges[0], "to": high})
    out[-1]["to"] = edges[-1]
    return axis, out


def split(building: BuildingPrism, slabs: Sequence[Dict[str, float]]) -> List[Part]:
    """Cut a footprint into slabs across the sun, keeping track of which original wall each new wall lies on."""
    from shapely.geometry import Polygon
    points = np.asarray(building.footprint_local, float)
    center = points.mean(0)
    across, slabs = square_cuts(points, slabs)
    along = np.array([-across[1], across[0]])
    body = Polygon(points).buffer(0)
    out: List[Part] = []
    for k, slab in enumerate(slabs):
        low = -1e3 if k == 0 else slab["from"]
        high = 1e3 if k == len(slabs) - 1 else slab["to"]
        band = Polygon([center + across * a + along * b for a, b in ((low, -1e3), (high, -1e3), (high, 1e3), (low, 1e3))])
        for piece in getattr(body.intersection(band), "geoms", [body.intersection(band)]):
            if piece.geom_type != "Polygon" or piece.area < 8:
                continue
            ring = ensure_ccw([[float(x), float(y)] for x, y in piece.exterior.coords[:-1]])
            facades = build_facades(ring, minimum_length=.001)
            part = building.model_copy(update={
                "id": f"{building.id}#{len(out) + 1}", "footprint_local": ring, "height": slab["height"], "levels": None, "facades": facades,
                "facade_elements": [], "fitted_footprint_local": [], "fitted_axes": {}, "centroid_local": [piece.centroid.x, piece.centroid.y]})
            source: Dict[int, Tuple[int, float, float]] = {}
            for wall in facades:
                for parent in building.facades:
                    p0, p1 = np.array(parent.p0), np.array(parent.p1)
                    span = p1 - p0
                    u = [float((np.array(q) - p0) @ span / (span @ span)) for q in (wall.p0, wall.p1)]
                    off = [float(np.hypot(*(np.array(q) - p0 - t * span))) for q, t in zip((wall.p0, wall.p1), u)]
                    if max(off) < 0.1 and u[1] > u[0]:
                        source[wall.index] = (parent.index, max(0.0, u[0]), min(1.0, u[1]))
            out.append((part, source))
    return out


def crop(view: View, u0: float, u1: float) -> View:
    cols = view.rgb.shape[1]
    a, b = round(u0 * cols), max(round(u0 * cols) + 8, round(u1 * cols))
    return View(view.camera, view.rgb[:, a:b], view.weight[:, a:b])


def fit_stepped(building: BuildingPrism, views: Dict[int, List[View]], slabs: Sequence[Dict[str, float]],
                **options: Any) -> Tuple[Node, Dict[str, Dict[int, WallFit]]]:
    """Fit every slab. ``building.height`` and the photos must reach the highest slab."""
    views = {i: register(usable(v)) for i, v in views.items()}
    photos = {i: fuse(v) for i, v in views.items() if v}
    grid = find_floors(building.model_copy(update={"levels": None}), photos)
    root = Node("generic_building", "building", params={"levels": grid.count, "height": grid.height, "stepped": True})
    decided: Dict[str, Dict[int, WallFit]] = {}
    for part, source in split(building, slabs):
        count = max(1, int(np.argmin([abs(v - part.height) for v in grid.lines[1:]])) + 1)
        own = Floors(grid.lines[:count + 1], grid.measured)
        part = part.model_copy(update={"height": own.height})
        mine = {i: cut_to([crop(v, u0, u1) for v in views.get(parent, [])], building.height, own.height)
                for i, (parent, u0, u1) in source.items()}
        mine = {i: [v for v in vs if v.seen.mean() > 0.12] for i, vs in mine.items()}
        tree, fits = fit_building(part, {i: v for i, v in mine.items() if v}, grid=own, registered=True, **options)
        volume = tree.children[0]
        volume.params = {"outline": part.footprint_local, "height": own.height, "levels": count, "name": part.id}
        volume.type = "volume.core" if part.height >= grid.height - 0.1 else "volume.wing"
        root.children.append(volume)
        decided[part.id] = fits
    share(root, decided)
    return root, decided


def share(root: Node, decided: Dict[str, Dict[int, WallFit]]) -> None:
    """Slabs that no camera saw take the design of a seen wall of another slab, facing the same way if possible."""
    def walls(volume: Node) -> List[Tuple[Node, np.ndarray, float]]:
        faces = {w.index: w for w in build_facades(volume.params["outline"], minimum_length=.001)}
        return [(f, np.array(faces[f.params["index"]].normal), faces[f.params["index"]].length) for f in volume.children]

    donors = [(normal, length, face, volume.params["name"]) for volume in root.children for face, normal, length in walls(volume)
              if decided[volume.params["name"]][face.params["index"]].origin not in ("plain", "borrowed")]
    if not donors:
        return
    for volume in root.children:
        fits = decided[volume.params["name"]]
        if any(f.origin != "plain" for f in fits.values()):
            continue
        for k, (face, normal, length) in enumerate(walls(volume)):
            _, _, donor, name = max(donors, key=lambda d: (round(float(d[0] @ normal)), min(d[1], 40)))
            index = face.params["index"]
            new = borrow(donor, length, volume.params["height"], name, volume.params["levels"])
            new.params = {"index": index}
            volume.children[k] = new
            fits[index] = WallFit(new, "borrowed", floors=volume.params["levels"])


def to_prisms(tree: Node, building: BuildingPrism) -> List[BuildingPrism]:
    """Buildings for the viewer: the building itself, or one per volume when the tree is terraced."""
    if not any("outline" in v.params for v in tree.children):
        return [to_v1(tree, building.model_copy(update={"height": tree.params.get("height", building.height)}))]
    out = []
    for volume in (v for v in tree.children if v.level == "volume"):
        ring = volume.params["outline"]
        part = building.model_copy(update={
            "id": volume.params["name"], "footprint_local": ring, "osm_footprint_local": ring, "fitted_footprint_local": [], "fitted_axes": {},
            "height": volume.params["height"], "levels": volume.params["levels"], "facades": build_facades(ring, minimum_length=.001), "facade_elements": [],
            "centroid_local": [math.fsum(p[0] for p in ring) / len(ring), math.fsum(p[1] for p in ring) / len(ring)]})
        out.append(to_v1(Node("generic_building", "building", size=list(tree.size), palette=tree.palette, children=[volume]), part))
    for around in (n for n in tree.children if n.level == "surroundings"):
        from .surroundings import render
        for item in render(around, building):
            hand_over(item, building, out)
    return out


def hand_over(item: Any, building: BuildingPrism, parts: Sequence[BuildingPrism]) -> None:
    """Give something that stands before a wall of the whole building to the slab whose wall is parallel to it."""
    wall = next(f for f in building.facades if f.index == item.facade_index)
    along = (np.array(wall.p1) - wall.p0) / wall.length
    place = np.array(wall.p0) + along * item.u * wall.length + np.array(wall.normal) * item.surface_offset_m
    for part in parts:
        for f in part.facades:
            if (np.array(f.p1) - f.p0) @ along / f.length > 0.9999:
                reach = place - f.p0
                part.facade_elements.append(item.model_copy(update={
                    "facade_index": f.index, "u": float(reach @ along) / f.length, "v": item.v * building.height / part.height,
                    "surface_offset_m": float(reach @ np.array(f.normal))}))
                return


def main() -> None:
    """Collect taller photos of every building in the saved areas that the satellite shows as terraced."""
    from .evidence import collect_area
    from .v1_run import AREAS, load_area
    for area in AREAS:
        found = {b.id: slabs_of(b) for b in load_area(area)[0].values()}
        found = {k: v for k, v in found.items() if v}
        if found:
            heights = {k: max(s["height"] for s in v) + 2.0 for k, v in found.items()}
            print({k: [round(s["height"]) for s in v] for k, v in found.items()})
            print(collect_area(area, heights, STEP_OUT))


if __name__ == "__main__":
    main()
