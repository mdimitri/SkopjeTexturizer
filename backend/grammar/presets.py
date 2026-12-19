"""Building types as reusable trees: learned from v1's fitted buildings, then fitted to any footprint.

    .venv\\Scripts\\python.exe -m backend.grammar.presets

writes ``data/40_v1_presets.json``. A preset keeps one tree per wall role (front and side), the typical
colours, and the range that each strip width took over all buildings of that type. What was specific to
one building (which flat has a closed shutter, camera names, per-floor colour noise) is left out.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

from ..models import BuildingPrism
from .convert import compress, from_v1, join_floors, join_strips, mark_repeat, shape_key
from .layout import LayoutError, resolve
from .node import Node, Provenance, plain_copy

TARGET = Path(__file__).parent / "data" / "40_v1_presets.json"
# Inventory preset -> (v1 fitters that mark it, areas it was seen in).
TYPES: Dict[str, Tuple[Tuple[str, ...], Tuple[str, ...]]] = {
    "blue_metal_crown_tower": (("paint_blue_crown_face",), ()),
    "brick_concrete_recessed_wing_tower": (("paint_jane_recessed_wing_tower_face",), ()),
    "brick_concrete_gable_tower": (("paint_jane_gable_brick_tower_face",), ()),
    "beige_brown_loggia_tower": (("paint_brown_loggia_tower_face",), ("Biser_kuli",)),
    "diagonal_brick_corner_twin": (("paint_diagonal_brick_corner_subface",), ()),
    "split_recess_green_tower_11_and_6_floors": (("paint_green_split_tower_face",), ()),
    "paired_terrace_tower_brick_core_stair_core": (("fit_stacks",), ("bato_kuli",)),
    "blue_clad_end_bays_on_paired_wings": (("fit_wings",), ("Kenef",)),
    "stepped_yellow_ochre_wings": (("fit_wings",), ("novo_lisice_blokovi",)),
    "generic_symmetric_tower": (("fit_unclassified",), ()),
    "brick_estate_row": (("fit_estate",), ()),
    "compact_paired_bays_ribbed_cross_face": (("fit_compact",), ()),
    "terraced_mall": (("fit_terraced_mall",), ()),
    "arched_pavilion": (("fit_arched_pavilion",), ()),
    "twin_block_link": (("fit_stepped_two_block",), ()),
    "zigzag_brick_block": (("fit_zigzag_brick_block",), ()),
    "green_extrusion_wing_block": (("fit_green_wing_block",), ()),
}


def roles(building: BuildingPrism) -> Dict[int, str]:
    """Wall index -> "front" for walls along the longest one, otherwise "side"."""
    main = max(building.facades, key=lambda f: f.length)
    return {f.index: "front" if abs(sum(a * b for a, b in zip(f.normal, main.normal))) > 0.7 else "side"
            for f in building.facades}


def typical(node: Node) -> Node:
    """A copy without building-specific detail, with equal floors and strips joined again."""
    if node.layout == "layers":
        node = node.children[0]  # without loose fixtures
    width, height = node.size
    strips = []
    for strip in _flat(node, width, "strip"):
        cells = _flat(strip, height, "cell")
        strip = strip.copy()
        strip.children, strip.layout = cells, "column"
        strips.append(strip)
    simplify_colors([c for s in strips for c in s.children])
    glass = [tuple(c.palette[k]) for s in strips for c in s.children for k in c.palette if k.startswith("glass")]
    usual = [int(v) for v in np.median(glass, axis=0)] if glass else None
    for part in (p for s in strips for p in s.walk()):
        part.provenance = Provenance("inferred")
        if usual:  # curtains and reflections differ per flat; a type has one kind of glass
            part.palette = {k: list(usual) if k.startswith("glass") else v for k, v in part.palette.items()}
        if part.level == "element" and str(part.params.get("model_id", "")).startswith("grid-"):
            part.params = {"family": part.params.get("family", "trim"), "rectangular": True}
        part.size = [round(v, 3) for v in part.size]
        part.depth, part.thickness = round(part.depth, 3), round(part.thickness, 3)
        part.inset = [[round(v, 3) for v in i] if isinstance(i, list) else round(i, 3) for i in part.inset]
    for strip in strips:
        strip.children = compress(strip.children, [shape_key(c) for c in strip.children], join_floors)
        mark_repeat(strip.children, 1)
    out = Node("generic_face", "face", size=[width, height], layout="row",
               children=compress(strips, [shape_key(s) for s in strips], join_strips))
    mark_repeat(out.children, 0)
    return out


def simplify_colors(cells: List[Node], kinds: int = 5) -> None:
    """Reduce each kind of colour on a wall to its few main ones, weighted by how often they occur."""
    for base in {k.split("#")[0] for c in cells for k in c.palette} - {"glass"}:
        uses = [(c, k) for c in cells for k in c.palette if k.split("#")[0] == base and isinstance(c.palette[k], (list, tuple))]
        if not uses:
            continue
        colors = np.array([c.palette[k] for c, k in uses], float)
        centers = colors[:1]
        while len(centers) < kinds:  # farthest-point start, then a few k-means rounds
            gap = np.abs(colors[:, None] - centers[None]).sum(-1).min(1)
            if gap.max() < 45:
                break
            centers = np.vstack([centers, colors[gap.argmax()]])
        for _ in range(5):
            owner = np.abs(colors[:, None] - centers[None]).sum(-1).argmin(1)
            centers = np.array([np.median(colors[owner == i], axis=0) if (owner == i).any() else centers[i] for i in range(len(centers))])
        for (cell, key), i in zip(uses, owner):
            cell.palette[key] = [int(v) for v in centers[i]]


def _flat(node: Node, total: float, level: str) -> List[Node]:
    """Every strip of a face, or every cell of a strip, at its laid-out size and in its own colours."""
    axis, out = 0 if level == "strip" else 1, []
    for part in resolve(node, *((total, node.size[1]) if axis == 0 else (node.size[0], total))):
        if part.node.level == level and part.path:
            copy = part.node.copy()
            copy.count, copy.pattern = 1, []
            copy.size = [part.width, part.height]
            copy.stretch[axis] = "scale" if copy.stretch[axis] == "repeat" else copy.stretch[axis]
            if level == "cell":
                copy.palette = plain_copy(part.palette)
                copy.depth = part.depth - node.depth
            out.append(copy)
    return out


def skeleton(face: Node) -> List[str]:
    return [child.type for child in face.children]


def learn(buildings: List[BuildingPrism]) -> Dict[str, Any]:
    """One preset from every building of a type: the best seen one, with ranges from the others."""
    best = max(buildings, key=lambda b: (sum(f.coverage * f.length for f in b.facades) / sum(f.length for f in b.facades)))
    walls: Dict[str, List[Node]] = {"front": [], "side": []}
    roofs: Dict[str, Node] = {}
    for building in [best] + [b for b in buildings if b is not best]:
        tree, role = from_v1(building), roles(building)
        for node in tree.children[0].children:
            if node.level == "face":
                index = node.params["index"]
                walls[role[index]].append((building.facades[index].coverage if building is best else -1, typical(node)))
            elif node.level == "roof" and building is best:
                roofs.setdefault(role[node.params["face"]], node)
    faces = {}
    for role, found in walls.items():
        if not found:
            continue
        chosen = max(found, key=lambda item: item[0])[1]
        alike = [face for _, face in found if skeleton(face) == skeleton(chosen)]
        for k, strip in enumerate(chosen.children):
            widths = [face.children[k].size[0] for face in alike]
            if strip.stretch[0] != "fixed":
                strip.min_size = [round(min(widths) * 0.85, 2), 0.0]
                strip.max_size = None if strip.stretch[0] == "scale" else [round(max(widths) * 1.15, 2), 1000.0]
            strip.params["seen_width"] = [round(min(widths), 2), round(max(widths), 2)]
        faces[role] = chosen.to_dict()
    for role, roof in roofs.items():
        roof.params = {}
        for part in roof.walk():
            part.provenance = Provenance("inferred")
    levels = [len(b.facades[0].floor_edges_v) - 1 for b in buildings]
    return {"learned_from": [b.id for b in buildings], "shown_on": best.id, "levels": [min(levels), max(levels)],
            "height": [round(min(b.height for b in buildings), 1), round(max(b.height for b in buildings), 1)],
            "faces": faces, "roofs": {role: roof.to_dict() for role, roof in roofs.items()}}


def set_floors(face: Node, floors: int) -> None:
    """Give every strip the same number of storeys. The ground floor and the top ones stay."""
    for strip in (s for s in face.walk() if s.level == "strip" and s.children and s.children[0].level != "strip"):
        cells = _flat(strip, strip.size[1], "cell")
        while len(cells) > max(1, floors):
            del cells[max(0, len(cells) // 2)]
        middle = len(cells) // 2
        extra = [cells[middle - (k % max(1, middle))].copy() for k in range(floors - len(cells))]
        cells[middle:middle] = extra
        strip.children, strip.layout = cells, "column"


def squeeze(face: Node) -> None:
    """Let every strip get as narrow as it needs to, for a wall narrower than any seen."""
    for strip in (s for s in face.walk() if s.level in ("strip", "row")):
        strip.min_size = [0.0, 0.0]
        if strip.stretch[0] == "fixed":
            strip.stretch[0] = "scale"
        strip.params["squeezed"] = True


def donor_bays(face, width):
    """Fit contiguous examples, preserving piers, projecting slabs and cell hardware."""
    candidates=[]
    for i,strip in enumerate(face.children):
        if strip.level!="strip": continue
        span=0
        active=False
        for j,s in enumerate(face.children[i:],i):
            span+=s.size[0]*max(1,s.count)
            active|=any(n.level=="element" for n in s.walk())
            score=abs(span-width)/width
            if width>1.3 and not active:score+=2
            if width<1.1 and active:score+=1
            if span>0:candidates.append((score,i,j))
            if span>width*1.6:break
    if candidates:
        _,i,j=min(candidates)
        face.children=face.children[i:j+1]
        squeeze(face)
        for strip in face.children:
            strip.max_size=None
        face.size[0]=width
    return face


def apply_preset(preset: Dict[str, Any], building: BuildingPrism, ahead=None, *, mass_only=False) -> Node:
    """Tree of the preset on another building's walls. ``to_v1`` then draws it."""
    role = roles(building)
    if ahead is not None:
        role={f.index:"front" if abs(np.dot(f.normal,ahead))>.7 else "side" for f in building.facades}
    volume = Node("volume.core", "volume", size=[max(f.length for f in building.facades), building.height])
    roofed: Dict[str, int] = {}
    for facade in building.facades:
        name = role[facade.index] if role[facade.index] in preset["faces"] else next(iter(preset["faces"]))
        if mass_only:
            natural = preset["faces"][name]["size"][0]
            if name in preset["roofs"] and facade.length >= min(3.0,.45*natural):
                roof = Node.from_dict(preset["roofs"][name])
                if roof.layout == "row":
                    roof.params = {"face": facade.index}
                    volume.children.append(roof)
            continue
        face = Node.from_dict(preset["faces"][name])
        natural = face.size[0]
        if building.levels:
            set_floors(face, round(building.levels))
        if facade.length < .76*natural:
            donor_bays(face,facade.length)
        elif facade.length > natural*1.42 and face.layout=="row":
            # Repeat the inner register, retaining a single set of end piers.
            core=face.children[1:-1] or face.children
            step=sum(s.size[0]*s.count for s in core)
            repeats=min(16,round((facade.length-natural)/max(1,step)))
            face.children[-1:-1]=[s.copy() for _ in range(repeats) for s in core]
        try:
            resolve(face, facade.length, building.height)
        except LayoutError:
            squeeze(face)
        face.size = [facade.length, building.height]
        face.params = {"index": facade.index}
        volume.children.append(face)
        if name in preset["roofs"] and facade.length >= min(3.0,.45*natural):
            roof = Node.from_dict(preset["roofs"][name])
            if roof.layout == "row":
                roof.params = {"face": facade.index}
                volume.children.append(roof)
                if name in roofed:
                    face.params["depth_donor_face"] = roofed[name]
                else:
                    roofed[name] = facade.index
    return Node("generic_building", "building", size=list(volume.size), children=[volume])


def collect() -> Dict[str, List[BuildingPrism]]:
    from .v1_run import AREAS, load_area
    found: Dict[str, List[BuildingPrism]] = {name: [] for name in TYPES}
    for area in AREAS:
        buildings, branches = load_area(area)
        for key, building in buildings.items():
            fired = {name for name, _ in branches[key]}
            for preset, (fitters, areas) in TYPES.items():
                if fired & set(fitters) and (not areas or area in areas):
                    found[preset].append(building)
                    break
    return found


def painted(name: str) -> BuildingPrism:
    """A blank square building painted by the v1 fitter of a type that no saved building has."""
    from .. import facade_compact, facade_tower_types as towers
    from ..models import FacadeInfo
    corners, normals = [(0, 0), (22, 0), (22, 22), (0, 22)], [(0, -1), (1, 0), (0, 1), (-1, 0)]
    building = BuildingPrism(
        id=name, footprint_latlon=[], footprint_local=corners, centroid_local=[11, 11], height=34.0, levels=11,
        facades=[FacadeInfo(index=i, p0=p, p1=corners[(i + 1) % 4], normal=normals[i], length=22) for i, p in enumerate(corners)])
    for face in building.facades:
        wall = towers._make_wall_for_face(building, face, 11, None)
        if name.startswith("compact"):
            facade_compact.paint_wall(wall, ("pair", "rib")[face.index % 2], (0.36, 0.36)[face.index % 2],
                                      (0.45, 0.62)[face.index % 2], np.array([200.0, 180.0, 123.0]), 10)
        else:
            towers._paint_diagonal_brick_corner_subface(wall, {}, 34.0, 0.0, 1.0, is_roof_master=face.index % 2 == 0)
        building.facade_elements += wall.details
    return building


def main() -> None:
    out = {}
    for name, buildings in collect().items():
        drawn = not buildings
        out[name] = learn(buildings or [painted(name)])
        if drawn:
            out[name].update(learned_from=[], shown_on=None, note="drawn by v1's painter on a blank 22 m square; never seen in a photo")
        size = sum(Node.from_dict(f).complexity() for f in out[name]["faces"].values())
        print(f"{name}: {len(buildings)} buildings, {size} parts, {len(json.dumps(out[name])) // 1000} kB")
    TARGET.write_text(json.dumps({"presets": out}, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
