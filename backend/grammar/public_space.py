"""Pedestrian aprons, perimeter access and planting, local XY in metres."""

import random

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
import itertools


def landscape(blocks, road, walk, green, tree_spacing, seed, street_detail=1):
    rng = random.Random(seed)
    solids = [Polygon(b.footprint_local).buffer(0) for b in blocks]
    body = unary_union(solids)
    estate = body.minimum_rotated_rectangle.buffer(6 + walk, join_style=2)
    carriageway = estate.buffer(road, join_style=2).difference(estate)
    pedestrian = estate.difference(estate.buffer(-walk, join_style=2))
    links = []
    for polygon in solids:
        from shapely.ops import nearest_points

        a, b = nearest_points(polygon, estate.exterior)
        links.append(LineString([a, b]).buffer(walk * 0.45, cap_style=2))
    paths = unary_union([pedestrian, body.buffer(walk, join_style=2), *links]).intersection(estate).difference(body)
    planting = estate.difference(paths.union(body)).buffer(-1.25)

    def rings(shape):
        return [
            [list(r.coords) for r in [poly.exterior, *poly.interiors]]
            for poly in getattr(shape, "geoms", [shape])
            if poly.geom_type == "Polygon" and not poly.is_empty
        ]

    trees = []
    x, y, u, v = estate.bounds
    while x < u and len(trees) < 400:
        z = y
        while z < v and len(trees) < 400:
            p = Point(x + rng.uniform(-0.22, 0.22) * tree_spacing, z + rng.uniform(-0.22, 0.22) * tree_spacing)
            if rng.random() < green and planting.contains(p):
                trees.append([p.x, p.y, rng.uniform(3.2, 7.5), rng.randrange(4)])
            z += tree_spacing
        x += tree_spacing
    furniture = []
    if street_detail:
        import math

        def piece(x, y, angle, length, width, h, base, color):
            furniture.append([x, y, angle, length, width, h, base, color])

        points = list(estate.exterior.coords)
        for (x, y), (u, v) in itertools.pairwise(points):
            length = math.hypot(u - x, v - y)
            dx, dy = (u - x) / length, (v - y) / length
            nx, ny = (dy, -dx) if estate.exterior.is_ccw else (-dy, dx)
            angle = math.atan2(dy, dx)

            def place(along, out, a, b, h, base, color, x=x, y=y, dx=dx, dy=dy, nx=nx, ny=ny, angle=angle):
                piece(x + along * dx + out * nx, y + along * dy + out * ny, angle, a, b, h, base, color)

            for i in range(1, int(length / 6)):
                place(i * 6, road * 0.5, 2.4, 0.09, 0.014, -0.017, 0xEEE9D9)
            # Alternating curb lengths with a dropped crossing zone. The asphalt is continuous.
            for j in range(int(length / 1.5)):
                s = j * 1.5 + 0.75
                if abs(s - length * 0.5) > 2:
                    place(s, -0.09, 1.48, 0.18, 0.13, -0.018, 0xB6B5AA)
            if street_detail >= 2:
                for i in range(7):
                    place(length * 0.5, -0.0 + (i + 0.5) * road / 7, 3, road / 13, 0.016, -0.016, 0xE5E4D8)
                for i in range(1, int(length / 19) + 1):
                    s = length * i / (int(length / 19) + 1)
                    if abs(s - length * 0.5) < 2:
                        continue
                    place(s, -0.45, 0.115, 0.115, 5.2, 0, 0x555D5D)
                    place(s, 0.15, 0.11, 1.35, 0.105, 5.12, 0x4F5659)
                    place(s, 0.93, 0.35, 0.76, 0.14, 5, 0xD1CDBD)
            if street_detail >= 3:
                for start in (-3.5, 3.5):
                    s = length * 0.5 + start
                    for j in (-0.68, 0.68):
                        place(s + j, -0.28, 0.055, 0.055, 0.75, 0, 0x325C4A)
                    place(s, -0.28, 1.42, 0.055, 0.06, 0.74, 0x325C4A)
                    place(s, -0.28, 1.42, 0.05, 0.05, 0.29, 0x325C4A)
                    place(s + 0.92, -0.42, 0.29, 0.29, 0.67, 0, 0x4E5651)
                    place(s + 0.92, -0.42, 0.33, 0.33, 0.06, 0.67, 0x303636)
    return {
        "grass": rings(estate),
        "road": rings(carriageway),
        "walk": rings(paths),
        "trees": trees,
        "furniture": furniture,
    }
