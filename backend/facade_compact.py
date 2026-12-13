"""Detect compact apartment blocks with paired projecting bays and a ribbed cross face."""

from itertools import combinations

import cv2
import numpy as np

from .facade_layouts import Wall
from .facade_towers import _mirror


def evidence(w):
    # Horizontal transitions recur at lintels and sills. Exclude mask boundaries,
    # including skyline and foliage, before integrating over floors.
    red, green, blue = cv2.split(w.rgb)
    paint = w.mask & (red - blue > 32) & (green - blue > 21) & (green > 75)
    if paint.mean() < 0.32:
        return
    g = w.rgb.mean(2)
    edges = np.minimum(abs(g[4:] - g[:-4]), 55) * (w.mask[4:] & w.mask[:-4])
    v = cv2.GaussianBlur(edges.mean(0)[None, :], (0, 0), 5)[0]
    active = v > max(8.5, 0.57 * np.percentile(v, 95))
    runs = np.flatnonzero(np.diff(np.r_[False, active, False])).reshape(-1, 2)
    runs = [(a, b) for a, b in runs if b - a > 0.025 * w.w]
    for a, b in runs:
        if not 0.29 * w.w < b - a < 0.44 * w.w or abs((a + b) / 2 - w.w / 2) > 0.12 * w.w:
            continue
        outside = [(x + y) / 2 for x, y in runs if 0.045 * w.w < y - x < 0.11 * w.w]
        left = [x for x in outside if 0.08 * w.w < a - x < 0.21 * w.w]
        right = [x for x in outside if 0.08 * w.w < x - b < 0.21 * w.w]
        # A corner balcony has repeating slab edges beyond the outer
        # window. Require support on at least one side before wrapping.
        margin = round(0.12 * w.w)
        if left and right and max(v[:margin].max(), v[-margin:].max()) > 10:
            return "rib", (b - a) / w.w, (min(right) - max(left)) / w.w, paint, edges[:, a:b]
    for (a, b), (c, d) in combinations(runs, 2):
        width = (b - a + d - c) / 2
        if not 0.095 * w.w < min(b - a, d - c) <= max(b - a, d - c) < 0.18 * w.w:
            continue
        gap = (c + d - a - b) / 2
        if not 0.34 * w.w < gap < 0.63 * w.w or not 2.8 < gap / width < 5:
            continue
        if not any(b < x < y < c and y - x < 0.7 * width for x, y in runs):
            continue
        return "pair", width / gap, gap / w.w, paint, np.hstack([edges[:, a:b], edges[:, c:d]])


def row_count(w, edges):
    # Vote for a full storey period rather than half a window. A raised
    # entrance can be excluded from the recorded OSM storey count.
    e = edges - edges.mean(axis=0)
    scores = []
    for n in (w.levels - 1, w.levels):
        lag = w.h / (n + 1)
        score = max((e[k:] * e[:-k]).mean() for k in range(round(0.91 * lag), round(1.09 * lag) + 1))
        scores.append((score, n))
    return max(scores)


def balcony(w, x, cy, width, base, pitch, bridge):
    slab_depth = 0.96
    rail_outer = slab_depth - 0.02
    rail_thickness = 0.10
    rail_inner = rail_outer - rail_thickness

    def extend(extra):
        # The slab on just one of the perpendicular walls spans the corner
        # square. Both parapets run to its outside edge.
        part = w.details[-1]
        part.u += (-1 if x < w.w / 2 else 1) * extra / (2 * w.face.length)
        part.width += extra

    # Recessed opening, projecting slab, glass-colored balustrade and end caps.
    w.opening(x, cy, width * 0.91, 0.72 * pitch)
    w.box(x, cy + 0.36 * pitch, width, 0.075 * pitch, base * 1.08, slab_depth)
    if bridge:
        extend(slab_depth)
    for dy, h, tint in ((0.22, 0.19, [107, 118, 116]), (0.30, 0.09, base), (0.105, 0.036, base * 1.1)):
        w.box(x, cy + dy * pitch, width, h * pitch, tint, rail_thickness, "Balcony" if dy == 0.22 else "Trim")
        w.details[-1].surface_offset_m = rail_inner
        extend(rail_outer if bridge else rail_inner)
    inner = 1 if x < w.w / 2 else -1
    w.box(
        x + inner * (width / 2 - 1.5),
        cy + 0.21 * pitch,
        3,
        0.24 * pitch,
        base,
        rail_inner + rail_thickness / 2,
    )


def paint_wall(w, kind, measure, separation, base, rows):
    width = w.w
    pitch = w.h / (rows + 1)
    w.pitch = pitch
    trim = base * np.array([1.02, 0.96, 0.91])
    rim = 0.102
    if kind == "pair":
        # The towers project into the camera, so their apparent separation
        # is inflated. Regularize the return depth by the physical bay width.
        gap = np.clip(separation, 0.37, 0.49)
        span = np.clip(measure * gap * 1.65, 0.16, 0.205)
        a, b = (1 - gap - span) / 2, (1 - gap + span) / 2
        depth = np.clip(span * w.face.length * 0.48, 1.25, 2.4)
        strips = [
            (0, a, base, 0),
            (a, b, base, depth),
            (b, 1 - b, trim, -0.46),
            (1 - b, 1 - a, base, depth),
            (1 - a, 1, base, 0),
        ]
        columns = [((1 - gap) / 2, span * 0.63), (0.465, 0.047), (0.553, 0.071), ((1 + gap) / 2, span * 0.63)]
        if a - rim > 0.055:
            columns.extend([((rim + a) / 2, 0.044), (1 - (rim + a) / 2, 0.044)])
    else:
        step = measure / 4
        strips = [
            (0, 0.5 - step, base, 0),
            (0.5 - step, 0.5 + step, trim * 0.82, -0.65),
            (0.5 + step, 1, base, 0),
        ]
        columns = [(0.5 + k * step, 0.76 * step) for k in (-1.5, -0.5, 0.5, 1.5)]
        columns.extend([(0.5 + k * separation, 0.76 * step) for k in (-0.5, 0.5)])
    w.surface(base, [], [(a * width, b * width, c, d) for a, b, c, d in strips])
    # Keep the darker plinth flush with each individual setback.
    cut = 1 / (rows + 1)
    w.face.pieces = [
        part
        for p in w.face.pieces
        for part in (
            p.model_copy(
                update={"v1": cut, "color_rgb": (np.array(p.color_rgb) * 0.66).astype(int).tolist()}
            ),
            p.model_copy(update={"v0": cut}),
        )
    ]
    for a, b, _, depth in strips:
        if depth > 0:
            w.box((a + b) * width / 2, 0.055 * pitch, (b - a) * width, 0.11 * pitch, base * 1.04, 0.22)
    # A footprint error can put a window sample on warm wall paint. Use
    # local neutral glass where available and fall back to inferred glass.
    r, g, b = cv2.split(w.rgb)
    w.mask = w.mask & ((r - b < 32) | (g - b < 21))

    w.face.floor_edges_v = np.linspace(0, 1, rows + 2).tolist()
    for i in range(rows):
        cy = (i + 0.55) * pitch
        for u, size in columns:
            x = u * width
            w.opening(x, cy, width * size, 0.49 * pitch, panes=3 if size > 0.09 else None)
            w.box(x, cy + 0.254 * pitch, width * size * 1.04, 0.036 * pitch, base * 0.84, 0.18)
        for u in (rim / 2, 1 - rim / 2):
            balcony(w, u * width, cy, rim * width, trim, pitch, kind == "rib")
        if kind == "rib":
            for k in (-0.5, 0.5):
                w.box((0.5 + k * step) * width, cy + 0.36 * pitch, step * width, 0.12 * pitch, trim, 0.83)
    if kind == "rib":
        w.box(width / 2, (w.h - pitch) / 2, 0.016 * width, w.h - pitch, trim, 1.02)
    w.box(width / 2, w.h - 0.82 * pitch, 0.17 * width, 0.065 * pitch, trim * 0.74, 1.35)
    for u in (0.29, 0.71):
        w.opening(width * u, w.h - 0.38 * pitch, 0.126 * width, 0.54 * pitch, inferred=True)
    w.opening(width / 2, w.h - 0.38 * pitch, 0.095 * width, 0.74 * pitch, "Door", inferred=True)


def fit_compact(building, levels, samples, stacks):
    if any(
        abs(np.dot(f.normal, building.facades[i - 1].normal)) > 0.06 for i, f in enumerate(building.facades)
    ):
        return []
    candidates = []
    strongest = {}
    for face in building.facades:
        for score, view, rgb, weights in samples(face)[:3]:
            w = Wall(building, face, levels, (score, view, rgb, weights))
            strongest.setdefault(face.index, w)
            result = evidence(w)
            if not result:
                continue
            kind, measure, gap, mask, edges = result
            confidence, rows = row_count(w, edges)
            if confidence > 12:
                candidates.append((score, w, kind, measure, gap, mask, rows, confidence))
    pairs = [
        (a, b)
        for a, b in combinations(candidates, 2)
        if a[2] != b[2] and abs(np.dot(a[1].face.normal, b[1].face.normal)) < 0.06
    ]
    if not pairs:
        return []
    pair = max(pairs, key=lambda p: p[0][0] * p[1][0])
    # Projecting piers distort the apparent floor spacing more than the
    # recessed grid. Use the latter to resolve disagreement between views.
    rows = next(c[6] for c in pair if c[2] == "rib")
    base = np.mean([np.percentile(w.rgb[mask], 80, axis=0) for _, w, _, _, _, mask, _, _ in pair], 0)
    layouts = []
    for _, w, kind, measure, gap, _, _, _ in pair:
        paint_wall(w, kind, measure, gap, base, rows)
        stacks[w.face.index] = w.result()
        layouts.append((w, None))
        rear = min(building.facades, key=lambda f: np.dot(w.face.normal, f.normal))
        opposite = strongest.get(rear.index)
        if opposite and opposite.mask.mean() >= 0.4:
            # Preserve glazing, shutters and fixture evidence from the other
            # direction even when the regular grid is only partially visible.
            paint_wall(opposite, kind, measure, gap, base, rows)
            stacks[rear.index] = opposite.result()
            layouts.append((opposite, None))
        else:
            stacks[rear.index] = _mirror(w.face, rear, w.result())
    return layouts
