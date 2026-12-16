"""Meter-based site kit. Each box has an aligned semantic part and material key."""

from math import ceil, cos, hypot, pi, sin

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

PALETTE = {
    "concrete": 0xB6B2A7,
    "paver": 0xD2C4AE,
    "steel": 0x465964,
    "timber": 0xAF784A,
    "paint": 0xFFF6DC,
    "rubber": 0xB96C51,
    "turf": 0x608965,
    "canopy": 0x548387,
    "brick": 0xB56343,
    "sand": 0xDFBD87,
}
YARDS = [
    "basketball",
    "futsal",
    "playground",
    "dog_run",
    "garden",
    "pergola",
    "forum",
    "passage",
    "market",
    "orchard",
]


def sitekit(site=None):
    if site is None:
        site = {"grass": [], "walk": [], "road": [], "trees": [], "furniture": []}
    if "parts" not in site:
        site["parts"] = [["street", "mixed"] for _ in site["furniture"]]
    site["materials"] = PALETTE
    return site


def frame(site, x=0, y=0):
    def put(tag, mat, u, v, w, d, h, z=0, a=0):
        site["furniture"].append([x + u, y + v, a, w, d, h, z, PALETTE[mat]])
        site["parts"].append([tag, mat])

    return put


def pilotis(site, blocks, h):
    site["base_m"] = h
    site["soffit_m"] = 0.18
    body = unary_union([Polygon(b.footprint_local).buffer(0) for b in blocks])
    put = frame(site)
    # Reserve a pedestrian spine between the two inner lines of supports.
    for p in getattr(body, "geoms", [body]):
        x0, y0, x1, y1 = p.bounds
        nx, ny = max(1, ceil((x1 - x0) / 5)), max(1, ceil((y1 - y0) / 5))
        inner = p.buffer(-0.32)
        first = len(site["parts"])

        for i in range(nx + 1):
            for j in range(ny + 1):
                u = x0 + 0.4 + (x1 - x0 - 0.8) * i / nx
                v = y0 + 0.4 + (y1 - y0 - 0.8) * j / ny
                if abs(v - (y0 + y1) / 2) < min(
                    1.12, (y1 - y0) * 0.32
                ) or not inner.covers(Point(u, v)):
                    continue
                put("pier", "concrete", u, v, 0.42, 0.42, h)
                put("capital", "concrete", u, v, 0.64, 0.64, 0.24, h - 0.24)

        if len(site["parts"]) == first:
            # Thin or skew wings may miss every point on a world-aligned grid.
            for f in p.exterior.coords:
                from shapely.ops import nearest_points

                if inner.is_empty:
                    break
                pt = nearest_points(Point(f), inner)[1]
                if all(
                    hypot(pt.x - b[0], pt.y - b[1]) > 1.5
                    for b in site["furniture"][first:]
                ):
                    put("pier", "concrete", pt.x, pt.y, 0.36, 0.36, h)


def yard(site, key, x, y, scale, detail):
    """Standard reservation 52 by 32 times scale. Vertical dimensions stay human."""
    emit = frame(site, x, y)

    def add(tag, mat, u, v, w, d, h, z=0.02, a=0):
        emit(tag, mat, u * scale, v * scale, w * scale, d * scale, h, z, a)

    def rail(u, v, w, z=0):
        add("rail", "steel", u, v, w, 0.07, 0.09, z + 1.04)
        n = ceil(w / 2)
        for i in range(n + 1):
            add("post", "steel", u - w / 2 + w * i / n, v, 0.075, 0.075, 1.04, z)

    def arc(u, v, r, z, mat="paint", start=0, end=2 * pi):
        for i in range(24):
            t = (end - start) / 24
            a = start + (i + 0.5) * t
            add(
                "arc",
                mat,
                u + r * cos(a) * cos(t / 2),
                v + r * sin(a) * cos(t / 2),
                2 * r * sin(t / 2) + 0.012,
                0.075,
                0.02,
                z,
                a + pi / 2,
            )

    sport = key in ("basketball", "futsal")
    ball = key == "basketball"
    w, d = (28, 15) if ball else (40, 20) if sport else (32, 18)
    surface = (
        "rubber"
        if ball
        else "turf"
        if key in ("futsal", "dog_run", "orchard", "garden")
        else "sand"
        if key == "playground"
        else "paver"
    )
    add("apron", surface, 0, 0, w + 4, d + 4, 0.08, -0.06)
    if detail < 2:
        return
    if sport:
        add("halfway", "paint", 0, 0, 0.08, d, 0.012)
        for sign in (-1, 1):
            add("touchline", "paint", 0, sign * d / 2, w, 0.08, 0.012)
            add("baseline", "paint", sign * w / 2, 0, 0.08, d, 0.012)
        arc(0, 0, 1.8 if ball else 3, 0.032)
    if key in ("garden", "orchard"):
        for i in range(-2, 3):
            for sign in (-1, 1):
                site["trees"].append(
                    [x + i * 6 * scale, y + sign * 5 * scale, 4 + i * 0.3, i % 4]
                )
                if detail >= 3:
                    add("tree surround", "brick", i * 6, sign * 5, 1.8, 1.8, 0.18)
        add("path", "paver", 0, 0, 36, 2, 0.05)
    elif key == "dog_run":
        rail(0, 10, 34)
        for sign in (-1, 1):
            rail(sign * 9, -10, 16)
            add("fence", "steel", sign * 17, 0, 0.08, 20, 1)
        for i in range(9):
            add("weave pole", "canopy", i - 4, 2, 0.12, 0.12, 0.9)
        for i in range(3):
            add("hurdle", "timber", i * 4 - 4, -3, 0.12, 2, 0.25 + i * 0.12)
    elif key == "playground":
        for i in (-1, 1):
            add("swing frame", "steel", i * 3, 0, 0.14, 0.14, 2.7)
            add("seat", "timber", i, 0, 1, 0.48, 0.12, 0.52)
            for k in (-0.43, 0.43):
                add("chain", "steel", i + k, 0, 0.04, 0.04, 2.06, 0.64)
        add("crossbeam", "canopy", 0, 0, 6.2, 0.18, 0.18, 2.7)
        for i in range(6):
            add("stepping drum", "brick", 7 + i, 4 - i, 0.77, 0.77, 0.24 + i * 0.08)
        for i in range(5):
            add("climbing tier", "timber", -9 + i, 3, 1, 3, 0.32 * (i + 1))
    elif key == "passage":
        # Two stairs and a clear upper crossing above the lower path.
        n = 20
        add("skywalk", "concrete", 0, 0, 18, 3, 0.28, 3.12)
        for sign in (-1, 1):
            rail(0, sign * 1.45, 18, 3.4)
            for j in (-7.8, 0, 7.8):
                add("support", "concrete", j, sign * 1.23, 0.42, 0.42, 3.12)
            for i in range(n):
                u = sign * (9 + (i + 0.5) * 0.4)
                add("stair", "concrete", u, 0, 0.4, 3, (n - i) * 0.17, 0)
                for side in (-1, 1):
                    add(
                        "guard",
                        "steel",
                        u,
                        side * 1.45,
                        0.4,
                        0.065,
                        1.05,
                        (n - i) * 0.17,
                    )
    elif key in ("pergola", "market"):
        for i in range(-2, 3):
            u = i * 5
            for j in (-2, 2):
                for k in (-2, 2):
                    add("post", "steel", u + j, k, 0.15, 0.15, 3)
            if key == "market":
                add("counter", "timber", u, -1, 3.8, 0.85, 0.96)
                add("awning", "canopy", u, 0, 4.92, 5, 0.16, 3)
            else:
                for j in range(8):
                    add("shade slat", "timber", u - 2.1 + j * 0.6, 0, 0.2, 5, 0.2, 3)
    elif key == "forum":
        for i in range(3):
            for j in range(18):
                a = (j + 0.5) * pi / 18
                add(
                    "amphitheatre",
                    "concrete",
                    (6 + i) * cos(a),
                    (6 + i) * sin(a),
                    1.04 + i * 0.17,
                    0.97,
                    0.4 * (i + 1),
                    0.02,
                    a + pi / 2,
                )
    if detail < 3:
        return
    for s in (-1, 1):
        if ball:
            add("stanchion", "steel", 15 * s, 0, 0.18, 0.18, 3.25)
            add("bracket", "steel", 13.9 * s, 0, 2.2, 0.1, 0.1, 3.18)
            add("backboard", "paint", 12.8 * s, 0, 0.09, 1.8, 1.05, 2.9)
            arc(12.54 * s, 0, 0.225, 3.05, "brick")
            arc(8.2 * s, 0, 1.8, 0.032)
            for j in (-1, 1):
                add("key", "paint", 11.1 * s, j * 2.45, 5.8, 0.07, 0.015)
        elif key == "futsal":
            for j in (-1, 1):
                add("goal post", "paint", 20 * s, j * 1.5, 0.1, 0.1, 2)
            add("crossbar", "paint", 20 * s, 0, 0.1, 3.1, 0.1, 2)
            if detail >= 5:
                for i in range(16):
                    add("net", "steel", 21 * s, i * 0.2 - 1.5, 0.02, 0.02, 2)
        if detail >= 4:
            for j in (-1, 1):
                add("bench", "timber", s * 10, j * 13, 3, 0.55, 0.13, 0.43)
                for k in (-1, 1):
                    add("foot", "concrete", s * 10 + k, j * 13, 0.16, 0.52, 0.43, 0)
                if detail >= 5:
                    add("lamp", "steel", s * 16, j * 14, 0.12, 0.12, 4, 0)
                    add("lamp head", "paint", s * 16, j * 14, 0.52, 0.32, 0.18, 4)
