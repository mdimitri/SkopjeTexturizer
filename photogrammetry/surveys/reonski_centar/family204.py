"""Reonski Centar 204, two-tone point blocks (Fevruarski Pohod 23, 36, 48, 60). Metre-based, local X/Z, Y up.

Local frame: +X runs along bearing 90+deg (about 35), +Z faces bearing 180+deg (about 125).
Faces j=0 (+Z, south-east), 1 (+X, north-east), 2 (-Z, north-west), 3 (-X, south-west);
u runs left to right seen from outside. Corners A(-x,-z) B(+x,-z) C(+x,+z) D(-x,+z).

Built on family 203's skin-and-core machinery (copied so the package stays self-contained) with this family's
own palette and rules. Stage 1 is the OSM envelope; later stages are review passes and stay reproducible by
branching on `stage`. Registration in calib204.json (tools.reonski_calibrate); "height" is the cornice tip.
The four blocks share a two-tone cladding idea (a dark render mass and a light one) but differ in detail, so
each carries its own wall colours (WALL) and cladding zones ("clad" segments).
"""
import json
import math
from functools import lru_cache
from pathlib import Path

B36, B48, B60, B23 = 284497957, 284497951, 284497948, 284497956
OSM = {B36: ("osm_284497957", 25.0, 21.0, 8, -54.1),
       B48: ("osm_284497951", 23.99, 22.33, 8, -57.7),
       B60: ("osm_284497948", 22.97, 21.12, 8, -57.7),
       B23: ("osm_284497956", 25.77, 21.98, 8, -56.9)}
PLANS = dict(OSM)
LABELS = {B36: "Fevruarski Pohod 36", B48: "Fevruarski Pohod 48", B60: "Fevruarski Pohod 60",
          B23: "Fevruarski Pohod 23"}
ANCHOR = B36
LIMITS = {k: ((14, 34), (14, 30), (5, 12)) for k in PLANS}
VIEWS = {B36: [13, 11, 7], B48: [0, 6, 2], B60: [2, 6, 5], B23: [8, 0, 2]}
ALL_VIEWS = True  # render every street camera in every pass

CREAM, TERRA, GLASS, DARK, STONE, PALE = "#c99c4c", "#dbb862", "#5c707a", "#3a3739", "#a59a8b", "#f1ebe0"
ROOF, RAIL, SHUTTER = "#9b9c98", "#4a4b4d", "#ece9e2"
STONECLAD, SHOPGLASS, SOFFIT = "#b8a587", "#3f4d55", "#d9cdb8"
CAL = Path(__file__).with_name("calib204.json")
BROWN, WHITE, MAUVE = "#7d6158", "#e6e2da", "#957a71"
DBROWN, GREY = "#735b54", "#cfcbc3"
BRICK, LRED, SLATE = "#c8b192", "#b4483d", "#6d6e70"
LGREY, DGREY, YGREEN = "#cbcbc8", "#6f7174", "#c6c26a"
WALL = {}   # per-block base wall colour
PACKAGE_FILES = ("calib204.json",)   # data the recipe reads, shipped beside it in every package


@lru_cache(maxsize=1)
def calibration():
    if not CAL.exists():
        return {}
    return {k: v.get("solution") for k, v in json.loads(CAL.read_bytes()).items() if not k.startswith("_")}


def solved(number):
    return calibration().get(str(number)) or {}


def _apply_plans():
    for k, (key, w, d, n, deg) in OSM.items():
        s = solved(k)
        if s.get("plan"):
            PLANS[k] = (key, s["plan"][0], s["plan"][1], n, deg)


_apply_plans()


def camera(number, v):
    """Survey camera with the registered per-pano correction."""
    from tools.family_cycle import camera as base_camera, site_record
    from tools.reonski_calibrate import corrected, pano_key
    rec = site_record(__import__(__name__, fromlist=["x"]), number)
    cam = base_camera(rec, OSM[number][4], v)
    s = solved(number)
    anchor = solved(ANCHOR)
    g = (s.get("pitch_bias", anchor.get("pitch_bias", -3.0)), s.get("fov_scale", anchor.get("fov_scale", 1)))
    shift = s.get("cams", {}).get(pano_key(v), [0, 0, 0, 0])
    return corrected(cam, shift, g)


def build(number, width=None, depth=None, levels=None, changes=2, stage=5):
    _, W0, D0, N0, _ = PLANS[number]
    w = W0 if width is None else width
    d = D0 if depth is None else depth
    n = N0 if levels is None else levels
    lim = LIMITS[number]
    if not (all(lo <= v <= hi for v, (lo, hi) in zip((w, d, n), lim)) and n == int(n) and stage in range(1, 8)):
        raise ValueError("outside family 204 limits")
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
        ground, pitch = 3.2, 2.95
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

    return tower(number, w, d, n, stage, changes, rows, mesh, basis, tri, quad, levels)


def closeups(number, w, d, n):
    h = 21
    return [[0, 1.7, d/2+12, 0, 4, 46], [-w*.25, h*.6, d/2+16, 0, 2, 44],
            [w*.3, h+14, d*.45+12, -20, -40, 56], [-w*.3, h+12, -d*.45-12, 160, -36, 52]]


# ---------------------------------------------------------------------------
# Elevations measured on registered frames (tools.reonski_measure); u in metres from the face centre.
# Placeholder elevations (pass 2 replaces them with measured ones): ochre skin, punched windows.
def _plain(L, source):
    n = max(2, round(L/3.4))
    return dict(segments=[], windows=[(L*((a+.5)/n-.5), "w") for a in range(n)], ground=[(-L/2, L/2, "resid")],
                source=source)


SPEC = {k: {j: _plain(d if j % 2 else w, "envelope only") for j in range(4)} for k, (_, w, d, _, _) in OSM.items()}
# Block 36 (anchor). Two-tone, point-symmetric: a dark brown mass on two opposite corners (A and C) and a pale
# one on the others (B and D), split by a recessed grey loggia stack on every face. South face measured frontally
# on cam 11 (sills 4.8, 7.65, 10.3, 13.25, 16.0 m), west face on cam 13.
SPEC[B36] = {
    0: dict(segments=[(-.1, 12.5, "clad", BROWN), (-4.2, -.3, "loggia", "#8f8f8c")],
            windows=[(-9.2, "w"), (-6.6, "w"), (1.05, "fb"), (3.1, "w"), (6.3, "w"), (10.2, "wide")],
            ground=[(-12.5, .2, "resid"), (.2, 4.4, "entrance"), (4.4, 12.5, "resid")], ground_skin="#5e4a43",
            source="cam 11 (south, frontal)"),
    3: dict(segments=[(-9.7, -1.5, "clad", BROWN), (-9.6, -6.8, "loggia", WHITE), (-1.5, .7, "loggia", "#8f8f8c")],
            windows=[(-4.4, "w"), (2.6, "w"), (5.3, "w"), (8.1, "w")],
            ground=[(-9.7, 9.7, "resid")], ground_skin="#5e4a43", source="cam 13 (west, frontal)"),
    1: dict(inferred=3, source="cam 7 (east, through a tree): the west face turned half round (point symmetry)"),
    2: dict(inferred=0, source="unseen: the south face turned half round (point symmetry)"),
}
WALL[B36] = WHITE
# Block 48. Seen only from the west street (cams 0 and 7; the east views look at block 60 in front). A dark brown
# full-height mass at the A end and a grey part whose two top storeys stand back behind terraces; the grey part's
# ground storey is an open parking undercroft. Sills on cam 0: 4.27, 6.8, 9.68, 12.32, 15.03, 17.8 m.
SPEC[B48] = {
    3: dict(segments=[(-11.28, -2.1, "clad", DBROWN), (-1.8, 3.4, "balc"), (-2.1, 11.28, "setback", 16.8, 2.0)],
            windows=[(-9.0, "w"), (-6.2, "w"), (-4.3, "narrow"), (6.3, "w"), (7.9, "narrow"), (9.7, "w")],
            ground=[(-11.28, -2.1, "shop"), (-2.1, 11.28, "pilotis")], source="cams 0 and 7 (west)"),
    0: dict(segments=[(-12.06, 6.0, "balc"), (-12.06, 12.06, "setback", 16.8, 2.0)],
            windows=[(-9.0, "w"), (2.5, "w"), (8.0, "w"), (10.5, "narrow")],
            ground=[(-12.06, 12.06, "resid")], source="cam 2 (south face at grazing): balcony band, set-back top"),
    1: dict(inferred=0, source="unseen: the south face turned half round"),
    2: dict(segments=[(2.0, 12.06, "clad", DBROWN)], windows=[(-8.0, "w"), (-3.0, "w"), (4.5, "w"), (8.5, "w")],
            ground=[(-12.06, 12.06, "resid")], source="unseen: the brown mass runs round the A corner (cam 7 silhouette)"),
}
WALL[B48] = GREY
# Block 60. Buff brick-clad G+7 on the east road; cam 6 frontal on the east face (sills 4.9 ... 21.2 m): a central
# loggia stack with red back walls and dark grey slab edges, punched windows each side, a glazed shop storey;
# the north and south faces carry projecting balcony stacks at their east ends (silhouettes on cams 6 and 2).
SPEC[B60] = {
    1: dict(segments=[(-3.3, 2.9, "loggia", SLATE, .2)],
            windows=[(-8.1, "w"), (-5.3, "w"), (4.5, "w"), (7.2, "narrow")],
            ground=[(-10.37, 10.37, "shop")], loggia_back=LRED, source="cam 6 (east, frontal)"),
    2: dict(segments=[(-11.4, -6.0, "balc")], windows=[(-2.5, "w"), (2.0, "w"), (6.5, "w"), (9.5, "narrow")],
            ground=[(-11.4, -4.0, "shop"), (-4.0, 11.4, "resid")], source="cam 2 (north face at grazing past corner B)"),
    0: dict(inferred=(B60, 2, "mirror"), source="cam 6 silhouette only: the north face reflected"),
    3: dict(inferred=1, source="unseen (the west views look at the shopping hall): the east face turned half round"),
}
WALL[B60] = BRICK
# Block 23. Light grey G+7 framed in dark grey (corner bands and a band under the top storey), a central stack of
# yellow-green balconies; east face frontal on cam 8 (sills 5.4 ... 21.75 m), west and south faces on cam 2.
SPEC[B23] = {
    1: dict(segments=[(-9.59, -7.87, "clad", DGREY, 0), (7.62, 9.59, "clad", DGREY, 0),
                      (-9.59, 9.59, "clad", DGREY, 21.3, 21.95), (.36, 2.57, "balc")],
            windows=[(-4.45, "w"), (-1.15, "w"), (4.5, "w")],
            ground=[(-9.59, -2.45, "resid"), (-2.45, 8.73, "recess"), (8.73, 9.59, "resid")],
            balc_parapet=YGREEN, source="cam 8 (east, frontal)"),
    3: dict(segments=[(-9.59, -7.6, "clad", DGREY, 0), (7.6, 9.59, "clad", DGREY, 0),
                      (-9.59, 9.59, "clad", DGREY, 21.3, 21.95), (-5.5, -3.5, "balc")],
            windows=[(-1.5, "w"), (1.5, "w"), (4.5, "w")], ground=[(-9.59, 9.59, "resid")], balc_parapet=YGREEN,
            source="cam 2 (west face, oblique)"),
    0: dict(segments=[(-12.97, -11.0, "clad", DGREY, 0), (11.0, 12.97, "clad", DGREY, 0),
                      (-12.97, 12.97, "clad", DGREY, 21.3, 21.95), (-8.0, -3.5, "balc"), (3.5, 8.0, "balc")],
            windows=[(-10.0, "w"), (-1.5, "w"), (1.5, "w"), (10.0, "w")], ground=[(-12.97, 12.97, "resid")],
            source="cam 2 (south face, oblique): two balcony stacks"),
    2: dict(inferred=0, source="unseen: the south face turned half round"),
}
WALL[B23] = LGREY
WALL_FROM = {B60: (4, "#d5c3a5")}   # (pass, colour): a wall colour corrected at a later pass
REVISIONS = [
    # Block 23 pass 5 (cam 2 zoom): no dark band at corner D on either face; the south face has recessed loggia
    # stacks rather than projecting balconies; the ground storey is the same light grey render
    (B23, 3, 5, dict(segments=[(-9.59, -7.6, "clad", DGREY, 0), (-9.59, 9.59, "clad", DGREY, 21.3, 21.95),
                               (-5.6, -3.4, "loggia", False, .1)], ground_skin=LGREY)),
    (B23, 0, 5, dict(segments=[(11.0, 12.97, "clad", DGREY, 0), (-12.97, 12.97, "clad", DGREY, 21.3, 21.95),
                               (-8.0, -4.6, "loggia", False, .2), (-1.7, 1.7, "loggia", False, .2),
                               (4.6, 8.0, "loggia", False, .2)],
                     windows=[(-10.0, "w"), (-3.1, "narrow"), (3.1, "narrow"), (9.8, "w")], ground_skin=LGREY)),
    # Block 23 pass 3 (cam 8 at full size): the yellow-green stack is a recessed loggia stack whose parapets are
    # yellow-green panels, not projecting balconies; the ground storey is an open undercroft behind the canopy
    (B23, 1, 3, dict(segments=[(-9.59, -7.87, "clad", DGREY, 0), (7.62, 9.59, "clad", DGREY, 0),
                               (-9.59, 9.59, "clad", DGREY, 21.3, 21.95), (.2, 2.75, "loggia", False, .1)],
                     loggia_states=["D", "D"], loggia_parapet=YGREEN,
                     ground=[(-9.59, -2.45, "resid"), (-2.45, 8.73, "pilotis"), (8.73, 9.59, "resid")])),
    (B23, 3, 3, dict(segments=[(-9.59, -7.6, "clad", DGREY, 0), (7.6, 9.59, "clad", DGREY, 0),
                               (-9.59, 9.59, "clad", DGREY, 21.3, 21.95), (-5.6, -3.4, "loggia", False, .1)],
                     loggia_states=["D", "D"], loggia_parapet=YGREEN)),
    # Block 60 pass 3 (cam 6 full size): two-pane wide windows; the side balcony stacks have solid dark grey
    # parapets, not rails
    (B60, 1, 3, dict(windows=[(-8.1, "wide"), (-5.3, "wide"), (4.5, "wide"), (7.2, "w")])),
    (B60, 2, 3, dict(balc_parapet=SLATE)),
    # Block 60 pass 4 (cam 2 zoom): deep dark grey fascia bands across the loggia stack; paler buff brick
    (B60, 1, 4, dict(slab_band=SLATE)),
    # Block 48 pass 3 (cam 0 at full size): only the sixth storey of the grey part is recessed (dark brown back
    # wall behind a terrace rail); the top storey comes forward again; striped awnings on the balcony band
    (B48, 3, 3, dict(segments=[(-11.28, -2.1, "clad", DBROWN), (-1.8, 3.4, "balc"),
                               (-2.1, 11.28, "setback", 16.8, 1.8, 19.5, DBROWN)],
                     windows=[(-9.0, "w"), (-6.2, "w"), (-4.3, "narrow"), (5.0, "w"), (6.4, "narrow"), (9.0, "wide")],
                     loggia_states=["AOAOAOA", "OAOAOAO"])),
    # Block 48 pass 5, cam 2 zoom on the south face: the block is point-symmetric like 36. The south face is
    # grey with plain windows, a short balcony stack with awnings and a brown full-height end at corner C; the
    # parking undercroft turns the D corner. The east and north faces follow by the half turn.
    (B48, 0, 5, dict(segments=[(5.0, 8.3, "balc"), (8.3, 12.06, "clad", DBROWN),
                               (-12.06, 8.3, "setback", 16.8, 1.8, 19.5, DBROWN)],
                     windows=[(-9.5, "w"), (-6.5, "w"), (-3.0, "narrow"), (.5, "w"), (3.0, "w"), (10.2, "w")],
                     ground=[(-12.06, -2.0, "pilotis"), (-2.0, 12.06, "resid")],
                     source="cam 2 (south face from corner D)")),
    (B48, 1, 5, dict(inferred=3, source="unseen: the west face turned half round (point symmetry, as cam 2 shows)")),
    (B48, 2, 5, dict(inferred=0, source="unseen: the south face turned half round (point symmetry)")),
    (B48, 0, 3, dict(segments=[(-12.06, 6.0, "balc"), (-12.06, 12.06, "setback", 16.8, 1.8, 19.5, DBROWN)],
                     loggia_states=["AOOAOOA", "OAOOAOO"])),
    # Block 36 pass 3 (cam 11 at full size): mauve-brown, not red-brown; the brown runs down through the ground
    # storey; the tall french windows sit in a projecting white frame strip; the loggia stack is white-framed
    (B36, 0, 3, dict(segments=[(-.1, 12.5, "clad", MAUVE, 0), (.3, 1.8, "clad", WHITE), (-4.2, -.3, "loggia", WHITE)],
                     ground_skin=MAUVE)),
    (B36, 3, 3, dict(segments=[(-9.7, -1.5, "clad", MAUVE, 0), (-9.6, -6.8, "loggia", WHITE), (-1.5, .7, "loggia", WHITE)],
                     ground_skin=MAUVE)),
    # Block 36 pass 4: the brown plate stops at the ground storey (it hid the entrance) and stops short of the
    # white-framed balcony stack (it hid the frame); cam 13: open balconies in that stack
    (B36, 0, 4, dict(segments=[(-.1, 12.5, "clad", MAUVE), (.3, 1.8, "clad", WHITE), (-4.2, -.3, "loggia", WHITE)])),
    (B36, 3, 4, dict(segments=[(-6.8, -1.55, "clad", MAUVE), (-9.65, -6.8, "loggia", WHITE),
                               (-1.55, .6, "loggia", WHITE)])),
]
# Roof furniture read off the satellite crop (tools.survey_sitemap, 0.222 m/px, local frame), measured from
# the displaced roof's own centre, so relief displacement drops out. Plan metres from the block centre.
# sat7 (rotated crop, 15.9 px/m, measured from the displaced roof's own centre)
# sat36 (local roof crop, ~8 px/m): twelve stacks and vents scattered over all four slopes
ROOF_VENTS = {B36: ((-2.75, -6.9), (1.6, -6.7), (4.4, -6.2), (7.1, -6.2), (-5.6, -2.0), (-2.25, -1.6), (8.4, -3.2),
                    (5.4, 2.7), (3.9, 3.9), (0, 5.6), (-4.4, 2.9), (7.1, 4.5)),
              # sat48 (~8 px/m): stacks on every slope and hatches at the north and south eaves
              B48: ((-5.4, -5.6), (-4.4, -4.6), (-2.4, -9.2), (5.4, -1.9), (6.6, -3.1), (-7.2, 4.4), (-2.4, 3.8),
                    (6.6, 4.4), (.6, 9.0)),
              B60: ((-1.8, -2.1), (2.1, -4.0), (5.3, -3.4), (-2.9, 1.3), (-.7, 2.9), (-1.6, 5.0), (2.1, 5.2),
                    (5.6, 5.7), (6.9, 1.3)),
              B23: ((-6.9, -4.7), (-6.9, 2.0), (-6.9, 4.3), (6.8, -4.7), (7.2, 2.0), (7.2, 4.0))}
ROOF_DECK = {B48: (-3.0, 3.6, -3.1, .6), B60: (.3, 5.9, -2.4, 4.1)}   # sat60: deck east of centre
ROOF_COLOR = {B60: "#9a7a70", B23: "#94665a"}   # sat60: brown-red tiles   # sat48: a small flat deck where the hips stop
HOUSING = {B23: ((-3.1, 3.3, -4.0, 2.7, 3.8),)}   # sat23: lift and stair housing breaking the ridge, with a skylight
ROOF_FROM = {B36: 5, B48: 4, B60: 5, B23: 4}
ANNEX = {}
# cam 10: slab bottoms at 3.97 m and every 2.9 m above, so a raised ground storey of about 4.0 m
GROUND = [(B36, 2, 2.8), (B48, 2, 3.3), (B60, 2, 3.6), (B23, 2, 3.6)]

CORNICE = [(B36, 2, 1.2), (B36, 3, .75), (B48, 2, 1.0), (B60, 2, .7), (B23, 2, .8)]   # block 36 pass 3, cam 11: only a thin pale coping
BAND_SHIFT = {}
RAMPS = {}
# Raised front terraces: face, depth, height (cams 4, 10: stone-faced retaining wall with a black fence on top).
TERRACE = {}


def level(number, stage):
    """The shared vocabulary arrives complete (level 6); family 204's own findings are staged in the data."""
    return 6


def face_spec(number, j, stage):
    spec = dict(SPEC[number][j])
    for num, face, first, fields in sorted(REVISIONS, key=lambda r: r[2]):   # earlier passes first, whatever the listing order
        if num == number and face == j and stage >= first:
            spec.update(fields)
    ref = spec.get("inferred")
    if ref is not None:
        # an int borrows another face of the same block; a (block, face) pair borrows a sibling's face, and
        # (block, face, "mirror") borrows it reflected left to right; fields given beside "inferred" win
        src = face_spec(ref[0], ref[1], 99) if isinstance(ref, tuple) else face_spec(number, ref, stage)
        if isinstance(ref, tuple) and len(ref) > 2 and ref[2] == "mirror":
            src = mirrored(src)
        own = {k: v for k, v in spec.items() if k not in ("inferred", "source")}
        spec = dict(src, **own, inferred=ref, source=spec["source"])
    return spec


def mirrored(spec):
    out = dict(spec)
    out["segments"] = [(-b, -a, kind, *(rest[:1]+[-rest[1]]+rest[2:] if kind == "band" else rest))   # band centres flip
                       for a, b, kind, *rest in reversed(spec["segments"])]
    out["windows"] = [(-u, kind) for u, kind in reversed(spec["windows"])]
    out["ground"] = [(-b, -a, kind) for a, b, kind in reversed(spec["ground"])]
    if "loggia_states" in spec:
        out["loggia_states"] = tuple(reversed(spec["loggia_states"]))
    return out


def roof(number, w, d, top, stage, lv, f, tri, rows, mesh, terra):
    """Hipped roof over the cornice, ridge along the long axis; housing and vents from the satellite."""
    RC = ROOF_COLOR.get(number, ROOF) if stage >= ROOF_FROM.get(number, 99) else ROOF   # block 60: tiled roof
    p = f.point
    rise = ROOF_RISE.get(number, 2.2)
    furniture = stage >= ROOF_FROM.get(number, 99)
    for hx0, hx1, hz0, hz1, hh in HOUSING.get(number, ()) if furniture else ():
        f((hx0+hx1)/2, top-.2, (hz0+hz1)/2, hx1-hx0, hh, hz1-hz0, "#d9c8ad", "housing")
        f((hx0+hx1)/2, top-.2+hh-.2, (hz0+hz1)/2, hx1-hx0+.3, .25, hz1-hz0+.3, "#cbc3b5", "housingcap")   # sat12: pale cap
    W, D = w/2+.6, d/2+.6
    r = min(W, D)
    open_end = ROOF_OPEN.get(number)
    if open_end:   # slab halves: the ridge runs on into the neighbour's roof over the party wall
        return slab_roof(number, w, d, top, rise, open_end, f, tri, rows, mesh, furniture)
    for vx, vz in ROOF_VENTS.get(number, ()) if furniture else ():
        ry = top+rise*min(1, (W-abs(vx))/r, (D-abs(vz))/r)
        f(vx, ry-.1, vz, .38, .9, .38, "#5f5c58", "vent")
        f(vx, ry+.75, vz, .55, .08, .55, "#8b8882", "ventcap")
    A, B, C, Dd = p(-W, top, -D), p(W, top, -D), p(W, top, D), p(-W, top, D)
    deck = ROOF_DECK.get(number) if stage >= ROOF_FROM.get(number, 99) else None
    if deck:
        # sat7: a truncated hip; the slopes stop at a flat central deck ringed by a low parapet
        x0, x1, z0, z1 = [max(-.8*lim, min(.8*lim, v)) for v, lim in zip(deck, (W, W, D, D))]   # resized plans
        a, b, c, e = p(x0, top+rise, z0), p(x1, top+rise, z0), p(x1, top+rise, z1), p(x0, top+rise, z1)
        for P, Q, R, S in ((B, A, a, b), (Dd, C, c, e), (C, B, b, c), (A, Dd, e, a)):
            tri(P, Q, R, RC)
            tri(P, R, S, RC)
        tri(a, e, c, "#a9a59c")
        tri(a, c, b, "#a9a59c")
        for (u0, u1, v0, v1) in ((x0, x1, z0-.12, z0+.12), (x0, x1, z1-.12, z1+.12), (x0-.12, x0+.12, z0, z1),
                                 (x1-.12, x1+.12, z0, z1)):
            f((u0+u1)/2, top+rise, (v0+v1)/2, u1-u0, .55, v1-v0, "#d8d0bf", "parapet")
        if mesh["xyz"]:
            rows.append([0, 0, 0, 1, 1, 1, PALE, "roofMesh", 0, 0, 0, mesh])
        return rows
    if W >= D:
        r0, r1 = p(-(W-D), top+rise, 0), p(W-D, top+rise, 0)
        tri(B, A, r0, RC)
        if W-D > 1e-6:                                    # a square plan is a pyramid: no ridge, no quads
            tri(B, r0, r1, RC)                            # back plane
            tri(Dd, r1, r0, RC)                           # front plane
        tri(Dd, C, r1, RC)
        tri(C, B, r1, RC)                                 # hip ends
        tri(A, Dd, r0, RC)
    else:
        r0, r1 = p(0, top+rise, -(D-W)), p(0, top+rise, D-W)
        tri(A, Dd, r1, RC)
        tri(A, r1, r0, RC)
        tri(C, B, r0, RC)
        tri(C, r0, r1, RC)
        tri(B, A, r0, RC)
        tri(Dd, C, r1, RC)
    if mesh["xyz"]:
        rows.append([0, 0, 0, 1, 1, 1, PALE, "roofMesh", 0, 0, 0, mesh])
    return rows


ROOF_RISE = {}
# 26B is hipped at its west end only and 26A at its east end only (satellite): +1 opens the +X end, -1 the -X end.
ROOF_OPEN = {}
FRIEZE = "#ece3cf"
GROOVES = {}
# Projecting bays: (face, u0, u1, depth, first pass). Block 7, cam 5: both wings stand ~0.45 m proud of the
# deeper centre panel from the first floor up.
BAYS = {}
# Framed boxes: (face, u0, u1, y0, y1, depth, colour, first pass). Block 36, cam 13: a brown frame projects round
# the first- and second-floor balconies at the D end of the west face (repeated on the east face by symmetry).
FRAMES = {B36: ((3, 6.6, 9.7, 4.0, 9.6, .6, MAUVE, 4), (1, 6.6, 9.7, 4.0, 9.6, .6, MAUVE, 4))}
PALE_CORNICE = {}


def slab_roof(number, w, d, top, rise, open_end, f, tri, rows, mesh, furniture):
    p = f.point
    W, D = w/2+.6, d/2+.6
    xo = open_end*w/2             # the party-wall end: no eave overhang
    xh = -open_end*W              # the hipped end
    rh = -open_end*(W-D)          # ridge end over the hip
    for hx0, hx1, hz0, hz1, hh in HOUSING.get(number, ()) if furniture else ():
        f((hx0+hx1)/2, top-.2, (hz0+hz1)/2, hx1-hx0, hh+rise*.6, hz1-hz0, "#d9c8ad", "housing")
        f((hx0+hx1)/2, top-.2+hh+rise*.6-.2, (hz0+hz1)/2, hx1-hx0+.3, .25, hz1-hz0+.3, "#cbc3b5", "housingcap")
    for vx, vz in ROOF_VENTS.get(number, ()) if furniture else ():
        ry = top+rise*min(1, (D-abs(vz))/D)
        f(vx, ry-.1, vz, .38, .9, .38, "#5f5c58", "vent")
        f(vx, ry+.75, vz, .55, .08, .55, "#8b8882", "ventcap")
    h0, h1 = p(xh, top, -D), p(xh, top, D)
    o0, o1 = p(xo, top, -D), p(xo, top, D)
    rr, ro = p(rh, top+rise, 0), p(xo, top+rise, 0)
    s = open_end < 0              # mirroring the open end flips the winding
    for a, b, c in ((h0, o0, ro), (h0, ro, rr), (o1, h1, rr), (o1, rr, ro), (h1, h0, rr)):
        tri(*((a, b, c) if s else (b, a, c)), ROOF)
    tri(*((o0, o1, ro) if s else (o1, o0, ro)), "#b65a43")   # gable stub over the party wall
    if mesh["xyz"]:
        rows.append([0, 0, 0, 1, 1, 1, PALE, "roofMesh", 0, 0, 0, mesh])
    return rows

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
    # band centres and half widths scale with the face; other kinds' extra fields are colours and heights
    out["segments"] = [(a*k, b*k, kind, *rest[:1], *[r*k for r in rest[1:]]) if kind in ("band", "cband")
                       else (a*k, b*k, kind, *rest) for a, b, kind, *rest in spec["segments"]]
    out["windows"] = [(u*k, kind) for u, kind in spec["windows"]]
    out["ground"] = [(a*k, b*k, kind) for a, b, kind in spec["ground"]]
    return out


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
    # family 203: one ochre render (pass 3, cam 5: a lighter straw ochre); the deeper panels are "cream" segments
    terra = WALL.get(number, TERRA)
    if number in WALL_FROM and stage >= WALL_FROM[number][0]:
        terra = WALL_FROM[number][1]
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

    surround = False

    def window(g, u, y, kind):
        wd, ht, sill = {"w": (1.25, 1.45, .95), "fb": (.95, 2.15, .12), "small": (.62, .62, 1.6), "fbw": (1.75, 1.75, .45),
                        "sq": (1.25, 1.0, .75), "fbt": (1.75, 1.6, .2),
                        "wide": (1.85, 1.45, .95), "narrow": (.6, 1.15, 1.15), "slim": (.9, 1.35, .95),
                        "cas": (.68, 1.3, .95), "ow": (.85, 1.25, .95)}[kind]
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
        if kind in ("fbw", "fbt"):   # block 12, cam 10: wide french windows behind a low balustrade
            rail(g, u-wd/2-.1, u+wd/2+.1, yb, .22, .5)
        if kind == "cas":   # 26A cam 9: paired casements, each behind a small balconette rail
            rail(g, u-wd/2-.06, u+wd/2+.06, yb-.05, .2, .45)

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
                half = seg[5] if len(seg) > 5 else min(.55, (u1-u0)/2-.25)   # optional measured half width
                c0, c1 = max(centre-half, -lim+.05), min(centre+half, lim-.05)
                if stage >= BAND_SHIFT.get(number, 99):
                    # tower 10 pass 5 (cam 3 full size): a band opening next to a corner keeps its full width
                    # and slides inward off the corner pier instead of being clipped to a slit
                    c0, c1 = (c0, c0+2*half) if c0 > centre-half else (c1-2*half, c1) if c1 < centre+half else (c0, c1)
                for i in range(1, upper+1):
                    y = floor_y(i)
                    if lv >= 7:   # tower 16 cam 10 zoom: a projecting terracotta ledge marks every storey of a band
                        solid(g, max(u0, -lim)+.02, min(u1, lim)-.02, y-.16, y+.02, -.05, .16, "#b0624f", "ledge")
                    if pattern[(i-1) % len(pattern)] in "LA":
                        holes.append((c0, c1, y+.02, y+pitch-.42))
                        solid(g, c0, c1, y-.12, y+.02, -k, .12, PALE, "slab")
                        rail(g, c0+.04, c1-.04, y+.02, -.06)
                        if pattern[(i-1) % len(pattern)] == "A":   # 26A, 26B cam 7: striped awning over the loggia
                            awning(g, (c0+c1)/2, c1-c0, y+pitch-.42)
                    else:   # W window, F french door (block 12 pass 3, cam 10: the window band at corner B)
                        window(g, (c0+c1)/2, y, "fb" if pattern[(i-1) % len(pattern)] == "F" else "w")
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
                    if stage >= 3 and pattern[(i-1) % len(pattern)] in "LGA":
                        # slabs run past the corner as in the cam 0 silhouette
                        ext0 = .6 if a <= -lim+.06 else 0
                        ext1 = .6 if b >= lim-.06 else 0
                        g((a-ext0+b+ext1)/2, y-.14, .25, b-a+ext0+ext1, .16, .5, "#efe6d6", "slabedge")
                    if pattern[(i-1) % len(pattern)] in "LGA":
                        holes.append((ca, cb, y+.02, y+pitch-.35))
                        if pattern[(i-1) % len(pattern)] == "A":   # 26B cam 3: striped awning in the corner bay
                            awning(g, (ca+cb)/2, cb-ca, y+pitch-.35)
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
                    if fs.get("balc_parapet"):   # block 60, cam 2: solid dark grey parapets and slab edges
                        solid(g, a-.1, b+.1, y-.16, y+.02, .86, .94, fs["balc_parapet"], "slabedge")
                        solid(g, a-.1, b+.1, y+.02, y+1.0, .84, .94, fs["balc_parapet"], "parapet")
                    else:
                        rail(g, a-.05, b+.05, y+.02, .86)
            elif kind == "loggia":
                piers = [a, (a+b)/2-.15, (a+b)/2+.15, b]
                states = fs.get("loggia_states") if lv >= 4 else None
                framed = len(seg) > 3 and seg[3]   # block 14, cam 6: the loggia stack sits in a cream frame
                fcol = CREAM if framed == "cream" else framed   # family 204: or a frame of any render colour
                inset = seg[4] if len(seg) > 4 else .25
                openings = []
                for i in range(1, upper+1):
                    y = floor_y(i)
                    for side, (p0, p1) in enumerate(((piers[0]+inset, piers[1]), (piers[2], piers[3]-inset))):
                        holes.append((p0, p1, y+.02, y+pitch-.3))
                        openings.append((p0, p1, y+.02, y+pitch-.3))
                        state = states[side][(i-1) % len(states[side])] if states else "O"
                        mid, span, head = (p0+p1)/2, p1-p0, y+pitch-.3
                        if state in "OA":
                            if fs.get("loggia_back"):   # block 60, cam 6: red-rendered loggia back walls
                                g(mid, y+.02, -k+.02, span, pitch-.37, .03, fs["loggia_back"], "backwall")
                                g(mid, y+.1, -k+.06, min(1.0, span-.3), 2.2, .04, PALE, "frame")
                                g(mid, y+.18, -k+.09, min(.85, span-.45), 2.0, .03, GLASS, "pane", "clear")
                            rail(g, p0+.05, p1-.05, y+.02, -.06)
                            g(mid, y+1.0, -k+.04, span*.45, 1.25, .05, GLASS, "pane", "clear")
                        else:   # enclosed loggia: parapet, white frames and glazing at the face
                            solid(g, p0, p1, y+.02, y+.95, -.25, -.05, fs.get("loggia_parapet", terra))   # block 23: yellow-green
                            g(mid, y+.95, -.2, span, head-y-.95, .04, "#2e3a40" if state == "D" else GLASS, "pane", "clear")
                            m = max(2, round(span/.9))
                            for q in range(m+1):
                                g(p0+span*q/m, y+.95, -.16, .06, head-y-.95, .06, PALE, "mullion")
                            if state == "B":
                                g(mid, head-1.05, -.13, span-.1, 1.0, .03, SHUTTER, "blind")
                        if state == "A":
                            awning(g, mid, span, head)
                    if fs.get("slab_band"):   # block 60, cam 2: deep dark grey fascia bands at every loggia floor
                        solid(g, a-.05, b+.05, y-.38, y+.08, -k, .14, fs["slab_band"], "slab")
                    else:
                        solid(g, a, b, y-.1, y+.02, -k, .1, PALE, "slab")
                if framed:   # cream render over the terracotta skin, open at each loggia
                    cuts = sorted({a, b, *[x for o in openings for x in o[:2]]})
                    for x0, x1 in zip(cuts, cuts[1:]):
                        xm = (x0+x1)/2
                        yy = ground
                        for h0, h1 in sorted((o[2], o[3]) for o in openings if o[0] < xm < o[1]):
                            solid(g, x0, x1, yy, h0, .0, .05, fcol, "panel")
                            yy = h1
                        solid(g, x0, x1, yy, eave, .0, .05, fcol, "panel")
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
            elif kind == "setback":
                # block 48, cam 0: over part of a face the top storeys stand back behind a terrace with a rail;
                # seg = (a, b, "setback", from height, depth); windows given for the face are re-hung on the back wall
                y0, dep = seg[3], seg[4]
                y1 = seg[5] if len(seg) > 5 else eave   # block 48 pass 3: a recessed storey under a forward top storey
                wallc = seg[6] if len(seg) > 6 else terra
                holes.append((a, b, y0, y1))
                solid(g, a, b, y0-.2, y0, -dep, .05, PALE, "terraceslab")
                rail(g, a+.05, b-.05, y0, .02)
                solid(g, a, b, y0, y1, -dep-k, -dep, wallc, "setbackwall")
                solid(g, a, b, y1-.25, y1, -dep, 0, PALE, "eaveslab")
                for u, wk in fs["windows"]:
                    if a < u < b:
                        for i in range(1, upper+1):
                            if y0-.05 <= floor_y(i) < y1-.5:
                                window(g.offset(0, -dep), u, floor_y(i), wk)
            elif kind == "clad":
                # family 204: a second render or cladding colour over part of a face, ground storey up (or from
                # a given height), drawn as a thin plate the windows sit on
                c0 = seg[4] if len(seg) > 4 and seg[4] is not None else ground
                c1 = seg[5] if len(seg) > 5 else eave   # block 23: a horizontal band has a top too
                lay = .012*fs["segments"].index(seg)   # a later plate lies over an earlier one (block 36's white strip)
                g((a+b)/2, c0, .03+lay, b-a, c1-c0, .06, seg[3], "clad")
            elif kind == "cream":
                c0 = fs.get("plinth", 0) if fs.get("cream_ground") else ground   # block 12: cream runs down to the plinth
                g((a+b)/2, c0, .03, b-a-.1, eave-c0, .06, "#d0aa55" if stage >= 3 else CREAM, "panel")
                for i in range(1, upper+1):            # framed panel border and storey grooves
                    g((a+b)/2, floor_y(i)-.03, .065, b-a-.1, .04, .02, "#cdbda2", "groove")
                for side in (a+.06, b-.06):
                    g(side, ground, .07, .1, eave-ground, .03, PALE, "border")
        bays = [bx for bx in BAYS.get(number, ()) if bx[0] == j and stage >= bx[4]]
        for _, u0, u1, dep, _ in bays:
            # cam 5 ground zoom: the side wings project over the ground storey as shallow bays
            b0, b1 = max(u0, -lim), min(u1, lim)
            g((b0+b1)/2, ground, dep/2, b1-b0, eave-ground, dep, terra, "bay")
            g((b0+b1)/2, ground-.04, dep/2, b1-b0, .06, dep, "#c4a95c", "baysoffit")
            if stage >= GROOVES.get(number, 99):
                for q in range(1, int((eave-ground)/(pitch/2))):
                    g((b0+b1)/2, ground+q*pitch/2, dep+.02, b1-b0, .04, .02, "#bf9f4f", "groove")
        for fj, u0, u1, y0, y1, dep, col, first in FRAMES.get(number, ()):
            if fj == j and stage >= first:
                for (a0, a1, b0, b1) in ((u0, u0+.25, y0, y1), (u1-.25, u1, y0, y1), (u0, u1, y1-.25, y1), (u0, u1, y0, y0+.25)):
                    solid(g, a0, a1, b0, b1, 0, dep, col, "frame")
                for i in range(1, upper+1):
                    if y0 < floor_y(i)+.5 < y1:
                        solid(g, u0+.25, u1-.25, floor_y(i)-.12, floor_y(i)+.04, 0, dep-.05, PALE, "slab")
                        rail(g, u0+.3, u1-.3, floor_y(i)+.04, dep-.1)
        for u, kind in fs["windows"]:
            gw = next((g.offset(0, dep) for _, u0, u1, dep, _ in bays if u0 < u < u1), g)
            setbacks = [sg for sg in fs["segments"] if sg[2] == "setback" and sg[0] < u < sg[1]]
            for i in range(1, upper+1):
                if any(sg[3]-.05 <= floor_y(i) < (sg[5] if len(sg) > 5 else eave)-.5 for sg in setbacks):
                    continue   # re-hung on the set-back wall
                window(gw, u, floor_y(i), kind)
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
            if kind == "passage":
                # block 14, cam 9: the corner bay is open at ground level, a covered way through to the rear
                # yard, held by a stone-clad corner column; the back wall is dark, the soffit pale
                h = ground-.32
                ground_holes.append((a, b, 0, h))
                g((a+b)/2, 0, -6.0, b-a, h, .1, "#3d3a37", "passage")
                solid(g, a, b, h-.12, h, -6.0, .0, PALE, "soffit")
                corner = a if a < 0 else b
                solid(g, corner-.0 if a < 0 else corner-.55, corner+.55 if a < 0 else corner, 0, h, -.55, .0, "#9a8c7c", "column")
                continue
            if kind == "pilotis":
                # block 9, cam 2: the portal is a true undercroft, open for parking right through the plan, the
                # storeys above carried on square ochre columns at the face and a second row 5 m back
                h = ground-.32
                ground_holes.append((a, b, 0, h))
                g((a+b)/2, 0, -9.0, b-a, h, .1, "#4a4640", "undercroft")
                solid(g, a, b, h-.1, h, -9.0, .0, "#e0d2a6", "soffit")
                n = max(2, round((b-a)/3.2)+1)
                for q in range(n):
                    u = a+.3+(b-a-.6)*q/(n-1)
                    for zc in (-.35, -5.2):
                        solid(g, u-.25, u+.25, 0, h, zc-.25, zc+.25, terra, "column")
                continue
            if kind == "pier":
                # block 14, cam 6: rusticated grey-brown stone piers between the shopfronts
                solid(g, a, b, 0, ground-.32, -.04, .12, "#9a8c7c", "pier")
                for q in range(1, int((ground-.32)/.45)+1):
                    g((a+b)/2, q*.45-.03, .13, b-a, .03, .02, "#7b6f62", "course")
                ground_holes.append((a, b, 0, ground-.32))
                continue
            if kind == "door":
                # block 12, cam 10: a single dark stair door in the corner band, on the plinth, small canopy
                pl, mid = fs.get("plinth", 0), (a+b)/2
                ground_holes.append((mid-.6, mid+.6, pl, pl+2.25))
                g(mid, pl, -.25, 1.2, 2.25, .05, "#2f2b28", "door")
                g(mid, pl+1.0, -.2, 1.0, 1.1, .03, RAIL, "grille")
                g(mid, pl+2.3, .3, 1.6, .1, .7, PALE, "canopy")
                continue
            if kind == "pergola":
                # 26A, cam 9: a dark steel pergola runs along the cream part of the east end, posts at the kerb,
                # over a glazed entrance at its middle and ground windows either side
                pl, h = fs.get("plinth", 0), ground-.5
                for x in (a+.15, (a+b)/2, b-.15):
                    g(x, 0, 2.4, .1, h, .1, "#2b2c2e", "post")
                g((a+b)/2, h, 1.25, b-a, .14, 2.6, "#2b2c2e", "pergola")
                for q in range(int((b-a)/.5)+1):
                    g(a+q*(b-a)/int((b-a)/.5), h+.14, 1.25, .05, .06, 2.6, "#3a3b3d", "slat")
                mid = (a+b)/2
                ground_holes.append((mid-.9, mid+.9, pl, pl+2.3))
                g(mid, pl, -.3, 1.8, 2.3, .05, "#6f8a86", "pane", "clear")
                g(mid, pl, -.26, .08, 2.3, .08, PALE, "mullion")
                for u, wk in fs["windows"]:
                    if a+.5 < u < b-.5 and abs(u-mid) > 1.3:
                        ground_holes.append((u-.34, u+.34, .7+pl, 2.0+pl))
                        window(g, u, pl-.25, wk)
                continue
            if kind == "lobby":
                # block 12, cam 10: the entrance under the loggia stack: a glazed door under a striped awning at
                # the left, a glazed ground window at the right
                pl = fs.get("plinth", 0)
                ground_holes.append((a+.5, a+2.3, pl, pl+2.3))
                g(a+1.4, pl, -.3, 1.8, 2.3, .05, "#6f8a86", "pane", "clear")
                g(a+1.4, pl, -.26, .08, 2.3, .08, PALE, "mullion")
                awning(g, a+1.4, 3.2, pl+3.0)
                ground_holes.append((b-1.9, b-.7, pl+.7, pl+2.15))
                window(g, b-1.3, pl-.25, "w")
                continue
            if kind == "resid":
                # tower 10: a raised residential ground storey, windows on the upper-floor columns
                pl = fs.get("plinth", 0)   # block 12, cam 10: ground windows sit on a raised plinth
                for u, wk in fs["windows"]:
                    if a+.7 < u < b-.7:
                        wd = {"small": .62, "narrow": .6, "wide": 1.85}.get(wk, 1.25)
                        ground_holes.append((u-wd/2, u+wd/2, .7+pl, 2.15+pl) if lv < 8 else (u-wd/2, u+wd/2, .15, 1.6))
                        window(g, u, (-.25 if lv < 8 else -.8)+pl, "w" if wk in ("fb", "wide", "fbw", "fbt", "sq") else wk)
                        if fs.get("grilles"):   # security grilles on the ground-storey windows
                            gy = (.7 if lv < 8 else .15)+pl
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
        gsk = fs.get("ground_skin")
        skin(g, lim, 0, ground-.32, ground_holes, terra if gsk == "terra" else gsk if gsk else STONECLAD)
        if True:   # rainwater pipes where a face shows them
            for u in fs.get("pipes", []):
                g(u, 0, .12, .1, eave, .1, "#8d7f74", "downpipe")
        skin(g, lim, ground, eave, holes, terra)
        if stage >= GROOVES.get(number, 99):
            # cam 5 zoom: shallow render grooves run round the block at every floor line and mid-storey
            for q in range(int((eave-.3)/(pitch/2))+1):
                yq = ground+q*pitch/2 if q else .15
                if yq < eave-.2:
                    g(0, yq, .02, 2*lim, .04, .02, "#bf9f4f", "groove")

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
    for tr in TERRACE.get(number, []):
        if not tr.get("first", 0) <= stage <= tr.get("last", 99):
            continue
        j = tr["face"]
        g = f.offset(*[(0, d/2), (w/2, 0), (0, -d/2), (-w/2, 0)][j], j*math.pi/2)
        L = d if j % 2 else w
        dep, ht = tr["depth"], tr["height"]
        g(0, 0, dep/2, L+2*dep*0, ht, dep, "#b9a28c", "terrace")
        g(0, 0, dep, L, ht+.05, .3, "#cbbba2", "retaining")        # coursed stone facing toward the street
        for q in range(1, int(ht/.18)):
            g(0, q*.18, dep+.16, L, .02, .02, "#a8977f", "course")
        g(0, ht+1.2, dep, L, .05, .05, "#1f2421", "rail")              # black fence on the wall
        for q in range(int(L/.16)+1):
            g(-L/2+q*.16, ht, dep, .025, 1.2, .025, "#1f2421", "baluster")
    for ax in ANNEX.get(number, []):
        if ax.get("first", 0) <= stage <= ax.get("last", 99):
            annex(f, w, d, ax, lv)

    # cornice: deep terracotta overhang with a pale soffit and coping
    if lv >= 4:   # cams 1 and 2: the cornice reads about 0.9 m deep with a heavy overhang
        e2 = eave
        if cornice > 1:   # tower 8: a flush terracotta frieze rises above the top window heads first
            f(0, eave, 0, w, cornice-.6, d, FRIEZE, "frieze")   # cam 5: a deep pale attic band under the eave
            e2 = eave+cornice-.6
        light = stage >= PALE_CORNICE.get(number, 99)   # 26B, cam 3: a cream cornice band over the terracotta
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
    return roof(number, w, d, top, stage, lv, f, tri, rows, mesh, terra)

