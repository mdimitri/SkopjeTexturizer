"""Compile a neighbourhood or a single building to the same prisms as the game pipeline."""

import math
import random

import numpy as np
from shapely.geometry import LineString, Polygon, box

from . import novo
from .cancellation import checkpoint, publish_blocks, report, preview_extent
from .compose import compose, outline, preset, recipes, stand, wall
from .families import representatives, family_id, default_id
from .craft import section, trim
from .designs import source
from .library import load_library
from .massing import clearance_scale, layout_sites, plots, revise, secondary_plots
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
    placement="random",
    plot_types="",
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
    parking_ratio=None,
    single_access=False,
    outbuildings=0,
    garage=0,
    links=2,
    plaza=0,
    grade=0,
    bend=0,
    district="",
    district_fit="adaptive",
    skyline="avenue",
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
    _skyline=None,
    adjustments=None,
    **layout,
):
    # Detail-dependent diagnostics are external to the shared site parameters.
    name, secondary = default_id(name), default_id(secondary)
    if adjustments is None:
        adjustments = []
    if district:
        opts = locals().copy()
        opts.update(opts.pop("layout"))
        from .districts import generate_district

        return generate_district(opts)
    from .programmes import BRIEFS, REGISTERS

    lib = load_library()
    # Retain exact survey parts when the requested design fits the native generator.
    adaptive = set()
    explicit_design = (revision or around or kit or lift or register or rear or side or roof
                or rise != 1 or construction or motif or detail or front_angle is not None
                or joinery != "original" or treatment != "baseline" or finish != "graphite"
                or layout.get("adaptive_recipe"))
    from .novo import segments, massing
    sequences={}
    def prototype(key, floors=None, span=None, length=None):
        if key in novo.MEMBERS:
            s = novo.MEMBERS[key]
            w, d = s["size"]
            rule=novo.recipe(key)["layout"]["segments"]
            requested=(span or w,length or d)
            span,length=segments.dimensions(rule,*requested)
            if rule["special"]=="dome":
                # Drum and cross are fixed-size assemblies. Keep the nave
                # within their supported extent instead of swallowing them.
                span,length=min(span,w*1.65),min(length,d*1.65)
            if (span,length)!=requested:
                adjustments.append(dict(id="fit.minimum_core_dimensions",parts=1,width=span,depth=length))
            indices=sequences[key]=segments.order(rule,span)
            target = int(floors or s["levels"])
            n = min(rule["maxLevels"],novo.storeys(s, target))
            # Keep the requested lot. Avoid needle-like residential variants
            # when the circulation core cannot grow with additional storeys.
            if n>s["levels"]:
                pitch=novo.recipe(key)["layout"]["storeys"]["pitch"]
                rise=6*min(span,length) if s["residential"] else min(2*min(span,length),3*s["height"])
                capacity=int((rise-s["height"])/pitch)+s["levels"]
                n=min(n,max(s["levels"],capacity))
            if n != target:
                adjustments.append({"id": "fit.storeys_for_survey_style", "parts": n})
            height = s["height"] + novo.recipe(key)["layout"]["storeys"]["pitch"] * (n - s["levels"])
            if explicit_design or (changes and not massing.eligible(key,n,span,length)):
                if rule["special"]!="canopy":
                    height=max(n*2.35,rule["eave"]+novo.recipe(key)["layout"]["storeys"]["pitch"]*(n-s["levels"]))
                adaptive.add(key)
                design = novo.recipe(key)
                if indices:
                    design=dict(design,outline=segments.plan(novo.build(key,n,indices),dict(height=height)))
                ring = novo.footprint(design, span, length)
                return design, stand(ring, height, n, key), w, d
            design = {"class": "point_tower" if n >= 10 else "long_slab_block"}
            return design, stand(outline("bar", span or w, length or d), height, n, key), w, d
        design = preset(key) if key in recipes() else lib.presets[key]
        if key in recipes():
            w, d = design["size"]
        else:
            w = max(design["faces"].get("front", {"size": [22]})["size"][0], 8)
            d = min(w, 16)
        n = floors or round(sum(design["levels"]) / 2)
        building = stand(outline(design.get("plan", "bar"), span or w, length or d),
                         n * design.get("storey", 3.0), n, key)
        return design, building, w, d

    spec, base, w, d = prototype(name, levels, width, depth)
    layout.pop("adaptive_recipe", False)
    rng = random.Random(seed)
    root = Node(
        "generic_neighbourhood",
        "neighbourhood",
        params={"pattern": pattern, "seed": seed},
    )
    buildings, records = [], []
    alternatives = (
        [
            key
            for key in representatives()
            if preset(key)["class"] == spec.get("class", "point_tower") and family_id(key) != family_id(name)
        ]
        if mix and not secondary
        else []
    )
    templates = {}
    if pattern and (mix or plot_types) and (secondary or alternatives):
        partner = secondary or rng.choice(alternatives)
        sites = layout_sites(pattern, layout.get("repeat", 1), layout.get("urban", False),
                             layout.get("district_rows", 1))
        if plot_types:
            # District bands repeat the same local assignment on mirrored rows.
            assigned = {i for i in range(len(sites)) if plot_types[i % len(plot_types)] == "2"}
        else:
            assigned = secondary_plots(sites, mix, placement, seed)
        other = prototype(partner)[1]
        templates = dict.fromkeys(assigned, other)
        root.params["secondary_plots"] = sorted(assigned)
    lots = plots(
        base,
        pattern,
        seed=seed,
        clearance=min(width or w, depth or d) * 0.7 if revision else 0,
        templates=templates,
        **layout,
    )
    if _skyline:
        _skyline(lots)
    groups = []
    for index, lot in enumerate(lots):
        checkpoint()
        address=templates.get(index,base).id
        guard=novo.recipe(address)["layout"]["segments"] if address in novo.MEMBERS else None
        groups.append(revise(lot, mode, intensity, revision, breadth, projection,
                             annex_height, face_start, stepping, survey=guard) if revision else ([lot], []))
    if pattern and revision:
        from shapely.ops import unary_union

        # A large wing can exceed the initial reserve. Space entire groups
        # together so the plot map, camera extent and annexes remain aligned.
        bodies = [unary_union([Polygon(p.footprint_local) for p in parts]) for parts,_ in groups]
        extra = clearance_scale([lot.centroid_local for lot in lots], bodies, .3) - 1
        if extra:
            for i,lot in enumerate(lots):
                dx,dy = (v*extra for v in lot.centroid_local)
                def moved(p):
                    return stand([[x+dx,y+dy] for x,y in p.footprint_local], p.height, p.levels, p.id)
                lots[i] = moved(lot)
                parts,features = groups[i]
                groups[i] = ([moved(p) for p in parts], features)
    if pattern and not _cell:
        preview_extent([p for parts,_ in groups for p in parts])
        root.params["plot_rings"] = [lot.footprint_local for lot in lots]
    for k, (parts,features) in enumerate(groups):
        checkpoint()
        lot = lots[k]
        selected = templates.get(k, base).id
        if revision and len(features) < intensity:
            adjustments.append(
                {"id": "fit.skipped_intersection", "parts": intensity - len(features)}
            )
        records.extend({"id": f"structure.{feature}"} for feature in features)
        parent_splice=None
        for j, building in enumerate(parts):
            checkpoint()
            if selected in novo.MEMBERS:
                s = novo.MEMBERS[selected]
                if not j and sequences[selected]:
                    object.__setattr__(building,"_sequence",sequences[selected])
                root.params.setdefault("survey_models", {}).setdefault(selected,
                    "recipe" if selected in adaptive else "survey")
            hybrid = selected in adaptive and not j and not simplified and novo.recipe(selected)["layout"]["interventions"]["retainParent"]
            if selected in novo.MEMBERS and selected not in adaptive:
                n = novo.storeys(s, building.levels)
                building.levels = n
                building.height = building.osm_height = s["height"] + novo.recipe(selected)["layout"]["storeys"]["pitch"] * (n - s["levels"])
                root.children.append(Node("generic_building", "building", params=dict(study=selected, lot=k, levels=n)))
                if not simplified:
                    object.__setattr__(building, "_novo", (selected, n))
                buildings.append(building)
                if pattern and not _cell:
                    report("Building plots", k + 1, len(lots))
                continue
            local_seed = seed + 97 * k + j
            if selected in adaptive or selected in recipes():
                design = dict(novo.recipe(selected)) if selected in adaptive else preset(selected)
                if selected in adaptive and (not j or design["layout"]["interventions"]["inheritAnnex"]):
                    design["storey"] = design["layout"]["storeys"]["pitch"]
                if selected in adaptive and finish != "graphite":
                    from .skyline import METALS
                    design["colors"] = dict(design["colors"], roof=METALS[finish], metal=METALS[finish], tile=METALS[finish])
                era, kind = design["era"], design["class"]
                if j:
                    design = dict(design, volumes=None)
                for role, override in (("back", rear), ("side", side)):
                    if override:
                        design[role] = {"pattern": f"({override})*"}
                        if role == "side":
                            design.pop("left", None)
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
                tree = compose(design, building, front=direction, mass_only=simplified)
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
                            dict(design, volumes=None), building, front=direction, mass_only=simplified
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
                tree = apply_preset(lib.presets[selected], building, direction, mass_only=simplified)
                if register or side or rear or front_angle is not None or (roof and roof not in CROWNS):
                    # Library wall strips and roof profiles share palette roles absent from some presets.
                    tree.palette = {**source()["palette"], **tree.palette}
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
                detail or treatment != "baseline" or site != "baseline" or joinery != "original"
            ):
                trim(tree, detail, joinery, site)
            section(tree, construction, lib)
            tree.params.update(study=selected, lot=k)
            root.children.append(tree)
            if simplified:
                for v in tree.children:
                    v.children = [c for c in v.children if c.level == "roof"]
            checkpoint()
            if hybrid and (changes or kit):
                for part in tree.walk():
                    if part.params.get("modification") and part.level=="element":
                        part.params.setdefault("rectangular",True)
                        part.params.setdefault("model_id","alteration."+part.params["modification"])
            blocks = to_prisms(tree, building)
            if j and parent_splice is not None and blocks:
                # The grammar snaps the annex to its final floor elevations.
                parent_splice["contacts"][j-1]["height"]=max(b.height for b in blocks)
            if revision and selected in adaptive and not simplified:
                guard=design["layout"]["segments"]
                for edited in blocks:
                    gaps=segments.conflicts(edited,[p for p in parts if p is not building],guard["terraceClearance"])
                    if gaps:
                        object.__setattr__(edited,"_tight_faces",gaps)
                        for face in edited.facades:
                            if face.index in gaps:
                                face.pieces=face.pieces[:1]
                                for piece in face.pieces:
                                    piece.u0=piece.v0=piece.offset_m=0
                                    piece.u1=piece.v1=1
                                    piece.color_rgb=design["colors"]["wall"]
                        adjustments.append(dict(id="fit.facing_wall_clearance",parts=len(gaps)))
                        # Avoid orphan railings, sills or trim on blank returns.
                        edited.facade_elements=[e for e in edited.facade_elements if
                            e.facade_index not in gaps or e.mount!="facade" or
                            (gaps[e.facade_index]>=guard["windowClearance"] and
                             e.family in ("window","door") and e.depth<.32)]
            for block in blocks:
                if selected in adaptive and not simplified:
                    from .novo.assemblies import detail as survey_detail
                    survey_detail(block, design, joinery != "original")
                change_roof = bool(roof or rise!=1)
                if selected in adaptive and design.get("roof") == "hip" and not simplified and (not hybrid or change_roof):
                    object.__setattr__(block, "_hip", (rise, tree.palette["roof"]))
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
                if revision and not simplified and (selected in adaptive or selected in recipes()):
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
                tight=getattr(block,"_tight_faces",{})
                if tight:
                    # Later study motifs and fitted hardware must respect the same clearance.
                    block.facade_elements=[e for e in block.facade_elements if
                        e.facade_index not in tight or e.mount!="facade" or
                        (tight[e.facade_index]>=guard["windowClearance"] and
                         (e.family in ("window","door") or e.model_id.startswith("novo.")) and e.depth<.32)]
                if hybrid:
                    object.__setattr__(block,"_sequence",sequences[selected])
                    from .novo.interventions import splice
                    roles = {role for role, value in (("front",register),("side",side),("back",rear)) if value}
                    if construction or front_angle is not None:
                        roles.update(("front","side","back"))
                    splice(block,templates.get(k,base),lot,design,selected,
                           novo.storeys(s,block.levels),roles,front_angle,change_roof,parts[1:])
                    parent_splice=block._splice
                    from .craft import FINISH
                    block._splice.update(automaticPlan=not (revision or roles or kit or lift or motif or change_roof),
                                         hardware=detail, trim=FINISH[joinery][2] if joinery!="original" else None,
                                         metal=design["colors"]["roof"] if finish!="graphite" else None)
                    root.params["survey_models"][selected]="edited"
                if (revision and parent_splice and not change_roof and not simplified
                        and not (register or side or rear or construction or front_angle is not None)):
                    from .novo.wings import prepare
                    prepare(block,lot,selected,bool(j),parent_splice)
                if simplified:
                    for f in block.facades:
                        f.main_color_rgb = tree.palette.get("wall", [192, 188, 179])
            buildings.extend(blocks)
            if pattern and not _cell:
                report("Building plots", k + 1, len(lots))
                publish_blocks(len(buildings), blocks)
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
    if (pattern or single_access) and not _cell:
        from .public_space import landscape

        if (
            pattern
            or access
            or single_access
            or parking
            or parking_ratio is not None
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
                    pt for layer in ("road", "walk", "parking", "plazas", "grass")
                    for r in public.get(layer, []) for pt in r[0]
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
