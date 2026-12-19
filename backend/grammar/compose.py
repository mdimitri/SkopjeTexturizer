"""City-wide building types: a short recipe per type, laid out on any footprint.

    tree = compose(preset("ottoman_bazaar_shop_row"), building)
    blocks = to_prisms(tree, building)          # ready for the viewer

Recipes are in ``data/80_city_presets.json``. A recipe may extend another one ("like that, except ...").
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from ..geometry import build_facades, ensure_ccw
from ..models import BuildingPrism
from .designs import STOREY, face as make_face, source
from .layout import LayoutError, resolve, slack
from .library import DATA_DIR
from .families import RecipeCatalogue, default_id
from .node import Node, Provenance
from .presets import squeeze
from .roofs import roof as make_roof

MERGED = ("colors", "front", "side", "back")


@lru_cache(maxsize=1)
def recipes() -> RecipeCatalogue:
    base = json.loads((DATA_DIR / "80_city_presets.json").read_text(encoding="utf-8"))["recipes"]
    return RecipeCatalogue(base)


def preset(name: str) -> Dict[str, Any]:
    """A recipe with everything it takes over from its parents filled in."""
    name = default_id(name)
    own, seen = recipes()[name], [name]
    while own.get("like"):
        parent = own["like"]
        if parent in seen:
            raise ValueError(f"{name} extends itself")
        seen.append(parent)
        above = recipes()[parent]
        own = {**above, **{k: v for k, v in own.items() if k != "like"},
               **{k: {**above[k], **own[k]} for k in MERGED if isinstance(above.get(k), dict) and isinstance(own.get(k), dict)},
               **({"like": above["like"]} if above.get("like") else {"like": None})}
    resolved = {k: v for k, v in own.items() if v is not None}
    service = resolved["number"] in (64, 71, 72, 73, 74, 76, 77)
    resolved.setdefault("back", {"pattern": "(blind_wall_strip ventilation_louvre_strip)*" if service else
        "(window.single stair_core_strip window.twin)*", "ground": "blind_service_wall" if service else "residential_entrance_windows"})
    resolved.setdefault("side", {"pattern": "(blind_wall_strip tall_narrow_window_strip)*"})
    return resolved


def blend(first: Dict[str, Any], second: Dict[str, Any], share: float) -> Dict[str, Any]:
    """Mix two recipes: numbers and colours in proportion, everything else from the larger share."""
    if isinstance(first, dict) and isinstance(second, dict):
        return {k: blend(first[k], second[k], share) if k in first and k in second else (first.get(k, second.get(k)))
                for k in {**first, **second} if (k in first and k in second) or (k in first) == (share < 0.5)}
    if isinstance(first, (int, float)) and isinstance(second, (int, float)) and not isinstance(first, bool):
        mixed = first + (second - first) * share
        return round(mixed) if isinstance(first, int) and isinstance(second, int) else mixed
    if isinstance(first, list) and isinstance(second, list) and len(first) == len(second) and all(
            isinstance(x, (int, float)) for x in first + second):
        return [blend(a, b, share) for a, b in zip(first, second)]
    return first if share < 0.5 else second


def outline(plan: str, width: float, depth: float) -> List[List[float]]:
    """Typical footprints for showing a type on its own."""
    w, d = width / 2, depth / 2
    from .ensembles import special_plan
    custom=special_plan(plan)
    if custom:return [[w*x,d*y] for x,y in custom]
    if plan == "curve":
        radius = max(width * .9, depth + width * .15)
        half = width / (2 * radius)
        angles = np.linspace(-half, half, 9)
        outer = [[radius * math.sin(a), radius * math.cos(a) - radius] for a in angles]
        inner = [[(radius - depth) * math.sin(a), (radius - depth) * math.cos(a) - radius] for a in angles]
        return ensure_ccw(outer + inner[::-1])
    if plan in ("octagon", "round"):
        n = 8 if plan == "octagon" else 20
        return [[w * math.cos(2 * math.pi * (k + 0.5) / n), d * math.sin(2 * math.pi * (k + 0.5) / n)] for k in range(n)]
    if plan == "y":
        d = min(d, w*1.25)
        points = []
        for k in range(3):
            a = math.pi / 2 + 2 * math.pi * k / 3
            along, across = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
            points += [list(along * w - across * d / 2), list(along * w + across * d / 2),
                       list((np.array([math.cos(a + math.pi / 3), math.sin(a + math.pi / 3)])) * d / math.sqrt(3))]
        return ensure_ccw([[float(x), float(y)] for x, y in points])
    if plan == "cross":
        a, b = w * 0.45, d * 0.45
        return ensure_ccw([[-a, -d], [a, -d], [a, -b], [w, -b], [w, b], [a, b], [a, d], [-a, d], [-a, b], [-w, b], [-w, -b], [-a, -b]])
    if plan == "kink":
        return ensure_ccw([[-w, -d], [0, -d - width * 0.1], [w, -d], [w, d], [0, d - width * 0.1], [-w, d]])
    if plan == "sawtooth":
        teeth, step = max(2, round(width / 6)), depth * 0.22
        front = []
        for k in range(teeth):
            x = -w + width * k / teeth
            front += [[x, -d], [x + width / teeth, -d - step]]
        return ensure_ccw(front + [[w, d], [-w, d]])
    if plan == "rounded":
        radius = min(4.,w,d)
        turn = [[w - radius + radius * math.cos(a), -d + radius + radius * math.sin(a)] for a in np.linspace(-math.pi / 2, 0, 6)]
        return ensure_ccw([[-w, -d], *turn, [w, d], [-w, d]])
    return [[-w, -d], [w, -d], [w, d], [-w, d]]


def stand(outline_local: Sequence[Sequence[float]], height: float, levels: int, name: str = "demo") -> BuildingPrism:
    """A bare building on a given footprint."""
    ring = ensure_ccw([[float(x), float(y)] for x, y in outline_local])
    center = np.mean(ring, axis=0)
    return BuildingPrism(id=name, osm_id=name, name=name, footprint_latlon=[[0.0, 0.0] for _ in ring], footprint_local=ring,
                         osm_footprint_local=ring, centroid_local=[float(v) for v in center], centroid_latlon=[0.0, 0.0],
                         height=height, osm_height=height, levels=levels, facades=build_facades(ring, minimum_length=.001))


def demo(spec: Dict[str, Any], name: str = "demo") -> BuildingPrism:
    levels = round(sum(spec["levels"]) / 2)
    return stand(outline(spec.get("plan", "bar"), *spec["size"]), levels * spec.get("storey", STOREY), levels, name)


def wall(spec: Dict[str, Any], facade: Any, front: np.ndarray, floors: int, storey: float, height: float) -> Node:
    """The right design for one wall, by the way it faces."""
    side = float(np.array(facade.normal) @ front)
    role = "front" if side > 0.6 else "back" if side < -0.6 else "side"
    design = spec.get(role) or spec["front"]
    if role == "side" and spec.get("left") and np.dot(facade.normal, [-front[1],front[0]]) < 0:
        design = spec["left"]
    if facade.length < 2.4:
        design = {"pattern": design.get("narrow", "tall_narrow_window_strip" if facade.length >= 1.45 else "blind_wall_strip"), "crown": design.get("crown", "none")}
    node = make_face(design, facade.length, floors, storey)
    inner = node if node.layout != "layers" else node.children[0]
    try:
        resolve(inner, facade.length, height)
    except LayoutError:
        squeeze(inner)
        for part in inner.walk():
            if part.level in ("row", "strip"):
                part.min_size, part.max_size = [0.0, 0.0], None
    if node.layout == "layers":
        for extra in node.children[1:]:
            extra.inset[1] += height - node.size[1]  # trimmings follow the real top edge
    if spec.get("number", 0) >= 97:
        # Never crush an entrance, stair shaft or pier to fit a short return.
        from .library import load_library
        lib = load_library()
        for i, band in enumerate(inner.children):
            try:
                parts = resolve(band, facade.length, band.size[1])
                valid = all(all(lo-.004 <= val <= hi+.004 for attr,val in (("width",p.width),("height",p.height))
                    for lo,hi in [lib.spec(p.node.type).get("constraints",{}).get(attr,(0,math.inf))]) for p in parts)
            except LayoutError:
                valid = False
            if not valid:
                from .designs import band as compact
                ground = band.type.startswith("row.ground.")
                count = 1 if ground else max(1, round(band.size[1]/storey))
                new = compact("(window.single)*" if facade.length >= 2.4 else "blind_wall_strip",count,band.size[1]/count,{})
                new.size[0] = facade.length
                new.stretch[1] = band.stretch[1]
                inner.children[i] = new
    fill(inner, facade.length)
    node.size = [facade.length, height]
    node.params = {"index": facade.index, "role": role}
    return node


def fill(face: Node, width: float) -> None:
    """Plain wall on both ends where the strips may not grow wide enough; windows keep a believable size."""
    for band in (n for n in face.walk() if n.level == "row" and n.layout == "row" and n.size[0] == width):
        rest = slack(band, width)
        if rest > 0.02:
            floors = band.children[0]
            paint = next((c.paint for c in floors.walk() if c.level == "cell" and str(c.paint).startswith("wall")), "wall")
            ends = [Node("generic_strip", "strip", size=[rest / 2, band.size[1]], min_size=[0.0, 0.0], layout="column",
                         stretch=["scale", "scale"], provenance=Provenance("generated"),
                         children=[Node("generic_wall", "cell", size=[rest / 2, band.size[1]], min_size=[0.0, 0.0],
                                        stretch=["scale", "scale"], paint=paint)]) for _ in range(2)]
            band.children = [ends[0], *band.children, ends[1]]


def count_levels(rule: Any, levels: int) -> int:
    if isinstance(rule, str):
        value = levels * float(rule[1:]) if rule[0] == "*" else levels + int(rule)
    else:
        value = rule if rule is not None else levels
    return max(1, round(value))


def compose(spec: Dict[str, Any], building: BuildingPrism, levels: Optional[int] = None, front: Optional[Sequence[float]] = None, *, mass_only: bool = False) -> Node:
    """Lay a recipe out on a building. ``front`` is the direction of the street side; default: the longest wall."""
    from shapely.geometry import Polygon
    main = max(building.facades, key=lambda f: f.length)
    if front is None:  # square to the long side of the whole footprint, so a curved front stays one front
        box = np.array(Polygon(building.footprint_local).minimum_rotated_rectangle.exterior.coords)[:3]
        long = max(np.diff(box, axis=0), key=lambda e: float(np.hypot(*e)))
        front = np.array([-long[1], long[0]]) * (1 if np.array([-long[1], long[0]]) @ np.array(main.normal) >= 0 else -1)
    ahead = np.array(front, float)
    ahead /= np.hypot(*ahead)
    along = np.array([-ahead[1], ahead[0]])
    levels = int(levels or building.levels or round(building.height / spec.get("storey", STOREY)))
    palette = {**source()["palette"], **spec.get("colors", {})}
    root = Node("generic_building", "building", size=[main.length, building.height], palette=palette,
                params={"levels": levels, "preset": spec.get("id")}, provenance=Provenance("generated"))
    points = np.array(building.footprint_local, float)
    us, vs = points @ along, -(points @ ahead)
    origin = along * us.min() - ahead * vs.min()
    width, depth = float(np.ptp(us)), float(np.ptp(vs))
    body = Polygon(points).buffer(0)
    volumes = spec.get("volumes") or [{}]
    for number, volume in enumerate(volumes):
        mine = {**spec, **volume}
        floors = count_levels(volume.get("levels"), levels)
        storey = mine.get("storey", STOREY)
        ring, facades = None, building.facades
        pieces: List[Any] = [None]
        if volume.get("box"):
            u0, u1, v0, v1 = volume["box"]
            # Values above 1 are metres from the near end, below 0 metres from the far end.
            u0, u1 = (span(x, width) for x in (u0, u1))
            v0, v1 = (span(x, depth) for x in (v0, v1))
            cut = body.intersection(Polygon([origin + along * u - ahead * v for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]))
            pieces = [g for g in getattr(cut, "geoms", [cut]) if g.geom_type == "Polygon" and g.area > 3]
        for piece in pieces:
            if piece is not None:
                ring = ensure_ccw([[float(x), float(y)] for x, y in piece.exterior.coords[:-1]])
                facades = build_facades(ring, minimum_length=.001)
            elif len(volumes) > 1:
                ring = [list(p) for p in building.footprint_local]
            height = max(sum_height(mine, floors, storey), 2.2) if len(volumes) > 1 or not building.height else building.height
            if floors>1:
                height = max(height, *(sum_height(dict(mine,front=mine.get(role) or mine["front"]),floors,storey)
                                       for role in ("front","side","back")))
            node = Node(volume.get("type", "volume.core"), "volume", size=[width, height], provenance=Provenance("generated"))
            if ring is not None:
                node.params = {"outline": ring, "height": height, "levels": floors, "name": f"{building.id}#{len(root.children) + 1}"}
            if ring is None:
                root.params["height"]=height
            if not mass_only:
                node.children = [wall(mine, f, ahead, floors, storey, height) for f in facades]
            for name in [mine["roof"]] if isinstance(mine.get("roof"), str) else (mine.get("roof") or []):
                node.children.append(make_roof(f"roof.{name}"))
            root.children.append(node)
    return root


def span(value: float, total: float) -> float:
    return total + value if value < 0 else value * total if value <= 1 else min(total, value)


def sum_height(spec: Dict[str, Any], floors: int, storey: float) -> float:
    front = spec["front"]
    ground = source()["rows"][f"row.ground.{front['ground']}"]["height"] if front.get("ground") and floors > 1 else storey
    return ground + (floors - 1) * storey
