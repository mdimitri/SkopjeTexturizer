"""Changes made after a building was built: enclosed balconies, new windows, AC units, shops, extra floors, wear.

    changed, records = modify(tree, building, library, era="late_socialist", seed=7)

The original tree is never edited. ``changed`` is a copy in which every repeated cell became its own part, so one
flat can differ from the next, and each addition hangs inside the cell it belongs to and moves with it.
Cells that a camera saw are left alone, because what is there was already fitted from the photo.
The catalogue is ``data/60_modifications.json``.
"""
from __future__ import annotations

import json
from contextvars import ContextVar
import random
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from ..models import BuildingPrism
from .convert import PLAIN, anchored
from .layout import Placed, resolve
from .library import DATA_DIR, Context, Library
from .node import Node, Provenance
from .operations import expanded

Box = Tuple[float, float, float, float]
CLUSTERING = ("random", "floor", "module", "neighbours")


_treatment = ContextVar("treatment", default="baseline")


@lru_cache(maxsize=4)
def edition(name):
    """Compile finishes without multiplying the probability of a given modification."""
    from .craft import TREATMENTS
    data = json.loads((DATA_DIR / "60_modifications.json").read_text(encoding="utf-8"))
    from copy import deepcopy
    from .assemblies import extras
    data["modifications"].update(deepcopy(extras()))
    if name=="baseline":
        return data
    scale,tint=TREATMENTS[name]
    def colour(c):
        return [min(255,round(channel*tint)) for channel in c] if isinstance(c,list) else c
    for rule in data["modifications"].values():
        for part in rule.get("parts",[]):
            part["thick"] *= scale
            part["out"] *= scale
            part["color"] = colour(part["color"])
        for slot,colours in rule.get("paint",{}).items():
            rule["paint"][slot]=[colour(c) for c in colours]
        if "box" in rule:
            box=rule["box"]
            box["color"]=colour(box["color"])
            box["size"][1]*=scale**.5
        if "grow" in rule:
            rule["grow"]=[1+(v-1)*scale for v in rule["grow"]]
        if "push" in rule:
            rule["push"]*=scale
        if "panes" in rule:
            rule["panes"]=[max(2,round(v*scale)) for v in rule["panes"]]
        rule["rate"]=min(1,rule["rate"]*scale)
    return data


def catalogue():
    return edition(_treatment.get())


def modify_with_finish(treatment,*args,**kwargs):
    token = _treatment.set(treatment)
    try:
        tree,entries=modify(*args,**kwargs)
        for record in entries:
            record["treatment"]=treatment
        return tree,entries
    finally:
        _treatment.reset(token)


def unroll(node: Node, width: float, height: float) -> Node:
    """The same design with every repeated part written out at its laid-out size."""
    out = node.copy()
    out.size = [width, height]
    if node.level in ("cell", "element"):
        return out
    if node.layout == "layers":
        for k, child in enumerate(out.children):
            if child.level != "element" and child.anchor == ["stretch", "stretch"] and child.inset == [0.0, 0.0]:
                out.children[k] = unroll(child, width, height)
        return out
    across = node.layout == "row"
    out.children = [unroll(c, c.size[0] if across else width, height if across else c.size[1])
                    for c in expanded(node, width if across else height)]
    for child in out.children:
        child.min_size, child.max_size = [0.0, 0.0], None  # already laid out, so nothing may refuse its own size
        child.stretch = ["scale", "scale"]
    return out


@dataclass
class Spot:
    """One cell of the unrolled building, with who lives there."""

    cell: Node
    face: Node
    place: Placed
    index: int                # wall number
    floor: int
    strip: int
    kinds: Set[str]
    window: Optional[Box]     # in metres from the cell's lower-left corner
    module: Tuple[int, int] = (0, 0)
    flat: Tuple[int, ...] = ()
    applied: Set[str] = field(default_factory=set)

    @property
    def observed(self) -> bool:
        return self.cell.provenance.source == "observed" or any(
            c.provenance.source == "observed" for c in self.cell.children)


def is_opening(node: Node, family: str) -> bool:
    return node.params.get("family") == family


def survey(volume: Node, lengths: Dict[int, float], height: float, levels: int) -> List[Spot]:
    """Find the cells of a volume and group them into flats and stair modules."""
    spots: List[Spot] = []
    for face in (f for f in volume.children if f.level == "face"):
        index = face.params["index"]
        cells = [p for p in resolve(face, lengths[index], height) if p.node.level == "cell"]
        columns = sorted({round(p.x0, 2) for p in cells})
        for p in cells:
            cell = p.node
            local = {id(q.node): q for q in resolve(cell, p.width, p.height)[1:]}
            openings = [local[id(c)] for c in cell.children if is_opening(c, "window") and id(c) in local]
            widest = max(openings, key=lambda q: q.width * q.height, default=None)
            floor = min(levels - 1, int((p.y0 + 0.3 * min(3.0, p.height)) / (height / levels)))
            kinds = {"wall"} if p.width > 0.8 and p.height > 1.5 else set()
            if widest is not None:
                kinds |= {"window", "opening"}
            if cell.type.startswith("balcony") or any(is_opening(c, "projection") for c in cell.children):
                kinds |= {"balcony", "opening"}
            if cell.type.startswith("door") or any(is_opening(c, "door") for c in cell.children):
                kinds |= {"entrance"}
            if floor == 0 and p.width > 1.8:
                kinds |= {"ground"}
            if floor == levels - 1:
                kinds |= {"top"}
            spots.append(Spot(cell, face, p, index, floor, columns.index(round(p.x0, 2)), kinds,
                              (widest.x0, widest.y0, widest.x1, widest.y1) if widest else None))
    by_strip: Dict[Tuple[int, int], List[Spot]] = defaultdict(list)
    for s in spots:
        by_strip[s.index, s.strip].append(s)
    for column in by_strip.values():
        wide = column[0].place.width
        if wide > 2.5 and not any(s.kinds & {"opening", "entrance"} for s in column):
            for s in column:
                s.kinds |= {"blind"} | ({"side"} if s.floor == 0 else set())
        elif wide < 3.2 and all(s.window and s.window[2] - s.window[0] < 1.3 and "balcony" not in s.kinds for s in column):
            for s in column:
                s.kinds |= {"stair"}
    name_flats(spots, lengths)
    return spots


def name_flats(spots: Sequence[Spot], lengths: Dict[int, float]) -> None:
    """Two neighbouring openings on a floor make a flat, two flats and a stair a module. A flat may turn a corner."""
    order = sorted(lengths)
    for index in order:
        strips = sorted({(s.strip, s.place.x0) for s in spots if s.index == index})
        living, module, number = 0, 0, {}
        for strip, _ in strips:
            mine = [s for s in spots if s.index == index and s.strip == strip]
            stair = any("stair" in s.kinds for s in mine)
            if living >= 4 or stair and living >= 2:
                module, living = module + 1, 0
            number[strip] = (module, living // 2)
            living += any("opening" in s.kinds for s in mine) and not stair
        for s in (s for s in spots if s.index == index):
            module, pair = number[s.strip]
            s.module, s.flat = (index, module), (index, module, pair, s.floor)
    for here, after in zip(order, order[1:] + order[:1]):
        ends = {s.floor: s for s in spots if s.index == here and "opening" in s.kinds and lengths[here] - s.place.x1 < 4}
        for s in [s for s in spots if s.index == after and "opening" in s.kinds and s.place.x0 < 4]:
            if s.floor in ends and here != after:
                old = s.flat
                for t in spots:
                    if t.flat == old:
                        t.flat = ends[s.floor].flat


def measure(rule: Any, whole: float, window: float) -> float:
    """A size rule in metres: a number, '60%' of the cell, 'window', 'window+.1' or 'window*.4'."""
    if not isinstance(rule, str):
        return float(rule)
    if rule.endswith("%"):
        return whole * float(rule[:-1]) / 100
    rest = rule[len("window"):]
    return window * float(rest[1:]) if rest.startswith("*") else window + float(rest or 0)


def pick(options: Sequence[Any], rng: random.Random) -> Any:
    return options[rng.randrange(len(options))]


def note(node: Node, name: str) -> Node:
    node.provenance = Provenance("generated", [], 0.0, name)
    node.params["modification"] = name
    return node


def hang(part: Dict[str, Any], name: str, box: Tuple[float, float], window: Optional[Box], wall: Any, style: Dict[str, Any],
         rng: random.Random) -> Optional[Node]:
    """A catalogue part as an element inside a cell (or a whole wall) of ``box`` metres."""
    if "uv" in part:
        x,y,w,h=part["uv"]
        part={**part,"size":[w*box[0],h*box[1]],"x":["start",x*box[0]],"y":["start",y*box[1]]}
    uses_window = any("window" in str(v) for v in (*part["size"], part["x"][0], part["y"][0]))
    if uses_window and window is None:
        return None
    x0, y0, x1, y1 = window or (0.0, 0.0, 0.0, 0.0)
    w = measure(part["size"][0], box[0], x1 - x0) * style.get("share", 1.0)
    h = measure(part["size"][1], box[1], y1 - y0)
    if min(w, h) <= 0.005:
        return None

    def position(rule: Sequence[Any], size: float, total: float, low: float, high: float) -> float:
        anchor, shift = rule
        if uses_window and anchor == "center":
            return (low + high - size) / 2 + shift * (high - low if abs(shift) < 1 else 1)
        return {"start": shift, "center": (total - size) / 2 + shift, "end": total - size - shift, "window": low + shift,
                "window_right": high + shift, "window_top": high + shift}[anchor]

    x, y = position(part["x"], w, box[0], x0, x1), position(part["y"], h, box[1], y0, y1)
    color = part["color"]
    if isinstance(color, str):
        color = {"wall": lambda: wall, "enclosure": lambda: style.get("enclosure", [236, 236, 232]),
                 "any": lambda: pick(catalogue()["any_colours"], rng), "awning": lambda: pick(catalogue()["awning_colours"], rng)}[color]()
    (ax, ix, w), (ay, iy, h) = anchored(x, w, box[0]), anchored(y, h, box[1])
    return note(Node(part["type"], "element", size=[w, h], anchor=[ax, ay], inset=[ix, iy], depth=part["out"] + style.get("push", 0.0),
                     thickness=part["thick"], paint="trim", palette={"trim": list(color)}, params={"family": "trim", **({"stands_for": part["as"]} if "as" in part else {})}), name)


class Changes:
    """Puts catalogue entries onto the surveyed spots and keeps the list of what was done."""

    def __init__(self, library: Library, context: Context, present: Set[str], observed: bool):
        self.library, self.context, self.present, self.observed = library, context, present, observed
        self.records: List[Dict[str, Any]] = []
        self.overlays: Dict[int, List[Node]] = defaultdict(list)   # wall -> parts that cross many cells

    def possible(self, name: str, spot: Spot) -> bool:
        rule = catalogue()["modifications"][name]
        if rule["on"] not in spot.kinds or spot.floor > rule.get("max_floor", 10 ** 6) or name in spot.applied:
            return False
        if rule.get("era") and self.context.era and self.context.era not in rule["era"]:
            return False
        if rule.get("requires") and rule["requires"] not in self.present:
            return False
        if spot.observed and not self.observed:
            return False
        return not any(clash(name, other) for other in spot.applied)

    def put(self, name: str, spots: Sequence[Spot], rng: random.Random, style: Optional[Dict[str, Any]] = None) -> List[Spot]:
        """Apply one entry to the spots it fits; returns where it went."""
        rule = catalogue()["modifications"][name]
        style = {**(style or {}), **{k: rule[k] for k in ("push", "share") if k in rule}}
        good = [s for s in spots if self.possible(name, s)]
        if not good:
            return []
        paint = {slot: pick(colors, rng) for slot, colors in rule.get("paint", {}).items()}
        if rule["scope"] in ("face", "strip") and rule.get("parts") and rule["on"] != "window":
            self.cover(name, rule, good, rng)
        else:
            whole = paint or rule["scope"] in ("building", "face") or "max_floor" in rule or rule.get("choice")
            good = good if whole else [pick(good, rng)]
            for s in good:
                self.change(name, rule, s, paint, style, rng)
        for s in good:
            s.applied.add(name)
        self.records.append({"id": name, "seen": False, "cells": [[s.index, s.strip, s.floor] for s in good],
                             "flat": list(good[0].flat), **({"paint": paint} if paint else {})})
        return good

    def change(self, name: str, rule: Dict[str, Any], s: Spot, paint: Dict[str, Any], style: Dict[str, Any], rng: random.Random) -> None:
        wall = s.place.color or PLAIN
        if rule.get("remove"):
            s.cell.children = [c for c in s.cell.children if c.params.get("family") not in rule["remove"]]
        for slot, color in paint.items():
            if slot == "wall":
                s.cell.palette, s.cell.paint = {**s.cell.palette, "wall": color}, s.cell.paint or "wall"
                s.cell.depth += rule.get("push", 0.0)
            for child in s.cell.children:
                wanted = child.paint == slot or slot == "rail" and child.params.get("family") == "projection"
                if slot != "wall" and wanted and "modification" not in child.params:
                    old = child.palette.get(child.paint)
                    if slot == "rail" and isinstance(old, list):  # rust streaks, not a new coat of paint
                        color = [round(0.65 * a + 0.35 * b) for a, b in zip(old, color)]
                    child.palette = {**child.palette, child.paint: color}
        if rule.get("grow"):
            for child in (c for c in s.cell.children if c.params.get("family") == "window" or c.paint in ("frame", "glass")):
                child.size = [min(child.size[k] * rule["grow"][k], 0.94 * (s.place.width, s.place.height)[k]) for k in (0, 1)]
        if rule.get("panes") and s.window:
            x0, y0, x1, y1 = s.window
            s.cell.children = [c for c in s.cell.children if c.type != "element.window_parts.mullion"]
            count = pick(rule["panes"], rng)
            for k in range(1, count):
                bar = {"type": "element.window_parts.mullion", "size": [0.07, y1 - y0], "x": ["start", x0 + (x1 - x0) * k / count - 0.035],
                       "y": ["start", y0], "out": 0.08, "thick": 0.05, "color": [232, 232, 228]}
                s.cell.children.append(hang(bar, name, (s.place.width, s.place.height), None, wall, {}, rng))
        for part in rule.get("parts", []):
            if s.floor <= part.get("max_floor", 10 ** 6):
                node = hang(part, name, (s.place.width, s.place.height), s.window, wall, style, rng)
                if node is not None:
                    node.depth -= min(0.0, s.cell.depth) if style.get("flush") else 0.0
                    s.cell.children.append(node)

    def cover(self, name: str, rule: Dict[str, Any], spots: Sequence[Spot], rng: random.Random) -> None:
        """Parts that run over several cells, such as a pipe, a banner or a lift shaft."""
        x0, x1 = min(s.place.x0 for s in spots), max(s.place.x1 for s in spots)
        y0, y1 = min(s.place.y0 for s in spots), max(s.place.y1 for s in spots)
        for part in rule["parts"]:
            node = hang(part, name, (x1 - x0, y1 - y0), None, spots[0].place.color or PLAIN, {}, rng)
            if node is not None:
                p = resolve(Node("generic_cell", "cell", size=[x1 - x0, y1 - y0], children=[node]))[1]
                node.anchor, node.inset, node.size = ["start", "start"], [x0 + p.x0, y0 + p.y0], [p.width, p.height]
                node.depth += max(0.0, max(s.place.depth for s in spots))
                self.overlays[spots[0].index].append(node)

    def finish(self, volume: Node) -> None:
        for k, face in enumerate(volume.children):
            extra = self.overlays.get(face.params.get("index")) if face.level == "face" else None
            if extra:
                inner = face
                inner.anchor, inner.inset, inner.stretch = ["stretch", "stretch"], [0.0, 0.0], ["scale", "scale"]
                volume.children[k] = Node("generic_face", "face", size=list(face.size), params=dict(face.params),
                                          children=[inner, *extra], provenance=face.provenance)


def clash(a: str, b: str) -> bool:
    entries = catalogue()["modifications"]

    def lists(rule: Dict[str, Any], name: str) -> bool:
        return any(name.startswith(x[:-1]) if x.endswith("*") else name == x for x in rule.get("excludes", []))

    one, other = entries[a].get("one_of"), entries[b].get("one_of")
    return a != b and (lists(entries[a], b) or lists(entries[b], a) or bool(one) and one == other)


def roof_boxes(name: str, rule: Dict[str, Any], building: BuildingPrism, rng: random.Random) -> List[Node]:
    """Boxes on the roof, kept inside the footprint."""
    from shapely.geometry import Polygon, box as rectangle
    main = max(building.facades, key=lambda f: f.length)
    ax = [(main.p1[k] - main.p0[k]) / main.length for k in (0, 1)]
    flat = [(p[0] * ax[0] + p[1] * ax[1], -p[0] * ax[1] + p[1] * ax[0]) for p in building.footprint_local]
    body = Polygon(flat).buffer(0)
    u0, v0, u1, v1 = body.bounds
    spec = rule["box"]
    width, height, deep = (measure(r, (u1 - u0, 3.0, v1 - v0)[k], 0.0) for k, r in enumerate(spec["size"]))
    whole = any(isinstance(r, str) for r in spec["size"])
    out: List[Node] = []
    for _ in range(rng.randint(1, spec.get("count", 1))):
        for attempt in range(30):
            shrink = 1.0 if attempt < 15 or not whole else 0.6
            w, d = width * shrink, deep * shrink
            low_u, high_u, low_v, high_v = u0 + w / 2, u1 - w / 2, v0 + d / 2, v1 - d / 2
            u = rng.uniform(low_u, high_u) if high_u > low_u else (u0 + u1) / 2
            v = rng.uniform(low_v, high_v) if high_v > low_v else (v0 + v1) / 2
            if body.buffer(0.6).contains(rectangle(u - w / 2, v - d / 2, u + w / 2, v + d / 2)):
                break
        else:
            continue
        place = {"u": (u - u0) / (u1 - u0), "v": (v - v0) / (v1 - v0), "face": main.index, "family": "trim"}

        def block(bw: float, bh: float, bd: float, lift: float, color: Any, du: float = 0.0, dv: float = 0.0) -> None:
            spot = {**place, "u": place["u"] + du / (u1 - u0), "v": place["v"] + dv / (v1 - v0)}
            out.append(note(Node("generic_element", "element", size=[bw, bh], depth=lift, thickness=bd, paint="trim",
                                 palette={"trim": list(color)}, params=spot), name))

        steps = spec.get("steps", 1)
        if spec.get("frame"):
            block(w, 0.12, d, height - 0.12, spec["color"])
            for a in (-1, 1):
                for b in (-1, 1):
                    block(0.12, height - 0.12, 0.12, 0.0, spec["color"], a * (w / 2 - 0.1), b * (d / 2 - 0.1))
        else:
            for k in range(steps):
                part = 1 - 0.8 * k / steps
                block(w * (part if steps < 3 else 1), height / steps, d * part, k * height / steps,
                      [round(c * (1 - 0.05 * k)) for c in spec["color"]])
        if spec.get("windows"):
            block(w * 0.8, 1.2, d + 0.06, 0.9, (92, 110, 118))
            block(w + 0.06, 1.2, d * 0.7, 0.9, (92, 110, 118))
        if spec.get("rebar"):
            for k in range(5):
                block(0.04, 0.9, 0.04, height, (120, 84, 60), w * (k / 4 - 0.5) * 0.9, d * 0.45)
    return out


def modify(tree: Node, building: BuildingPrism, library: Library, era: Optional[str] = None, building_class: Optional[str] = None,
           intensity: Optional[float] = None, seed: int = 0, clustering: str = "neighbours", coherence: float = 0.2,
           over_observed: bool = False, only: Optional[Sequence[Dict[str, Any]]] = None, roof_reserved: bool = False, kit="", profile="slim", interval=1) -> Tuple[Node, List[Dict[str, Any]]]:
    """A changed copy of the building and the list of changes.

    ``intensity`` runs from 0 (as built) to 4 (heavily altered); without it the era decides. ``coherence`` is the
    chance that an owner copies the building's common style. ``only`` places exactly the given entries instead
    ({"id", "cells": [[wall, strip, floor], ...]}).
    """
    if clustering not in CLUSTERING:
        raise ValueError(f"Unknown clustering {clustering!r}")
    data = catalogue()
    level = data["intensity_by_era"].get(era, 2) if intensity is None else intensity
    if not 0 <= level <= 4:
        raise ValueError("intensity runs from 0 to 4")
    low = int(level)
    steps = data["intensity"]
    strength = steps[str(low)] + (steps[str(min(4, low + 1))] - steps[str(low)]) * (level - low)
    out, records = tree.copy(), []
    if strength == 0 and only is None and not kit:
        return out, records
    present = {name for n in tree.walk() for name in library.ancestors(n.type)}
    faces = {f.index: f for f in building.facades}
    for number, volume in enumerate(v for v in out.children if v.level == "volume"):
        here = building
        if "outline" in volume.params:
            from ..geometry import build_facades
            walls = build_facades(volume.params["outline"], minimum_length=.001)
            here = building.model_copy(update={"footprint_local": volume.params["outline"], "facades": walls})
            faces = {f.index: f for f in walls}
        height = volume.params.get("height") or tree.params.get("height") or building.height
        levels = max(1, int(volume.params.get("levels") or tree.params.get("levels") or round(height / 3)))
        lengths = {f.params["index"]: faces[f.params["index"]].length for f in volume.children if f.level == "face"}
        volume.children = [unroll(f, lengths[f.params["index"]], height) if f.level == "face" else f for f in volume.children]
        spots = survey(volume, lengths, height, levels)
        changes = Changes(library, Context(era, building_class), present, over_observed)
        if only is not None:
            for k, wish in enumerate(only):
                cells = {tuple(c) for c in wish["cells"]}
                mine = [s for s in spots if (s.index, s.strip, s.floor) in cells]
                changes.put(wish["id"], mine, random.Random(f"{seed}/{k}"))
        else:
            sample(changes, spots, strength, seed * 1000 + number, clustering, coherence)
            roof = random.Random(f"{seed}/{number}/roof")
            for name, rule in data["modifications"].items():
                if not roof_reserved and rule["on"] == "roof" and roof.random() < rule["rate"] * strength and (not rule.get("era") or era in rule["era"]):
                    heavy = [r for r in changes.records if r.get("roof") and isinstance(catalogue()["modifications"][r["id"]]["box"]["size"][0], str)]
                    occupied = any(n.level == "roof" or n.level == "element" and "modification" not in n.params for n in volume.children)
                    if (heavy or occupied) and isinstance(rule["box"]["size"][0], str):
                        continue  # one added storey is enough, and it needs a flat, empty roof
                    boxes = roof_boxes(name, rule, here, roof)
                    if boxes:
                        volume.children += boxes
                        changes.records.append({"id": name, "seen": False, "cells": [], "roof": True})
        if kit:
            from .assemblies import mount
            cells=[s.cell for s in spots if not s.applied]
            for spot in spots:
                spot.cell.params["hosts"]=sorted(spot.kinds)
            count=mount(volume,kit,profile,interval,allowed={id(c) for c in cells})
            if count:changes.records.append({"id":"mount_"+kit,"cells":[],"count":count})
        changes.finish(volume)
        records += [{**r, "volume": number} for r in changes.records]
    out.params["modifications"] = records
    return out, records


def sample(changes: Changes, spots: Sequence[Spot], strength: float, seed: int, clustering: str, coherence: float) -> None:
    """Let every owner, stair module and shop decide for itself."""
    data = catalogue()
    entries = {n:r for n,r in data["modifications"].items() if not r.get("kit")}
    fixtures=defaultdict(list)
    for n,r in data["modifications"].items():
        if r.get("kit"):fixtures[r["on"]].append(n)
    common = random.Random(f"{seed}/style")
    choices: Dict[str, List[str]] = defaultdict(list)
    for name, rule in entries.items():
        if rule.get("choice"):
            choices[rule["choice"]].append(name)

    def choose(slot: str, rng: random.Random) -> str:
        return rng.choices(choices[slot], [entries[n]["rate"] for n in choices[slot]])[0]

    house_style = {slot: choose(slot, common) for slot in choices}

    def keen(flat: Tuple[int, ...]) -> float:
        """How likely this owner is to change things, compared with the average."""
        if clustering == "random":
            return 1.0
        key = flat[3] if clustering == "floor" else flat[:2]
        if clustering == "neighbours":  # enthusiasm fades slowly from floor to floor
            floor, part = divmod(flat[3], 3)
            a, b = (random.Random(f"{seed}/{flat[:2]}/{floor + k}").uniform(0.3, 1.7) for k in (0, 1))
            return a + (b - a) * part / 3
        return random.Random(f"{seed}/{key}").uniform(0.3, 1.7)

    flats: Dict[Tuple[int, ...], List[Spot]] = defaultdict(list)
    for s in spots:
        flats[s.flat].append(s)
    for flat, mine in sorted(flats.items()):
        rng, will = random.Random(f"{seed}/{flat}"), min(1.6, strength * keen(flat))
        open_balconies = [s for s in mine if "balcony" in s.kinds and s.cell.type not in (
            "balcony.closed_terrace", "balcony.informal_enclosed_balcony")]
        done: List[str] = []
        hosts=sorted({h for spot in mine for h in spot.kinds if h in fixtures})
        if hosts and rng.random()<.08*will:
            changes.put(rng.choice(fixtures[rng.choice(hosts)]),mine,rng)
        if open_balconies and rng.random() < data["enclosure_rate"] * will:
            done += enclose(changes, open_balconies, spots, house_style if rng.random() < coherence else
                            {slot: choose(slot, rng) for slot in choices}, rng)
        for name, rule in entries.items():
            if rule["scope"] != "flat" or rule.get("choice") or rule["on"] == "roof":
                continue
            chance = rule["rate"] * will
            for edge in data["implies"]:
                if edge["b"] == name and edge["a"] in done:
                    chance = max(chance, edge["chance"])
            if rule.get("needs") and rule["needs"] not in done:
                continue
            if rng.random() < chance and changes.put(name, mine, rng):
                done.append(name)
    keys = {"module": lambda s: s.module, "floor": lambda s: (s.index, s.floor), "strip": lambda s: (s.index, s.strip),
            "face": lambda s: s.index, "building": lambda s: 0, "half": lambda s: 0}
    for name, rule in entries.items():
        if rule["scope"] not in keys or rule["on"] == "roof":
            continue
        groups: Dict[Any, List[Spot]] = defaultdict(list)
        for s in spots:
            if rule["on"] in s.kinds:
                groups[keys[rule["scope"]](s)].append(s)
        for key, mine in sorted(groups.items()):
            rng = random.Random(f"{seed}/{name}/{key}")
            if rule.get("needs") and not any(rule["needs"] in s.applied for s in mine):
                continue
            chance = rule["rate"] * strength
            for edge in data["implies"]:
                if edge["b"] == name and any(edge["a"] in s.applied for s in mine):
                    chance = max(chance, edge["chance"])
            if rng.random() < chance:
                if rule["scope"] == "half":
                    mine = [s for s in mine if s.place.x0 < 0.5 * max(t.place.x1 for t in mine if t.index == s.index)]
                changes.put(name, mine, rng)


def enclose(changes: Changes, balconies: Sequence[Spot], spots: Sequence[Spot], style: Dict[str, str], rng: random.Random) -> List[str]:
    """Close the balconies of one flat: frame, infill, form and opening pattern belong together."""
    entries = catalogue()["modifications"]
    frame, infill, form, opening = (style[f"enclosure_{k}"] for k in ("frame", "infill", "form", "opening"))
    if entries[form].get("floors") == 2:
        above = {(s.index, s.strip, s.floor + 1) for s in balconies}
        balconies = list(balconies) + [s for s in spots if (s.index, s.strip, s.floor) in above and "balcony" in s.kinds]
    look = {"enclosure": pick(entries[frame]["paint"]["enclosure"], rng), "push": entries[form].get("push", 0.0),
            "share": entries[form].get("share", 1.0), "flush": True}
    names = [frame, form] if entries[form].get("replaces_infill") else [frame, infill, opening, form]
    put = [n for n in names if changes.put(n, balconies, rng, look)]
    if put:
        for s in balconies:
            if put[0] in s.applied:
                s.cell.type = "balcony.informal_enclosed_balcony"
    return [*put, "enclosure"] if put else []
