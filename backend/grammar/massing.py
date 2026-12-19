"""Plan surgery in metres, performed before façade composition. All rings are CCW."""

import math
import random

from shapely import STRtree
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from .compose import stand

# Transverse sections, normalised from the left jamb to the right jamb.
PROFILES = {
    "bow": [(i / 8, 0.35 + 0.65 * math.sin(math.pi * i / 8)) for i in range(9)],
    "apse": [(i / 6, math.sqrt(max(0, 1 - (i / 3 - 1) ** 2))) for i in range(7)],
    "prow": [(0, 0.45), (0.5, 1), (1, 0.45)],
    "lantern": [(0, 0.52), (0.24, 1), (0.76, 1), (1, 0.52)],
    "offset": [(0, 0.4), (1, 1)],
    "reverse": [(0, 1), (1, 0.4)],
    "pleat": [(i / 6, 1 if i % 2 else 0.5) for i in range(7)],
    "terrace": [(0, 0.45), (0.32, 0.45), (0.32, 0.74), (0.66, 0.74), (0.66, 1), (1, 1)],
    "pair": [(0, 1), (0.35, 1), (0.35, 0.38), (0.65, 0.38), (0.65, 1), (1, 1)],
    "trident": [
        (i / 5 + (j / 5), 1 if i % 2 == 0 else 0.44) for i in range(5) for j in (0, 1)
    ],
    "keystone": [(0, 0.5), (0.25, 0.5), (0.25, 1), (0.75, 1), (0.75, 0.5), (1, 0.5)],
    "saw": [(0, 0.5), (0.33, 1), (0.33, 0.5), (0.66, 1), (0.66, 0.5), (1, 1)],
}
MODES = [
    "mixed",
    "wing",
    "block",
    "recess",
    "chamfer",
    *PROFILES,
    *("cut_" + k for k in PROFILES),
    *("annex_" + k for k in PROFILES),
]
STEPPING = ("natural", "ascending", "descending", "alternating", "podium", "equal")


def revise(
    building,
    mode,
    intensity,
    revision,
    breadth=1.0,
    projection=1.0,
    annex_height=0.0,
    face_start=0,
    stepping="natural",
    survey=None,
):
    """Cut or extend a subset of edges. Reject self-intersection and courtyard closure."""
    rng = random.Random(f"{building.id}/{mode}/{intensity}/{revision}")
    ring = building.footprint_local

    def length(i):
        return math.dist(ring[i], ring[(i + 1) % len(ring)])

    edges = sorted(range(len(ring)), key=lambda i: -length(i))
    if revision % 2:
        edges.reverse()
    edges = [i for i in edges if length(i) >= length(max(edges, key=length)) * 0.45]
    rng.shuffle(edges)
    if face_start:
        edges.sort(key=lambda i: (i - face_start + 1) % len(ring))
    body = orient(Polygon(ring).buffer(0))
    additions = []
    features = []
    palette = [m for m in MODES if m != "mixed"]
    rng.shuffle(palette)
    for k in range(intensity):
        i = edges[k % len(edges)]
        modes = [m for m in mode.split(",") if m and m != "mixed"]
        kind = (modes[k % len(modes)] if modes else palette[k % len(palette)])
        count = (intensity - 1 - k % len(edges)) // len(edges) + 1
        a, b = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        span = length(i)

        def point(u, v, a=a, dx=dx, dy=dy, span=span):
            return (a[0] + u * dx + dy * v / span, a[1] + u * dy - dx * v / span)

        centre = (k // len(edges) + rng.uniform(0.43, 0.57)) / count
        half = min(0.4, rng.uniform(0.19, 0.32) * breadth) / count
        lo, hi = centre - half, centre + half
        reach = (
            min(span * half * 2, math.sqrt(body.area) * 0.48)
            * rng.uniform(0.7, 1.35)
            * projection
        )
        if survey:
            cutting=kind=="recess" or kind.startswith("cut_")
            # Leave a structural spine and avoid cutting through two wings.
            if cutting:
                reach=min(reach,survey["maxCut"])
                half=min(half,8/span)
                lo,hi=centre-half,centre+half
            else:
                reach=min(reach,14)
            if survey["special"]=="canopy" and (kind=="block" or kind.startswith("annex_")):
                kind="wing" if kind=="block" else kind.removeprefix("annex_")
        for factor in (1, 0.6, 0.35, 0.2):
            depth = (
                reach
                * factor
                * (-1 if kind == "recess" or kind.startswith("cut_") else 1)
            )
            if survey and (abs(depth)<.9 or (hi-lo)*span<2.1):continue
            slope = half * 0.45 if kind == "chamfer" else 0
            points = [
                point(lo, 0),
                point(hi, 0),
                point(hi - slope, depth),
                point(lo + slope, depth),
            ]
            profile = PROFILES.get(kind.removeprefix("cut_").removeprefix("annex_"))
            if profile:
                points = points[:2] + [
                    point(lo + 2 * half * u, depth * v)
                    for u, v in reversed(profile)
                    if v
                ]
            tab = Polygon(points)
            if any(tab.intersects(extra) for extra, _ in additions):
                continue
            if kind == "block" or kind.startswith("annex_"):
                if tab.intersection(body).area > 1e-6:
                    continue
                t = k / max(1, intensity - 1)
                ratio = {
                    "natural": rng.uniform(0.28, 0.78),
                    "equal": 1,
                    "ascending": 0.25 + 0.75 * t,
                    "descending": 1 - 0.75 * t,
                    "alternating": 0.35 if k % 2 else 0.85,
                    "podium": min(1, 2 / building.levels),
                }[stepping]
                if annex_height:
                    ratio = (
                        annex_height if stepping == "natural" else ratio * annex_height
                    )
                levels = max(1, round(building.levels * ratio))
                additions.append((tab, levels))
            else:
                # Cross the source edge by a fraction to avoid floating point slivers.
                cutter = Polygon(
                    [point(lo, -depth * 0.002), point(hi, -depth * 0.002), *points[2:]]
                )
                candidate = (
                    body.difference(cutter) if depth < 0 else body.union(cutter)
                ).simplify(0.0001)
                if (
                    candidate.geom_type != "Polygon"
                    or not candidate.is_valid
                    or candidate.interiors
                    or abs(candidate.area - body.area) < tab.area * 0.98
                    or candidate.minimum_clearance < min(0.25, span * 0.025)
                    or candidate.area < body.area * 0.42
                ):
                    continue
                if survey and depth<0:
                    core=candidate.buffer(-1.6,join_style=2)
                    if core.is_empty or len(getattr(core,"geoms",[core]))>len(getattr(body.buffer(-1.6,join_style=2),"geoms",[body])):
                        continue
                    if survey["special"]=="dome" and not candidate.contains(body.centroid.buffer(2.4)):
                        continue
                body = candidate
            features.append(kind)
            break

    def shape(poly, floors, name):
        return stand(
            list(orient(poly).exterior.coords)[:-1],
            building.height * floors / building.levels,
            floors,
            name,
        )

    return [shape(body, building.levels, building.id)] + [
        shape(p, f, f"{building.id}-annex-{i}") for i, (p, f) in enumerate(additions)
    ], features


# Coordinates in plot units, orientation in quarter turns, storeys relative to the anchor.
LAYOUTS = {
    "parallel": [(0, 0, 0, 1), (0, 1, 0, 1), (0, 2, 0, 1)],
    "staggered": [(0, 0, 0, 1), (0.4, 1, 0, 0.8), (0.8, 2, 0, 1)],
    "enclave": [(0, 0, 0, 1), (1, 1, 1, 0.8), (0, 2, 2, 1), (-1, 1, 3, 0.8)],
    "gateway": [(0, 0, 1, 1), (1, 0, 3, 1), (0.5, 1, 2, 0.4)],
    "comb": [(0, 0, 0, 0.65), (-1, 1, 1, 1), (0, 1, 1, 1), (1, 1, 1, 1)],
    "plaza": [(0, 0, 0, 1), (1, 0, 0, 0.8), (0, 1, 2, 0.8), (1, 1, 2, 1)],
    "ribbon": [(0, 0, 0, 1), (1, 0, 0, 1), (2, 0, 0, 0.75), (3, 0, 0, 1)],
    "corner": [(0, 0, 0, 1), (1, 0, 0, 0.85), (1, 1, 1, 1)],
    "fan": [(0, 0, 0, 1), (1, 0.35, 0.4, 0.85), (-1, 0.35, -0.4, 0.85)],
    "paired": [(0, 0, 0, 1), (1, 0, 2, 1)],
    "zigzag": [(0, 0, 0, 1), (1, 0.45, 0, 1), (2, 0, 0, 1), (3, 0.45, 0, 1)],
    "courts": [
        (0, 0, 0, 1),
        (1, 0, 0, 0.8),
        (2, 0, 0, 1),
        (1, 1, 2, 0.7),
        (2, 1, 2, 0.7),
    ],
    "terraced": [(0, 0, 0, 0.55), (0, 1, 0, 0.8), (0, 2, 0, 1)],
    "spine": [(0, 0, 1, 1), (1, 0, 3, 1), (0, 1, 1, 0.65), (1, 1, 3, 0.65)],
    "crescent": [
        (0, 0, 0, 1),
        (1.2, 0.3, 0.28, 0.8),
        (-1.2, 0.3, -0.28, 0.8),
        (2.2, 1, 0.55, 0.65),
    ],
    "cluster": [(0, 0, 0, 1), (1, 0.15, 1, 0.6), (0.4, 1.2, 2, 0.8)],
}
# spacing, lateral spacing, rotation, secondary height, alternate setback
FABRICS = {
    "narrow_lane": (3, 6, 0, 1, 0),
    "garden_plots": (10, 15, 0, 0.85, 3),
    "market_walk": (5, 10, 0, 0.55, 1),
    "tower_park": (25, 31, 0.08, 1.15, 5),
    "industrial_yards": (17, 26, 0, 0.65, 6),
    "slope": (9, 12, 0.14, 0.7, 4),
    "civic_axis": (22, 20, 0, 1, 0),
    "infill": (1, 9, 0, 1.28, 1),
    "shared_green": (14, 22, 0.04, 0.9, 2),
    "boulevard": (8, 18, 0, 1.1, 0),
}
from .constellations import LAYOUTS as FORMED

LAYOUTS.update(FORMED)
PATTERNS = {
    f"{fabric}_{layout}": {"fabric": fabric, "layout": layout, "plots": len(points)}
    for fabric in FABRICS
    for layout, points in LAYOUTS.items()
}


def layout_sites(pattern, repeat=1, urban=False, district_rows=1):
    sites = LAYOUTS[PATTERNS[pattern]["layout"]]
    stride = max(x for x, *_ in sites) - min(x for x, *_ in sites) + 1.2
    sites = [
        (x + row * stride, y, t, h) for row in range(repeat) for x, y, t, h in sites
    ]
    if urban and district_rows>1:
        low,high=min(p[1] for p in sites),max(p[1] for p in sites)
        # Stack facing bands in plan. Alternate high and low edges across each shared court.
        sites=[(x,(low+high-y if band%2 else y)+band*(high-low+1.15),
                2-t if band%2 else t,h*(.78 if band%2 else 1))
               for band in range(district_rows) for x,y,t,h in sites]
    return sites


PLACEMENTS = ("interleave", "centre", "edge", "frontage", "cluster", "random")


def secondary_plots(sites, share, placement, seed):
    """Choose whole plots in layout space before rotating or mirroring the block."""
    count = len(sites)
    if not share or not count:
        return set()
    if share >= 1:
        return set(range(count))
    if count == 1:
        return {0} if share >= .5 else set()
    target = max(1, min(count - 1, math.floor(count * share + .5)))
    indices = list(range(count))
    x, y = (sum(p[axis] for p in sites) / count for axis in (0, 1))

    def radius(i):
        return math.hypot(sites[i][0] - x, sites[i][1] - y)

    def distance(i, j):
        return math.dist(sites[i][:2], sites[j][:2])

    if placement == "random":
        return set(random.Random(seed).sample(indices, target))
    if placement == "frontage":
        indices.sort(key=lambda i: (sites[i][1], sites[i][0]))
    elif placement == "cluster":
        anchor = min(indices, key=lambda i: sites[i][:2])
        indices.sort(key=lambda i: distance(i, anchor))
    elif placement in ("edge", "centre"):
        indices.sort(key=radius, reverse=placement == "edge")
    else:
        # Farthest-first spacing keeps adjacent corners from all becoming type B.
        first = min(indices, key=radius)
        chosen = {first}
        nearest = [distance(i, first) for i in indices]
        while len(chosen) < target:
            pick = max((i for i in indices if i not in chosen), key=nearest.__getitem__)
            chosen.add(pick)
            for i in indices:
                nearest[i] = min(nearest[i], distance(i, pick))
        return chosen
    return set(indices[:target])


def plots(
    building,
    pattern,
    *,
    spacing=1.0,
    streets=1.0,
    rotation=0.0,
    stagger=0.0,
    height_mix=1.0,
    scatter=0.0,
    repeat=1,
    seed=0,
    angle_mix=0.0,
    scale_mix=0.0,
    clearance=0.0,
    urban=False,
    mirror=False,
    district_rows=1,
    templates=None,
):
    if not pattern:
        return [building]
    entry = PATTERNS[pattern]
    xgap, ygap, turn, ratio, setback = FABRICS[entry["fabric"]]
    rng = random.Random(seed)
    if urban:
        # Keep the street datum common across fabrics. Compact the gaps, never the buildings.
        turn = 0
        xgap, ygap = min(xgap, 5.2), min(ygap, 8.5)
        setback *= .45
    turn += math.radians(rotation)
    xgap, ygap = xgap * spacing + clearance, ygap * streets + clearance
    anchors = []
    footprints = []
    heights = []
    primary = building
    templates = templates or {}
    # Use a common pitch large enough for either class, keeping the plot axes aligned.
    envelopes = [Polygon(b.footprint_local).bounds for b in {id(b): b for b in (primary, *templates.values())}.values()]
    w = max(right-left for left, _, right, _ in envelopes)
    d = max(top-bottom for _, bottom, _, top in envelopes)
    sites = LAYOUTS[entry["layout"]]
    if urban and any(t % 2 for _, _, t, _ in sites):
        w = d = max(w, d)
    elif any(t % 2 for _, _, t, _ in sites):
        w = d = math.hypot(w, d)
    sites = layout_sites(pattern, repeat, urban, district_rows)
    for i, (x, y, t, h) in enumerate(sites):
        building = templates.get(i, primary)
        if mirror:
            # Mirror the arrangement and heading before composing facades. Preserve handed joinery.
            x, t = -x, -t
        jitter = math.radians(rng.uniform(-angle_mix, angle_mix))
        angle = math.pi * t / 2 + (-jitter if mirror else jitter)
        scale = 1 + rng.uniform(-scale_mix, scale_mix)
        dx, dz = rng.uniform(-scatter, scatter), rng.uniform(-scatter, scatter)
        if mirror:
            dx = -dx
        cx, cy = building.centroid_local
        c, s = math.cos(angle), math.sin(angle)
        # Expand the spacing between plot centres, keeping each footprint
        # and its seeded offsets unchanged. Sliding one lot east breaks rings.
        anchors.append((x * (w + xgap), y * (d + ygap)))
        ring = []
        for u, v in building.footprint_local:
            u, v = (u - cx) * scale, (v - cy) * scale
            ring.append((u*c - v*s + dx, v*c + u*s + (i % 2)*(setback + stagger) + dz))
        footprints.append(ring)
        n = max(1, round(building.levels * (1 + height_mix * (h * (ratio if i % 2 else 1) - 1))))
        heights.append((building.height * n / building.levels, n, f"{building.id}-plot-{i}"))

    pitch = clearance_scale(anchors, [
        Polygon([(x+a, y+b) for a,b in ring])
        for (x,y),ring in zip(anchors, footprints)
    ], clearance * .45 + .05)
    c, s = math.cos(turn), math.sin(turn)
    result = []
    for (x,y),ring,height in zip(anchors, footprints, heights):
        points = [(x*pitch + a, y*pitch + b) for a,b in ring]
        result.append(stand([[a*c - b*s, b*c + a*s] for a,b in points], *height))
    return result


def clearance_scale(anchors, shapes, gap):
    """Expand centre spacing uniformly without stretching the buildings."""
    from shapely.affinity import translate
    from .cancellation import checkpoint

    if len({tuple(p) for p in anchors}) != len(anchors):
        raise ValueError("Coincident plot centres")
    scale = 1.0
    candidates = shapes
    while True:
        checkpoint()
        left, right = STRtree(candidates).query(candidates, predicate="dwithin", distance=gap)
        if not (left != right).any():
            return scale
        scale *= 1.05
        candidates = [translate(shape, x*(scale-1), y*(scale-1))
                      for (x,y),shape in zip(anchors, shapes)]
