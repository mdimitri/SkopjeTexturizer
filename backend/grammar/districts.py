"""Districts assemble complete local plans in variable-width street blocks."""

import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from .cancellation import checkpoint
from .commons import frame, pilotis, sitekit, yard
from .node import Node

# Uppercase residential ensembles; lowercase programme or public space.
PLANS = {
    "lisice_green_axis": "TgT/RsR/PbP",
    "aerodrom_pairs": "PgP/TkT/RfR",
    "school_spine": "RsR/EpE/TbT",
    "twin_nurseries": "PkR/gTg/RkP",
    "central_sports": "RThR/PbfP/EsTE",
    "park_fingers": "TgRgT/PsPbk",
    "tower_gates": "TgT/PsP/TfT",
    "civic_belt": "RRR/sgh/TPP",
    "boulevard_schools": "TsPkT/RgfbR",
    "garden_courts": "EgE/PkP/EpE",
    "perimeter_islands": "EgP/EbE/PsE",
    "corner_towers": "TRT/gsg/TbT",
    "open_commons": "PgR/gbg/RkP",
    "stepped_edges": "SgS/PsP/SfS",
    "parallel_frames": "RgR/RhR/RbR",
    "court_chain": "EEg/Pks/gbE",
    "gateway_square": "TpT/EgE/RmR",
    "civic_corners": "sRT/Pgp/Thk",
    "split_forum": "PpR/Tug/RbP",
    "shared_threshold": "EmT/pgs/TRE",
    "linear_park": "RTE/ggg/ksP",
    "orchard_edge": "ogo/RkR/TbT",
    "sports_green": "TgP/bgf/RhT",
    "diagonal_gardens": "gPk/TgP/bRg",
    "school_meadow": "skg/ggP/RTR",
    "transit_grove": "TmT/ogo/PsP",
    "long_green": "PTgRP/RsgkT/PbgPR",
    "market_green": "PmR/ogp/RsT",
    "field_chain": "TbfR/PghP",
    "protected_play": "RkR/EyE/TgT",
    "campus_walk": "TuT/pxg/RhR",
    "library_axis": "PlP/TgT/RpR",
    "workshop_row": "Ruw/PxT/gfP",
    "garden_steps": "SgP/Sok/SbT",
    "hill_courts": "SoS/EgE/PsP",
    "arcade_lane": "Rmx/pgP/TsT",
    "courts_and_decks": "ExE/Pgp/TuT",
    "terrace_market": "SmS/PgP/RhR",
    "crossing_park": "PxT/pgp/TsP",
    "faculty_green": "uTw/pgx/PhP",
}
LOCAL = {
    "T": "tower_park_paired",
    "P": "shared_green_parallel",
    "R": "market_walk_ribbon",
    "S": "slope_terraced",
    "E": "shared_green_enclave",
}
CIVIC = {
    "s": "primary_school_court",
    "k": "garden_kindergarten",
    "u": "university_forum",
    "h": "sports_hall_gallery",
    "m": "terrace_mall",
    "l": "reading_rotunda",
    "w": "faculty_workshops",
}
OPEN = {
    "g": "garden",
    "o": "orchard",
    "p": "forum",
    "b": "basketball",
    "f": "futsal",
    "x": "passage",
    "y": "playground",
}


from .constellations import OUTLINES, plans

PLANS.update(plans())
ZONES = LOCAL | CIVIC | OPEN


def valid_zones(plan, zones):
    if not zones:
        return True
    if not plan:
        return False
    rows = zones.split("/")
    return (
        len(rows) == len(PLANS[plan].split("/"))
        and all(len(r) == len(PLANS[plan].split("/")[0]) for r in rows)
        and all(k in ZONES for r in rows for k in r)
        and any(k in LOCAL or k in CIVIC for r in rows for k in r)
    )


def generate_district(opts):
    from .studio import generate

    plan = opts.pop("district")
    rows = (opts.pop("zones") or PLANS[plan]).split("/")
    nx, ny = len(rows[0]), len(rows)
    organic = (
        plan in OUTLINES
        or opts["access"]
        or opts["edge"] != "contour"
        or any(
            opts[k]
            for k in ("grade", "bend", "outbuildings", "parking", "garage", "plaza")
        )
        or opts["links"] != 2
    )
    sites = OUTLINES.get(plan) or [
        (i - nx / 2 + 0.5, j - ny / 2 + 0.5, 0, 1) for j in range(ny) for i in range(nx)
    ]
    root = Node(
        "generic_district",
        "district",
        params={"district": plan, "plan": rows, "lots": 0, "exposed_m2": 0},
    )
    site = sitekit()
    root.params["site"] = site
    put = frame(site)
    blocks, records, cells = [], [], []
    walk, road, service, major, median = [
        opts[k] for k in ("walk", "road", "service", "boulevard", "median")
    ]
    pad = opts["margin"] + walk
    scale = opts["yard_scale"]
    widths = [max(36 * opts["stretch"], 52 * scale) + 2 * pad] * nx
    depths = [32 * scale + 2 * pad] * ny
    for j, row in enumerate(rows):
        for i, key in enumerate(row):
            checkpoint()
            if key in OPEN:
                continue
            local = dict(
                opts, seed=opts["seed"] + j * nx + i, amenity="off", _cell=True
            )
            if key in CIVIC:
                local.update(
                    name=CIVIC[key], pattern="", levels=None, width=None, depth=None
                )
            else:
                local["pattern"] = opts["pattern"] or LOCAL[key]
                if organic:
                    x, y, t, _ = sites[j * nx + i]
                    local["rotation"] = opts.get("rotation", 0) + 90 * t
                    if opts["grade"]:
                        local["levels"] = max(
                            1,
                            round(
                                (opts["levels"] or 6)
                                * (
                                    1
                                    + opts["grade"]
                                    * y
                                    / max(1, max(abs(p[1]) for p in sites))
                                )
                            ),
                        )
            child, parts, edits = generate(**local)
            bounds = unary_union(
                [Polygon(b.footprint_local).buffer(0) for b in parts]
            ).bounds
            a, b, c, d = bounds
            widths[i] = max(widths[i], (c - a) * opts["stretch"] + 2 * pad)
            depths[j] = max(depths[j], d - b + 2 * pad)
            cells.append((i, j, child, parts, (a + c) / 2, (b + d) / 2))
            records.extend(edits)

    def place(i, j, child, parts, cx, cy, x, y):
        checkpoint()
        dx, dy = x - cx, y - cy

        def move(pt, dx=dx, dy=dy):
            return [pt[0] + dx, pt[1] + dy]

        child.params.update(origin=[dx, dy], cell=[i, j])
        root.children.append(child)
        for k in ("lots", "exposed_m2"):
            root.params[k] += child.params[k]
        for b in parts:
            b.id = f"{i}-{j}-{b.id}"
            b.footprint_local = list(map(move, b.footprint_local))
            b.osm_footprint_local = b.footprint_local
            b.centroid_local = move(b.centroid_local)
            for f in b.facades:
                f.p0, f.p1 = move(f.p0), move(f.p1)
            for e in b.facade_elements:
                e.id = f"{i}-{j}-{e.id}"
            blocks.append(b)

    if organic:
        from .estates import estate

        pts = [(x + opts["bend"] * 0.24 * y * y, y) for x, y, t, h in sites]
        # Scale the diagram by the tightest pair of actual parcels. Using the
        # biggest cell as a square module leaves enormous gaps around a school.
        sizes = {(i, j): (26 * scale, 16 * scale) for i in range(nx) for j in range(ny)}
        for i, j, child, parts, cx, cy in cells:
            sizes[i, j] = (
                max(abs(x - cx) for b in parts for x, y in b.footprint_local),
                max(abs(y - cy) for b in parts for x, y in b.footprint_local),
            )
        span = 1
        for k, (x, y) in enumerate(pts):
            u, v = sizes[k % nx, k // nx]
            for m, (a, b) in enumerate(pts[:k]):
                w, h = sizes[m % nx, m // nx]
                gap = 2 * pad + service
                span = max(
                    span,
                    min(
                        (u + w + gap) / max(0.0001, abs(x - a) * opts["stretch"]),
                        (v + h + gap) / max(0.0001, abs(y - b)),
                    ),
                )
        centres = {
            (k % nx, k // nx): (x * span * opts["stretch"], y * span)
            for k, (x, y) in enumerate(pts)
        }
        parks = []
        for (i, j), (x, y) in centres.items():
            key = rows[j][i]
            if key in OPEN:
                use = (
                    opts["amenity"]
                    if key == "g" and opts["amenity"] not in ("", "off")
                    else OPEN[key]
                )
                parks.append((x, y, scale, use))
        for cell in cells:
            place(*cell, *centres[cell[:2]])
        site = estate(blocks, opts, parks, True)
        root.params.update(site=site, centres=list(centres.values()))
        if opts["lift"]:
            pilotis(site, blocks, opts["lift"])
        return root, blocks, records

    def axis(sizes, gaps):
        pos = -0.5 * (sum(sizes) + sum(gaps))
        centres, roads = [], []
        for n, gap in enumerate(gaps):
            roads.append((pos + gap / 2, gap))
            pos += gap
            if n < len(sizes):
                centres.append(pos + sizes[n] / 2)
                pos += sizes[n]
        return centres, roads, pos

    spine = min(ny, opts["spine"] - 1) if opts["spine"] else ny // 2
    xs, vertical, right = axis(
        widths,
        [road * (opts["cross_axis"] if i == nx // 2 else 1) for i in range(nx + 1)],
    )
    ys, horizontal, top = axis(
        depths, [major + median if k == spine else service for k in range(ny + 1)]
    )

    def draw(layer, poly):
        site[layer].append(
            [list(poly.exterior.coords), *[list(r.coords) for r in poly.interiors]]
        )

    draw("grass", box(-right, -top, right, top))
    for x, g in vertical:
        draw("road", box(x - g / 2, -top, x + g / 2, top))
        if opts["street_detail"] >= 2:
            for y, d in zip(ys, depths):
                for i in range(-int(g), int(g), 2):
                    put(
                        "crossing",
                        "paint",
                        x + (i + 0.5) * 0.45,
                        y - d / 2 + 2,
                        0.45,
                        2.4,
                        0.013,
                        -0.012,
                    )
    for j, (y, g) in enumerate(horizontal):
        for i, x in enumerate(xs):
            half = widths[i] / 2
            draw("road", box(x - half, y - g / 2, x + half, y + g / 2))
            if j == spine and median:
                if opts["street_detail"] >= 3:
                    for m in range(3, int(widths[i]) - 3, 6):
                        for sign in (-1, 1):
                            put(
                                "lane",
                                "paint",
                                x - half + m,
                                y + sign * (median / 2 + major / 4),
                                3,
                                0.14,
                                0.012,
                                -0.01,
                            )
                put(
                    "central reservation",
                    "concrete",
                    x,
                    y,
                    widths[i] - 4,
                    median,
                    0.18,
                    -0.03,
                )
                if median >= 2:
                    for m in range(5, int(widths[i]) - 4, round(opts["tree_spacing"])):
                        site["trees"].append([x - half + m, y, 5, m % 4])
    paths = []
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            w, d = widths[i] / 2, depths[j] / 2
            p = box(x - w, y - d, x + w, y + d)
            paths.append(p.difference(p.buffer(-walk, join_style=2)))
            key = rows[j][i]
            if key in OPEN:
                use = (
                    opts["amenity"]
                    if opts["amenity"] not in ("", "off") and key == "g"
                    else OPEN[key]
                )
                yard(site, use, x, y, scale, opts["yard_detail"])
                paths.append(box(x - w, y - walk / 2, x + w, y + walk / 2))
                paths.append(box(x - walk / 2, y - d, x + walk / 2, y + d))
            if opts["green"] > 0:
                for m in range(
                    3, int(w * 2) - 3, round(opts["tree_spacing"] / opts["green"])
                ):
                    site["trees"].append([x - w + m, y + d - walk - 1.6, 4, m % 4])
            if opts["street_detail"]:
                for s in (-1, 1):
                    put(
                        "streetlight",
                        "steel",
                        x + s * (w - walk / 2),
                        y - d + 3,
                        0.14,
                        0.14,
                        6,
                    )
                    put(
                        "luminaire",
                        "paint",
                        x + s * (w - walk / 2),
                        y - d + 3,
                        0.6,
                        0.35,
                        0.2,
                        6,
                    )
    for i, j, child, parts, cx, cy in cells:
        place(i, j, child, parts, cx, cy, xs[i], ys[j])
        # Connect every occupied parcel to the pedestrian ring. Constrain planting to
        # residual ground, including recessed courts and the gaps between blocks.
        x, y = xs[i], ys[j]
        w, d = widths[i] / 2, depths[j] / 2
        cell = box(x - w, y - d, x + w, y + d)
        solids = unary_union([Polygon(b.footprint_local).buffer(0) for b in parts])
        links = []
        for p in getattr(solids, "geoms", [solids]):
            start, end = nearest_points(p, cell.exterior)
            links.append(LineString([start, end]).buffer(walk * 0.48, cap_style=2))
        paving = unary_union([solids.buffer(walk * 0.7), *links]).difference(solids)
        paths.append(paving)
        ground = cell.buffer(-walk - 4).difference(solids.union(paving).buffer(2))
        rng = random.Random(opts["seed"] + i + nx * j)
        step = opts["tree_spacing"]
        for a in range(int(2 * w / step)):
            for b in range(int(2 * d / step)):
                u = x - w + (a + rng.uniform(0.25, 0.75)) * step
                v = y - d + (b + rng.uniform(0.25, 0.75)) * step
                if rng.random() < opts["green"] and ground.contains(Point(u, v)):
                    site["trees"].append(
                        [u, v, rng.uniform(3.2, 7.2), rng.randrange(4)]
                    )
    network = unary_union(paths)
    for poly in getattr(network, "geoms", [network]):
        if poly.geom_type == "Polygon":
            draw("walk", poly)
    if opts["lift"]:
        pilotis(site, blocks, opts["lift"])
    root.params["exposed_m2"] = round(root.params["exposed_m2"], 1)
    return root, blocks, records
