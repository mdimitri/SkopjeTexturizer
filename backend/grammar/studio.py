"""Compile a neighbourhood or a single building to the same prisms as the game pipeline."""

import math
import random

import numpy as np
from shapely.geometry import LineString, Polygon

from .compose import compose, outline, preset, recipes, stand, wall
from .craft import section, trim
from .designs import source
from .library import load_library
from .massing import plots, revise
from .modifications import modify_with_finish
from .node import Node
from .observations import apply as apply_study
from .presets import apply_preset
from .skyline import CROWNS, crown
from .surroundings import surround
from .volumes import to_prisms


def contacts(blocks):
    """Report exposed wall m², and prune façade fixtures buried in adjoining solids."""
    polygons = [Polygon(b.footprint_local).buffer(0) for b in blocks]
    exposed = 0.0
    for i, b in enumerate(blocks):
        blocked = {}
        for face in b.facades:
            line = LineString([face.p0, face.p1])
            blockers = []
            for j, other in enumerate(polygons):
                if i == j or not other.intersects(line):
                    continue
                # Probe just outside the wall. Coincident exterior boundaries on
                # stepped buildings belong to the tallest, with a stable tie break.
                if polygons[i].intersection(other).area > 0.005 and (blocks[j].height, j) < (b.height, i):
                    continue
                hit = line.intersection(other.buffer(0.001))
                for piece in getattr(hit, "geoms", [hit]):
                    if piece.length < 0.01:
                        continue
                    from shapely.geometry import Point, box

                    u, v = sorted(line.project(Point(pt)) for pt in [piece.coords[0], piece.coords[-1]])
                    blockers.append(box(u, 0, v, min(b.height, blocks[j].height)))
            exposed += face.length * b.height
            if blockers:
                from shapely.ops import unary_union

                blocked[face.index] = unary_union(blockers)
                exposed -= blocked[face.index].area
        if blocked:
            lengths = {f.index: f.length for f in b.facades}
            b.facade_elements = [
                e
                for e in b.facade_elements
                if e.facade_index not in blocked
                or not blocked[e.facade_index].covers(Point(e.u * lengths[e.facade_index], e.v * b.height))
            ]
    return round(exposed, 1)


def generate(
    name,
    levels,
    width,
    depth,
    changes,
    around,
    seed,
    *,
    revision=0,
    mode="mixed",
    intensity=2,
    roof="",
    rise=1.0,
    finish="graphite",
    detail=0,
    joinery="original",
    treatment="baseline",
    site="baseline",
    pattern="",
    simplified=False,
    mix=0.0,
    density=1.0,
    coherence=0.2,
    secondary="",
    rear="",
    side="",
    motif="",
    study_face=-1,
    bays=1.0,
    relief=1.0,
    construction="",
    front_angle=None,
    breadth=1.0,
    projection=1.0,
    annex_height=0.0,
    face_start=0,
    road=6.0,
    walk=1.8,
    green=0.4,
    tree_spacing=8.0,
    street_detail=1,
    **layout,
):
    lib = load_library()
    spec = preset(name) if name in recipes() else lib.presets[name]
    if name in recipes():
        w, d = spec["size"]
    else:
        w = max(spec["faces"].get("front", {"size": [22]})["size"][0], 8)
        d = min(w, 16)
    n = levels or round(sum(spec["levels"]) / 2)
    base = stand(outline(spec.get("plan", "bar"), width or w, depth or d), n * spec.get("storey", 3.0), n, name)
    rng = random.Random(seed)
    root = Node("generic_neighbourhood", "neighbourhood", params={"pattern": pattern, "seed": seed})
    buildings, records = [], []
    lots = plots(base, pattern, seed=seed, clearance=min(width or w, depth or d) * 0.7 if revision else 0, **layout)
    alternatives = (
        [key for key in recipes() if preset(key)["class"] == spec.get("class", "point_tower") and key != name]
        if mix
        else []
    )
    occupied = []
    for k, lot in enumerate(lots):
        selected = name
        if k and rng.random() < mix:
            selected = secondary or (rng.choice(alternatives) if alternatives else name)
        parts, features = (
            revise(lot, mode, intensity, revision, breadth, projection, annex_height, face_start)
            if revision
            else ([lot], [])
        )
        # Large projections can outgrow the gap reserved in the original lot plan.
        if pattern and revision:
            from shapely.affinity import translate
            from shapely.ops import unary_union

            union = unary_union([Polygon(p.footprint_local) for p in parts])
            shift = 0.0
            while any(union.intersects(neighbour) for neighbour in occupied):
                distance = max(w * 0.1, 1.0)
                union = translate(union, xoff=distance)
                shift += distance
            if shift:
                parts = [stand([[x + shift, y] for x, y in p.footprint_local], p.height, p.levels, p.id) for p in parts]
            occupied.append(union.buffer(0.3))
        records.extend({"id": f"structure.{feature}"} for feature in features)
        for j, building in enumerate(parts):
            local_seed = seed + 97 * k + j
            if selected in recipes():
                design = preset(selected)
                era, kind = design["era"], design["class"]
                if revision and (j or mode != "block"):
                    design = dict(design, volumes=None, roof="flat_parapet_coping")
                for role, override in (("back", rear), ("side", side)):
                    if override:
                        design[role] = {"pattern": f"({override})*"}
                if roof:
                    design["roof"] = None if roof in CROWNS else roof
                    design["volumes"] = [{**v, "roof": design["roof"]} for v in design.get("volumes") or []]
                direction = (
                    None
                    if front_angle is None
                    else [math.sin(math.radians(front_angle)), -math.cos(math.radians(front_angle))]
                )
                tree = compose(design, building, front=direction)
            else:
                era, kind = "late_socialist", "point_tower"
                tree = apply_preset(lib.presets[selected], building)
                if side or rear or front_angle is not None:
                    ahead = (
                        np.array(max(building.facades, key=lambda f: f.length).normal)
                        if front_angle is None
                        else np.array([math.sin(math.radians(front_angle)), -math.cos(math.radians(front_angle))])
                    )
                    tree.palette = {**source()["palette"], **tree.palette}
                    volume = tree.children[0]
                    for pos, node in enumerate(volume.children):
                        if node.level != "face":
                            continue
                        f = building.facades[node.params["index"]]
                        dot = np.dot(f.normal, ahead)
                        override = rear if dot < -0.6 else side if dot <= 0.6 else ""
                        if override:
                            volume.children[pos] = wall(
                                {"front": {"pattern": f"({override})*"}},
                                f,
                                ahead,
                                building.levels,
                                building.height / building.levels,
                                building.height,
                            )
                if roof:
                    from .roofs import roof as make_roof

                    volume = tree.children[0]
                    volume.children = [node for node in volume.children if node.level != "roof"]
                    if roof not in CROWNS:
                        volume.children.append(make_roof("roof." + roof))
            if roof not in CROWNS and rise != 1:
                for node in tree.walk():
                    if node.level == "roof" and "rise" in node.params:
                        node.params["rise"] *= rise
            if changes and not simplified:
                tree, edits = modify_with_finish(
                    treatment,
                    tree,
                    building,
                    lib,
                    era=era,
                    building_class=kind,
                    intensity=changes,
                    seed=local_seed,
                    coherence=coherence,
                )
                records.extend(edits)
            if around and not simplified and not j:
                neighbours = [q.footprint_local for q in lots if q is not lot] + [q.footprint_local for q in parts[1:]]
                tree, items = surround(
                    tree, building, lib, kind, local_seed, neighbours=neighbours, density=density, section=construction
                )
                records.extend(items)
            if not simplified and (detail or treatment != "baseline" or site != "baseline"):
                trim(tree, detail, joinery, site)
            section(tree, construction, lib)
            tree.params.update(study=selected, lot=k)
            root.children.append(tree)
            if simplified:
                for v in tree.children:
                    v.children = [c for c in v.children if c.level == "roof"]
            blocks = to_prisms(tree, building)
            for block in blocks:
                if roof in CROWNS:
                    block.facade_elements.extend(crown(block, roof, rise, finish, local_seed))
                if motif and not simplified:
                    placed = apply_study(block, motif, study_face, bays, relief, local_seed)
                    if placed:
                        records.append({"id": "study." + motif, "parts": placed})
                if simplified:
                    for f in block.facades:
                        f.main_color_rgb = tree.palette.get("wall", [192, 188, 179])
            buildings.extend(blocks)
    root.params["exposed_m2"] = contacts(buildings)
    if pattern:
        from .public_space import landscape

        root.params["site"] = landscape(buildings, road, walk, green, tree_spacing, seed, street_detail)
    root.params["lots"] = len(lots)
    return root, buildings, records
