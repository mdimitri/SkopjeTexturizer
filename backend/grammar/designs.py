"""Turns the library's named parts into geometry.

    cell("window.twin", palette)             one bay on one floor
    face("corner_pier (window_wing recessed_terrace_loggia_strip)* corner_pier", ...)   a whole wall

The shapes are in ``data/25_designs.json``; every size follows the space the part is given.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .convert import anchored
from .library import DATA_DIR
from .node import Node, Provenance

STOREY = 3.0
FAMILY = {"frame": "window", "sash": "window", "leaf": "door", "parapet_panel": "projection", "glass_balustrade": "projection",
          "frameless_glass_balustrade": "projection", "cantilever_trough": "projection"}


@lru_cache(maxsize=1)
def source() -> Dict[str, Any]:
    data = json.loads((DATA_DIR / "25_designs.json").read_text(encoding="utf-8"))
    from .atlas import enrich
    return enrich({"palette": data["palette"], **data["designs"]})


def full_name(short: str) -> str:
    """"window_wing" -> "strip.window_wing"; names that already have a group stay."""
    return short if short.startswith("@") or "." in short else f"strip.{short}"


def part(spec: Sequence[Any], width: float, height: float) -> Node:
    kind, x, y, w, h, out, thick, slot = spec
    (ax, ix, w), (ay, iy, h) = anchored(x, w, width), anchored(y, h, height)
    return Node(kind, "element", size=[w, h], anchor=[ax, ay], inset=[ix, iy], depth=out, thickness=thick, paint=slot,
                params={"family": FAMILY.get(kind.rsplit(".", 1)[-1], "trim")})


def cell(name: str, wall: Optional[str] = None, height: float = STOREY) -> Node:
    """One bay. Names starting with "@" are helper shapes and become generic cells."""
    spec = source()["cells"][name]
    width = spec["width"]
    return Node("generic_cell" if name.startswith("@") else name, "cell", size=[width, height], min_size=[0.0, 0.0],
                stretch=["scale", "scale"], depth=spec.get("depth", 0.0), paint=wall or spec.get("wall", "wall"),
                children=[part(p, width, height) for p in spec["parts"]], provenance=Provenance("generated"),
                params={"design": name} if name.startswith("@") else {})


def strip(token: str, floors: int, height: float, body: Dict[str, Any]) -> Node:
    """A vertical band. Token: name, then optional ``:wall`` (palette slot), ``@width`` and ``/other`` for alternating floors."""
    names, wall, width = re.fullmatch(r"([^:=]+)(?::([a-z0-9]+))?(?:=([\d.]+))?", token).groups()
    turned = names.startswith("~") and "/" not in names and "." not in names
    cells = names.lstrip("~").split("/") if turned else names.split("/")
    spec: Dict[str, Any] = {}
    kind = "generic_strip"
    if len(cells) == 1 and full_name(cells[0]) in source()["strips"]:
        kind = full_name(cells[0])
        spec = source()["strips"][kind]
        cells = spec["cell"].split("/")
    wall = wall or spec.get("wall")
    made = []
    for name in cells:
        node = cell(name.lstrip("~"), wall, height)
        node.mirrored = name.startswith("~")
        made.append(node)
    natural = float(width or spec.get("width") or made[0].size[0])
    children: List[Node] = []
    walls = body.get("walls")
    for k in range(floors):
        node = made[k % len(made)].copy()
        if body.get("nth") and k % body["nth"] == body["nth"] - 1 and node.children and not node.type.startswith("solid"):
            node = cell("window.ribbon_segment", wall, height)
        if walls and node.paint == "wall":
            node.paint = walls[min(len(walls) - 1, k * len(walls) // max(1, floors))]
        if body.get("cycle") and k % body["cycle"] and node.paint == "wall":
            node.paint = "wall2"
        if children and same(children[-1], node):
            children[-1].count += 1
        else:
            children.append(node)
    fixed = spec.get("fixed", False)
    return Node(kind, "strip", size=[natural, floors * height], layout="column", mirrored=turned, depth=spec.get("depth", 0.0),
                min_size=[natural * (0.6 if fixed else 0.72), 0.0], max_size=[natural * (1.5 if fixed else 1.4), 1e4],
                stretch=["scale", "scale"], children=children, provenance=Provenance("generated"))


def same(a: Node, b: Node) -> bool:
    return (a.type, a.mirrored, a.paint, a.size, a.params) == (b.type, b.mirrored, b.paint, b.size, b.params)


def parse(pattern: str) -> List[Any]:
    """"a (b c)* d" -> ["a", ("*", ["b", "c"]), "d"]; "(b c)~" also mirrors every second copy."""
    out: List[Any] = []
    for group, sign, token in re.findall(r"\(([^)]*)\)([*~]?)|(\S+)", pattern):
        out.append((sign or "*", group.split()) if group else token)
    return out


def band(pattern: str, floors: int, height: float, body: Dict[str, Any]) -> Node:
    """Strips side by side over ``floors`` storeys. Starred groups repeat to fill the wall."""
    children = []
    for item in parse(pattern):
        if isinstance(item, str):
            children.append(strip(item, floors, height, body))
            continue
        sign, tokens = item
        strips = [strip(t, floors, height, body) for t in tokens]
        if sign == "~":
            back = [s.copy() for s in reversed(strips)]
            for s in back:
                s.mirrored = not s.mirrored
            strips += back
        width = sum(s.size[0] for s in strips)
        children.append(Node("generic_row", "row", size=[width, floors * height], layout="row", children=strips,
                             min_size=[width * 0.72, 0.0], max_size=[width * 1.4, 1e4], stretch=["repeat", "scale"],
                             provenance=Provenance("generated")))
    return Node("generic_row", "row", size=[sum(c.size[0] for c in children), floors * height], layout="row", children=children,
                min_size=[0.0, 0.0], stretch=["scale", "scale"], provenance=Provenance("generated"))


def ground(name: str) -> Node:
    """The street-level row: a door in the middle with its neighbours repeating to both sides."""
    spec = source()["rows"][name]
    height = spec["height"]
    cells = spec["cells"]
    pattern = f"({cells[0]})* {cells[1]} ({cells[2]})*" if len(cells) == 3 else f"({' '.join(cells)})*"
    row = band(pattern, 1, height, {})
    row.type, row.depth = name, spec.get("depth", 0.0)
    row.stretch[1] = "fixed"
    if spec.get("wall"):
        row.palette["wall"] = spec["wall"]
    return row


def trimmings(name: str, width: float, total: float, wall_rows: float) -> List[Node]:
    """Cornices, parapets, letters and rails of a crown row, hung from the top edge of a wall ``total`` metres high."""
    out = []
    for b in source()["rows"][name].get("bands", []):
        y = total + b["y"]
        spots = [(0.0, width)]
        if "share" in b:
            spots = [(b["x"] * width, b["share"] * width)]
        elif "step" in b:
            count = max(1, round(width / b["step"]))
            spots = [(width * (k + 0.5) / count - b["w"] / 2, b["w"]) for k in range(count)]
        for x, w in spots:
            out.append(Node(b["t"], "element", size=[w, b["h"]], anchor=["start", "start"], inset=[x, y], depth=b["o"],
                            thickness=b["d"], paint=b["c"], params={"family": "trim"}, provenance=Provenance("generated")))
    return out


def face(spec: Dict[str, Any], width: float, floors: int, storey: float, with_ground: bool = True) -> Node:
    """A wall: ground row, body strips and crown.

    ``spec``: {"pattern", "ground", "crown", "body"}; row names may leave out "row.ground." and so on.
    """
    rows = source()["rows"]
    children: List[Node] = []
    left = floors
    if with_ground and spec.get("ground") and floors > 1:
        low = ground(f"row.ground.{spec['ground']}")
        children.append(low)
        left -= 1
    crown_name = f"row.crown.{spec.get('crown', 'none')}"
    crown = rows[crown_name]
    top = min(crown.get("floors", 0), max(0, left - 1))
    body = rows[f"row.body.{spec.get('body', 'uniform_floors')}"]
    main = band(spec["pattern"], max(1, left - top), storey, body)
    main.type = f"row.body.{spec.get('body', 'uniform_floors')}"
    children.append(main)
    if top:
        cap = band(f"({crown['cell']})*" if crown.get("cell") else spec["pattern"], top, storey, {})
        cap.type, cap.depth = crown_name, crown.get("depth", 0.0)
        if crown.get("wall"):
            cap.palette["wall"] = crown["wall"]
        children.append(cap)
    height = sum(c.size[1] for c in children)
    for child in children:
        child.min_size, child.size[0] = [0.0, 0.0], width
    wall = Node("generic_face", "face", size=[width, height], layout="column", children=children, stretch=["scale", "scale"],
                provenance=Provenance("generated"))
    extra = trimmings(crown_name, width, height, storey)
    if extra:
        wall.anchor = ["stretch", "stretch"]
        wall = Node("generic_face", "face", size=[width, height], children=[wall, *extra], stretch=["scale", "scale"],
                    provenance=Provenance("generated"))
    return wall
