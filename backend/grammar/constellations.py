"""Centres in units of one parcel. Both scales use the same local axes."""

from math import cos, pi, sin

MASKS = {
    "square": "xxx/x.x/xxx",
    "diamond": "..x/.x.x/x...x/.x.x/..x",
    "cross": ".x/xxx/.x",
    "long_cross": "..x/..x/xxxxx/..x/..x",
    "saltire": "x...x/.x.x/..x/.x.x/x...x",
    "cascade": "x/xx/xxx/xxxx",
    "stairs": "xx/.xx/..xx/...xx",
    "switchback": "xxxx/...x/xxxx/x/xxxx",
    "cloister": "xxxx/x..x/x..x/xxxx",
    "pinwheel": ".xx/.x.x/xxxxx/x..x/..xx",
    "ladder": "xxx/x.x/xxx/x.x/xxx",
    "barbell": "x...x/xxxxx/x...x",
    "trident": "x.x.x/x.x.x/xxxxx/..x",
    "wedge": "x/..x/....x/..x/x",
    "bowtie": "x...x/xx.xx/..x/xx.xx/x...x",
    "table": "xxxxx/.x.x/.x.x",
    "bridgehead": "xxx/.x/.x/xxx",
    "garden_gate": "xxxx/x..x/x..x",
    "checker": "x.x.x/.x.x/x.x.x",
    "fingers": "xxxxx/x.x.x/x.x.x",
    "scissor": "x..x/.xx/.xx/x..x",
    "ziggurat": "..x/.xxx/xxxxx",
    "courtyard_pair": "xxxxx/x.x.x/xxxxx",
    "portals": "xxx.x/x.xxx/x...x",
    "hook": "...x/...x/x..x/xxxx",
    "meander": "xxx../..xxx/....x/..xxx",
    "staples": "x.xx/x..x/xx.x",
    "fold": "x..x/xx.xx/.xx.x",
    "woven": "x.x.x/xxxxx/.x.x",
    "mill": "xx.x/.x.x/xxxxx/x.x/x.xx",
    "keyhole": ".xxx/.x.x/.xxx/..x/..x",
    "echelon": "xxx/.xxx/..xxx",
    "buttress": "x.x./xxxx/x.x.",
    "split_spine": ".x.x/xxxxx/..x/..x",
    "terraces": "xxxx/.xxx/..xx",
    "archipelago": "xx..x/x..xx/..x/xx..x",
}


def mask(text):
    points = [
        (x, y)
        for y, row in enumerate(text.split("/"))
        for x, c in enumerate(row)
        if c == "x"
    ]
    a, b = max(x for x, y in points) / 2, max(y for x, y in points) / 2
    return [(x - a, y - b, 0, 1) for x, y in points]


FORMS = {k: mask(v) for k, v in MASKS.items()}
for name, steps, span, aspect, lobes, drift in [
    ("ring", 10, 1, 1, 0, 0),
    ("crescent", 8, 0.64, 1, 0, 0),
    ("ellipse", 12, 1, 0.62, 0, 0),
    ("spiral", 14, 1.35, 1, 0, 2),
    ("fan", 7, 0.42, 1, 0, 0),
    ("horseshoe", 10, 0.81, 0.8, 0, 0),
    ("clover", 12, 1, 1, 3, 0),
    ("star", 10, 1, 1, 5, 0),
    ("rosette", 16, 1, 1, 4, 0),
    ("delta", 9, 1, 1, 3, 0),
    ("scallop", 9, 0.6, 1, 4, 0),
    ("crescent_gate", 7, 0.72, 0.68, 0, 0.7),
    ("nautilus", 11, 0.92, 0.78, 2, 1.2),
    ("ripple", 14, 1, 0.8, 7, 0),
    ("crown", 8, 0.51, 1, 6, 0),
    ("shell", 8, 0.75, 1, 3, 1),
    ("sickle", 6, 0.34, 0.62, 0, 0.8),
    ("orbital", 8, 1, 1, 0, 0),
]:
    pts = []
    for i in range(steps):
        t = i / steps
        theta = 2 * pi * span * t
        radius = (
            steps / (2 * pi * span) * (1 + (0.23 * cos(lobes * theta) if lobes else 0))
            + drift * t
        )
        pts.append(
            (radius * cos(theta), radius * aspect * sin(theta), 1 + theta * 2 / pi, 1)
        )
    FORMS[name] = pts


def skyline(pts, kind):
    for i, (x, y, t, _) in enumerate(pts):
        u = i / (len(pts) - 1)
        if kind == "stairs":
            h = 0.55 + 0.94 * u
        elif kind == "crest":
            h = 1.5 - abs(2 * u - 1)
        else:
            h = (1.42, 0.97, 0.65)[i % 3]
        yield x, y, t, h


LAYOUTS = {
    f"{k}_{kind}": list(skyline(points, kind))
    for k, points in FORMS.items()
    for kind in ("stairs", "crest", "cascade")
}
PROGRAMS = {
    "schools": "TsPgyR",
    "sport": "PbhRfT",
    "orchard": "EogSkP",
    "forum": "TmpRgl",
    "campus": "PuTwxs",
    "river": "SgpTyR",
    "market": "RmPxgE",
    "nursery": "EkTygo",
}
OUTLINES = {}


def plans():
    for form, points in FORMS.items():
        for label, sequence in PROGRAMS.items():
            name = f"{label}_{form}"
            OUTLINES[name] = points
            yield name, "".join(sequence[i % len(sequence)] for i in range(len(points)))
