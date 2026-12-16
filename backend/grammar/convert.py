"""Turns a building fitted by v1 into a grammar tree, and any tree back into v1's data model.

``from_v1`` finds the structure in v1's flat lists: pieces become strips, floors become cells, equal
floors become one repeated cell, and equal groups of strips become one repeated module.
``to_v1`` lays a tree out on a building's walls and writes pieces, relief, elements and roof spans.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from ..models import BuildingPrism, FacadeElementPlacement, FacadePiece, FacadeReliefSection, RoofSpan
from .layout import Placed, resolve
from .node import Node, Provenance

SAME = 0.006      # metres: closer than this is the same position
MAX_PERIOD = 8
PLAIN = [190, 185, 176]
EQUIPMENT = {"outdoor-unit", "fan-grille"}
FACE_STATE = ("main_color_rgb", "cross_roof", "cross_roof_camera", "cross_roof_corner", "depth_donor_face",
              "wing_offset_m", "joined_corners")
SLOTS = {"window": "frame", "door": "door", "projection": "parapet", "trim": "trim"}
ELEMENT_TYPES = {"window": "element.window_parts.frame", "door": "element.door_parts.leaf",
                 "projection": "element.balcony_parts.parapet_panel"}
FAMILIES = {**{kind: family for family, kind in ELEMENT_TYPES.items()}, "element.window_parts.glass_pane": "window"}


# --- comparing and joining parts ---------------------------------------------------------------------

def close(a: Any, b: Any, tolerance: float = SAME) -> bool:
    """Equal structure, with numbers allowed to differ by ``tolerance``."""
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None:
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tolerance
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k], tolerance) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, tolerance) for x, y in zip(a, b))
    return a == b


def shape_key(node: Node, colors: bool = True) -> Dict[str, Any]:
    """A part as plain data without provenance, optionally without colours."""
    data = node.to_dict()

    def strip(item: Dict[str, Any]) -> None:
        item.pop("provenance", None)
        if not colors:
            item.pop("palette", None)
            item.pop("paint", None)
        for child in item.get("children", []):
            strip(child)
    strip(data)
    return data


def compress(nodes: List[Node], keys: List[Any],
             join: Callable[[List[List[Node]]], Optional[List[Node]]]) -> List[Node]:
    """Replace back-to-back repeats with one counted group, best saving first at each position.

    ``keys`` holds plain data per node; nodes with close keys count as equal.
    """
    known: Dict[Tuple[int, int], bool] = {}

    def same(i: int, j: int) -> bool:
        if (i, j) not in known:
            known[i, j] = close(keys[i], keys[j])
        return known[i, j]

    out, i = [], 0
    while i < len(nodes):
        candidates = []
        for period in range(1, min(MAX_PERIOD, (len(nodes) - i) // 2) + 1):
            repeats = 1
            while i + (repeats + 1) * period <= len(nodes) and all(
                    same(i + k, i + repeats * period + k) for k in range(period)):
                repeats += 1
            candidates += [(period * (r - 1), -period, r) for r in range(2, repeats + 1)]
        joined = None
        for _, negative, repeats in sorted(candidates, reverse=True):
            period = -negative
            joined = join([nodes[i + r * period:i + (r + 1) * period] for r in range(repeats)])
            if joined:
                out += joined
                i += period * repeats
                break
        if not joined:
            out.append(nodes[i])
            i += 1
    return out


def even(sizes: Sequence[float]) -> Optional[float]:
    """Mean size, when equal copies of it land on every real seam."""
    mean, run = sum(sizes) / len(sizes), 0.0
    for k, size in enumerate(sizes, 1):
        run += size
        if abs(run - k * mean) > SAME:
            return None
    return mean


def merged(values: Sequence[float], tolerance: float) -> List[float]:
    out: List[float] = []
    for value in sorted(values):
        if not out or value - out[-1] > tolerance:
            out.append(value)
    return out


def flat(value: Any) -> List[float]:
    return [x for v in value for x in (flat(v) if isinstance(v, (list, tuple)) else [v])]


def summary(nodes: Sequence[Node]) -> Provenance:
    """Provenance of a merged part: observed when any copy was seen, with the share that was."""
    parts = [p.provenance for node in nodes for p in node.walk() if p.level == "element"]
    if not parts:
        return Provenance("inferred")
    seen = sum(p.source == "observed" for p in parts)
    cameras = Counter(c for p in parts for c in p.camera_ids)
    return Provenance("observed" if seen else "inferred", [c for c, _ in cameras.most_common(4)],
                      round(seen / len(parts), 3), f"{seen} of {len(parts)} parts fitted")


# --- v1 to grammar -----------------------------------------------------------------------------------

def anchored(start: float, size: float, total: float) -> Tuple[str, Any, float]:
    """How a part follows its cell when the cell is resized: (anchor, inset, size)."""
    if size >= 0.7 * total:
        return "stretch", [start, total - start - size], size
    middle = start + size / 2
    if abs(middle - total / 2) < 0.25 * total:
        return "center", middle - total / 2, size
    return ("start", start, size) if middle < total / 2 else ("end", total - start - size, size)


def element_node(e: FacadeElementPlacement, x: float, y: float, w: float, h: float, plane: float) -> Node:
    """An element whose lower-left corner is (x, y) in a cell of w x h metres lying at ``plane``."""
    ax, ix, width = anchored(x, e.width, w)
    ay, iy, height = anchored(y, e.height, h)
    params: Dict[str, Any] = {"model_id": e.model_id, "category": e.category, "family": e.family}
    for name, default in (("variant", 1), ("shape_code", 0), ("rectangular", False), ("trim_color_rgb", None)):
        if getattr(e, name) != default:
            params[name] = getattr(e, name)
    if e.surface_offset_m is None:
        params["on_wall"] = True
    slot = SLOTS.get(e.family, "trim")
    source = "inferred" if e.source == "inferred" else "observed"
    return Node(
        ELEMENT_TYPES.get(e.family, "generic_element"), "element", size=[width, height], anchor=[ax, ay], inset=[ix, iy],
        depth=0.0 if e.surface_offset_m is None else e.surface_offset_m - plane, thickness=e.depth, params=params,
        paint=slot, palette={slot: list(e.color_rgb)},
        provenance=Provenance(source, list(e.source_camera_ids), float(e.fit_confidence)))


def name_window_parts(cell: Node) -> None:
    """v1 draws a window as a frame-coloured box with plain boxes on top; tell those apart."""
    placed = {id(p.node): p for p in resolve(cell)}
    frames = [placed[id(c)] for c in cell.children if c.params.get("family") in ("window", "door")]
    for child in cell.children:
        if child.type != "generic_element" or child.params.get("family") != "trim":
            continue
        p = placed[id(child)]
        x, y = (p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2
        for f in frames:
            if not (f.x0 <= x <= f.x1 and f.y0 - 0.15 <= y <= f.y1 + 0.15) or p.width > 1.25 * f.width:
                continue
            kind, slot = None, None
            if p.height < 0.22 and p.width > 0.8 * f.width:
                kind, slot = ("sill", "trim") if y < (f.y0 + f.y1) / 2 else ("head_lintel", "trim")
            elif p.width < 0.25 and p.height > 0.5 * f.height:
                kind, slot = "mullion", "frame"
            elif f.y0 <= y <= f.y1 and p.width > 0.2 * f.width and p.height > 0.15 * f.height and p.width <= f.width:
                kind, slot = "glass_pane", "glass"
            if kind:
                child.type = f"element.window_parts.{kind}"
                child.palette = {slot: child.palette[child.paint]}
                child.paint = slot
                break


def name_strip(strip: Node) -> str:
    """Closest inventory type, judged from what the strip holds."""
    cells = [c for c in strip.walk() if c.level == "cell"]
    parts = [p for c in cells for p in c.children]
    families = {p.params.get("family") for p in parts}
    width, wall = strip.size[0], cells[0].palette.get("wall") or PLAIN
    if "projection" in families:
        return "strip.recessed_terrace_loggia_strip" if strip.depth < -0.05 else "strip.cantilever_balcony_strip"
    if "window" in families:
        widest = max(p.size[0] for p in parts if p.params.get("family") == "window")
        return "strip.tall_narrow_window_strip" if widest < 0.8 and width < 2.0 else "strip.window_wing"
    if width < 0.65 and abs(strip.depth) > 0.02:
        return "strip.divider_fin"
    if wall[0] - wall[2] > 45 and wall[0] - wall[1] > 20 and parts:
        return "strip.brick_strip_with_slab_lines"
    return "strip.blind_wall_strip"


def name_cell(cell: Node) -> str:
    families = Counter(p.params.get("family") for p in cell.children)
    if families["projection"]:
        if families["window"]:
            return "balcony.closed_terrace"
        return "balcony.open_loggia" if cell.depth < -0.05 else "balcony.cantilever_with_concrete_parapet"
    if families["door"]:
        return "door.apartment_entrance_door"
    if families["window"]:
        return ("window.single", "window.twin", "window.triple", "window.quad")[min(families["window"], 4) - 1]
    return "solid.blind_wall" if cell.children else "generic_wall"


def share_slots(cells: List[Node]) -> None:
    """Move part colours of matching cells into cell palettes, with the same slot names in each."""
    palettes: List[Dict[str, Any]] = [{"wall": cell.palette.get("wall")} for cell in cells]
    for k, child in enumerate(cells[0].children):
        base, number = child.paint.split("#")[0], 1
        # A part's colour is its own until shared, then the cell's.
        values = [{**cell.palette, **cell.children[k].palette}[cell.children[k].paint] for cell in cells]
        slot = base
        while any(p.get(slot, v) != v for p, v in zip(palettes, values)):
            number += 1
            slot = f"{base}#{number}"
        for cell, palette, value in zip(cells, palettes, values):
            palette[slot] = value
            cell.children[k].paint, cell.children[k].palette = slot, {}
    for cell, palette in zip(cells, palettes):
        cell.palette = palette


def join_floors(groups: List[List[Node]]) -> Optional[List[Node]]:
    """Join equal cells into one repeated cell; colours that change become a rhythm."""
    heights = [sum(c.size[1] for c in group) for group in groups]
    height = even(heights)
    if height is None:
        return None
    if len(groups[0]) == 1:
        cells = [group[0].copy() for group in groups]
        share_slots(cells)
        out = cells[0]
        out.count, out.size[1] = len(cells), height
        for slot in list(out.palette):
            values = [cell.palette[slot] for cell in cells]
            if any(value != values[0] for value in values):
                out.pattern.append({"kind": "color", "slot": slot, "values": values, "phase": 0})
        out.provenance = summary([group[0] for group in groups])
        return [out]
    # A longer period has no place for a colour rhythm, so colours must agree too.
    first = groups[0]
    if not all(close(shape_key(a), shape_key(b)) for group in groups[1:] for a, b in zip(first, group)):
        return None
    cells = [c.copy() for c in first]
    for cell in cells:
        share_slots([cell])
    cells[-1].size[1] += height - heights[0]
    return [Node("generic_strip", "strip", size=[first[0].size[0], height], layout="column", stretch=["scale", "scale"],
                 children=cells, count=len(groups), provenance=summary([c for g in groups for c in g]))]


def join_strips(groups: List[List[Node]]) -> Optional[List[Node]]:
    widths = [sum(s.size[0] for s in group) for group in groups]
    width = even(widths)
    if width is None:
        return None
    first = [s.copy() for s in groups[0]]
    if len(first) == 1:
        first[0].count, first[0].size[0] = len(groups), width
        return first
    first[-1].size[0] += width - widths[0]
    return [Node("generic_row", "row", size=[width, first[0].size[1]], layout="row", stretch=["scale", "scale"],
                 children=first, count=len(groups), provenance=summary([s for g in groups for s in g]))]


def mark_repeat(nodes: List[Node], axis: int) -> None:
    """Let the longest run change its count when the wall changes; the others keep theirs."""
    runs = [n for n in nodes if n.count > 1]
    if runs:
        longest = max(runs, key=lambda n: n.count * n.size[axis])
        longest.stretch[axis], longest.count = "repeat", 1


def strip_node(building: BuildingPrism, facade: Any, u0: float, u1: float, floors: List[float],
               elements: List[FacadeElementPlacement]) -> Node:
    width, height = facade.length, building.height
    w, middle = (u1 - u0) * width, (u0 + u1) / 2
    wall = list(facade.main_color_rgb or PLAIN)
    mine = [p for p in facade.pieces if p.u0 <= middle <= p.u1]
    vs = merged(floors + [v for p in mine for v in (p.v0, p.v1)], 0.002 / height)
    vs[-1] = 1.0
    cells = []
    for v0, v1 in zip(vs, vs[1:]):
        piece = next((p for p in mine if p.v0 <= (v0 + v1) / 2 <= p.v1), None)
        h = (v1 - v0) * height
        cell = Node("generic_wall", "cell", size=[w, h], min_size=[0.0, 0.0], stretch=["scale", "scale"],
                    depth=piece.offset_m if piece else 0.0, paint="wall",
                    palette={"wall": list(piece.color_rgb) if piece else wall})
        for e in elements:
            if (v0 <= e.v or v0 == vs[0]) and (e.v < v1 or v1 == 1.0):
                cell.children.append(element_node(
                    e, e.u * width - e.width / 2 - u0 * width, e.v * height - e.height / 2 - v0 * height, w, h, cell.depth))
        name_window_parts(cell)
        # The same order on every floor, so that equal floors compare equal.
        cell.children.sort(key=lambda c: (c.params["model_id"], round(c.depth, 1), round(c.thickness, 2), c.anchor,
                                          [round(x, 1) for x in flat(c.inset)], [round(s, 1) for s in c.size]))
        cell.type = name_cell(cell)
        cells.append(cell)
    depths: Counter = Counter()
    for cell in cells:
        depths[round(cell.depth, 4)] += cell.size[1]
    plane = depths.most_common(1)[0][0]
    for cell in cells:
        cell.depth = round(cell.depth - plane, 4)
    seen = summary(cells)
    runs = compress(cells, [shape_key(c, False) for c in cells], join_floors)
    for cell in (c for run in runs for c in run.walk()):
        if cell.level == "cell" and any(child.palette for child in cell.children):
            share_slots([cell])
    mark_repeat(runs, 1)
    strip = Node("generic_strip", "strip", size=[w, height], layout="column", stretch=["scale", "scale"],
                 depth=plane, children=runs, provenance=seen)
    strip.type = name_strip(strip)
    if strip.type == "strip.divider_fin":
        strip.stretch[0] = "fixed"
    return strip


def face_node(building: BuildingPrism, facade: Any, elements: List[FacadeElementPlacement]) -> Node:
    # Patterns that v1 borrowed from a neighbour can be wider than the wall, so stay within it.
    us = merged([0.0, 1.0] + [min(1.0, max(0.0, u)) for p in facade.pieces for u in (p.u0, p.u1)], 0.002 / facade.length)
    us[-1] = 1.0
    floors = merged([0.0, 1.0, *facade.floor_edges_v], 0.002 / building.height)
    owned: List[List[FacadeElementPlacement]] = [[] for _ in us[1:]]
    for e in elements:
        owned[next((i for i in range(len(owned)) if e.u < us[i + 1]), len(owned) - 1)].append(e)
    strips = [strip_node(building, facade, u0, u1, floors, mine) for u0, u1, mine in zip(us, us[1:], owned)]
    row = compress(strips, [shape_key(s) for s in strips], join_strips)
    mark_repeat(row, 0)
    return Node("generic_face", "face", size=[facade.length, building.height], layout="row", children=row,
                provenance=summary(strips))


def roof_node(building: BuildingPrism, facade: Any) -> Node:
    """Roof spans of one wall, as heights above the building's height."""
    spans, width = sorted(facade.roof_spans, key=lambda s: s.u0), facade.length
    children = []
    for s in spans:
        level = abs(s.left_m - s.right_m) < 0.05
        children.append(Node(
            "roof.stepped_per_bay_spans" if level else "roof.shed_series_per_bay", "roof", size=[(s.u1 - s.u0) * width, 1.0],
            min_size=[0.0, 1.0], stretch=["scale", "fixed"], anchor=["start", "start"], inset=[s.u0 * width, 0.0],
            depth=s.offset_m, paint="roof",
            palette={"roof": list(s.color_rgb), **({"fascia": list(s.fascia_rgb)} if s.fascia_rgb else {})},
            params={"left_rise": s.left_m - building.height, "right_rise": s.right_m - building.height, "canopy": s.canopy_m,
                    "overhang": s.overhang_m, "soffit_drop": building.height - s.soffit_m if s.soffit_m else None},
            provenance=Provenance("observed" if s.source_camera_id else "inferred", [s.source_camera_id], 0.5)))
    seams = [0.0] + [x for s in spans for x in (s.u0, s.u1)] + [1.0]
    unbroken = all(abs(a - b) * width < SAME / 2 for a, b in zip(seams[::2], seams[1::2]))
    return Node("generic_roof", "roof", size=[width, 1.0], layout="row" if unbroken else "layers", children=children,
                params={"face": facade.index})


def from_v1(building: BuildingPrism) -> Node:
    """Grammar tree of a fitted building."""
    volume = Node("volume.core", "volume", size=[max(f.length for f in building.facades), building.height])
    for facade in building.facades:
        mine = [e for e in building.facade_elements if e.facade_index == facade.index and e.mount == "facade"]
        loose = [e for e in mine if e.model_id in EQUIPMENT or e.outline_uv]
        face = face_node(building, facade, [e for e in mine if e not in loose])
        if loose:  # fixtures hang over the regular wall, so they never break its repeats
            face.anchor, face.stretch = ["stretch", "stretch"], ["scale", "scale"]
            face = Node("generic_face", "face", size=list(face.size), children=[face])
            for e in loose:
                node = element_node(e, e.u * facade.length - e.width / 2, e.v * building.height - e.height / 2,
                                    facade.length, building.height, 0.0)
                if e.outline_uv:
                    node.params["outline"] = [[(u - e.u) * facade.length / e.width, (v - e.v) * building.height / e.height]
                                              for u, v in e.outline_uv]
                face.children.append(node)
        face.params = {"index": facade.index, "floors": list(facade.floor_edges_v),
                       **{k: getattr(facade, k) for k in FACE_STATE if getattr(facade, k) not in (None, [], 0.0, False)}}
        if facade.depth_donor_face is not None:  # wall 0 is a real donor, not an empty value
            face.params["depth_donor_face"] = facade.depth_donor_face
        volume.children.append(face)
    volume.children += [roof_node(building, f) for f in building.facades if f.roof_spans]
    for e in building.facade_elements:
        if e.mount == "roof":
            node = element_node(e, 0.0, 0.0, 1.0, 1.0, 0.0)
            node.type, node.anchor, node.inset, node.size = "generic_element", ["center", "center"], [0.0, 0.0], [e.width, e.height]
            node.params.update(u=e.u, v=e.v, face=e.facade_index)
            volume.children.append(node)
    return Node("generic_building", "building", size=list(volume.size), children=[volume],
                params={"levels": building.levels, "outline": [list(p) for p in building.fitted_footprint_local]})


# --- grammar to v1 -----------------------------------------------------------------------------------

def grid_pieces(cells: List[Placed], width: float, height: float) -> List[FacadePiece]:
    """Wall panels on one shared grid, because the viewer looks neighbours up by exact coordinates."""
    xs = merged([0.0, width] + [x for c in cells for x in (c.x0, c.x1)], 0.001)
    xs[-1] = width

    def nearest(value: float) -> int:
        return min(range(len(xs)), key=lambda i: abs(xs[i] - value))

    columns: List[List[Placed]] = [[] for _ in xs[1:]]
    for cell in cells:
        for i in range(nearest(cell.x0), nearest(cell.x1)):
            columns[i].append(cell)
    cuts = [0.0, height]
    for column in columns:
        column.sort(key=lambda c: c.y0)
        cuts += [high.y0 for low, high in zip(column, column[1:])
                 if low.color != high.color or abs(low.depth - high.depth) > 1e-6]
    ys = merged(cuts, 0.001)
    ys[-1] = height
    out = []
    for i, column in enumerate(columns):
        for low, high in zip(ys, ys[1:]):
            middle = (low + high) / 2
            cell = next((c for c in column if c.y0 - 1e-6 <= middle <= c.y1 + 1e-6), None)
            if cell:
                out.append(FacadePiece(
                    u0=xs[i] / width, u1=xs[i + 1] / width, v0=low / height, v1=high / height, offset_m=round(cell.depth, 4),
                    color_rgb=cell.color or PLAIN, coverage=float(cell.node.provenance.source == "observed")))
    return out


def relief(pieces: List[FacadePiece]) -> List[FacadeReliefSection]:
    out: List[FacadeReliefSection] = []
    for p in pieces:
        if not p.offset_m:
            continue
        last = out[-1] if out else None
        depth = min(6.0, max(-10.0, p.offset_m))
        if last and (last.u0, last.v1, last.offset_m) == (p.u0, p.v0, depth):
            last.v1 = p.v1
        else:
            out.append(FacadeReliefSection(u0=p.u0, u1=p.u1, v0=p.v0, v1=p.v1, offset_m=depth))
    return out


def placement(part: Placed, building: BuildingPrism, facade: Any, number: int) -> FacadeElementPlacement:
    node, p = part.node, part.node.params
    u, v = (part.x0 + part.x1) / 2 / facade.length, (part.y0 + part.y1) / 2 / building.height
    side = -1 if part.mirrored else 1
    family = p.get("family") or FAMILIES.get(node.type, "trim")
    category = p.get("category") or {"projection": "Balcony"}.get(family, family.title())
    return FacadeElementPlacement(
        id=f"{building.id}-grammar-{facade.index}-{number}", facade_index=facade.index, u=u, v=v,
        model_id=p.get("model_id", f"grid-{category}"), category=category, family=family,
        variant=p.get("variant", 1), shape_code=p.get("shape_code", 0),
        rectangular=p.get("rectangular", "model_id" not in p), trim_color_rgb=p.get("trim_color_rgb"),
        outline_uv=[[u + side * x * part.width / facade.length, v + y * part.height / building.height]
                    for x, y in p.get("outline", [])],
        width=part.width, height=part.height, depth=node.thickness or 0.05, color_rgb=part.color or PLAIN,
        surface_offset_m=None if p.get("on_wall") else round(part.depth, 4),
        source="fitted" if node.provenance.source == "observed" else "inferred",
        fit_confidence=node.provenance.confidence, source_camera_ids=node.provenance.camera_ids)


def render_face(face: Node, building: BuildingPrism, facade: Any) -> List[FacadeElementPlacement]:
    """Write a face tree onto a wall of any length; returns its elements."""
    placed = resolve(face, facade.length, building.height)
    cells = [p for p in placed if p.node.level == "cell"]
    facade.pieces = grid_pieces(cells, facade.length, building.height)
    facade.relief_sections = relief(facade.pieces)
    facade.floor_edges_v = list(face.params.get("floors") or merged(
        [0.0, 1.0] + [c.y1 / building.height for c in cells], 0.3 / building.height))
    for name in FACE_STATE:
        default = type(facade).model_fields[name].get_default(call_default_factory=True)
        setattr(facade, name, face.params.get(name, default))
    if not facade.main_color_rgb and facade.pieces:
        areas: Counter = Counter()
        for p in facade.pieces:
            areas[tuple(p.color_rgb)] += (p.u1 - p.u0) * (p.v1 - p.v0)
        facade.main_color_rgb = list(areas.most_common(1)[0][0])
    return [placement(p, building, facade, i) for i, p in enumerate(placed)
            if p.node.level in ("element","detail") and p.width > 1e-3 and p.height > 1e-3]


def render_roof(roof: Node, building: BuildingPrism, facade: Any) -> List[RoofSpan]:
    out = []
    for part in resolve(roof, facade.length, roof.size[1])[1:]:
        p = part.node.params
        left, right = p["left_rise"], p["right_rise"]
        if part.mirrored:
            left, right = right, left
        drop = p.get("soffit_drop")
        out.append(RoofSpan(
            u0=max(0.0, part.x0 / facade.length), u1=min(1.0, part.x1 / facade.length), left_m=building.height + left,
            right_m=building.height + right, offset_m=part.depth, canopy_m=p["canopy"], overhang_m=p.get("overhang", 0.0),
            soffit_m=0.0 if drop is None else building.height - drop, color_rgb=part.color,
            fascia_rgb=part.palette.get("fascia"), source_camera_id=(part.node.provenance.camera_ids or [""])[0]))
    return out


def to_v1(root: Node, building: BuildingPrism) -> BuildingPrism:
    """Lay the tree out on the building's walls. The building supplies the footprint and height."""
    out = building.model_copy(update={"facade_elements": []}).model_copy(deep=True)
    facades = {f.index: f for f in out.facades}
    for facade in out.facades:
        facade.pieces, facade.relief_sections, facade.roof_spans, facade.cross_roof = [], [], [], []
    out.fitted_footprint_local = root.params.get("outline", [])
    for around in (n for n in root.children if n.level == "surroundings"):
        from .surroundings import render as render_around
        out.facade_elements += render_around(around, out)
    for node in (n for volume in root.children if volume.level != "surroundings" for n in volume.children):
        if node.level == "face":
            if root.palette:  # colours set for the whole building
                node = node.copy()
                node.palette = {**root.palette, **node.palette}
            out.facade_elements += render_face(node, out, facades[node.params["index"]])
        elif node.level == "roof" and "shape" in node.params:
            from .roofs import render as render_shape
            above = next(v for v in root.children if any(c is node for c in v.children))
            out.facade_elements += render_shape(node, out, {**root.palette, **above.palette, **node.palette})
        elif node.level == "roof":
            facade = facades[node.params["face"]]
            facade.roof_spans = render_roof(node, out, facade)
        elif node.level == "element":
            p = node.params
            part = Placed(node, (), 0.0, 0.0, *node.size, node.depth, False, False, node.palette)
            item = placement(part, out, facades.get(p["face"], out.facades[0]), len(out.facade_elements))
            item.mount, item.u, item.v, item.facade_index = "roof", p["u"], p["v"], p["face"]
            out.facade_elements.append(item)
    return out
