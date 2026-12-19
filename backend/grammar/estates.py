"""Pedestrian courts and service networks, constructed around occupied parcels."""

import random
from math import cos, pi, sin

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

from .cancellation import checkpoint, report
from .commons import frame, sitekit, yard

ROUTES = {
    f"{kind}_{gate}": (kind, i * pi / 5)
    for i, gate in enumerate(
        (
            "east",
            "orchard",
            "north_east",
            "north",
            "upstream",
            "west",
            "downstream",
            "south_west",
            "south",
            "park",
        )
    )
    for kind in ("fork", "loop", "crescent", "dogleg", "court", "spine")
}


def draw(site, key, shape):
    if shape.is_empty:
        return
    if shape.geom_type != "Polygon":
        for part in getattr(shape, "geoms", []):
            draw(site, key, part)
        return
    if key == "road" and shape.interiors:
        # Keep road polygons usable by simple consumers that ignore inner rings.
        hole = max((Polygon(r) for r in shape.interiors), key=lambda p: p.area)
        x = hole.representative_point().x
        a, b, c, d = shape.bounds
        if a < x < c and hole.area > 1e-8:
            for half in [box(a - 1, b - 1, x, d + 1), box(x, b - 1, c + 1, d + 1)]:
                draw(site, key, shape.intersection(half))
            return
    site[key].append(
        [list(shape.exterior.coords), *[list(h.coords) for h in shape.interiors]]
    )


def street_lamps(site, street, free, spacing):
    """Place lights along clear verges, keeping poles out of routes and parking."""
    from shapely.prepared import prep

    if street.is_empty or free.is_empty:
        return
    put = frame(site)
    safe = prep(free.buffer(-0.2))
    nearby = set()
    grid = spacing / 2
    border = street.buffer(0.55).boundary
    for ring in getattr(border, "geoms", [border]):
        count = int(ring.length / spacing)
        for i in range(count):
            point = ring.interpolate((i + 0.5) / count, normalized=True)
            x, y = point.coords[0]
            key = (int(x // grid), int(y // grid))
            if key in nearby or not safe.contains(point):
                continue
            nearby.update((key[0]+u, key[1]+v) for u in (-1,0,1) for v in (-1,0,1))
            put("lamp", "steel", x, y, 0.12, 0.12, 4.5)
            put("lamp head", "paint", x, y, 0.4, 0.4, 0.18, 4.5)


def estate(buildings, opts, parks=(), district=False):
    from shapely.ops import polylabel

    report("Routing streets and reserving courts")
    site = sitekit()
    put = frame(site)
    rng = random.Random(opts["seed"])
    from .parking import demand, allocate, selection_stats
    parking = site["parking_summary"] = demand(buildings,opts)
    blocks = [Polygon(b.footprint_local).buffer(0) for b in buildings]
    reserved = [
        box(x - 26 * s, y - 16 * s, x + 26 * s, y + 16 * s) for x, y, s, key in parks
    ]
    solid = unary_union(blocks + reserved).buffer(0.05)
    walk = opts["walk"]
    road = opts["road"]
    major = opts["boulevard"] if district else road
    median = opts["median"] if district else 0
    edge = opts["edge"]
    grid = district and opts.get("urban_grid")
    margin = opts["margin"] + walk + road + 10
    if district:
        margin = walk + opts["margin"]*.55 + (4 if opts["parking"] or opts["garage"] else 0)
        if grid:
            major,median=opts["service"],0
    # The same site must have the same land budget as the resident ratio changes.
    if opts.get("parking_ratio") is not None or parking["requested"]:
        margin += 6
    envelope = solid.convex_hull
    if edge == "rectangle":
        envelope = envelope.envelope
    elif edge == "ridge":
        envelope = envelope.minimum_rotated_rectangle
    elif edge in ("forest", "river"):
        # Close nearby bends, preserving the larger inlet spaces.
        r = margin * 2
        land = solid.buffer(r)
        if land.geom_type == "Polygon":
            envelope = Polygon(land.exterior).buffer(-r * 0.65)
    inner = envelope.buffer(margin, join_style=2 if edge == "rectangle" else 1)
    belt = inner.buffer(major + median)
    outer = belt.buffer(walk + 3)
    roads = [belt.difference(inner)]
    if median:
        a = inner.buffer(major / 2)
        roads = [a.difference(inner), belt.difference(a.buffer(median))]
    kind, angle = ROUTES[opts["access"] or "fork_east"]
    gate_style = round(angle * 5 / pi)
    origin = solid.centroid
    cx, cy = origin.x, origin.y
    extent = max(inner.bounds[2] - inner.bounds[0], inner.bounds[3] - inner.bounds[1])

    def radial(dist, offset=0):
        return (
            cx + dist * cos(angle) - offset * sin(angle),
            cy + dist * sin(angle) + offset * cos(angle),
        )

    service = opts["service"] if district else road
    lane = service / 2
    gate = radial(extent * 1.5)
    far = radial(-extent * 1.5)
    routes = []

    def link(*points):
        routes.append(LineString(points).buffer(lane))

    if grid:
        # The fitter has reserved both corridors before packing the street fronts.
        length=extent*3+abs(cx)+abs(cy)
        cross=road*opts["cross_axis"]/2
        routes.append(box(-cross,-length,cross,length))
        middle=opts["median"]/2
        side=opts["boulevard"]/2
        routes.extend([box(-length,middle,length,middle+side),
                       box(-length,-middle-side,length,-middle)])
    if grid and not opts["access"]:
        pass
    elif kind == "loop":
        routes.append(inner.buffer(-margin * 0.48).boundary.buffer(lane))
        link(gate, radial(0))
    elif kind == "dogleg":
        link(gate, radial(extent * 0.14), radial(-extent * 0.14, extent * 0.2), far)
    elif kind == "crescent":
        link(
            *[
                radial(extent * (i / 16 - 1), extent * 0.22 * sin(i * pi / 32))
                for i in range(33)
            ]
        )
    elif kind == "fork":
        link(gate, radial(0))
        for sign in (-1, 1):
            link(radial(0), radial(-extent, sign * extent * 0.63))
    elif kind == "court":
        link(gate, radial(0))
        routes.append(origin.buffer(2 * service).boundary.buffer(lane))
    else:
        link(gate, far)
    # Ten entrance hierarchies. Keep a direct connection to the approach
    # and branch off the primary route in its own local frame.
    if gate_style:
        station = radial(0.21 * extent)
        link(gate, station)
        span = 0.18 * extent
        if gate_style in (1, 2):
            # One-ended delivery spur or cross-street.
            link(station, radial(0.21 * extent, span))
            if gate_style == 2:
                link(station, radial(0.21 * extent, -extent))
        elif gate_style in (3, 4):
            for sign in [1] if gate_style == 3 else [-1, 1]:
                link(
                    station,
                    radial(0.13 * extent, sign * span),
                    radial(0.32 * extent, sign * span),
                    radial(0.4 * extent),
                )
        elif gate_style in (5, 6):
            for i in range(3):
                t = (0.08 + i * 0.1) * extent
                link(
                    radial(t),
                    radial(t, span * (-1 if gate_style == 6 and i % 2 else 1)),
                )
            link(station, radial(0.08 * extent))
        elif gate_style == 7:
            routes.append(Point(station).buffer(service * 1.7).boundary.buffer(lane))
            link(station, radial(0))
        elif gate_style == 8:
            link(station, radial(0.21 * extent, span), radial(-extent, span))
        else:
            link(
                station,
                radial(0.11 * extent, span),
                radial(0, -span),
                radial(-extent, -span),
            )
    # A bypass around each exclusion keeps through routes connected at obstacles.
    avoid = solid.buffer(walk + 1)
    raw = unary_union(routes).intersection(inner)
    if district and not grid:
        # Give each cluster a service approach from the nearer of the perimeter
        # and the access roads. Terminate before the protected pedestrian strip.
        access = raw.union(inner.boundary)
        for group in getattr(avoid, "geoms", [avoid]):
            if group.distance(access) <= service * 1.5:
                continue
            start, end = nearest_points(access, group)
            spur = LineString([start, end])
            tip = spur.interpolate(max(0, spur.length - lane * 1.8))
            link(start, tip)
            routes.append(tip.buffer(lane * 1.65))
        raw = unary_union(routes).intersection(inner)
    for p in (() if grid else getattr(avoid, "geoms", [avoid])):
        if raw.intersects(p):
            routes.append(p.buffer(service).difference(p))
    roads.append(unary_union(routes).intersection(inner).difference(avoid))
    if district and median:
        cross = (
            LineString([gate, far]).buffer(lane).intersection(belt.difference(inner))
        )
        roads.append(cross)
    street = unary_union(roads)
    paths = [
        inner.difference(inner.buffer(-walk)),
        outer.difference(belt),
        solid.buffer(walk),
    ]
    available = inner.buffer(-walk).difference(
        unary_union([street.buffer(0.4), solid.buffer(0.55)])
    )
    shared = district or bool(opts.get("pattern")) or opts.get("parking_ratio") is not None
    if shared:
        from .pedestrian import connect
        paths.extend(connect(site,solid,inner,street,opts))
    plaza = None
    for polygon in sorted(
        getattr(available, "geoms", [available]), key=lambda p: -p.area
    )[:8]:
        if shared or not opts["plaza"] or polygon.is_empty:
            break
        center = polylabel(polygon, tolerance=1)
        radius = min(opts["plaza"], center.distance(polygon.boundary))
        if radius < 4:
            continue
        plaza = center.buffer(radius)
        paths.append(plaza)
        x, y = center.x, center.y
        for sign in (-1, 1):
            for i in range(-int(radius * 0.5), int(radius * 0.5), 4):
                put(
                    "seat",
                    "timber",
                    x + i,
                    y + sign * radius * 0.71,
                    2,
                    0.56,
                    0.14,
                    0.4,
                )
                for k in (-0.7, 0.7):
                    put(
                        "leg",
                        "steel",
                        x + i + k,
                        y + sign * radius * 0.71,
                        0.14,
                        0.45,
                        0.4,
                    )
        if radius > 6:
            put("play mat", "rubber", x, y, 6, 4, 0.05)
            for i in range(5):
                put(
                    "stepping drum",
                    "timber",
                    x - 2 + i,
                    y + (-1) ** i * 0.5,
                    0.62,
                    0.62,
                    0.22 + i * 0.09,
                    0.05,
                )
            for i in (-1, 1):
                put("climbing post", "steel", x + 2 * i, y + 1.5, 0.1, 0.1, 2.1)
            for i in range(3):
                put("climbing bar", "canopy", x, y + 1.5, 4, 0.12, 0.1, 0.7 + i * 0.65)
        break
    for i, p in enumerate([] if shared else blocks + reserved):
        checkpoint()
        near = sorted((q for q in blocks + reserved if q is not p), key=p.distance)
        destinations = [street, *near[: opts["links"]]]
        if plaza is not None:
            destinations.append(plaza)
        for q in destinations:
            a, b = nearest_points(p, q)
            if a.distance(b) > 0.05:
                paths.append(LineString([a, b]).buffer(walk * 0.52))
    paving = unary_union(paths).difference(street.union(solid))
    report("Fitting parking bays and access aisles")
    bays,paving,street = allocate(site,parking,inner,street,solid,paving,opts)
    occupied = unary_union([solid.buffer(0.8), paving, street,bays])
    # Locate service strips against a street with enough clear depth for the whole bay.
    stalls = parking["requested"]-parking["provided"]
    garage = opts["garage"]
    sheds = opts["outbuildings"]
    for p in getattr(street, "geoms", [street]):
        if not (garage or sheds):
            break
        for ring in [*p.interiors, p.exterior]:
            for n in range(0, int(ring.length), 3):
                if not (garage or sheds):
                    break
                if n % 60 == 0:
                    checkpoint()
                pt = ring.interpolate(n)
                for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                    a = pi / 2 if dx else 0
                    w, d = (10, 8) if garage else (6, 4) if sheds else (2.6, 5)
                    offset = d/2 + .24 + (walk if shared else 0)
                    x, y = pt.x + dx*offset, pt.y + dy*offset
                    u, v = (d / 2, w / 2) if dx else (w / 2, d / 2)
                    bay = box(x - u, y - v, x + u, y + v)
                    if not inner.contains(bay) or occupied.intersects(bay):
                        continue
                    occupied = occupied.union(bay)
                    if garage:
                        for level in range(garage):
                            z = level * 3
                            put(
                                "garage deck", "concrete", x, y, w, d, 0.22, z + 2.78, a
                            )
                            for sign in (-1, 1):
                                for k in (-1, 1):
                                    put(
                                        "garage pier",
                                        "concrete",
                                        x + sign * (u - 0.4),
                                        y + k * (v - 0.4),
                                        0.42,
                                        0.42,
                                        2.78,
                                        z,
                                    )
                            put(
                                "service core",
                                "brick",
                                x + dx * 2.7,
                                y + dy * 2.7,
                                3,
                                2,
                                2.78,
                                z,
                                a,
                            )
                            put(
                                "garage screen",
                                "steel",
                                x + dx * 3.8,
                                y + dy * 3.8,
                                w,
                                0.13,
                                1.1,
                                z,
                                a,
                            )
                        garage = 0
                    elif sheds:
                        tag = ("cycle shelter", "recycling station", "utility kiosk")[
                            (sheds - 1) % 3
                        ]
                        put(tag + " slab", "concrete", x, y, w, d, 0.12, 0, a)
                        put(tag + " cap", "canopy", x, y, w, d, 0.21, 2.64, a)
                        put(
                            tag + " rear",
                            "brick",
                            x + dx * 1.76,
                            y + dy * 1.76,
                            w,
                            0.26,
                            2.52,
                            0.12,
                            a,
                        )
                        for sign in (-1, 1):
                            put(
                                tag + " post",
                                "steel",
                                x + sign * dy * 2.7 - dx * 1.6,
                                y + sign * dx * 2.7 - dy * 1.6,
                                0.15,
                                0.15,
                                2.52,
                                0.12,
                            )
                        if tag == "cycle shelter":
                            for i in range(-3, 4):
                                put(
                                    "cycle stand",
                                    "steel",
                                    x + dy * i * 0.72,
                                    y + dx * i * 0.72,
                                    0.08,
                                    1.3,
                                    0.81,
                                    0.12,
                                    a,
                                )
                        elif tag == "recycling station":
                            for i, m in enumerate(("turf", "rubber", "steel")):
                                put(
                                    "container",
                                    m,
                                    x + dy * (i - 1) * 1.6,
                                    y + dx * (i - 1) * 1.6,
                                    1.36,
                                    1.48,
                                    1.52,
                                    0.12,
                                    a,
                                )
                        else:
                            put(tag, "concrete", x, y, 5.1, 3.2, 2.5, 0.12, a)
                            for i in range(6):
                                put(
                                    "vent",
                                    "steel",
                                    x - dx * 1.65,
                                    y - dy * 1.65,
                                    3,
                                    0.1,
                                    0.09,
                                    1 + i * 0.18,
                                    a,
                                )
                        sheds -= 1
                    break
    if edge == "forest":
        outer = outer.buffer(12)
    if edge == "river":
        # A linear embankment promenade at the north edge of the development.
        west, _, east, north = outer.bounds
        bank = LineString(
            [(west, north + 8), ((west + east) / 2, north + 5), (east, north + 12)]
        )
        connector = LineString(nearest_points(bank, belt))
        promenade = bank.buffer(walk * 1.5).union(connector.buffer(walk))
        outer = outer.union(promenade.buffer(5))
        occupied = occupied.union(promenade)
        paving = paving.union(promenade)
    # Resolve surfaces after the last parking flare and river connection. Aisles
    # touch their bays, and painted crossings remain on the road by design.
    # The grass layer is the continuous ground datum used for site area.
    plazas = unary_union([Polygon(r[0], r[1:]) for r in site.get("plazas", [])])
    if not bays.is_empty:
        street = street.difference(bays)
    if not plazas.is_empty:
        paving = paving.difference(plazas)
    if edge == "river":
        paving = paving.difference(unary_union([street, bays, solid]))
    draw(site, "grass", outer)
    draw(site, "road", street)
    draw(site, "walk", paving)
    for x, y, s, key in parks:
        yard(site, key, x, y, s, opts["yard_detail"])
    left, bottom, right, top = outer.bounds
    step = opts["tree_spacing"]
    from shapely.prepared import prep

    planting = outer.difference(occupied.buffer(1.6))
    green = prep(planting)
    for _ in range(min(12000, int(outer.area / step**2))):
        x, y = rng.uniform(left, right), rng.uniform(bottom, top)
        if green.contains(Point(x, y)) and rng.random() < opts["green"] * (
            2 if edge == "forest" else 1
        ):
            site["trees"].append([x, y, rng.uniform(3, 8), rng.randrange(4)])
    if opts["green"]>0 and not site["trees"] and not planting.is_empty:
        # A sparse random sample may miss every safe pocket in a compact district.
        pocket=max(getattr(planting,"geoms",[planting]),key=lambda p:p.area)
        if pocket.area>0:
            pt=pocket.representative_point()
            if green.contains(pt):
                site["trees"].append([pt.x,pt.y,3.2,0])
    if opts.get("street_detail", 1) >= 2:
        # Perimeter lights sit on the outer pavement, 55 cm behind the curb.
        verge = belt.buffer(walk + 3).difference(belt)
        free = outer.difference(occupied).union(verge).difference(unary_union([plazas, bays, solid, street]))
        street_lamps(site, street, free, 24 if opts["street_detail"] == 2 else 16)
    for kind, n in (
        ("parking", stalls),
        ("garage_decks", garage),
        ("outbuildings", sheds),
    ):
        if n:
            opts["adjustments"].append({"id": "fit.unplaced_" + kind, "parts": n})
    site["building_stats"]=selection_stats(buildings,opts,site)
    site["unplaced"] = {"parking": stalls, "garage": garage, "outbuildings": sheds}
    return site
