"""Compile a neighbourhood or a single building to the same prisms as the game pipeline."""

import math
import random

import numpy as np
from shapely.geometry import LineString, Polygon, box

from .cancellation import checkpoint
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
    padded = [p.buffer(0.001) for p in polygons]
    exposed = 0.0
    for i, b in enumerate(blocks):
        checkpoint()
        blocked = {}
        for face in b.facades:
            line = LineString([face.p0, face.p1])
            blockers = []
            for j, other in enumerate(polygons):
                if i == j or not padded[j].intersects(line):
                    continue
                # Probe just outside the wall. Coincident exterior boundaries on
                # stepped buildings belong to the tallest, with a stable tie break.
                if polygons[i].intersection(other).area > 0.005 and (
                    blocks[j].height,
                    j,
                ) < (b.height, i):
                    continue
                hit = line.intersection(padded[j])
                for piece in getattr(hit, "geoms", [hit]):
                    if piece.length < 0.01:
                        continue
                    from shapely.geometry import Point

                    u, v = sorted(
                        line.project(Point(pt))
                        for pt in [piece.coords[0], piece.coords[-1]]
                    )
                    blockers.append(box(u, 0, v, min(b.height, blocks[j].height)))
            exposed += face.length * b.height
            if blockers:
                from shapely.ops import unary_union

                blocked[face.index] = unary_union(blockers)
                exposed -= blocked[face.index].area
        if blocked:
            lengths = {f.index: f.length for f in b.facades}

            def visible(e, blocked=blocked, lengths=lengths, b=b):
                if (
                    e.facade_index not in blocked
                    or e.category in ("Roof", "Surroundings")
                    or e.mount == "roof"
                ):
                    return True
                u, v = e.u * lengths[e.facade_index], e.v * b.height
                mask = blocked[e.facade_index]
                if e.family in ("window", "door", "projection"):
                    # An opening bisected by a party wall is unusable, even with its centre outside.
                    a, c = 0.48 * e.width, 0.48 * e.height
                    return not mask.intersects(box(u - a, v - c, u + a, v + c))
                return not mask.covers(Point(u, v))

            b.facade_elements = [e for e in b.facade_elements if visible(e)]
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
    stepping="natural",
    intensity=2,
    roof="",
    rise=1.0,
    finish="graphite",
    detail=0,
    joinery="original",
    treatment="baseline",
    site="baseline",
    pattern="",
    kit="",
    profile="slim",
    interval=1,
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
    zones="",
    spine=0,
    cross_axis=1,
    access="",
    edge="contour",
    parking=0,
    outbuildings=0,
    garage=0,
    links=2,
    plaza=0,
    grade=0,
    bend=0,
    district="",
    boulevard=18,
    median=3,
    service=5,
    margin=7,
    stretch=1,
    amenity="",
    yard_detail=5,
    yard_scale=1,
    lift=0,
    register="",
    tiers=5,
    modules=2,
    setback=0.12,
    _cell=False,
    adjustments=None,
    **layout,
):
    # Detail-dependent diagnostics are external to the shared site parameters.
    if adjustments is None:
        adjustments = []
    if district:
        opts = locals().copy()
        opts.update(opts.pop("layout"))
        from .districts import generate_district

        return generate_district(opts)
    from .programmes import BRIEFS, REGISTERS

    lib = load_library()
    spec = preset(name) if name in recipes() else lib.presets[name]
    if name in recipes():
        w, d = spec["size"]
    else:
        w = max(spec["faces"].get("front", {"size": [22]})["size"][0], 8)
        d = min(w, 16)
    n = levels or round(sum(spec["levels"]) / 2)
    base = stand(
        outline(spec.get("plan", "bar"), width or w, depth or d),
        n * spec.get("storey", 3.0),
        n,
        name,
    )
    rng = random.Random(seed)
    root = Node(
        "generic_neighbourhood",
        "neighbourhood",
        params={"pattern": pattern, "seed": seed},
    )
    buildings, records = [], []
    lots = plots(
        base,
        pattern,
        seed=seed,
        clearance=min(width or w, depth or d) * 0.7 if revision else 0,
        **layout,
    )
    alternatives = (
        [
            key
            for key in recipes()
            if preset(key)["class"] == spec.get("class", "point_tower") and key != name
        ]
        if mix and not secondary
        else []
    )
    occupied = []
    for k, lot in enumerate(lots):
        checkpoint()
        selected = name
        if k and rng.random() < mix:
            selected = secondary or (rng.choice(alternatives) if alternatives else name)
        parts, features = (
            revise(
                lot,
                mode,
                intensity,
                revision,
                breadth,
                projection,
                annex_height,
                face_start,
                stepping,
            )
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
                parts = [
                    stand(
                        [[x + shift, y] for x, y in p.footprint_local],
                        p.height,
                        p.levels,
                        p.id,
                    )
                    for p in parts
                ]
            occupied.append(union.buffer(0.3))
        if revision and len(features) < intensity:
            adjustments.append(
                {"id": "fit.skipped_intersection", "parts": intensity - len(features)}
            )
        records.extend({"id": f"structure.{feature}"} for feature in features)
        for j, building in enumerate(parts):
            checkpoint()
            local_seed = seed + 97 * k + j
            if selected in recipes():
                design = preset(selected)
                era, kind = design["era"], design["class"]
                if j:
                    design = dict(design, volumes=None)
                for role, override in (("back", rear), ("side", side)):
                    if override:
                        design[role] = {"pattern": f"({override})*"}
                        design["volumes"] = [
                            {**v, role: design[role]}
                            for v in design.get("volumes") or []
                        ]
                if lift:
                    # Shopfronts and entrance stairs cannot occupy the elevated floor.
                    def raised(spec):
                        return {
                            **spec,
                            **{
                                role: {**spec[role], "ground": None}
                                for role in ("front", "back", "side")
                                if spec.get(role)
                            },
                        }

                    design = raised(design)
                    design["volumes"] = [raised(v) for v in design.get("volumes") or []]
                if register:
                    front = {**design["front"], "pattern": f"({REGISTERS[register]})*"}
                    design = dict(
                        design,
                        front=front,
                        volumes=[
                            dict(v, front=front) for v in design.get("volumes") or []
                        ],
                    )
                if roof:
                    design["roof"] = None if roof in CROWNS else roof
                    design["volumes"] = [
                        {**v, "roof": design["roof"]}
                        for v in design.get("volumes") or []
                    ]
                direction = (
                    None
                    if front_angle is None
                    else [
                        math.sin(math.radians(front_angle)),
                        -math.cos(math.radians(front_angle)),
                    ]
                )
                tree = compose(design, building, front=direction)
                if design.get("volumes") and (
                    not tree.children or (revision and mode != "block")
                ):
                    from shapely.ops import unary_union

                    covered = unary_union(
                        [
                            Polygon(v.params.get("outline", building.footprint_local))
                            for v in tree.children
                        ]
                    )
                    if (
                        Polygon(building.footprint_local).difference(covered).area
                        > 0.05
                    ):
                        tree = compose(
                            dict(design, volumes=None), building, front=direction
                        )
                        adjustments.append({"id": "fit.continuous_envelope"})
            else:
                era, kind = "late_socialist", "point_tower"
                direction = (
                    None
                    if front_angle is None
                    else [
                        math.sin(math.radians(front_angle)),
                        -math.cos(math.radians(front_angle)),
                    ]
                )
                tree = apply_preset(lib.presets[selected], building, direction)
                if register or side or rear or front_angle is not None:
                    ahead = (
                        np.array(max(building.facades, key=lambda f: f.length).normal)
                        if front_angle is None
                        else np.array(
                            [
                                math.sin(math.radians(front_angle)),
                                -math.cos(math.radians(front_angle)),
                            ]
                        )
                    )
                    tree.palette = {**source()["palette"], **tree.palette}
                    volume = tree.children[0]
                    for pos, node in enumerate(volume.children):
                        if node.level != "face":
                            continue
                        f = building.facades[node.params["index"]]
                        dot = np.dot(f.normal, ahead)
                        override = rear if dot < -0.6 else side if dot <= 0.6 else ""
                        if register and dot > 0.6:
                            override = REGISTERS[register]
                        if override:
                            volume.children[pos] = wall(
                                {"front": {"pattern": f"({override})*"}},
                                f,
                                ahead,
                                round(building.levels),
                                building.height / round(building.levels),
                                building.height,
                            )
                if roof:
                    from .roofs import roof as make_roof

                    volume = tree.children[0]
                    volume.children = [
                        node for node in volume.children if node.level != "roof"
                    ]
                    if roof not in CROWNS:
                        volume.children.append(make_roof("roof." + roof))
            if roof not in CROWNS and rise != 1:
                for node in tree.walk():
                    if node.level == "roof" and "rise" in node.params:
                        node.params["rise"] *= rise
            if (changes or kit) and not simplified:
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
                    roof_reserved=bool(roof),
                    kit=kit,
                    profile=profile,
                    interval=interval,
                )
                if kit and not any(e["id"] == "mount_" + kit for e in edits):
                    adjustments.append({"id": "fit.no_compatible_bays_for_" + kit})
                records.extend(edits)
            if around and not simplified and not j:
                neighbours = [q.footprint_local for q in lots if q is not lot] + [
                    q.footprint_local for q in parts[1:]
                ]
                tree, items = surround(
                    tree,
                    building,
                    lib,
                    kind,
                    local_seed,
                    neighbours=neighbours,
                    density=density,
                    section=construction,
                )
                records.extend(items)
            if not simplified and (
                detail or treatment != "baseline" or site != "baseline"
            ):
                trim(tree, detail, joinery, site)
            section(tree, construction, lib)
            tree.params.update(study=selected, lot=k)
            root.children.append(tree)
            if simplified:
                for v in tree.children:
                    v.children = [c for c in v.children if c.level == "roof"]
            checkpoint()
            blocks = to_prisms(tree, building)
            for block in blocks:
                if roof in CROWNS:
                    block.facade_elements.extend(
                        crown(
                            block,
                            roof,
                            rise,
                            finish,
                            local_seed,
                            tiers,
                            modules,
                            setback,
                        )
                    )
                if revision and not simplified and selected in recipes():
                    from .guards import returns

                    n_filled = returns(block)
                    if n_filled:
                        adjustments.append(
                            {"id": "fit.return_panels", "parts": n_filled}
                        )
                if motif and not simplified:
                    placed = apply_study(
                        block, motif, study_face, bays, relief, local_seed
                    )
                    if placed:
                        records.append({"id": "study." + motif, "parts": placed})
                if simplified:
                    for f in block.facades:
                        f.main_color_rgb = tree.palette.get("wall", [192, 188, 179])
            buildings.extend(blocks)
    root.params["exposed_m2"] = contacts(buildings)
    from .guards import fixtures

    for block in buildings:
        checkpoint()
        if lift:
            # Surroundings use a host wall frame but stay anchored at grade.
            for e in block.facade_elements:
                if e.category == "Surroundings":
                    e.v -= lift / block.height
        fixed = fixtures(block)
        if fixed:
            adjustments.append({"id": "fit.fixture_clearance", "parts": fixed})
    if pattern and not _cell:
        from .public_space import landscape

        if (
            access
            or parking
            or outbuildings
            or garage
            or plaza
            or edge != "contour"
            or links != 2
        ):
            from .estates import estate

            root.params["site"] = estate(buildings, locals())
        else:
            root.params["site"] = landscape(
                buildings, road, walk, green, tree_spacing, seed, street_detail
            )
    if not _cell:
        from .commons import pilotis, sitekit, yard

        if not amenity and name in BRIEFS:
            amenity = BRIEFS[name][-1]
        if lift or amenity not in ("", "off"):
            public = sitekit(root.params.get("site"))
            root.params["site"] = public
            if lift:
                pilotis(public, buildings, lift)
            if amenity not in ("", "off"):
                from shapely.geometry import MultiPoint

                pts = [p for b in buildings for p in b.footprint_local] + [
                    pt for r in public["road"] for pt in r[0]
                ]
                a, b, c, d = MultiPoint(pts).bounds
                yard(
                    public,
                    amenity,
                    (a + c) / 2,
                    b - 16 * yard_scale - 2,
                    yard_scale,
                    yard_detail,
                )
    root.params["lots"] = len(lots)
    return root, buildings, records
