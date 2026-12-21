"""Reonski Centar 201, south towers. Metre-based, local X/Z plan, Y up.

Local frame: +X runs along the OSM edge at bearing 90-deg, +Z faces bearing 180-deg.
Faces j=0 (+Z), 1 (+X), 2 (-Z), 3 (-X); u runs left to right seen from outside.
Corners A(-x,-z) B(+x,-z) C(+x,+z) D(-x,+z).

Stage 1 is the OSM envelope. Later stages are review passes and stay reproducible by
branching on `stage`. Plan offsets, wall plans and parapet heights come from the joint
camera/envelope registration in calib201.json (hand-measured corners, tools.reonski_calibrate).
"""
import json
import math
from functools import lru_cache
from pathlib import Path

T18, T16, T10, T08, T20 = 1563928778, 1563928777, 1563928774, 284497964, 1563928775
OSM = {T18: ("osm_1563928778", 25.29, 23.79, 10, -12.9),
       T16: ("osm_1563928777", 25.29, 23.79, 10, -12.9),
       T10: ("osm_1563928774", 25.29, 23.79, 10, -12.9),
       T08: ("osm_284497964", 25.29, 23.79, 10, -12.9),
       T20: ("osm_1563928775", 23.58, 24.76, 11, -10.8)}
PLANS = dict(OSM)
LABELS = {T18: "Fevruarski Pohod 18", T16: "Fevruarski Pohod 16", T10: "Fevruarski Pohod 10",
          T08: "Fevruarski Pohod 8", T20: "Fevruarski Pohod 20"}
LIMITS = {k: ((16, 40), (14, 36), (4, 14)) for k in PLANS}
VIEWS = {T18: [1, 2, 4], T16: [1, 2, 0], T10: [2, 0, 6], T08: [3, 2, 0], T20: [9, 1, 6]}
ALL_VIEWS = True  # render every street camera in every pass

CREAM, TERRA, GLASS, DARK, STONE, PALE = "#e3d3b8", "#b65a43", "#5c707a", "#3a3739", "#a59a8b", "#f1ebe0"
ROOF, RAIL, SHUTTER = "#9b9c98", "#4a4b4d", "#ece9e2"
CAL = Path(__file__).with_name("calib201.json")
PACKAGE_FILES = ("calib201.json",)   # data the recipe reads, shipped beside it in every package


@lru_cache(maxsize=1)
def calibration():
    return {k: v.get("solution") for k, v in json.loads(CAL.read_bytes()).items() if not k.startswith("_")}


def solved(number):
    return calibration().get(str(number)) or {}


# Storeys counted on registered frames where OSM building:levels disagrees (tower 20: OSM says 11, cam 1
# shows a ground storey and nine upper floors at a 2.98 m pitch under a 30.65 m roof edge).
MEASURED_LEVELS = {1563928775: 10}


def _apply_plans():
    for k, (key, w, d, n, deg) in OSM.items():
        s = solved(k)
        n = MEASURED_LEVELS.get(k, n)
        if s.get("plan"):
            PLANS[k] = (key, s["plan"][0], s["plan"][1], n, deg)


_apply_plans()


def camera(number, v):
    """Survey camera with the registered per-pano correction (shared by repeated frames)."""
    from tools.family_cycle import camera as base_camera, site_record
    from tools.reonski_calibrate import corrected, pano_key
    rec = site_record(__import__(__name__, fromlist=["x"]), number)
    cam = base_camera(rec, OSM[number][4], v)
    s = solved(number)
    anchor = solved(T18)
    g = (s.get("pitch_bias", anchor.get("pitch_bias", 0)), s.get("fov_scale", 1))
    shift = s.get("cams", {}).get(pano_key(v), [0, 0, 0, 0])
    return corrected(cam, shift, g)


def build(number, width=None, depth=None, levels=None, changes=2, stage=5):
    _, W0, D0, N0, _ = PLANS[number]
    w = W0 if width is None else width
    d = D0 if depth is None else depth
    n = N0 if levels is None else levels
    lim = LIMITS[number]
    if not (all(lo <= v <= hi for v, (lo, hi) in zip((w, d, n), lim)) and n == int(n) and stage in range(1, 8)):
        raise ValueError("outside family 201 limits")
    n = int(n)
    resized = (w, d, n) != (W0, D0, N0)
    rows = []
    mesh = dict(xyz=[], colors=[])

    def basis(x, z, theta=0):
        c, s = math.cos(theta), math.sin(theta)

        def f(u, y, t, a, b, q, color, tag="wall", finish=None):
            if min(a, b, q) <= 0:
                # on the surveyed envelope every part must have a size; a resized tower can squeeze a
                # measured opening or band to nothing, and that part is then dropped
                assert resized, (a, b, q, tag)
                return
            rows.append([round(v, 5) for v in (x+c*u+s*t, y+b/2, z-s*u+c*t, a, b, q)]
                        + [color, tag, 0, 0, theta]+([{"finish": finish}] if finish else []))

        def offset(u, t, turn=0):
            return basis(x+c*u+s*t, z-s*u+c*t, theta+turn)
        f.offset = offset
        f.point = lambda u, y, t: (x+c*u+s*t, y, z-s*u+c*t)
        return f

    def tri(a, b, c, paint):
        for p in (a, b, c):
            mesh["xyz"].extend(p)
        mesh["colors"].append(paint)

    def quad(a, b, c, e, paint):
        tri(a, b, c, paint)
        tri(a, c, e, paint)

    def pane(g, u, y, a, b, t=0, frame=PALE):
        g(u, y-.05, t+.03, a+.16, b+.14, .1, frame, "frame")
        g(u, y, t+.09, a, b, .06, GLASS, "pane", "clear")

    if stage == 1:
        ground, pitch = 3.6, 2.95
        h = ground+(n-1)*pitch
        f = basis(0, 0)
        f(0, 0, 0, w, h, d, TERRA)
        f(0, h, 0, w, .3, d, STONE, "roof")
        for j in range(4):
            span = d if j % 2 else w
            g = f.offset(*[(0, d/2), (w/2, 0), (0, -d/2), (-w/2, 0)][j], j*math.pi/2)
            bays = max(1, round(span/3.2))
            for a in range(bays):
                u = span*((a+.5)/bays-.5)
                for i in range(1, n):
                    pane(g, u, ground+(i-1)*pitch+.9, 1.3, 1.4)
        return rows

    if stage >= 3 or (number != T18 and stage >= 2):
        return tower(number, w, d, n, stage, changes, rows, mesh, basis, tri, quad, levels)

    # ---- registered massing (pass 2) ----
    s = solved(number)
    sx, sz = s.get("offset", [0, 0])
    top = s.get("height", 3.7+(n-1)*2.75+.5)*(1 if levels is None else 1)
    cornice = .55
    ground = 3.7
    pitch = (top-cornice-ground)/(N0-1)
    if levels is not None:
        top = ground+(n-1)*pitch+cornice
    eave = top-cornice
    c = 2.6   # corner loggia length along each face
    k = 1.55  # corner loggia depth (wall set back from the envelope)
    f = basis(sx, sz)

    # ground storey fills the plan; upper storeys form a cross that leaves four open corners
    f(0, 0, 0, w, ground, d, STONE, "podium")
    f(0, ground, 0, w, eave-ground, d-2*c, TERRA)
    f(0, ground, 0, w-2*c, eave-ground, d, TERRA)
    # corner back walls are recessed by k inside the cross arms
    for sxn in (-1, 1):
        for szn in (-1, 1):
            cx, cz = sxn*(w/2-c/2), szn*(d/2-c/2)
            # infill the inner (c-k) square so the open loggia is an L of depth k
            fx, fz = sxn*(w/2-c+(c-k)/2), szn*(d/2-c+(c-k)/2)
            f(fx, ground, fz, c-k, eave-ground, c-k, TERRA, "corner")
            for i in range(N0-1 if levels is None else n-1):
                y = ground+i*pitch
                f(cx, y-.2, cz, c, .2, c, PALE, "slab")
    # cornice over the full plan, closing the loggias at the top
    f(0, eave, 0, w+.5, cornice, d+.5, TERRA, "cornice")
    f(0, eave+cornice-.12, 0, w+.62, .12, d+.62, PALE, "coping")
    # low pyramid roof inside the cornice
    p = f.point
    y0, rise = top, 1.5
    A, B, C, D = p(-w/2-.2, y0, -d/2-.2), p(w/2+.2, y0, -d/2-.2), p(w/2+.2, y0, d/2+.2), p(-w/2-.2, y0, d/2+.2)
    apex = p(0, y0+rise, 0)
    for a, b in ((B, A), (C, B), (D, C), (A, D)):
        tri(a, b, apex, ROOF)

    # cream panels and windows, face by face
    for j in range(4):
        L = d if j % 2 else w
        T = w if j % 2 else d
        g = f.offset(*[(0, d/2), (w/2, 0), (0, -d/2), (-w/2, 0)][j], j*math.pi/2)
        inner = L-2*c
        for a in (-1, 1):
            u = a*inner/4
            g(u, ground, .04, inner/2-1.4, eave-ground, .08, CREAM, "panel")
            for col in (-1, 1):
                for i in range(N0-1 if levels is None else n-1):
                    y = ground+i*pitch
                    pane(g, u+col*inner/9, y+.95, 1.15, 1.35, .08)
    if mesh["xyz"]:
        rows.append([0, 0, 0, 1, 1, 1, PALE, "roofMesh", 0, 0, 0, mesh])
    return rows


def closeups(number, w, d, n):
    h = 29
    return [[0, 1.7, d/2+12, 0, 4, 46], [-w*.25, h*.6, d/2+16, 0, 2, 44],
            [w*.3, h+14, d*.45+12, -20, -40, 56], [-w*.3, h+12, -d*.45-12, 160, -36, 52]]


# ---------------------------------------------------------------------------
# Pass 3 onwards: elevations measured on registered frames (tools.reonski_measure).
# u is metres from the face centre, left to right seen from outside, on the wall plan.
# Segment kinds: band (terracotta corner band with a stack of openings), cream (raised
# framed panel), terra (plain terracotta), stair (recessed glazed stair curtain), loggia
# (recessed balcony stack). Window kinds: w, fb (french balcony door), small, wide.
# Band patterns read bottom to top, one letter per upper storey: L loggia, W window.
# Ground kinds: shop, recess, entrance, stone.
# "inferred" faces borrow the layout of another face and are never scored as verified.
SPEC = {
    T18: {
        1: dict(segments=[(-11.69, -9.2, "band", "WLLLLLLLL", -10.1), (-9.2, -1.87, "cream"), (-1.87, -1.43, "terra"),
                          (-1.43, .98, "stair"), (.98, 1.4, "terra"), (1.4, 9.37, "cream"),
                          (9.37, 11.69, "band", "LLWWWWWLL", 10.05)],
                windows=[(-7.7, "small"), (-4.9, "fb"), (-2.6, "fb"), (2.75, "fb"), (4.4, "fb"), (7.8, "wide")],
                ground=[(-11.69, -8.2, "stone"), (-8.2, -3.6, "recess"), (-3.6, -1.43, "stone"),
                        (-1.43, .98, "entrance"), (.98, 11.69, "stone")], source="cams 0, 1 (east, frontal)"),
        3: dict(segments=[(-11.69, -9.74, "band", "LWLLLLLWW", -10.25), (-9.74, -4.28, "cream"),
                          (-4.28, 2.95, "loggia"), (2.95, 8.93, "cream"), (8.93, 11.69, "band", "LLLLLLLLW", 9.95)],
                windows=[(-8.1, "w"), (-5.44, "w"), (4.55, "w"), (7.51, "w")],
                ground=[(-11.69, -9.74, "stone"), (-9.74, 8.93, "shop"), (8.93, 11.69, "stone")],
                source="cams 2, 3 (west)"),
        2: dict(segments=[(-10.69, -3.63, "cream"), (-3.63, 3.59, "terra"), (3.59, 8.19, "cream"),
                          (8.19, 10.69, "band", "LLLWLLLLL", 9.6)],
                windows=[(-7.26, "w"), (-5.05, "w"), (-2.34, "fb"), (.2, "w"), (2.9, "small"), (4.98, "w"),
                         (7.27, "w")],
                ground=[(-10.69, -3.6, "recess"), (-3.6, 9.6, "shop"), (9.6, 10.69, "stone")], source="cam 4 (north)"),
        0: dict(inferred=2, source="unseen; 180-degree rotation of the north elevation"),
    },
}
SPEC[T18][0] = dict(SPEC[T18][2], inferred=2, source=SPEC[T18][0]["source"])

# Tower 16: north and west measured on its own registered frames; east and south never seen close up.
SPEC[T16] = {
    2: dict(segments=[(-10.75, -8.66, "band", "LLLLLLLLL", -9.7), (-8.66, -3.67, "cream"), (-3.67, 3.76, "terra"),
                      (3.76, 9.09, "cream"), (9.09, 10.83, "band", "LLLLLLLLL", 9.95)],
            windows=[(-7.13, "w"), (-5.0, "narrow"), (-2.48, "w"), (-.07, "fb"), (2.37, "w"), (6.57, "w")],
            ground=[(-10.83, 10.83, "stone")], source="cams 10, 1, 12 (north)"),
    3: dict(segments=[(-11.7, -9.66, "band", "LLLLLLLLL", -10.6), (-9.66, -3.68, "cream"), (-3.68, 2.5, "loggia"),
                      (2.5, 9.62, "cream"), (9.62, 11.7, "band", "LLLLLLLLL", 10.6)],
            windows=[(-7.7, "w"), (-4.8, "w"), (4.1, "w"), (7.1, "w")],
            ground=[(-11.7, -.83, "black"), (-.83, 9.42, "shop"), (9.42, 11.7, "stone")], source="cams 2, 6, 8 (west)"),
    1: dict(inferred=(T18, 1), source="far views only (cams 0, 7); borrowed from the anchor's east elevation"),
    0: dict(inferred=2, source="unseen; 180-degree rotation of the north elevation"),
}

# Tower 10 is the anchor turned a quarter: its north face is the anchor's west (central loggia stack),
# its west face the anchor's north/south type. East and south are never photographed, so they borrow
# the anchor faces that this rotation brings round (north type on the east, the stair face on the south),
# which the satellite supports: the roof housing sits south of the apex.
SPEC[T10] = {
    2: dict(segments=[(-10.86, -9.06, "band", "WLLLWLWWW", -10.0), (-9.06, -3.43, "cream"), (-3.43, 3.87, "loggia"),
                      (3.87, 8.67, "cream"), (8.67, 10.86, "band", "LLLLWWWWL", 9.75)],
            windows=[(-7.49, "w"), (-4.48, "w"), (4.81, "w"), (7.36, "w")],
            loggia_states=("OGOOGOOOG", "OOOODOBOG"),
            ground=[(-10.86, 10.86, "resid")], source="cams 10, 2, 11 (north)"),
    3: dict(segments=[(-11.71, -9.93, "band", "LLLLLLWLW", -11.0), (-9.93, -4.56, "cream"), (-4.56, -1.41, "terra"),
                      (-1.41, 1.49, "cream"), (1.49, 4.63, "terra"), (4.63, 9.65, "cream"),
                      (9.65, 11.71, "band", "LWLWWLWWL", 10.64)],
            windows=[(-8.08, "w"), (-5.68, "w"), (-3.23, "small"), (-.15, "fb"), (2.65, "w"), (5.89, "w"), (8.12, "w")],
            ground=[(-11.71, 11.71, "resid")], source="cams 3, 1, 12 (west)"),
    1: dict(inferred=(T18, 2), source="unseen; the anchor's north elevation, brought round by the quarter turn"),
    0: dict(inferred=(T18, 1), source="unseen; the anchor's east stair elevation, brought round by the quarter turn"),
}

# Tower 8 repeats tower 10's quarter-turned arrangement (central loggia stack on the north, the pier face on
# the west), with shops along both street fronts. East and south are borrowed exactly as on tower 10.
SPEC[T08] = {
    2: dict(segments=[(-10.87, -8.13, "band", "WLWWWWWWW", -9.3), (-8.13, -3.16, "cream"), (-3.16, 3.23, "loggia"),
                      (3.23, 8.81, "cream"), (8.81, 10.87, "band", "LWWWWLWLW", 9.74)],
            windows=[(-7.01, "w"), (-4.53, "w"), (4.28, "w"), (7.26, "w")],
            loggia_states=("OOOGBOOGA", "OODOOOOGG"),
            ground=[(-10.87, 10.87, "shop")], source="cam 3 (north, frontal), cams 8, 11"),
    3: dict(segments=[(-11.73, -9.59, "band", "LLLLWWWWW", -10.73), (-9.59, -3.86, "cream"), (-3.86, -.99, "terra"),
                      (-.99, 1.41, "cream"), (1.41, 4.16, "terra"), (4.16, 9.26, "cream"),
                      (9.26, 11.73, "band", "WLWLWLWLW", 10.81)],
            windows=[(-7.72, "w"), (-5.64, "w"), (-3.04, "small"), (-.05, "fb"), (2.67, "w"), (5.75, "w"), (7.89, "w")],
            ground=[(-11.73, 11.73, "shop")], source="cams 2, 4 (west)"),
    1: dict(inferred=(T18, 2), source="unseen; the anchor's north elevation, brought round by the quarter turn"),
    0: dict(inferred=(T18, 1), source="far view only (cam 0); the anchor's east stair elevation, brought round"),
}

# Tower 20 is the family's variant: terracotta walls with cream-surrounded windows, cream corner stacks of
# recessed balconies (wide on the east face, narrow on the south) and a central stack of projecting balconies
# on the south. North and west are never photographed: they repeat south and east turned half round.
SPEC[T20] = {
    0: dict(segments=[(-11.43, -10.2, "cband", "LLLLLLLLL"), (-10.2, -3.82, "terra"), (-3.82, 3.29, "balc"),
                      (3.29, 9.73, "terra"), (9.73, 11.43, "cband", "LLLLLLLLL")],
            windows=[(-8.51, "slim"), (-7.26, "slim"), (-5.28, "w"), (4.7, "w"), (6.77, "slim"), (8.43, "slim")],
            loggia_states=("BOOOAGOOO", "BOOOBBOGO"),
            ground=[(-11.43, 11.43, "resid")], source="cams 1, 3, 9 (south, frontal)"),
    1: dict(segments=[(-11.8, -8.18, "cband", "LLLLLLLLL"), (-8.18, 7.18, "terra"), (7.18, 11.8, "cband", "GGLGLGLGL")],
            windows=[(-6.91, "w"), (-3.92, "w"), (-1.3, "fb"), (2.07, "w"), (4.7, "slim"), (6.2, "slim")],
            ground=[(-11.8, 11.8, "resid")], pipes=[-4.3, 6.8], source="cams 0, 4 (east, frontal)"),
    2: dict(inferred=0, source="unseen; 180-degree rotation of the south elevation"),
    3: dict(inferred=1, source="unseen; 180-degree rotation of the east elevation"),
}

# Corrections found in later rounds: (number, face, first stage, replacement fields).
REVISIONS = [
    # Round 3 inspection of cams 4 and 12: the north face has a corner band at the east (B) end too.
    (T18, 2, 4, dict(segments=[(-10.69, -8.85, "band", "LLLLLWLLL", -9.75), (-8.85, -3.2, "cream"), (-3.2, 3.54, "terra"),
                               (3.54, 8.48, "cream"), (8.48, 10.69, "band", "LLLWLLLLL", 9.75)],
                     windows=[(-7.02, "w"), (-4.67, "w"), (-1.93, "fb"), (.08, "w"), (2.55, "small"), (4.93, "w"), (7.02, "w")],
                     ground=[(-10.69, -3.6, "recess"), (-3.6, 9.6, "shop"), (9.6, 10.69, "stone")],
                     source="cams 4, 12 (north), remeasured")),
    (T18, 0, 4, dict(inferred=2, source="unseen; 180-degree rotation of the remeasured north elevation")),
    # Round 3 inspection of cam 2: the west loggia bays differ floor by floor (bottom to top, left then right).
    # O open with railing, G glazed enclosure, B glazed with blind down, A striped awning, D dark glazing.
    (T18, 3, 4, dict(loggia_states=("AGOAGBDBO", "AOGGAGAOO"))),
    # Round 4, cam 4 zoom: the centre column carries the french balconies; the left one is a plain window.
    # Tower 16 pass 3 (cam 10 and cam 2 zooms): band openings floor by floor, west loggia bay states.
    (T16, 2, 3, dict(segments=[(-10.75, -8.66, "band", "WLLLWWLLW", -9.7), (-8.66, -3.67, "cream"),
                               (-3.67, 3.76, "terra"), (3.76, 9.09, "cream"), (9.09, 10.83, "band", "LLLWLWLWW", 9.95)])),
    (T16, 3, 3, dict(segments=[(-11.7, -9.66, "band", "LLLWWLLLL", -10.6), (-9.66, -3.68, "cream"),
                               (-3.68, 2.5, "loggia"), (2.5, 9.62, "cream"), (9.62, 11.7, "band", "WLLLWLLWW", 10.6)],
                     loggia_states=("OAGBGOOGO", "BGGGGOGGG"))),
    # Tower 16 pass 4 (cams 1 and 10 at full size): the east cream column carries one wide triple window per
    # floor, and the west ground storey ends in a dark glazed box rather than stone.
    (T16, 2, 4, dict(windows=[(-7.13, "w"), (-5.0, "narrow"), (-2.48, "w"), (-.07, "fb"), (2.37, "w"), (6.57, "wide")])),
    (T16, 3, 4, dict(ground=[(-11.7, -.83, "black"), (-.83, 9.42, "shop"), (9.42, 11.7, "recess")])),
    # Tower 10 pass 3 (cams 10, 11): main entrance with a dark canopy under the loggia stack, and a
    # secondary door under the west band.
    (T10, 2, 3, dict(ground=[(-10.86, .4, "resid"), (.4, 4.5, "entrance"), (4.5, 8.9, "resid"), (8.9, 10.3, "entrance"),
                             (10.3, 10.86, "resid")])),
    # Tower 10 pass 4 (cam 10 zoom): the ground storey under the loggia stack is a white-framed glazed lobby
    # beside the canopied entrance.
    (T10, 2, 4, dict(ground=[(-10.86, -2.6, "resid"), (-2.6, .4, "recess"), (.4, 4.5, "entrance"), (4.5, 8.9, "resid"),
                             (8.9, 10.3, "entrance"), (10.3, 10.86, "resid")])),
    # Tower 8 pass 3 (cams 2, 3, 8 at full size): the shop row splits into dark glazed units, vinyl-papered
    # units and a cafe with awnings on the west front.
    (T08, 2, 3, dict(ground=[(-10.87, -4.4, "shop"), (-4.4, 4.3, "shop"), (4.3, 10.87, "vinyl")])),
    (T08, 3, 3, dict(ground=[(-11.73, -4.0, "vinyl"), (-4.0, -.05, "shop"), (-.05, 9.3, "cafe"), (9.3, 11.73, "stone")])),
    (T18, 2, 5, dict(windows=[(-7.02, "w"), (-4.67, "w"), (-1.93, "w"), (.08, "fb"), (2.55, "small"), (4.93, "w"),
                              (7.02, "w")])),
]


# Roof furniture read off the satellite mosaic (tools.survey_sitemap crops, 0.22 m/px), corrected for the
# roughly 7.6 m north and 1.9 m east relief displacement of a 29 m roof. Apex-relative plan metres.
ROOF_VENTS = {
    T18: ((-6.7, -9.8), (-2.0, -8.7), (-4.2, -5.8), (-.9, -4.6), (-.6, -2.3), (3.3, 2.1), (5.5, 2.1),
          (-.9, 5.2), (-4.2, 6.6), (1.1, 6.8), (-6.2, 8.8), (9.1, 7.4)),
    T16: ((-9.3, -9.1), (4.2, -8.9), (-4.5, -5.9), (6.1, -5.5), (-1.7, -4.4), (-1.4, -1.9), (.8, -1.9), (8.0, -1.1),
          (1.4, 1.7), (-1.4, 2.8), (6.1, 2.2), (-1.4, 5.3), (-4.5, 6.7), (-9.5, 9.5), (3.9, 10.0),
          (-7.5, -2.7), (-7.5, -.7), (-7.5, 1.3), (-7.5, 3.3)),   # the dark bar on sat16: a row of four stacks
    # sat20, measured from the apex: a row of stacks along the north slope and two pairs lower down
    T20: ((-6.2, -9.7), (5.4, -10.0), (-7.3, -6.9), (-3.6, -7.5), (1.0, -7.5), (2.7, -7.5), (-6.2, 1.7), (5.7, 1.7),
          (-9.6, 5.8), (9.3, 5.8)),
    T10: ((-10.6, -7.2), (-6.4, -5.0), (-9.3, -2.7), (-5.0, -1.9), (5.0, -5.5), (8.0, -6.6), (4.4, -1.6), (5.8, -.4),
          (-9.6, 3.7), (-4.5, 5.3), (6.9, 8.4)),
}
# Roof furniture that only enters at a later pass of a tower: (tower: first stage).
ROOF_FROM = {T20: 5}
HOUSING = {T16: (3.3, 6.3, -4.1, -2.7), T08: (-1.9, 2.6, 2.0, 10.9),
           T20: (-.7, .7, -.1, .9),   # sat20: only a small hatch box at the apex
           T10: (-1.9, 2.6, 2.0, 10.9)}   # tower 10 is the anchor turned 90 degrees: housing beside the south stair   # sat16: a small dark box, not the anchor's long housing

# Single-storey annexes in front of a face: face, u0, u1, depth, height, note.
ANNEX = {
    # cams 1, 10, 12: black-clad commercial pavilion along the whole north face, one storey, projecting
    # a few metres; brand lettering and the casino graphics are deliberately left out.
    T16: [dict(face=2, u0=-11.2, u1=11.6, depth=4.0, height=3.3, portal=(-3.6, -.1), last=2),
          # pass 3, cams 2 and 10: the pavilion is shallower and lower; its west end barely shows past corner A
          dict(face=2, u0=-11.2, u1=11.6, depth=2.2, height=3.1, portal=(-3.6, -.1), first=3),
          # pass 5, cam 2 at full size: the pavilion wraps the north-west corner and runs along the west
          # ground storey at full pavilion height as far as the shop, flush with its north return.
          dict(face=3, u0=-13.9, u1=-.83, depth=.77, height=3.1, portal=None, first=5)],
}


# Ground storey height where it differs from the anchor's 2.85 m: (tower, first stage, metres).
GROUND = [
    # Tower 10 pass 4, cam 10 frontal: window sills step 2.69 m from 3.21 m to 24.70 m, so the first floor
    # sits near 2.3 m above the north grade (the terrace over the garage is higher than the street).
    (T10, 4, 2.3),
    # Tower 8 pass 5, cam 3 frontal: sills step 2.55 m from 4.50 m to 24.87 m, so the shop storey is taller.
    (T08, 5, 3.5),
]
# Cornice zone height (eave to roof edge) where it differs from 0.6 m.
CORNICE = [
    (T08, 5, 1.75),   # cam 3: about 2 m of plain terracotta between the top window heads and the roof edge
]

# First stage at which corner-band openings slide off the corner pier instead of clipping (a pass-5 finding
# on tower 10; earlier passes keep their clipped slits so they stay reproducible).
BAND_SHIFT = {T10: 5, T16: 6, T18: 6, T08: 2, T20: 2}

# Basement garage ramps dropping beside a face: face, u0, u1, length (metres outward).
RAMPS = {
    T10: [dict(face=2, u0=-9.8, u1=-5.3, length=9.0, last=2),   # cam 2: ramp to a garage door under the north-east bay
          # pass 3, cam 2 at full size: a sunken forecourt runs along the face in front of the garage door,
          # held by a brick wall at the east end and a striped retaining wall under a raised terrace.
          dict(face=2, u0=-9.8, u1=-5.3, length=6.0, forecourt=(-10.7, 2.0), terrace=1.6, first=3)],
    # tower 8 pass 3, cams 3 and 8: the same arrangement on the north front, door under the shop terrace
    T08: [dict(face=2, u0=-6.5, u1=-3.2, length=5.0, forecourt=(-6.8, 10.5), terrace=3.5, first=3, last=3),
          # pass 4, cam 8 at full size: the ramp is east of the shop terrace and drops to a door under the
          # north-east corner; the terrace in front of the shops is raised with steps at its west end.
          dict(face=2, u0=-10.6, u1=-7.9, length=8.0, sunken=(-16.0, -7.8), plaza=(-7.8, 11.4, 3.6, (4.0, 9.0)),
               first=4)],
}


def annex(f, w, d, ax, lv):
    j = ax["face"]
    g = f.offset(*[(0, d/2), (w/2, 0), (0, -d/2), (-w/2, 0)][j], j*math.pi/2)
    u0, u1, dep, ht = ax["u0"], ax["u1"], ax["depth"], ax["height"]
    mid, span = (u0+u1)/2, u1-u0
    g(mid, 0, dep/2, span, ht, dep, "#1c1b1d", "annex")
    g(mid, ht, dep/2, span+.1, .12, dep+.1, "#2b2a2c", "coping")
    g(mid, .1, dep+.01, span-.2, .06, .03, "#d7d3cc", "trim")          # pale base and head trims
    g(mid, ht-.35, dep+.01, span-.2, .06, .03, "#d7d3cc", "trim")
    if not ax.get("portal"):
        return
    p0, p1 = ax["portal"]
    pm, ps = (p0+p1)/2, p1-p0
    for inset in (0, .35):                                              # double white portal frame
        g(pm-ps/2+inset, 0, dep+.03, .1, ht-.45-inset, .05, "#f2f0ec", "portal")
        g(pm+ps/2-inset, 0, dep+.03, .1, ht-.45-inset, .05, "#f2f0ec", "portal")
        g(pm, ht-.55-inset, dep+.03, ps-2*inset, .1, .05, "#f2f0ec", "portal")
    g(pm, 0, dep+.02, ps*.45, 2.3, .04, "#39454b", "pane", "clear")


def scaled(spec, L, own):
    """A face borrowed from a sibling, or any face of a resized tower, is stretched to the wall length.
    own = (tower, face) of the face being built."""
    ref = spec.get("inferred")
    src = ref if isinstance(ref, tuple) else own
    _, w0, d0, _, _ = PLANS[src[0]]
    L0 = d0 if src[1] % 2 else w0
    if L == L0:
        return spec
    k = L/L0
    out = dict(spec)
    out["segments"] = [(a*k, b*k, kind, *rest[:1], *[r*k for r in rest[1:]]) for a, b, kind, *rest in spec["segments"]]
    out["windows"] = [(u*k, kind) for u, kind in spec["windows"]]
    out["ground"] = [(a*k, b*k, kind) for a, b, kind in spec["ground"]]
    return out


def level(number, stage):
    """Feature level of the shared vocabulary. Siblings start at pass 2 with everything the anchor
    learned through its pass 5 plus its pending pass-6 fix (level 6), then add their own rounds."""
    if number == T18:
        return stage if stage <= 5 else stage+1   # anchor pass 6 picks up the siblings' findings too
    return stage+4


def face_spec(number, j, stage):
    spec = dict(SPEC[number][j])
    for num, face, first, fields in REVISIONS:
        if num == number and face == j and stage >= first:
            spec.update(fields)
    ref = spec.get("inferred")
    if ref is not None and level(number, stage) >= 4:
        # an int borrows another face of the same tower; a (tower, face) pair borrows a sibling's face
        src = face_spec(ref[0], ref[1], 99) if isinstance(ref, tuple) else face_spec(number, ref, stage)
        spec = dict(src, inferred=ref, source=spec["source"])
    return spec

STONECLAD, SHOPGLASS, SOFFIT = "#b8a587", "#3f4d55", "#d9cdb8"


def tower(number, w, d, n, stage, changes, rows, mesh, basis, tri, quad, levels):  # noqa: C901
    """Pass 3+: skin-and-core tower. A 1.0 m skin carries every recess; the core is the back wall."""
    s = solved(number)
    sx, sz = s.get("offset", [0, 0])
    N0 = PLANS[number][3]
    lv = level(number, stage)
    top = s.get("height", 29.0)
    cornice, ground, k = .6, 2.85, 1.0
    for num, first, value in GROUND:
        if num == number and stage >= first:
            ground = value
    for num, first, value in CORNICE:
        if num == number and stage >= first:
            cornice = value
    pitch = (top-cornice-ground)/(N0-1)
    upper = n-1
    eave = ground+upper*pitch
    top = eave+cornice
    f = basis(sx, sz)
    spec = {j: scaled(face_spec(number, j, stage), (d if j % 2 else w), (number, j)) for j in range(4)}
    terra = TERRA if lv < 4 else "#c96b52" if lv == 4 else "#c27560"
    interior = TERRA if lv < 4 else "#5a4741"

    def floor_y(i):          # i = 1..upper, floor level of upper storey i
        return ground+(i-1)*pitch

    # core (back wall of every recess) and ground storey
    f(0, 0, 0, w-2*k, eave, d-2*k, interior, "core")
    f(0, ground-.32, 0, w+.12, .32, d+.12, terra, "string")

    def face(j):
        L = d if j % 2 else w
        g = f.offset(*[(0, d/2), (w/2, 0), (0, -d/2), (-w/2, 0)][j], j*math.pi/2)
        # skins: faces 0/2 own the corner squares
        lim = L/2 if j % 2 == 0 else L/2-k
        return g, L, lim

    def solid(g, u0, u1, y0, y1, t0, t1, color, tag="wall"):
        if u1-u0 > .005 and y1-y0 > .005 and t1-t0 > .005:
            g((u0+u1)/2, y0, (t0+t1)/2, u1-u0, y1-y0, t1-t0, color, tag)

    def skin(g, lim, y0, y1, holes, color):
        """Skin between -lim..lim and y0..y1 with rectangular through-holes (u0,u1,h0,h1)."""
        cuts = sorted({-lim, lim, *[max(-lim, min(lim, x)) for h in holes for x in h[:2]]})
        for a, b in zip(cuts, cuts[1:]):
            mid = (a+b)/2
            spans = sorted((h[2], h[3]) for h in holes if h[0] < mid < h[1])
            y = y0
            for h0, h1 in spans:
                solid(g, a, b, y, h0, -k, 0, color)
                y = max(y, h1)
            solid(g, a, b, y, y1, -k, 0, color)

    surround = number == T20

    def window(g, u, y, kind):
        wd, ht, sill = {"w": (1.25, 1.45, .95), "fb": (.95, 2.15, .12), "small": (.62, .62, 1.6),
                        "wide": (1.85, 1.45, .95), "narrow": (.6, 1.15, 1.15), "slim": (.9, 1.35, .95)}[kind]
        yb = y+sill
        if surround:   # tower 20: every window sits in a broad cream render surround
            g(u, yb-.22, .01, wd+.5, ht+.44, .05, "#ead9bd", "surround")
        g(u, yb-.06, .02, wd+.2, ht+.16, .08, PALE, "frame")
        g(u, yb, .07, wd, ht, .05, GLASS, "pane", "clear")
        g(u, yb, .1, .05, ht, .04, PALE, "mullion")
        if kind != "small":
            g(u, yb+ht-.32, .1, wd, .32, .06, SHUTTER, "blind")       # roller shutter box/blind
            g(u, yb-.1, .12, wd+.28, .06, .2, PALE, "sill")
        if kind == "fb":
            rail(g, u-wd/2, u+wd/2, yb, .26, .9)

    def awning(g, u, span, y):
        # striped canvas awning dropping forward from the loggia head
        for q in range(max(4, int(span/.3))):
            uu = u-span/2+(q+.5)*span/max(4, int(span/.3))
            g(uu, y-.55, .25, span/max(4, int(span/.3))-.01, .07, 1.0, "#e8e2d3" if q % 2 else "#8d6a4f", "awning")
        g(u, y-.75, .74, span, .22, .04, "#e8e2d3", "valance")

    def rail(g, u0, u1, y, t, hgt=1.0):
        g((u0+u1)/2, y+hgt-.05, t, u1-u0, .05, .05, RAIL, "rail")
        m = max(2, int((u1-u0)/.13))
        for q in range(m+1):
            g(u0+(u1-u0)*q/m, y, t, .022, hgt-.05, .022, RAIL, "baluster")

    for j in range(4):
        fs = spec[j]
        g, L, lim = face(j)
        holes, ground_holes = [], []
        for seg in fs["segments"]:
            u0, u1, kind = seg[:3]
            a, b = max(u0, -lim+.05), min(u1, lim-.05)
            if kind == "band":
                pattern, centre = seg[3], seg[4]
                half = min(.55, (u1-u0)/2-.25)
                c0, c1 = max(centre-half, -lim+.05), min(centre+half, lim-.05)
                if stage >= BAND_SHIFT.get(number, 99):
                    # tower 10 pass 5 (cam 3 full size): a band opening next to a corner keeps its full width
                    # and slides inward off the corner pier instead of being clipped to a slit
                    c0, c1 = (c0, c0+2*half) if c0 > centre-half else (c1-2*half, c1) if c1 < centre+half else (c0, c1)
                for i in range(1, upper+1):
                    y = floor_y(i)
                    if lv >= 7:   # tower 16 cam 10 zoom: a projecting terracotta ledge marks every storey of a band
                        solid(g, max(u0, -lim)+.02, min(u1, lim)-.02, y-.16, y+.02, -.05, .16, "#b0624f", "ledge")
                    if pattern[(i-1) % len(pattern)] == "L":
                        holes.append((c0, c1, y+.02, y+pitch-.42))
                        solid(g, c0, c1, y-.12, y+.02, -k, .12, PALE, "slab")
                        rail(g, c0+.04, c1-.04, y+.02, -.06)
                    else:
                        window(g, (c0+c1)/2, y, "w")
            elif kind == "cband":
                # tower 20: cream corner stacks of recessed balconies; a projecting pale slab and a rail per floor
                pattern = seg[3]
                ca, cb = a+.25, b-.25
                if stage < 3:
                    g((a+b)/2, ground, .02, b-a, eave-ground, .04, "#e6d8c0", "panel")
                else:   # pass 3 (cam 0 full size): cream piers and spandrels only, so the balcony recesses stay open
                    for x0, x1 in ((a, ca), (cb, b)):
                        g((x0+x1)/2, ground, .02, x1-x0, eave-ground, .04, "#e6d8c0", "pier")
                    for i in range(1, upper+1):
                        y = floor_y(i)
                        g((a+b)/2, y+pitch-.35, .02, cb-ca, .35, .04, "#e6d8c0", "spandrel")
                    g((a+b)/2, 0, .02, b-a, ground, .04, "#e6d8c0", "pier")
                for i in range(1, upper+1):
                    y = floor_y(i)
                    if stage >= 3 and pattern[(i-1) % len(pattern)] in "LG":
                        # slabs run past the corner as in the cam 0 silhouette
                        ext0 = .6 if a <= -lim+.06 else 0
                        ext1 = .6 if b >= lim-.06 else 0
                        g((a-ext0+b+ext1)/2, y-.14, .25, b-a+ext0+ext1, .16, .5, "#efe6d6", "slabedge")
                    if pattern[(i-1) % len(pattern)] in "LG":
                        holes.append((ca, cb, y+.02, y+pitch-.35))
                        if stage >= 4:   # pass 4, cams 0 and 1: light back walls with a white-framed balcony door
                            g((ca+cb)/2, y+.02, -k+.02, cb-ca, pitch-.37, .03, "#e9dfcf", "backwall")
                            g((ca+cb)/2, y+.1, -k+.06, min(1.0, cb-ca-.3), 2.2, .04, PALE, "frame")
                            g((ca+cb)/2, y+.18, -k+.09, min(.85, cb-ca-.45), 2.0, .03, GLASS, "pane", "clear")
                        solid(g, a, b, y-.14, y+.02, -k, .55, "#efe6d6", "slab")
                        if pattern[(i-1) % len(pattern)] == "G":
                            g((ca+cb)/2, y+.95, -.3, cb-ca, pitch-1.35, .04, GLASS, "pane", "clear")
                            solid(g, ca, cb, y+.02, y+.95, -.32, -.2, "#e6d8c0")
                        else:
                            rail(g, a+.05, b-.05, y+.02, .5)
                    else:
                        window(g, (a+b)/2, y, "slim")
            elif kind == "balc":
                # tower 20: central stack of balconies projecting 0.9 m with pale slab edges, two bays per floor
                states = fs.get("loggia_states") if lv >= 6 else None
                piers = [a, (a+b)/2-.12, (a+b)/2+.12, b]
                for i in range(1, upper+1):
                    y = floor_y(i)
                    solid(g, a-.1, b+.1, y-.16, y+.02, -k, .9, "#efe6d6", "slab")
                    for side, (p0, p1) in enumerate(((piers[0]+.2, piers[1]), (piers[2], piers[3]-.2))):
                        holes.append((p0, p1, y+.02, y+pitch-.35))
                        state = states[side][(i-1) % len(states[side])] if states else "O"
                        mid, span, head = (p0+p1)/2, p1-p0, y+pitch-.35
                        if stage >= 3:   # cam 1 full size: pale back walls with white-framed doors and shutters
                            g(mid, y+.02, -k+.02, span, pitch-.37, .03, "#e9dfcf", "backwall")
                            for dx in (-span/4, span/4):
                                g(mid+dx, y+.1, -k+.06, span*.42, 2.2, .04, PALE, "frame")
                                g(mid+dx, y+.18, -k+.09, span*.36, 1.3, .03, GLASS, "pane", "clear")
                                g(mid+dx, y+1.48, -k+.09, span*.36, .8, .03, SHUTTER, "blind")
                        else:
                            g(mid, y+.3, -k+.04, span*.5, 2.1, .05, GLASS, "pane", "clear")      # french doors at the back
                        if state == "A":
                            awning(g, mid, span, head)
                        if state in "BG":
                            g(mid, head-1.1, -k+.1, span-.2, 1.05, .03, SHUTTER, "blind")
                    rail(g, a-.05, b+.05, y+.02, .86)
            elif kind == "loggia":
                piers = [a, (a+b)/2-.15, (a+b)/2+.15, b]
                states = fs.get("loggia_states") if lv >= 4 else None
                for i in range(1, upper+1):
                    y = floor_y(i)
                    for side, (p0, p1) in enumerate(((piers[0]+.25, piers[1]), (piers[2], piers[3]-.25))):
                        holes.append((p0, p1, y+.02, y+pitch-.3))
                        state = states[side][(i-1) % len(states[side])] if states else "O"
                        mid, span, head = (p0+p1)/2, p1-p0, y+pitch-.3
                        if state in "OA":
                            rail(g, p0+.05, p1-.05, y+.02, -.06)
                            g(mid, y+1.0, -k+.04, span*.45, 1.25, .05, GLASS, "pane", "clear")
                        else:   # enclosed loggia: parapet, white frames and glazing at the face
                            solid(g, p0, p1, y+.02, y+.95, -.25, -.05, terra)
                            g(mid, y+.95, -.2, span, head-y-.95, .04, "#2e3a40" if state == "D" else GLASS, "pane", "clear")
                            m = max(2, round(span/.9))
                            for q in range(m+1):
                                g(p0+span*q/m, y+.95, -.16, .06, head-y-.95, .06, PALE, "mullion")
                            if state == "B":
                                g(mid, head-1.05, -.13, span-.1, 1.0, .03, SHUTTER, "blind")
                        if state == "A":
                            awning(g, mid, span, head)
                    solid(g, a, b, y-.1, y+.02, -k, .1, PALE, "slab")
            elif kind == "stair":
                holes.append((a, b, ground, eave))
                solid(g, a, b, ground, eave, -k, -.3, terra)          # stair shaft wall behind the glass
                g((a+b)/2, ground, -.24, b-a, eave-ground, .04, "#6f8a86" if lv < 4 else "#4f6f68", "curtain", "clear")
                for i in range(1, upper+1):
                    y = floor_y(i)
                    g((a+b)/2, y-.2, -.2, b-a, .5, .08, "#b4b6b3", "spandrel")
                    if lv >= 4:   # intermediate transoms seen in cam 1 (three glass rows per storey)
                        for q in (.95, 1.75):
                            g((a+b)/2, y+q, -.19, b-a, .05, .07, "#c7c9c6", "transom")
                m = max(2, round((b-a)/.8))
                for q in range(m+1):
                    g(a+(b-a)*q/m, ground, -.19, .06, eave-ground, .08, "#c7c9c6", "mullion")
            elif kind == "cream":
                g((a+b)/2, ground, .03, b-a-.1, eave-ground, .06, CREAM, "panel")
                for i in range(1, upper+1):            # framed panel border and storey grooves
                    g((a+b)/2, floor_y(i)-.03, .065, b-a-.1, .04, .02, "#cdbda2", "groove")
                for side in (a+.06, b-.06):
                    g(side, ground, .07, .1, eave-ground, .03, PALE, "border")
        for u, kind in fs["windows"]:
            for i in range(1, upper+1):
                window(g, u, floor_y(i), kind)
                # cams 1, 2, 12: split-unit air conditioners beside roughly a third of the windows
                if lv >= 5 and kind not in ("small", "narrow") and (int(u*7)+i*5+j*3+number) % 3 == 0:
                    side = .95 if (i+j) % 2 else -.95
                    g(u+side, floor_y(i)+(.2 if kind == "fb" else 1.0), .25, .8, .55, .3, "#eeeeea", "ac")
        # ground storey
        for u0, u1, kind in fs["ground"]:
            a, b = max(u0, -lim+.05), min(u1, lim-.05)
            if b-a <= .02:   # a resized face can push a segment past the corner
                continue
            if kind in ("vinyl", "cafe"):
                # tower 8: shopfronts papered over with light vinyl (the printed adverts are left out) and a
                # cafe under grey striped awnings; stone-clad piers between bays
                ground_holes.append((a, b, 0, ground-.32))
                g((a+b)/2, 0, -.3, b-a, ground-.32, .05, "#e7e4de" if kind == "vinyl" else SHOPGLASS, "pane",
                  None if kind == "vinyl" else "clear")
                g((a+b)/2, ground-.75, -.25, b-a, .4, .12, "#2c2a2b", "fascia")
                m = max(1, round((b-a)/3.0))
                for q in range(m+1):
                    g(a+(b-a)*q/m, 0, -.2, .35, ground-.32, .3, "#b5a58a", "pier")
                if kind == "cafe":
                    for q in range(m):
                        ua, ub = a+(b-a)*q/m+.2, a+(b-a)*(q+1)/m-.2
                        g((ua+ub)/2, ground-.95, .7, ub-ua, .08, 1.4, "#6b6e70", "awning")
                        g((ua+ub)/2, ground-1.2, 1.38, ub-ua, .3, .04, "#e8e6e1", "valance")
                continue
            if kind in ("shop", "recess", "entrance", "black"):
                ground_holes.append((a, b, 0, ground-.32))
            if kind == "resid":
                # tower 10: a raised residential ground storey, windows on the upper-floor columns
                for u, wk in fs["windows"]:
                    if a+.7 < u < b-.7:
                        wd = {"small": .62, "narrow": .6, "wide": 1.85}.get(wk, 1.25)
                        ground_holes.append((u-wd/2, u+wd/2, .7, 2.15) if lv < 8 else (u-wd/2, u+wd/2, .15, 1.6))
                        window(g, u, -.25 if lv < 8 else -.8, "w" if wk in ("fb", "wide") else wk)
                        if lv >= 7 and number != T20:   # cams 10, 11: security grilles on every ground-storey window
                            gy = .7 if lv < 8 else .15
                            for q in range(1, 6):
                                g(u-wd/2+wd*q/6, gy, .16, .03, 1.45, .03, RAIL, "grille")
                            g(u, gy+.7, .16, wd, .03, .03, RAIL, "grille")
                continue
            if kind == "shop" and lv >= 5:
                # cams 2, 4: continuous fascia band over the shops (signage omitted) and a slim canopy
                g((a+b)/2, ground-.95, .02, b-a, .6, .14, "#d8d2c4", "fascia")
                g((a+b)/2, ground-1.0, .55, b-a, .08, 1.1, "#bfc3c4", "canopy")
            if kind == "shop":
                g((a+b)/2, .35, -.35, b-a, ground-1.05, .05, SHOPGLASS, "pane", "clear")
                g((a+b)/2, 0, -.35, b-a, .35, .1, STONECLAD, "stallriser")
                g((a+b)/2, ground-.7, -.3, b-a, .38, .12, DARK, "fascia")
                m = max(1, round((b-a)/2.6))
                for q in range(m+1):
                    g(a+(b-a)*q/m, 0, -.3, .12, ground-.32, .12, DARK, "mullion")
            elif kind == "black":
                # cam 2: the black pavilion cladding continues along the west ground storey
                solid(g, a, b, 0, ground-.32, 0, .35, "#1c1b1d", "cladding")
                g((a+b)/2, ground-.6, .36, b-a, .06, .03, "#d7d3cc", "trim")
            elif kind == "entrance":
                g((a+b)/2, 0, -.5, b-a, ground-.45, .05, "#6f8a86", "pane", "clear")
                g((a+b)/2, ground-.45, -.08, b-a+.3, .14, .9, PALE, "canopy")
            elif kind == "recess":
                m = max(1, round((b-a)/3.2))
                for q in range(1, m):
                    g(a+(b-a)*q/m, 0, -.45, .4, ground-.32, .4, STONECLAD, "pilotis")
                g((a+b)/2, .9, -k+.05, b-a, 1.6, .05, SHOPGLASS, "pane", "clear")
            else:
                solid(g, a, b, 0, ground-.32, -.04, .03, STONECLAD, "cladding")
                if lv >= 5:   # cam 1 zoom: coursed sandstone-look cladding
                    for q in range(1, int((ground-.32)/.3)):
                        g((a+b)/2, q*.3, .03, b-a, .025, .02, "#9c8a70", "course")
        skin(g, lim, 0, ground-.32, ground_holes, terra if (number == T20 and stage >= 3) else STONECLAD)
        if number == T20 and stage >= 3:   # cam 0: two rainwater pipes run the full height of the east face
            for u in fs.get("pipes", []):
                g(u, 0, .12, .1, eave, .1, "#8d7f74", "downpipe")
        skin(g, lim, ground, eave, holes, terra)

    for rp in RAMPS.get(number, []):
        if not rp.get("first", 0) <= stage <= rp.get("last", 99):
            continue
        j = rp["face"]
        g = f.offset(*[(0, d/2), (w/2, 0), (0, -d/2), (-w/2, 0)][j], j*math.pi/2)
        mid, span, ln = (rp["u0"]+rp["u1"])/2, rp["u1"]-rp["u0"], rp["length"]
        if rp.get("sunken"):
            s0, s1 = rp["sunken"]
            g((s0+s1)/2, .005, ln/2, s1-s0, .02, ln, "#4a4744", "rampvoid")
            for (ua, ub, ta, tb) in ((s1, s1+.25, 0, ln), (s0, s1, ln, ln+.25)):     # striped retaining walls
                g((ua+ub)/2, 0, (ta+tb)/2, ub-ua, .9, tb-ta, "#8f877c", "retaining")
            for q in range(int(ln/.6)):
                g(s1+.26, .1, .3+q*.6, .02, .6, .28, "#d9b93a" if q % 2 else "#2a2a2a", "stripe")
            for q in range(int((s1-s0)/.6)):
                g(s0+.3+q*.6, .1, ln-.01, .28, .6, .02, "#d9b93a" if q % 2 else "#2a2a2a", "stripe")
            g(mid, 0, .03, span, .9, .04, "#6e7174", "garagedoor")
            p0, p1, dep, (st0, st1) = rp["plaza"]
            g((p0+p1)/2, 0, dep/2, p1-p0, .35, dep, "#b9a08a", "plaza")                    # terracotta-paved terrace
            for q in range(3):                                                          # steps down at its west end
                g((st0+st1)/2, 0, dep+.15+q*.3, st1-st0+q*.6, .35-q*.11, .3, "#9a948b", "step")
        elif rp.get("forecourt"):
            f0, f1 = rp["forecourt"]
            tr = rp["terrace"]
            g((f0+f1)/2, .005, tr+ln/2, f1-f0, .02, ln, "#4a4744", "rampvoid")
            g(f0-.12, 0, tr+ln/2, .25, .9, ln+.2, "#8a4a3c", "rampwall")                 # brick end wall
            g((rp["u1"]+f1)/2, 0, tr/2, f1-rp["u1"], .85, tr, "#b9ad9c", "terrace")        # raised terrace
            g((rp["u1"]+f1)/2, 0, tr+.05, f1-rp["u1"], .85, .1, "#7d766c", "retaining")
            for q in range(int((f1-rp["u1"])/.6)):                                       # hazard striping
                g(rp["u1"]+.3+q*.6, .1, tr+.11, .28, .6, .02, "#d9b93a" if q % 2 else "#2a2a2a", "stripe")
        else:
            g(mid, .005, ln/2, span, .02, ln, "#3b3936", "rampvoid")                  # sunken ramp read as a dark void
            for side in (rp["u0"]-.12, rp["u1"]+.12):
                g(side, 0, ln/2, .25, 1.0, ln, "#9a8f84", "rampwall")
        g(mid, 0, .03, span, .35, .04, "#6e7174", "garagedoor")
    for ax in ANNEX.get(number, []):
        if ax.get("first", 0) <= stage <= ax.get("last", 99):
            annex(f, w, d, ax, lv)

    # cornice: deep terracotta overhang with a pale soffit and coping
    if lv >= 4:   # cams 1 and 2: the cornice reads about 0.9 m deep with a heavy overhang
        e2 = eave
        if cornice > 1:   # tower 8: a flush terracotta frieze rises above the top window heads first
            f(0, eave, 0, w, cornice-.6, d, terra, "frieze")
            e2 = eave+cornice-.6
        light = number == T20 and stage >= 3   # cams 0 and 1: a pale, shallow roof edge on tower 20
        f(0, e2, 0, w+(1.0 if light else 1.7), top-e2+.3, d+(1.0 if light else 1.7), "#e8dcc6" if light else terra,
          "cornice")
        f(0, e2-.04, 0, w+1.6, .05, d+1.6, SOFFIT, "soffit")
        f(0, top+.2, 0, w+(1.12 if light else 1.82), .1, d+(1.12 if light else 1.82),
          PALE if lv == 4 or (light and stage >= 4) else "#a65f4d", "coping")
        top += .3
    else:
        f(0, eave, 0, w+1.3, cornice, d+1.3, TERRA, "cornice")
        f(0, eave-.04, 0, w+1.2, .05, d+1.2, SOFFIT, "soffit")
        f(0, top-.1, 0, w+1.42, .1, d+1.42, PALE, "coping")
    p = f.point
    rise = 1.6
    if lv >= 4:
        # Satellite (sat18) and cam 1: stair and lift housing beside the east stair, flat-capped,
        # rising above the pyramid; vent stacks scattered over the roof planes (apex-relative metres).
        hx0, hx1, hz0, hz1 = (2.0, w/2-.7, -2.2, 2.0) if lv == 4 else HOUSING.get(number if stage >= ROOF_FROM.get(number, 0) else T18,
                                                                          (2.0, w/2-.7, -2.6, 1.9))
        # pass 6 (anchor cam 1): only a low box shows above the cornice, so the housing barely clears the roof
        hh = rise+1.4 if lv < 6 else rise+.45
        f((hx0+hx1)/2, top-.2, (hz0+hz1)/2, hx1-hx0, hh, hz1-hz0, CREAM if lv < 6 else "#d9c8ad", "housing")
        f((hx0+hx1)/2, top-.2+hh-.2, (hz0+hz1)/2, hx1-hx0+.3, .25, hz1-hz0+.3, terra, "housingcap")
        if lv < 6:
            f(hx1-.02, top+.5, (hz0+hz1)/2, .05, 1.9, 1.0, DARK, "door")
        for vx, vz in ROOF_VENTS.get(number if stage >= ROOF_FROM.get(number, 0) else T18, ROOF_VENTS[T18]):
            ry = top+rise*(1-max(abs(vx)/(w/2+.6), abs(vz)/(d/2+.6)))
            f(vx, ry-.1, vz, .38, .9, .38, "#5f5c58", "vent")
            f(vx, ry+.75, vz, .55, .08, .55, "#8b8882", "ventcap")
    A, B, C, D = p(-w/2-.6, top, -d/2-.6), p(w/2+.6, top, -d/2-.6), p(w/2+.6, top, d/2+.6), p(-w/2-.6, top, d/2+.6)
    apex = p(0, top+rise, 0)
    for a, b in ((B, A), (C, B), (D, C), (A, D)):
        tri(a, b, apex, ROOF)
    if mesh["xyz"]:
        rows.append([0, 0, 0, 1, 1, 1, PALE, "roofMesh", 0, 0, 0, mesh])
    return rows
