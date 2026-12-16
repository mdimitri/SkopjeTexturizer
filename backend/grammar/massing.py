"""Plan surgery in metres, performed before façade composition. All rings are CCW."""

import math
import random

from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from .compose import stand


def revise(building, mode, intensity, revision, breadth=1.0, projection=1.0, annex_height=0.0, face_start=0):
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
    for k in range(intensity):
        i = edges[k % len(edges)]
        kind = mode if mode != "mixed" else ["wing", "recess", "block", "chamfer", "wing"][k]
        count = (intensity - 1 - k % len(edges)) // len(edges) + 1
        a, b = ring[i], ring[(i + 1) % len(ring)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        span = length(i)

        def point(u, v, a=a, dx=dx, dy=dy, span=span):
            return (a[0] + u * dx + dy * v / span, a[1] + u * dy - dx * v / span)

        centre = (k // len(edges) + rng.uniform(0.43, 0.57)) / count
        half = min(0.4, rng.uniform(0.19, 0.32) * breadth) / count
        lo, hi = centre - half, centre + half
        reach = min(span * half * 2, math.sqrt(body.area) * 0.48) * rng.uniform(0.7, 1.35) * projection
        for factor in (1, 0.6, 0.35, 0.2):
            depth = reach * factor * (-1 if kind == "recess" else 1)
            slope = half * 0.45 if kind == "chamfer" else 0
            points = [point(lo, 0), point(hi, 0), point(hi - slope, depth), point(lo + slope, depth)]
            tab = Polygon(points)
            if any(tab.intersects(extra) for extra, _ in additions):
                continue
            if kind == "block":
                if tab.intersection(body).area > 1e-6:
                    continue
                levels = max(1, round(building.levels * (annex_height or rng.uniform(0.28, 0.78))))
                additions.append((tab, levels))
            else:
                # Cross the source edge by a fraction to avoid floating point slivers.
                cutter = Polygon([point(lo, -depth * 0.002), point(hi, -depth * 0.002), *points[2:]])
                candidate = (body.difference(cutter) if depth < 0 else body.union(cutter)).simplify(0.0001)
                if (
                    candidate.geom_type != "Polygon"
                    or not candidate.is_valid
                    or candidate.interiors
                    or abs(candidate.area - body.area) < tab.area * 0.98
                    or candidate.minimum_clearance < 0.05
                ):
                    continue
                body = candidate
            features.append(kind)
            break

    def shape(poly, floors, name):
        return stand(list(orient(poly).exterior.coords)[:-1], building.height * floors / building.levels, floors, name)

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
    "courts": [(0, 0, 0, 1), (1, 0, 0, 0.8), (2, 0, 0, 1), (1, 1, 2, 0.7), (2, 1, 2, 0.7)],
    "terraced": [(0, 0, 0, 0.55), (0, 1, 0, 0.8), (0, 2, 0, 1)],
    "spine": [(0, 0, 1, 1), (1, 0, 3, 1), (0, 1, 1, 0.65), (1, 1, 3, 0.65)],
    "crescent": [(0, 0, 0, 1), (1.2, 0.3, 0.28, 0.8), (-1.2, 0.3, -0.28, 0.8), (2.2, 1, 0.55, 0.65)],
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
PATTERNS = {
    f"{fabric}_{layout}": {"fabric": fabric, "layout": layout, "plots": len(points)}
    for fabric in FABRICS
    for layout, points in LAYOUTS.items()
}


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
):
    if not pattern:
        return [building]
    entry = PATTERNS[pattern]
    xgap, ygap, turn, ratio, setback = FABRICS[entry["fabric"]]
    rng = random.Random(seed)
    turn += math.radians(rotation)
    xgap, ygap = xgap * spacing + clearance, ygap * streets + clearance
    result = []
    occupied = []
    bounds = Polygon(building.footprint_local).bounds
    w, d = bounds[2] - bounds[0], bounds[3] - bounds[1]
    sites = LAYOUTS[entry["layout"]]
    if any(t % 2 for _, _, t, _ in sites):
        w = d = math.hypot(w, d)
    stride = max(x for x, *_ in sites) - min(x for x, *_ in sites) + 1.2
    sites = [(x + row * stride, y, t, h) for row in range(repeat) for x, y, t, h in sites]
    for i, (x, y, t, h) in enumerate(sites):
        angle = math.pi * t / 2 + math.radians(rng.uniform(-angle_mix, angle_mix))
        scale = 1 + rng.uniform(-scale_mix, scale_mix)
        dx, dz = rng.uniform(-scatter, scatter), rng.uniform(-scatter, scatter)
        cx, cy = building.centroid_local
        c, s = math.cos(angle), math.sin(angle)
        ring = []
        for u, v in building.footprint_local:
            u, v = (u - cx) * scale, (v - cy) * scale
            a = x * (w + xgap) + u * c - v * s + dx
            b = y * (d + ygap) + v * c + u * s + (i % 2) * (setback + stagger) + dz
            ring.append([a * math.cos(turn) - b * math.sin(turn), b * math.cos(turn) + a * math.sin(turn)])
        # Keep every requested lot, moving colliding neighbours outward.
        while any(Polygon(ring).intersects(p) for p in occupied):
            step = max(2, w * 0.15)
            ring = [[a + step * math.cos(turn), b + step * math.sin(turn)] for a, b in ring]
        occupied.append(Polygon(ring).buffer(clearance * 0.45 + 0.05))
        n = max(1, round(building.levels * (1 + height_mix * (h * (ratio if i % 2 else 1) - 1))))
        result.append(stand(ring, building.height * n / building.levels, n, f"{building.id}-plot-{i}"))
    return result
