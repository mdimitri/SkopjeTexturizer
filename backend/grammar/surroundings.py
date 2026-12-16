"""What stands beside a building: steps, ramps, fences, retaining walls, garages, benches.

    changed, records = surround(tree, building, library, seed=7)

Each item is a small tree of its own, laid along a run in front of one wall, so it can be stretched (a longer fence
gets more posts), mirrored or recoloured like any other part. ``render`` turns the items into the same placements
the viewer already draws. The catalogue is ``data/70_surroundings.json``.
"""
from __future__ import annotations

import json
import math
import random
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from ..models import BuildingPrism, FacadeElementPlacement
from .convert import anchored
from .layout import resolve
from .library import DATA_DIR, Library
from .node import Node, Provenance

STOREY = 3.0
# How often a plot of this class has its own fence, compared with the catalogue's rates.
FENCED = {"detached_house": 1.6, "villa": 1.8, "row_semi_detached_house": 1.5, "school_hospital": 1.5, "religious": 1.2}
Ground = Callable[[float, float], float]   # local x, z -> metres above the foot of the building


@lru_cache(maxsize=1)
def catalogue() -> Dict[str, Any]:
    from copy import deepcopy
    from .atlas import FINISHES
    base = json.loads((DATA_DIR / "70_surroundings.json").read_text(encoding="utf-8"))["surroundings"]
    for name,item in list(base.items()):
        for style,(scale,offset,_) in FINISHES.items():
            alt=deepcopy(item)
            alt["section"]=style
            for b in alt["boxes"]+alt.get("posts",[]):
                if isinstance(b["d"],(int,float)):
                    b["d"]*=scale
                if isinstance(b["o"],(int,float)):
                    b["o"]+=offset*.5
                b["c"]=[min(255,round(c*(1+offset*.55))) for c in b["c"]]
            if alt.get("step"):
                alt["step"]*=scale
            base[name+"_"+style]=alt
    return base


@dataclass
class Run:
    """A straight stretch along a wall: from ``start`` metres after its first corner, ``out`` metres in front of it."""

    face: int
    start: float
    length: float
    out: float = 0.0
    gap: float = 0.0    # distance to the neighbour opposite
    drop: float = 0.0   # how far the ground falls away


def number(rule: Any, values: Dict[str, float]) -> float:
    if not isinstance(rule, str):
        return float(rule)
    name, op, rest = re.fullmatch(r"([A-Za-z]+)(?:([-+*])([\d.]+))?", rule).groups()
    value = values[name]
    return value if not op else value * float(rest) if op == "*" else value + float(op + rest)


def build(name: str, run: Run) -> Node:
    """An item of the catalogue as a tree, sized for its run."""
    spec = catalogue()[name]
    values = {"L": run.length, "H": STOREY, "gap": run.gap, "drop": run.drop}

    def part(b: Dict[str, Any], width: float) -> Node:
        a, w, y, h, o, d = (number(b[k], values) for k in "awyhod")
        ax, ix, w = anchored(a, w, width)
        return Node("generic_element", "element", size=[w, h], anchor=[ax, "start"], inset=[ix, y], depth=o, thickness=d,
                    paint="item", palette={"item": list(b["c"])}, params={"family": "trim"})

    tall = max(number(b["y"], values) + number(b["h"], values) for b in spec["boxes"] + spec.get("posts", []))
    size = [run.length, tall]
    item = Node(f"around.{name}", "surroundings", size=size, min_size=[0.3, tall], stretch=["scale", "fixed"],
                children=[part(b, run.length) for b in spec["boxes"]], provenance=Provenance("generated", [], 0.0, "surroundings"),
                params={"face": run.face, "start": run.start, "out": run.out})
    if spec.get("posts"):
        step = min(spec["step"], run.length)
        post = Node("generic_surrounding", "surroundings", size=[step, tall], stretch=["repeat", "scale"],
                    min_size=[0.75 * step, 0.0], max_size=[1.4 * step, 99.0], children=[part(b, step) for b in spec["posts"]])
        item.children.append(Node("generic_surrounding", "surroundings", size=size, layout="row", children=[post],
                                  anchor=["stretch", "stretch"], stretch=["scale", "scale"]))
    return item


def front_wall(building: BuildingPrism, entrances: Sequence[Run], streets: Sequence[Any]) -> int:
    """The wall with most entrances, or the one nearest to a street, or the longest."""
    from shapely.geometry import LineString, Point
    if entrances:
        counts: Dict[int, int] = {}
        for e in entrances:
            counts[e.face] = counts.get(e.face, 0) + 1
        return max(counts, key=lambda k: counts[k])
    long = [f for f in building.facades if f.length > 0.5 * max(g.length for g in building.facades)]
    if streets:
        lines = [s if hasattr(s, "distance") else LineString(s) for s in streets]
        return min(long, key=lambda f: min(
            Point((f.p0[0] + f.p1[0]) / 2 + 2 * f.normal[0], (f.p0[1] + f.p1[1]) / 2 + 2 * f.normal[1]).distance(s) for s in lines)).index
    return max(long, key=lambda f: f.length).index


def point(facade: Any, x: float, out: float) -> Tuple[float, float]:
    t = x / facade.length
    return tuple(facade.p0[k] + (facade.p1[k] - facade.p0[k]) * t + facade.normal[k] * out for k in (0, 1))


def plot_sides(building: BuildingPrism, out: float) -> List[Run]:
    """The four sides of a box around the building, ``out`` metres away, each tied to a wall parallel to it."""
    main = max(building.facades, key=lambda f: f.length)
    along = np.array([(main.p1[k] - main.p0[k]) / main.length for k in (0, 1)])
    runs = []
    for direction in (along, -along, np.array([-along[1], along[0]]), np.array([along[1], -along[0]])):
        walls = [f for f in building.facades if f.length > 1 and (np.array(f.p1) - f.p0) @ direction / f.length > 0.9995]
        if not walls:
            continue
        wall = max(walls, key=lambda f: f.length)
        points = np.array(building.footprint_local, float)
        x, y = (points - wall.p0) @ direction, (points - wall.p0) @ np.array(wall.normal)
        runs.append(Run(wall.index, float(x.min()) - out, float(np.ptp(x)) + 2 * out, float(y.max()) + out))
    return runs


def entrances_of(tree: Node, building: BuildingPrism) -> Tuple[List[Run], List[Run]]:
    """Doors, and shop cells, at street level."""
    doors, shops = [], []
    lengths = {f.index: f.length for f in building.facades}
    for face in (f for v in tree.children for f in v.children if f.level == "face" and f.params.get("index") in lengths):
        index = face.params["index"]
        for p in resolve(face, lengths[index], building.height):
            if p.node.level != "cell" or p.y0 > 1.5:
                continue
            run = Run(index, p.x0, p.width)
            if p.node.type.startswith("door.") or any(c.params.get("family") == "door" for c in p.node.children):
                doors.append(run)
            elif p.node.type.startswith("shop.") or any(
                    str(c.params.get("modification", "")).startswith("10.7") for c in p.node.children):
                shops.append(run)
    return doors, shops


def surround(tree: Node, building: BuildingPrism, library: Library, building_class: Optional[str] = None, seed: int = 0,
             neighbours: Sequence[Any] = (), streets: Sequence[Any] = (), ground: Optional[Ground] = None,
             density: float = 1.0, section: str = "") -> Tuple[Node, List[Dict[str, Any]]]:
    """A copy of the tree with its surroundings. ``neighbours`` are footprints and ``streets`` lines, both in local metres."""
    from shapely.geometry import LineString, Polygon
    rng = random.Random(f"{seed}/around")
    faces = {f.index: f for f in building.facades}
    blocks = [Polygon(n).buffer(0) if not hasattr(n, "bounds") else n for n in neighbours]
    body = Polygon(building.footprint_local).buffer(0)
    doors, shops = entrances_of(tree, building)
    front = front_wall(building, doors, streets)
    facing = np.array(faces[front].normal)
    present = {name for n in tree.walk() for name in library.ancestors(n.type)}
    present |= {n.params["stands_for"] for n in tree.walk() if "stands_for" in n.params}
    if not doors:
        doors = [Run(front, faces[front].length / 2 - 1, 2.0)]
    items: List[Node] = []
    taken: List[Any] = []

    def outline(run: Run, depth: float) -> Any:
        f = faces[run.face]
        return Polygon([point(f, run.start + a * run.length, run.out + b * depth) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])

    def free(run: Run, depth: float, strict: bool) -> bool:
        area = outline(run, max(0.3, depth)).buffer(-0.05)
        return not any(b.intersects(area) for b in blocks) and body.intersection(area).area < 0.3 and (
            not strict or not any(t.intersects(area) for t in taken))

    def add(name: str, run: Run, strict: bool = True, check: bool = True) -> bool:
        spec = catalogue()[name]
        values = {"L": run.length, "H": STOREY, "gap": run.gap, "drop": run.drop}
        depth = max([number(b["o"], values) + number(b["d"], values) for b in spec["boxes"] + spec.get("posts", [])] or [0.3])
        if run.length < 0.5 or check and not free(run, depth, strict):
            return False
        items.append(build(name, run))
        if strict and depth > 0.3:
            taken.append(outline(run, depth))
        return True

    def chosen(at: str) -> List[str]:
        """Draw items for one kind of place; those that exclude each other share one draw."""
        names = [n for n, s in catalogue().items() if s.get("section","")==section and s["at"] == at and s.get("needs", "") in present | {""}]
        out, groups = [], {}
        for n in names:
            groups.setdefault(catalogue()[n].get("excl", n), []).append(n)
        for mine in groups.values():
            rates = [catalogue()[n]["rate"] * density for n in mine]
            if at == "boundary":
                rates = [r * FENCED.get(building_class, 0.2) for r in rates]
            if rng.random() < min(1.0, sum(rates)):
                out.append(rng.choices(mine, rates)[0])
        return sorted(out, key=lambda n: -catalogue()[n]["rate"])

    style = chosen("entrance")  # every entrance of a building gets the same kind of steps
    for door in doors[:8]:
        for name in style:
            length = catalogue()[name]["length"]
            add(name, Run(door.face, door.start + (door.length - length) / 2, length), strict=False)
    for shop in shops:
        for name in chosen("shop"):
            length = catalogue()[name]["length"]
            add(name, Run(shop.face, shop.start + max(0.0, (shop.length - length) / 2), min(length, shop.length)))
    if any(t.startswith(("volume.through_passage", "around.passages.through")) for t in present):
        for name in chosen("passage"):
            length = catalogue()[name]["length"]
            add(name, Run(front, faces[front].length * rng.uniform(0.3, 0.7) - length / 2, length), check=False)
    for f in building.facades:
        side = float(np.array(f.normal) @ facing)
        where = "street" if side > 0.7 else "back" if side < -0.7 else "side"
        for name in chosen("wall"):
            spec = catalogue()[name]
            if spec.get("side", where) == where and f.length > spec["length"] + 1:
                add(name, Run(f.index, rng.uniform(0.5, f.length - spec["length"] - 0.5), spec["length"]))
        gap = opposite(f, blocks)
        if f.length > 4 and 2 < gap < 14:
            for name in chosen("neighbour"):
                length = catalogue()[name]["length"]
                add(name, Run(f.index, (f.length - length) / 2, length, gap=gap), strict=False, check=False)
    for name in chosen("wall_all"):
        for f in (f for f in building.facades if f.length > 1.5):
            add(name, Run(f.index, 0.0, f.length), strict=False)
    for name in chosen("boundary") + chosen("boundary_all"):
        for run in plot_sides(building, catalogue()[name].get("out", 4.0)):
            f = faces[run.face]
            pieces = [run]
            if catalogue()[name]["at"] == "boundary" and float(np.array(f.normal) @ facing) > 0.9:
                door = min(doors, key=lambda d: 0 if d.face == run.face else 1)
                middle = door.start + door.length / 2 if door.face == run.face else run.start + run.length / 2
                for gate in chosen("gate"):
                    add(gate, Run(run.face, middle - 0.8, 1.6, run.out), strict=False)
                pieces = [Run(run.face, run.start, middle - 1.2 - run.start, run.out),
                          Run(run.face, middle + 1.2, run.start + run.length - middle - 1.2, run.out)]
            for piece in pieces:
                add(name, piece, strict=False)
    if ground is not None:
        for run in plot_sides(building, 5.0):
            f = faces[run.face]
            run.drop = float(np.median([-ground(*point(f, run.start + a * run.length, run.out)) for a in (0.2, 0.5, 0.8)]))
            if run.drop > 0.6:
                for name in chosen("slope"):
                    add(name, run, strict=False)
    for name in chosen("yard"):
        spec = catalogue()[name]
        sides = [f for f in building.facades if float(np.array(f.normal) @ facing) < 0.3 and f.length > 0.6 * spec["length"]]
        for f in rng.sample(sides, len(sides))[:3]:
            start = rng.uniform(0.0, max(0.0, f.length - spec["length"]))
            if add(name, Run(f.index, start, spec["length"], spec["out"])):
                break
    out = tree.copy()
    out.children = [c for c in out.children if c.level != "surroundings"]
    if items:
        out.children.append(Node("generic_surrounding", "surroundings", size=list(tree.size), children=items))
    return out, [{"id": i.type, "face": i.params["face"], "start": round(i.params["start"], 2), "length": round(i.size[0], 2)} for i in items]


def opposite(facade: Any, blocks: Sequence[Any]) -> float:
    """Distance from the middle of a wall straight ahead to the next building."""
    from shapely.geometry import LineString, Point
    start = Point(point(facade, facade.length / 2, 0.05))
    ray = LineString([start, point(facade, facade.length / 2, 40.0)])
    hits = [start.distance(b.intersection(ray)) for b in blocks if b.intersects(ray)]
    return min(hits, default=math.inf)


def render(node: Node, building: BuildingPrism, ground: Optional[Ground] = None) -> List[FacadeElementPlacement]:
    """Placements for the viewer. On uneven ground long parts are cut so that they step with the terrain."""
    out: List[FacadeElementPlacement] = []
    faces = {f.index: f for f in building.facades}
    for item in node.children:
        f, base = faces[item.params["face"]], item.params["out"]
        for p in resolve(item):
            if p.node.level != "element" or p.width < 1e-3 or p.height < 1e-3:
                continue
            x0, x1 = item.params["start"] + p.x0, item.params["start"] + p.x1
            cuts = max(1, math.ceil((x1 - x0) / 2.5)) if ground is not None else 1
            for k in range(cuts):
                a, b = x0 + (x1 - x0) * k / cuts, x0 + (x1 - x0) * (k + 1) / cuts
                level = ground(*point(f, (a + b) / 2, base + p.depth)) if ground is not None else 0.0
                out.append(FacadeElementPlacement(
                    id=f"{building.id}-around-{len(out)}", facade_index=f.index, model_id=item.type, category="Surroundings", family="trim",
                    u=(a + b) / 2 / f.length, v=((p.y0 + p.y1) / 2 + level) / building.height, width=b - a, height=p.height,
                    depth=p.node.thickness, surface_offset_m=base + p.depth, color_rgb=p.color, rectangular=True, source="inferred"))
    return out
