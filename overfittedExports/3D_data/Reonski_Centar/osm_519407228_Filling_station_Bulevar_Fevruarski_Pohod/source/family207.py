"""Reonski Centar 207, commercial: the shopping hall at Bulevar Fevruarski Pohod 46 and the filling station on the
boulevard. Metre-based, local X/Z, Y up.

Local frame: +X runs along bearing 90+deg, +Z faces bearing 180+deg. Faces j=0 (+Z), 1 (+X), 2 (-Z), 3 (-X);
u runs left to right seen from outside. Corners A(-x,-z) B(+x,-z) C(+x,+z) D(-x,+z).

Neither building is a residential block, so this family has its own generators: `hall` (a two-storey retail
hall with a gallery storey and a three-storey corner volume) and `station` (a wedge canopy over pump islands
beside a low shop). Stage 1 is the mapped envelope; later stages are review passes, reproducible by branching
on `stage`. Registration in calib207.json (tools.reonski_calibrate); "height" is the hall's cornice and the
canopy's top edge. Every shop name, brand mark, price sign and advertising graphic is left out.
"""
import json
import math
from functools import lru_cache
from pathlib import Path

F46, PS = 284497908, 519407228
OSM = {F46: ("osm_284497908", 66.3, 17.7, 2, -57.5),
       PS: ("osm_519407228", 24.8, 11.6, 1, -60.4)}   # the station is registered on its canopy
PLANS = dict(OSM)
LABELS = {F46: "Bulevar Fevruarski Pohod 46", PS: "Filling station, Bulevar Fevruarski Pohod"}
ANCHOR = F46
LIMITS = {F46: ((40, 90), (12, 30), (2, 2)), PS: ((12, 36), (6, 20), (1, 1))}
VIEWS = {F46: [0, 19, 16], PS: [9, 3, 4]}
ALL_VIEWS = True
CAL = Path(__file__).with_name("calib207.json")
PACKAGE_FILES = ("calib207.json",)
GLASS, PALE, DARK = "#5c707a", "#f1ebe0", "#3a3739"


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
        raise ValueError("outside family 207 limits")
    rows = []
    mesh = dict(xyz=[], colors=[])
    s = solved(number)
    sx, sz = s.get("offset", [0, 0])

    def basis(x, z, theta=0):
        c, sn = math.cos(theta), math.sin(theta)

        def f(u, y, t, a, b, q, color, tag="wall", finish=None):
            if min(a, b, q) <= 0:
                return
            rows.append([round(v, 5) for v in (x+c*u+sn*t, y+b/2, z-sn*u+c*t, a, b, q)]
                        + [color, tag, 0, 0, theta]+([{"finish": finish}] if finish else []))

        def offset(u, t, turn=0):
            return basis(x+c*u+sn*t, z-sn*u+c*t, theta+turn)
        f.offset = offset
        f.point = lambda u, y, t: (x+c*u+sn*t, y, z-sn*u+c*t)
        return f

    def tri(a, b, c, paint):
        for p in (a, b, c):
            mesh["xyz"].extend(p)
        mesh["colors"].append(paint)

    f = basis(sx, sz)
    top = s.get("height", 9.0 if number == F46 else 6.0)
    if stage == 1:
        f(0, 0, 0, w, top, d, "#d8d6d0")
        f(0, top, 0, w, .3, d, "#9b9c98", "roof")
        return rows
    (hall if number == F46 else station)(f, tri, w, d, top, stage)
    if mesh["xyz"]:
        rows.append([0, 0, 0, 1, 1, 1, PALE, "roofMesh", 0, 0, 0, mesh])
    return rows


def faces(f, w, d):
    """Face bases j=0..3 at the wall line: u to the right seen from outside, t outward."""
    return [f.offset(*[(0, d/2), (w/2, 0), (0, -d/2), (-w/2, 0)][j], j*math.pi/2) for j in range(4)]


def closeups(number, w, d, n):
    h = 9 if number == F46 else 6
    return [[0, 1.7, -d/2-12, 180, 3, 46], [-w*.3, h*.6, -d/2-16, 170, 2, 44],
            [w*.3, h+16, -d*.45-14, 200, -40, 56], [-w*.3, h+14, d*.45+12, -20, -36, 52]]


PANEL, JOINT, SILVER, RED, GALLERYGLASS = "#e4e6e6", "#b4b9bc", "#c3c7c9", "#d8312b", "#8fa3ad"


def hall(f, tri, w, d, top, stage):
    """Bulevar Fevruarski Pohod 46. Measured on cams 0 and 19 (south-west long face, j=2), 16 (west end, j=3),
    5 and 10 (east end, j=1); heights from the registered frames: white metal-panel ground storey to 4.0 m, a
    projecting slab with a glazed gallery balustrade, a set-back ribbon-window gallery storey, a deep silver
    fascia to the cornice at 8.2 m."""
    G, SL, k = 4.0, 4.45, 1.8          # panel top, slab top, gallery set-back on the long front
    fas = 7.1                          # fascia bottom
    F = faces(f, w, d)
    # ground storey: the full footprint
    f(0, 0, 0, w, G, d, PANEL, "ground")
    f(0, 0, 0, w+.1, .3, d+.1, "#9fa3a5", "plinth")
    # gallery storey: set back on the long front and the ends, flush at the rear
    # pass 4, cam 16: at the west end the gallery storey stands flush on the ground-storey wall
    ux0, ux1, uz0, uz1 = -w/2+(1.0 if 2 <= stage < 4 else 0), w/2-1.0, -d/2+k, d/2
    gw, gd = ux1-ux0, uz1-uz0
    gx, gz = (ux0+ux1)/2, (uz0+uz1)/2
    f(gx, G, gz, gw, fas-G, gd, "#d5d8da", "gallery storey")
    # slab over the ground storey, projecting 1.2 m on the front and the ends
    f(0, G, -.6, w+2.4, SL-G, d+1.2, SILVER, "slab")
    f(0, G-.06, -.6, w+2.3, .06, d+1.1, "#c9cdd0" if stage >= 3 else "#9ea4a8", "soffit")
    # fascia from the gallery storey's head to the cornice, out to the slab line
    fx0 = -w/2-(.6 if stage >= 4 else 1.2)   # cam 16: only a thin overhang over the flush west end
    f((fx0+w/2+1.2)/2, fas, -.6, w/2+1.2-fx0, top-fas, d+1.2, SILVER, "fascia")
    for q in range(1, 5 if stage >= 3 else 2):   # cam 0: the fascia is laid in horizontal metal strips
        f(0, fas+q*(top-fas)/5, -.6, w+2.45, .03, d+1.25, "#a4aaae", "fascia joint")
    f(0, top-.05, 0, w+2.2, .12, d+1.0, "#a9aeb1", "roof")
    # gallery balustrade: glass between steel posts, on the front and both ends
    for j in (1, 2, 3):
        L = d+1.2 if j % 2 else w+2.4
        g = F[j]
        t = 1.15 if j != 2 else 1.15
        if j % 2:
            g = f.offset(*[(0, 0), (w/2, -.6), (0, 0), (-w/2, -.6)][j], j*math.pi/2)
        if stage >= 3:   # cam 0 full size: an open steel railing, handrail over four horizontal bars
            for yb in (.2, .4, .6, .8):
                g(0, SL+yb, t, L, .025, .025, "#c4c9cc", "bar")
        else:
            g(0, SL, t, L, .9, .03, GALLERYGLASS, "balustrade", "clear")
        g(0, SL+.95, t, L, .06, .08, "#d9dcde", "handrail")
        for q in range(int(L/1.5)+1):
            g(-L/2+q*L/int(L/1.5), SL, t, .05, 1.0, .05, "#9aa0a4", "post")
    # ribbon windows of the gallery storey between white pier panels (cam 0: piers every 5.9 m)
    gfront = f.offset(gx, uz0, math.pi)
    piers = [-17.26+5.85*q for q in range(-3, 9)]
    for i in range(len(piers)-1):
        a, b = piers[i]+.6, piers[i+1]-.6
        a, b = max(a, -gw/2+.3), min(b, gw/2-.3)
        if b-a < .5:
            continue
        if stage >= 3:
            # cam 0 full size: no glazed ribbon; grey metal panels between the piers, a horizontal joint at
            # mid-height and vertical joints every 1.5 m, with a few small square windows
            gfront((a+b)/2, SL, .02, b-a, fas-SL, .04, "#a9b0b5", "panel")
            gfront((a+b)/2, 5.75, .05, b-a, .035, .02, "#8d9397", "joint")
            m = max(2, round((b-a)/1.5))
            for q in range(1, m):
                gfront(a+(b-a)*q/m, SL, .05, .03, fas-SL, .02, "#8d9397", "joint")
            if i % 2:
                gfront((a+b)/2, 5.6, .05, .7, .7, .03, "#3e4a52", "pane", "clear")
        else:
            gfront((a+b)/2, 5.0, .02, b-a, 1.7, .05, "#40505a" if stage >= 2 else GLASS, "ribbon", "clear")
    for u in piers:
        if -gw/2 < u < gw/2:
            gfront(u, SL, .04, 1.2, fas-SL, .06, "#eef0f0", "pier")
    for j, L in ((1, gd), (3, gd)):   # end walls of the gallery storey: two ribbon bays each
        ge = f.offset(*[(0, 0), (ux1, gz), (0, 0), (ux0, gz)][j], j*math.pi/2)
        for c in (-L/4, L/4):
            ge(c, 5.0, .02, L/2-1.4, 1.7, .05, "#40505a", "ribbon", "clear")
    # ground storey: panel joints (cams 0, 10: 1.6 m panels in two courses)
    if stage >= 3:
        for j in range(4):
            L = d if j % 2 else w
            g = F[j]
            for q in range(1, int(L/1.6)):
                g(-L/2+q*L/int(L/1.6), .3, .01, .04, G-.3, .02, JOINT, "joint")
            g(0, 2.05, .01, L, .04, .02, JOINT, "joint")
    # shopfront and entrance at the west end of the long front (cam 19)
    g = F[2]
    if stage >= 2:
        g(26.2, .3, .03, 12.2, 2.9, .05, "#33414a", "shopfront", "clear")
        for q in range(9):
            g(20.1+q*12.2/8, .3, .07, .08, 2.9, .07, "#c9cdd0", "mullion")
        g(23.6, 0, .06, 3.2, 2.4, .05, "#5a7480", "entrance", "clear")
        g(26.2, 3.2, .05, 12.4, .8, .06, "#eceeee", "fascia")      # sign band, left blank
        g(23.6, 2.6, 1.0, 4.0, .12, 2.0, "#8a9094", "canopy")
    if stage >= 4:   # cam 10: two plant units on a pad at the east end of the front
        for u in ((-27.0, -25.6) if stage < 5 else (-31.0, -29.5)):   # pass 5, cam 5: right at the east corner
            g(u, 0, .9, 1.2, 1.1, 1.1, "#c8c9c6", "condensing unit")
            g(u, .85, .35, .55, .55, .05, "#3c3f41", "fan")
    if stage >= 5:
        # cam 10: a red fire-hose cabinet in the panel wall and a small louvre high under the slab; low steel
        # fencing round the plant pad (cam 5)
        g(-19.6, 1.0, .06, .7, .9, .12, "#c6342c", "hose cabinet")
        g(-5.4, 3.1, .05, .6, .5, .04, "#4a4e51", "louvre")
        g(-30.25, 0, 1.6, 3.4, 1.3, .04, "#9aa0a4", "fence")
    # west end (face 3, cam 16): glazed shop at its south half, the red corner volume at its north half
    g = F[3]
    if stage >= 2:
        g(-5.05, .3, .03, 4.9, 2.9, .05, "#33414a", "shopfront", "clear")
        g(-5.05, 3.2, .05, 5.0, .8, .06, "#eceeee", "fascia")
        # pass 4, cam 16 full size: the red mass is the middle of the north half (u -1.1 to 6.5), white again at
        # the corner, and the gallery slab and roof overhang reach 2.5 m past the west wall
        red0, red1 = (-1.1, 6.5) if stage >= 4 else (-.5, d/2)
        g((red0+red1)/2, 0, .08, red1-red0, top+.05, .08, RED, "red cladding")
        g((red0+red1)/2+1.2, .3, .17, 2.8, 2.8, .05, "#4c5a62", "door glass", "clear")
        g((red0+red1)/2, 5.0, 1.32, red1-red0-1.2, 1.7, .05, "#40505a", "ribbon", "clear")
        if stage >= 4:
            g(0, G, 1.85, d+1.2, SL-G, 1.3, SILVER, "slab")
            g(0, SL+.95, 2.45, d+1.2, .06, .08, "#d9dcde", "handrail")
            for yb in (.2, .4, .6, .8):
                g(0, SL+yb, 2.45, d+1.2, .025, .025, "#c4c9cc", "bar")
        # the red volume rises a storey above the cornice, 6 m back along the rear face
        ex = -w/2+3.0
        f(ex, top, (red0+red1)/2, 6.0, 1.75, red1-red0, RED, "corner storey")
        r = f.offset(ex-3.0, (red0+red1)/2, -math.pi/2)
        r(0, top+.45, .03, red1-red0-1.4, .9, .05, "#eef0f0", "window band")
        r(0, top+.55, .07, red1-red0-1.8, .7, .04, "#40505a", "pane", "clear")
        f(ex, top+1.75, (red0+red1)/2, 6.3, .12, red1-red0+.3, "#b32823", "corner storey cap")
        if stage < 4:
            F[0](-w/2+3.0, 0, .08, 6.0, top+.05, .08, RED, "red cladding")
    # roof: membrane, a plant room at the east end (cam 5, sat) and units at the west end (sat)
    if stage >= 4:
        f(26.5, top, 0, 9.0, 1.4, 6.0, "#cfd2d3", "plant room")
        f(26.5, top+1.4, 0, 9.3, .1, 6.3, "#9ea4a8", "plant room cap")
        for x, z in ((-28.5, -1.5), (-28.5, 2.0), (-24.0, 0)):
            f(x, top, z, 1.6, .9, 1.2, "#b9bcbd", "roof unit")


def station(f, tri, w, d, top, stage):
    """Filling station on the boulevard, registered on its canopy (cams 9, 3 and 4): a 24.8 x 11.6 m wing whose
    top edge stands at 5.5 m; the fascia is 0.4 m deep at the shop end and swells to 1.5 m at the far tip
    (cams 9 and 3). The low shop stands past the canopy's south-east end (cam 9: 9.3 m of front, 3.7 m high).
    Pumps, columns and the shop are measured on cams 3, 9 and 1; every brand mark, price sign and flag is left out."""
    p = f.point
    thin, thick = (.4, 1.5) if stage >= 2 else (.8, .8)
    W, D = w/2, d/2
    # canopy as a closed solid: flat top, soffit falling toward the far (-x) tip; rounded tips in plan (cam 1)
    nose = 1.2 if stage >= 3 else 0
    outline = [(-W+nose, -D), (W-nose*.5, -D), (W, -D+nose*.5), (W, D-nose*.5), (W-nose*.5, D), (-W+nose, D),
               (-W, D-nose), (-W, -D+nose)]
    outline = [q for i, q in enumerate(outline) if q != outline[i-1]]   # square tips before pass 3
    # pass 4, cams 4 and 9 full size: a gull wing, both tips raised over a valley at mid-length, the fascia
    # deepest at the valley
    xv, dip = (-1.0, .7) if stage >= 4 else (0, 0)
    if stage >= 4:
        outline.insert(1, (xv, -D))
        outline.insert(outline.index((-W+nose, D)), (xv, D))

    def ytop(x):
        return top-dip*(1-abs(x-xv)/(W+abs(xv)))

    def under(x):
        if stage >= 4:
            return ytop(x)-(thin+(1.3-thin)*(1-abs(x-xv)/(W+abs(xv))))
        return top-(thin+(thick-thin)*(W-x)/w)
    ctr_t, ctr_b = p(xv, ytop(xv), 0), p(xv, under(xv)+.15, 0)
    edge = "#cfd3d5"
    for i in range(len(outline)):
        (x0, z0), (x1, z1) = outline[i], outline[(i+1) % len(outline)]
        tri(p(x1, ytop(x1), z1), p(x0, ytop(x0), z0), ctr_t, "#a7abad")             # top (dark on the satellite)
        tri(p(x0, under(x0), z0), p(x1, under(x1), z1), ctr_b, "#f2f2f0")          # white soffit
        a0, a1, b0, b1 = p(x0, ytop(x0), z0), p(x1, ytop(x1), z1), p(x0, under(x0), z0), p(x1, under(x1), z1)
        tri(a0, a1, b1, edge)
        tri(a0, b1, b0, edge)
    if stage >= 3:   # cam 9: a dark line runs along the fascia a third of the way down
        for zz, j in ((-D-.02, 0), (D+.02, 1)):
            for x0 in range(int(-W+nose), int(W-nose)):
                y = ytop(x0+.5)-(ytop(x0+.5)-under(x0+.5))*.35
                f(x0+.5, y, zz, 1.0, .07, .02, "#3d4a5a", "fascia line")
    # columns and pump islands (cams 1, 3, 9)
    for cx in (-6.5, 1.5):
        h = under(cx)
        cw = 1.3 if stage >= 4 else .8   # cam 9: broad flat columns carrying the (blank) price boards
        f(cx, 0, 0, cw, h, .6 if stage >= 4 else .8, "#c6c9cb", "column")
        if stage >= 2:
            f(cx, 0, 0, 5.0, .22, 1.3, "#b9b6ae", "island")
            for dz in (-.9, .9) if stage >= 3 else ():
                f(cx-1.6, .22, 0, .25, .9, .25, "#d6332c" if stage >= 4 else "#c8c9c6", "bollard")
            f(cx+1.2, .22, 0, 1.1, 1.9, .45, "#e9e9e6", "dispenser")
            f(cx+1.2, 1.3, -.24, .8, .5, .02, "#2f3335", "display")
            f(cx+1.2, 1.3, .24, .8, .5, .02, "#2f3335", "display")
            f(cx, 1.6, -.42, .7, 1.6, .03, "#e4e4e2", "column panel")   # price board, left blank
    if stage >= 5:
        # cams 3 and 9: a kerbed concrete planter along the boulevard in front of the pumps, a waste bin pair
        # and a low steel rail at the shop end
        f(-6.3, 0, -D-2.6, 15.7, .6, 1.2, "#b8b4ab", "planter")
        f(-6.3, .6, -D-2.6, 15.3, .08, .9, "#7a8a5a", "planting")
        f(W+.6, 0, -D-2.2, 1.6, 1.1, .9, "#6f7a5f", "bins")
    # shop past the south-east end of the canopy
    if stage >= 2:
        sx0, sx1, sz0, sz1, sh = W-1.7, W+7.6, -D, D+.6, 3.7
        f((sx0+sx1)/2, 0, (sz0+sz1)/2, sx1-sx0, sh-.6, sz1-sz0, "#b9bdc0", "shop")
        f((sx0+sx1)/2, sh-.6, (sz0+sz1)/2, sx1-sx0+.15, .6, sz1-sz0+.15, "#e2b43c", "band")
        if stage >= 4:   # cam 4: a charcoal frame round the shop's top and its open end
            # a border only (pass 5: the roof inside it stays light on the satellite, and the end wall is
            # grey panelling inside the frame)
            L, Dz = sx1-sx0+.3, sz1-sz0+.3
            for zz in (sz0-.075, sz1+.075):
                f((sx0+sx1)/2, sh, zz, L, .45, .3, "#4a4d50", "frame")
            for xx in (sx0-.075, sx1+.075):
                f(xx, sh, (sz0+sz1)/2, .3, .45, Dz, "#4a4d50", "frame")
            for zz in (sz0-.075, sz1+.075):
                f(sx1+.08, 0, zz, .3, sh, .3, "#4a4d50", "frame")
            f(sx0+.2, sh, (sz0+sz1)/2, .1, .05, .1, "#4a4d50", "frame")
            f((sx0+sx1)/2, sh-.02, (sz0+sz1)/2, L-.4, .06, Dz-.4, "#c7c9c8", "roof membrane")
        else:
            f((sx0+sx1)/2, sh, (sz0+sz1)/2, sx1-sx0+.2, .12, sz1-sz0+.2, "#6d7072", "coping")
        if stage >= 3:   # cams 4 and 9: grey cladding laid in horizontal slats; glazed door and window on the front
            for q in range(1, 8):
                for zz in (sz0-.01, sz1+.01):
                    f((sx0+sx1)/2, q*.38, zz, sx1-sx0, .03, .02, "#8f9497", "slat joint")
            f(sx0+2.5, 0, sz0-.03, 1.9, 2.4, .04, "#3c4b55", "door", "clear")
            f(sx0+5.4, .9, sz0-.03, 2.6, 1.6, .04, "#3c4b55", "window", "clear")
            f(sx0+6.0, .5, sz1+.03, 1.0, 2.0, .04, "#9ea4a8", "service door")
        if stage >= 4:   # cam 4: roof plant and a flue at the rear
            f(sx0+2.0, sh+.12, sz1-2.5, 1.4, .8, 1.0, "#c9cbcb", "roof unit")
            f(sx0+4.0, sh+.12, sz1-1.0, .3, 1.8, .3, "#d9dadb", "flue")
