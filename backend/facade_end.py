"""Cross sections observed on the short ends of paired residential wings."""

import itertools

import numpy as np

from .facade_finishes import warm_runs
from .facade_layouts import Wall
from .facade_mass import EXTRA, SCALE, detect, skyline
from .facade_relief import outline_from_profiles


def side_candidate(w):
    fit = skyline(w.gray, w.mask, getattr(w, "rgb", None))
    if not fit:
        return
    y, points, quality = fit
    if quality < 0.42 or len(points) < 3:
        return
    peak = int(np.argmin(y))
    if not 0.14 * w.w < peak < 0.86 * w.w:
        return
    if min(y[0], y[-1]) - y[peak] < 0.55 * SCALE:
        return
    # Ignore steep silhouettes caused by a neighboring tower.
    if np.max(abs(y[12:] - y[:-12])) > 2.4 * SCALE:
        return
    spans = detect(w.gray, w.mask, y)
    if len(spans) < 2:
        return
    valid = w.mask & (np.arange(w.h)[:, None] > y + 19)
    if (valid & (np.arange(w.h)[:, None] < y + 113)).sum() < w.w * 10:
        return
    return quality, y, points, spans


def upper_finish(front):
    """Reuse a measured blue-over-neutral paint break at the same deck height."""
    for p in front.pieces:
        if p.v1 == 1 and p.v0 > 0 and p.color_rgb[2] - p.color_rgb[0] > 30:
            for lower in front.pieces:
                if (
                    lower.u0 == p.u0
                    and lower.u1 == p.u1
                    and lower.v1 == p.v0
                    and np.ptp(lower.color_rgb) < 25
                ):
                    return p.v0, lower.color_rgb


def continue_finish(face, finish):
    if not finish:
        return
    cut, base = finish
    face.main_color_rgb = base
    face.pieces = [
        part
        for p in face.pieces
        for part in (p.model_copy(update={"v1": cut, "color_rgb": base}), p.model_copy(update={"v0": cut}))
    ]


def paired_rails(w, centers, a, b, y, pitch):
    """Look for matching short blue parapets flanking a darker shaft."""
    left = max(x for x, _ in centers if x < a)
    right = min(x for x, _ in centers if x > b)
    if max(a - left, right - b) > 1.6 * SCALE:
        return {}
    rows = np.arange(w.h)[:, None] - y
    valid = w.mask & (rows > 19) & (rows < 3 * pitch)
    blue = valid & (w.rgb[:, :, 2] - w.rgb[:, :, 0] > 30)
    common = np.ones(w.h, bool)
    regions = {}
    for x in (left, right):
        col = slice(max(0, round(x - 0.52 * SCALE)), min(w.w, round(x + 0.52 * SCALE)))
        common &= blue[:, col].mean(1) > 0.56
        regions[x] = col
    runs = np.flatnonzero(np.diff(np.r_[False, common, False])).reshape(-1, 2)
    if not any(0.12 * pitch <= j - i <= 0.55 * pitch for i, j in runs):
        return {}
    return {x: np.median(w.rgb[:, col][blue[:, col] & common[:, None]], axis=0) for x, col in regions.items()}


def paint_side(w, y, spans, eave, finish, deck):
    # Use the first few visible storeys to identify facade-wide material
    # changes and the dark vertical core between flanking openings.
    rows = np.arange(w.h)[:, None] - y
    upper = w.mask & (rows > 19) & (rows < 113)
    pixels = w.rgb[upper]
    base = np.percentile(pixels, 89, axis=0)
    blue = upper & (w.rgb[:, :, 2] - w.rgb[:, :, 0] > 30)
    color = np.median(w.rgb[blue], axis=0) if blue.any() else base
    strength = blue.sum(0) / np.maximum(upper.sum(0), 1)
    colored = np.convolve(strength, np.ones(17) / 17, mode="same") > 0.45
    dark = upper & (w.gray < 0.58 * base.mean())
    shadow = np.convolve(dark.sum(0) / np.maximum(upper.sum(0), 1), np.ones(11) / 11, mode="same")
    core = shadow > 0.56
    changes = np.flatnonzero(np.diff(colored)) + 1
    cuts = [0, *changes, w.w]
    # Blue-clad vertical end bays (e.g. Asnom 14/118, 16/134, 18/136) project outward with terraces & windows.
    strips = [
        (a, b, color if colored[a] else base, 0.82 if (colored[a] and (b - a) < 0.68 * w.w) else 0.0)
        for a, b in itertools.pairwise(cuts)
    ]
    pitch = w.h / EXTRA / w.levels
    w.height *= EXTRA
    w.surface(base, [], strips)
    w.face.floor_edges_v = np.linspace(0, 1, w.levels + 1).tolist()
    centers = []
    for a, b, _ in spans:
        n = max(1, round((b - a) / (1.4 * SCALE)))
        for j in range(n):
            x = a + (j + 0.5) * (b - a) / n
            centers.append((x, (b - a) / n))
    rails = {}
    for a, b in np.flatnonzero(np.diff(np.r_[False, core, False])).reshape(-1, 2):
        if not 0.65 * SCALE < b - a < 2.8 * SCALE:
            continue
        x = (a + b) / 2
        if not any(t < a for t, _ in centers) or not any(t > b for t, _ in centers):
            continue
        rails.update(paired_rails(w, centers, a, b, y, pitch))
        top = w.h - min(eave[a:b]) * SCALE + 17
        w.box(x, (top + w.h) / 2, b - a, w.h - top, base * 0.42, 0.23)
        for k in range(1, int((w.h - top) / pitch)):
            w.box(x, w.h - k * pitch, b - a, 0.08 * pitch, base * 0.64, 0.38)
    for x, width in centers:
        edge = x in (centers[0][0], centers[-1][0]) and min(x, w.w - x) < 0.23 * w.w
        balcony = edge or x in rails
        lo = max(0, int(x - width))
        hi = min(w.w, int(x + width) + 1)
        ceiling = (min(eave[lo:hi]) - 0.5) * SCALE
        if x in rails:
            ceiling = (min(eave[max(0, int(t - SCALE)) : int(t + SCALE)].min() for t in rails) - 0.5) * SCALE
        count = max(1, min(w.levels, int(ceiling / pitch + 0.35)))
        # Keep every column on the building's shared horizontal floor grid instead of
        # stretching each column to its local sloping eave height.
        # A clipped corner often leaves only the inner shutter in the mask.
        # Complete a short missing return within one balcony width of the edge.
        gap = min(x, w.w - x)
        if edge and x not in rails and 2.4 * SCALE < gap < 4.5 * SCALE:
            side = -1 if x < w.w / 2 else 1
            cols = slice(0, int(x)) if side < 0 else slice(int(x), w.w)
            supported = (upper[:, cols].sum(0) > 0.5 * pitch).sum()
            if 0.7 * SCALE < supported < 2.4 * SCALE:
                x += side * (gap - 1.6 * SCALE)
                width = max(width, 1.65 * SCALE)
        for i in range(count - 1):
            cy = w.h - (count - i - 0.56) * pitch
            w.opening(x, cy, width * 0.91, (0.68 if balcony else 0.51) * pitch)
            if balcony:
                side = -1 if x < w.w / 2 else 1
                size = min(2.4 * SCALE, 2 * min(x, w.w - x) + width)
                cx = np.clip(x + side * width * 0.72, size / 2, w.w - size / 2)
                shade = color if colored[int(x)] else base
                if x in rails:
                    cx, size, shade = x, min(1.7 * SCALE, width * 1.35), rails[x]
                if finish and (w.h - cy - 0.19 * pitch) / SCALE < finish[0] * deck:
                    shade = np.asarray(finish[1])
                w.box(cx, cy + 0.34 * pitch, size, 0.08 * pitch, shade * 0.88, 0.75)
                w.box(cx, cy + 0.19 * pitch, size, 0.23 * pitch, shade, 0.13, "Balcony")
                w.details[-1].surface_offset_m = 0.62
                w.box(cx, cy + 0.065 * pitch, size, 0.035 * pitch, shade * 0.63, 0.14)
                w.details[-1].surface_offset_m = 0.62
                for sign in (-1, 1):
                    w.box(cx + sign * (size / 2 - 1), cy + 0.19 * pitch, 2, 0.23 * pitch, shade, 0.7)
    for e in w.details:
        e.v *= EXTRA


def oblique_corner(w, front, rear, stacks, profile):
    """Color a corner from a second view whose vertical roof jump is too
    steep for estimating the ridge. Only continue an observed balcony stack."""
    fit = skyline(w.gray, w.mask)
    if not fit:
        return
    y, _, quality = fit
    if quality < 0.7:
        return
    rows = np.arange(w.h)[:, None] - y
    edge = w.mask & (rows >= 0) & (rows < 14)
    top = w.mask & (rows > 17) & (rows < 150)
    fascia = warm_runs(w.rgb, edge)
    rails = warm_runs(w.rgb, top)
    blue = top & (w.rgb[:, :, 2] - w.rgb[:, :, 0] > 30)
    if fascia.sum() < w.w * 2 or rails.sum() < w.w or blue.sum() < w.w * 12:
        return
    forward = np.dot(np.subtract(w.face.p1, w.face.p0), front.face.normal) > 0
    near = w.face.p1 if forward else w.face.p0
    at_end = np.linalg.norm(np.subtract(near, front.face.p1)) < np.linalg.norm(
        np.subtract(near, front.face.p0)
    )
    span = front.face.roof_spans[-1 if at_end else 0]
    height = span.right_m if at_end else span.left_m
    # Limit transfer to the measured outer wing, stopping at its first deep step.
    tint = np.percentile(w.rgb[fascia], 80, axis=0).round().astype(int).tolist()
    for face, reverse in ((front.face, at_end), (rear, not at_end)):
        for s in reversed(face.roof_spans) if reverse else face.roof_spans:
            if abs(s.offset_m - span.offset_m) > 2:
                break
            s.fascia_rgb = tint
    rail = np.percentile(w.rgb[rails], 80, axis=0)
    panel = np.median(w.rgb[blue], axis=0)
    neutral = top & (np.ptp(w.rgb, axis=2) < 23)
    base = (
        np.percentile(w.rgb[neutral], 88, axis=0)
        if neutral.sum() > 2 * w.w
        else np.asarray(front.face.main_color_rgb)
    )
    boundary = int(np.median(np.where(blue)[1]))
    boundary = (
        np.clip(boundary, 0.45 * w.w, 0.8 * w.w) if forward else np.clip(boundary, 0.2 * w.w, 0.55 * w.w)
    )
    left, right = (base, panel) if forward else (panel, base)
    w.surface(base, [], [(0, boundary, left, 0), (boundary, w.w, right, 0)])
    w.face.cross_roof_camera = w.view.id
    pitch = w.pitch
    w.height *= EXTRA
    for side in (-1, 1):
        x = 2 * SCALE if side < 0 else w.w - 2 * SCALE
        h = height if (side > 0) == forward else height + profile[-1][1]
        n = max(1, min(w.levels, int((h - 0.65) * SCALE / pitch + 0.35)))
        for i in range(1, n):
            cy = w.h - (i + 0.48) * pitch
            w.opening(x, cy, 3.8 * SCALE, 0.7 * pitch, inferred=True)
            w.box(x, cy + 0.33 * pitch, 4 * SCALE, 0.08 * pitch, rail * 0.86, 1.0)
            w.box(x, cy + 0.205 * pitch, 4 * SCALE, 0.18 * pitch, rail, 0.13, "Balcony")
            w.details[-1].surface_offset_m = 0.87
    for e in w.details:
        e.v *= EXTRA
    stacks[w.face.index] = w.result()


def fit_end(building, front, rear, sides, stacks):
    best = None
    alternatives = []
    for side, samples in sides:
        for sample in samples:
            w = Wall(building, side, front.levels, sample)
            alternatives.append(w)
            candidate = side_candidate(w)
            if not candidate:
                continue
            quality, y, pts, spans = candidate
            score = quality * sample[0]
            if best is None or score > best[0]:
                best = score, w, y, pts, spans
    if not best:
        return
    _, w, y, pts, spans = best
    face = front.face
    towards = np.dot(np.subtract(w.face.p1, w.face.p0), face.normal) < 0
    start, end = (w.face.p0, w.face.p1) if towards else (w.face.p1, w.face.p0)
    at_end = np.linalg.norm(np.subtract(start, face.p1)) < np.linalg.norm(np.subtract(start, face.p0))
    near = face.p1 if at_end else face.p0
    far = rear.p0 if at_end else rear.p1
    if np.linalg.norm(np.subtract(end, far)) > 0.5:
        return
    distance = np.dot(np.subtract(near, far), face.normal)
    if distance < 6:
        return
    # Use the side evidence to anchor the wing ends to the footprint.
    # Preserve the measured relative recesses, checking the entire polygon.
    anchor = face.roof_spans[-1 if at_end else 0].offset_m
    if anchor > 0 and min(s.offset_m for s in face.roof_spans) - anchor >= -10:
        profiles = [
            sorted(
                (p.u0, p.u1, p.offset_m - (anchor if f.index in (face.index, rear.index) else 0))
                for p in f.pieces
                if p.v1 == 1
            )
            for f in building.facades
        ]
        if outline_from_profiles(building.facades, profiles):
            for f in (face, rear):
                for part in [*f.pieces, *f.relief_sections, *f.roof_spans]:
                    part.offset_m -= anchor
                for span in f.roof_spans:
                    span.canopy_m -= anchor
                for item in stacks[f.index][0]:
                    item.surface_offset_m -= anchor
    t0 = float(np.clip(np.dot(np.subtract(near, start), face.normal) / distance, 0, 0.4))
    if t0 > 0.01:
        face.cross_roof_corner = [float(at_end), t0, *start]
    ordered = pts if towards else pts[::-1]
    profile = [[0.0, 0.0]]
    for x, level in ordered:
        t = x / (w.w - 1) if towards else 1 - x / (w.w - 1)
        rise = float(np.clip((ordered[0, 1] - level) / SCALE, -0.085 * w.height, 0.085 * w.height))
        if t0 or t:
            profile.append([t0 + (1 - t0) * t, rise])
    face.cross_roof = profile
    face.cross_roof_camera = w.view.id
    w.face.cross_roof_camera = w.view.id
    delta = profile[-1][1]
    for span in rear.roof_spans:
        span.left_m += delta
        span.right_m += delta
    for item in stacks[rear.index][0]:
        item.v *= 1 + delta / w.height
    edge = face.roof_spans[-1].right_m if at_end else face.roof_spans[0].left_m
    eave = edge + np.clip((ordered[0, 1] - y) / SCALE, -0.085 * w.height, 0.085 * w.height)
    finish = upper_finish(face)
    deck = min(
        building.height, min(min(s.left_m, s.right_m) for f in building.facades for s in f.roof_spans) - 0.4
    )
    paint_side(w, y, spans, eave, finish, deck)
    stacks[w.face.index] = w.result()
    for other in alternatives:
        if np.dot(w.face.normal, other.face.normal) < -0.99 and other.face.index not in stacks:
            oblique_corner(other, front, rear, stacks, profile)
            if other.face.index in stacks:
                continue_finish(other.face, finish)
    # Complete a short beveled corner with the adjoining side material.
    for corner in building.facades:
        if corner.coverage >= 0.1 or corner.index in stacks:
            continue
        if (corner.p0 == near and corner.p1 == start) or (corner.p1 == near and corner.p0 == start):
            u = 0.1 if towards else 0.9
            shade = next(p.color_rgb for p in w.face.pieces if p.u0 <= u <= p.u1)
            corner.pieces = [
                w.face.pieces[0].model_copy(
                    update={"u0": 0.0, "u1": 1.0, "color_rgb": shade, "coverage": 0.0}
                )
            ]
            continue_finish(corner, finish)
            stacks[corner.index] = ([], 0, 0)
            building.facade_elements = [
                e
                for e in building.facade_elements
                if e.facade_index != corner.index or e.source == "manual" or e.mount != "facade"
            ]
    continue_finish(w.face, finish)
    # Mirror the fitted short end onto an unobserved opposite end wall of matching length.
    for other_face in building.facades:
        if (
            other_face.index in stacks
            or other_face.coverage >= 0.15
            or other_face.roof_spans
            or np.dot(w.face.normal, other_face.normal) > -0.98
            or not (0.85 <= other_face.length / max(w.face.length, 0.1) <= 1.15)
        ):
            continue
        other_face.main_color_rgb = w.face.main_color_rgb
        other_face.floor_edges_v = list(w.face.floor_edges_v)
        other_face.pieces = [
            p.model_copy(update={"u0": 1.0 - p.u1, "u1": 1.0 - p.u0, "coverage": 0.0})
            for p in reversed(w.face.pieces)
        ]
        mirrored_items = [
            e.model_copy(
                update={
                    "id": f"{building.id}-fac{other_face.index}-mirror-{i}",
                    "facade_index": other_face.index,
                    "u": 1.0 - e.u,
                    "outline_uv": [[1.0 - ux, vy] for ux, vy in e.outline_uv],
                    "source": "inferred",
                    "source_camera_ids": [],
                }
            )
            for i, e in enumerate(stacks[w.face.index][0])
        ]
        stacks[other_face.index] = (mirrored_items, 0, len(mirrored_items))
    return w


def join_stepped_ends(building):
    """Fit flat side panels between the two displaced eaves, preserving OSM axes."""
    faces = building.facades
    if len(faces) != 4 or any(f.joined_corners for f in faces):
        return
    ends = [i for i,f in enumerate(faces) if not f.roof_spans]
    if len(ends) != 2 or ends[1]-ends[0] != 2:
        return
    bounds = {}
    for i in ends:
        side, prev, nxt = faces[i], faces[i-1], faces[(i+1)%4]
        if (side.relief_sections or not side.pieces or side.length < 1 or
                any(abs(p.offset_m) > .001 for p in side.pieces) or
                any(abs(np.dot(side.normal, f.normal)) > .12 for f in (prev,nxt))):
            return
        start = max(prev.roof_spans, key=lambda s:s.u1).offset_m
        end = min(nxt.roof_spans, key=lambda s:s.u0).offset_m
        lo, hi = -start/side.length, 1+end/side.length
        if hi-lo < .25:
            return
        bounds[i] = (lo, hi-lo)
    if not any(lo > .01 or lo+width < .99 for lo,width in bounds.values()):
        return
    profiles = []
    for i, f in enumerate(faces):
        # Connect the exact displaced endpoints directly. Including both
        # projections of a slightly skew corner makes millimetre-wide loops.
        if i in bounds:
            profiles.append([])
            continue
        profiles.append(sorted((p.u0, p.u1, p.offset_m)
                               for p in f.pieces if p.v1 == 1))
    outline = outline_from_profiles(faces, profiles)
    if not outline:
        return
    for i, (lo,width) in bounds.items():
        side = faces[i]
        for piece in side.pieces:
            piece.u0, piece.u1 = lo+piece.u0*width, lo+piece.u1*width
        for e in building.facade_elements:
            if e.facade_index == side.index and e.mount == "facade" and e.source != "manual":
                e.u = lo+e.u*width
                e.width *= width
                e.outline_uv = [[lo+x*width,y] for x,y in e.outline_uv]
    for f in faces:
        f.joined_corners = True
    building.fitted_footprint_local = outline


def reconcile_wing_corner(building):
    """Test a rectangular envelope against a weakly observed single chamfer."""
    from .geometry import build_facades
    from .models import FittedAxis

    faces = building.facades
    if len(faces) != 5 or building.fitted_axes:
        return
    front = next((f for f in faces if f.roof_spans and f.depth_donor_face is None), None)
    if front is None or front.coverage < .25:
        return
    i = faces.index(front)
    bevel, right, rear, left = [faces[(i+j) % 5] for j in range(1, 5)]
    if (rear.depth_donor_face != front.index or not rear.roof_spans
            or bevel.length > .18*front.length or bevel.coverage >= .15
            or not 1 < rear.length/front.length < 1.15
            or abs(np.dot(left.normal, front.normal)) > .025
            or np.dot(right.normal, left.normal) > -.99
            or np.dot(front.normal, rear.normal) > -.995
            or any(e.source == "manual" or (e.facade_index == bevel.index and e.source == "fitted"
                                          and e.family in ("window", "projection"))
                   for e in building.facade_elements)):
        return
    # Require matching stepped wings and a recessed link before changing topology.
    spans = front.roof_spans
    if (len(spans) < 6 or not front.source_camera_ids
            or any(abs(a.u0+b.u1-1) > .005 or abs(a.offset_m-b.offset_m) > .1
                   or abs(a.left_m-b.right_m) > .15 for a,b in zip(spans,reversed(spans)))):
        return
    center = next((s for s in spans if s.u0 <= .5 <= s.u1), None)
    if not center or spans[0].offset_m-center.offset_m < 3:
        return
    # Continue the observed left end perpendicular to the front. Both long
    # walls share the same width, including the rear of the roof sweep.
    n = np.asarray(front.normal)
    depth = float(np.dot(np.subtract(front.p0,rear.p1), n))
    if depth < 6 or abs(depth-left.length) > .05*left.length:
        return
    back = [np.asarray(p)-depth*n for p in (front.p1,front.p0)]
    axes = build_facades([front.p0, front.p1, *back])
    if len(axes) != 4:
        return
    profiles = [sorted((p.u0,p.u1,p.offset_m) for p in f.pieces if p.v1 == 1)
                if f.roof_spans else [] for f in (front,right,rear,left)]
    outline = outline_from_profiles(axes, profiles)
    if not outline:
        return
    outer = spans[0].offset_m
    for axis in (axes[1], axes[3]):
        sign = 1 if axis is axes[1] else -1
        axis.p0 = (np.array(axis.p0)+sign*outer*n).tolist()
        axis.p1 = (np.array(axis.p1)-sign*outer*n).tolist()
        axis.length += 2*outer
    building.fitted_axes = {face.index: FittedAxis(**axis.model_dump())
                            for face,axis in zip((front,right,rear,left),axes)}
    building.fitted_footprint_local = outline
    if front.cross_roof_corner:
        split = front.cross_roof_corner[1]
        front.cross_roof = [[(t-split)/(1-split), rise] for t,rise in front.cross_roof if t >= split]
        front.cross_roof_corner = None
    for face in (front,right,rear,left):
        face.joined_corners = True
    # Mirror structural placements, leaving observed shutters and fixtures local.
    right.pieces = [p.model_copy(update={"u0":1-p.u1,"u1":1-p.u0,"coverage":0.})
                    for p in reversed(left.pieces)]
    right.relief_sections = [p.model_copy(update={"u0":1-p.u1,"u1":1-p.u0,"source_camera_ids":[]})
                             for p in reversed(left.relief_sections)]
    right.floor_edges_v = list(left.floor_edges_v)
    right.main_color_rgb = left.main_color_rgb
    items = []
    for e in building.facade_elements:
        if e.mount != "facade":
            items.append(e)
            continue
        if e.facade_index == bevel.index or (e.facade_index == right.index and e.family != "fixture"):
            continue
        if e.facade_index == rear.index:
            e.width *= front.length/rear.length
        if e.facade_index == left.index and e.family != "fixture":
            items.append(e.model_copy(update=dict(
                id=e.id+"-opposite", facade_index=right.index, u=1-e.u,
                outline_uv=[[1-x,y] for x,y in e.outline_uv], source="inferred",
                vote_count=0, source_camera_ids=[], fit_confidence=.25)))
        items.append(e)
    building.facade_elements = items
