"""Symmetric apartment bays on towers with no building-use classification."""

import cv2
import numpy as np

from .facade_layouts import Wall
from .facade_periodic import _projection_depth, rhythm
from .facade_towers import _mirror


def bands(w, p):
    g = w.gray
    valid = w.mask.sum(0) > 3 * p
    if valid.mean() < 0.66:
        return
    q = np.array([np.percentile(col[m], 14) if ok else 0 for col, m, ok in zip(g.T, w.mask.T, valid)])
    q = np.interp(np.arange(w.w), np.flatnonzero(valid), q[valid])
    q = cv2.GaussianBlur(q[None, :], (0, 0), 3)[0]
    half = int(0.425 * w.w)

    def loss(mid):
        return np.mean(np.abs(q[mid - half : mid] - q[mid : mid + half][::-1]))

    mid = min(range(round(0.46 * w.w), round(0.54 * w.w) + 1), key=loss)
    radius = min(mid, w.w - mid)
    folded = (q[mid - radius : mid][::-1] + q[mid : mid + radius]) / 2
    threshold, _ = cv2.threshold(folded.astype("uint8"), 0, 255, cv2.THRESH_OTSU)
    diff = np.ptp(np.percentile(folded, [10, 90]))
    active = (folded <= threshold + 1).astype("uint8")
    active = cv2.morphologyEx(
        active[None, :], cv2.MORPH_CLOSE, np.ones((1, max(1, round(0.7 * w.w / w.face.length) | 1)), np.uint8)
    )[0]

    scale = w.w / w.face.length
    if diff < 35 or loss(mid) > 0.4 * diff:
        return
    spans = []
    for a, b in np.flatnonzero(np.diff(np.r_[0, active, 0])).reshape(-1, 2):
        if (b - a) * (2 if a == 0 else 1) < 1.1 * scale:
            continue
        if not a:
            spans.append((mid - b, mid + b))
        else:
            spans.extend([(mid - b, mid - a), (mid + a, mid + b)])
    if not spans or sum(b - a for a, b in spans) > 0.85 * w.w:
        return
    return sorted(spans)


def candidate(w):
    if w.mask.mean() < 0.24:
        return
    fit = rhythm(w.gray, w.mask, w.levels)
    if not fit or fit[3] < 0.42:
        return
    pitch, _, dy, corr = fit
    spans = bands(w, pitch)
    if not spans:
        return
    solid = np.ones(w.w, bool)
    for a, b in spans:
        solid[a:b] = False
    if (w.mask & solid).mean() < 0.025:
        return
    # Require periodic edges inside the dark strips themselves. Slab
    # borders on a featureless wall should not seed balcony rows.
    lag = round(pitch)
    a, b = dy[:-lag, ~solid], dy[lag:, ~solid]
    if np.sum(a * b) < 0.37 * np.linalg.norm(a) * np.linalg.norm(b) or np.std(a) < 8:
        return
    return corr, w, pitch, spans, solid


def sample_color(w, x, y, width, height):
    roi = np.s_[
        max(0, round(y - height / 2)) : round(y + height / 2),
        max(0, round(x - width / 2)) : round(x + width / 2),
    ]
    mask = w.mask[roi]
    if mask.size and mask.mean() > 0.5:
        return np.median(w.rgb[roi][mask], axis=0)


def floor_grid(w, pitch, solid):
    m = w.mask & solid
    base = np.median(w.rgb[m], axis=0)
    trim = np.percentile(w.rgb[w.mask], 92, axis=0)
    # Locate horizontal slab lines on the solid piers, avoiding shadows
    # from balconies. Exclude the roof and the podium from voting.
    profile = ((w.gray - base.mean()) * m).sum(1) / np.maximum(1, m.sum(1))
    phases = np.arange(round(pitch))
    ys = np.rint(phases[:, None] + pitch * np.arange(1, int(w.h / pitch) - 1)).astype(int)
    phase = int(np.median(profile[ys], axis=1).argmax())
    top = phase if phase > 0.35 * pitch else phase + pitch
    n = min(w.levels, round((w.h - top) / pitch))
    pitch = min(pitch, (w.h - top) / n)
    return base, trim, top + np.arange(n + 1) * pitch


def balcony_divider(w, a, b):
    """Find a persistent light pier flanked by darker openings across multiple floors."""
    scale = w.w / w.face.length
    if (b - a) / scale < 5.5 or scale < 6:
        return None
    mid = (a + b) // 2
    best = None
    for x in range(mid - round(0.45 * scale), mid + round(0.45 * scale) + 1):
        for r in range(round(0.17 * scale), round(0.4 * scale) + 1):
            area = np.s_[:, x - 3 * r : x + 3 * r]
            valid = w.mask[area].all(1)
            if valid.sum() < 4 * w.pitch:
                continue
            l, c, h = np.split(w.gray[area][valid], 3, axis=1)
            diff = c.mean(1) - np.maximum(l.mean(1), h.mean(1))
            score = np.mean(diff.clip(-30, 60))
            if best is None or score > best[0]:
                best = score, x, r, (diff > 12).mean()
    if best and best[0] > 12 and best[3] > 0.45:
        _, x, r, _ = best
        return x - r, x + r
    return None


def paint(w, spans, base, trim, edges, shared):
    # Sample the original locations, then register every part to the
    # building-wide elevations so the slab lines meet around corners.
    pitch = w.pitch = edges[1] - edges[0]
    strips = []
    openings = []
    dividers = set()
    cursor = 0
    scale = w.w / w.face.length
    for a, b in spans:
        if a > cursor:
            strips.append((cursor, a, base, 0))
        width = (b - a) / scale
        depth = _projection_depth(width / np.ceil(width / 4.5)) if width > 2.5 else 0
        divider = balcony_divider(w, a, b)
        if divider:
            left, right = divider
            # Keep the original balcony projection. The half-metre setback
            # is a depth prior; a single view supplies only the pier width.
            strips.extend(
                [
                    (a, left, base * 0.82, depth),
                    (left, right, base * 0.87, depth - 0.5),
                    (right, b, base * 0.82, depth),
                ]
            )
            dividers.add(divider)
            openings.extend([(a, left), (right, b)])
        else:
            strips.append((a, b, base * 0.82, depth))
            openings.append((a, b))
        cursor = b
    if cursor < w.w:
        strips.append((cursor, w.w, base, 0))
    w.surface(base, shared, strips, (shared[0], trim * 0.85))
    for a, b, _, _ in strips:
        if (a, b) in dividers:
            continue
        for y in edges:
            w.box((a + b) / 2, y, b - a, 0.096 * pitch, trim, 0.12)
    for a, b in openings:
        width = (b - a) / scale
        # Narrow, continuously dark glazing vs separate openings with
        # opaque parapets. Estimate module count in metric coordinates.
        pixels = w.gray[:, a:b][w.mask[:, a:b]]
        glazed = width < 2.1 and len(pixels) and np.median(pixels) < 0.8 * base.mean()
        modules = 1 if glazed else max(2 if width > 2.5 else 1, round(width / 1.95))
        span = (b - a) / modules
        for j in range(modules):
            x = a + (j + 0.5) * span
            samples = [sample_color(w, x, y + 0.69 * pitch, 0.7 * span, 0.24 * pitch) for y in edges[:-1]]
            palette = [v for v in samples if v is not None]
            for i, y in enumerate(edges[:-1]):
                if glazed:
                    w.opening(x, y + 0.5 * pitch, span, 0.98 * pitch)
                    continue
                # The window head projects 4% past the frame on each side.
                frame = (
                    span / 1.08 if dividers and any(a == r or b == l for l, r in dividers) else span * 0.96
                )
                w.opening(x, y + 0.42 * pitch, frame, pitch * 0.76)
                if width < 2.3:
                    continue
                shade = samples[i]
                if shade is None:
                    shade = palette[(i * 7 + j) % len(palette)] if palette else base * 0.72
                w.box(
                    x,
                    y + 0.70 * pitch,
                    span * 0.91,
                    0.34 * pitch,
                    shade,
                    0.36,
                    "Balcony",
                    samples[i] is not None,
                )
                w.box(x, y + 0.53 * pitch, span * 0.94, 0.038 * pitch, trim, 0.39)
                w.box(x, y + 0.89 * pitch, span, 0.07 * pitch, trim, 0.41)
    ratio = (shared[1] - shared[0]) / pitch
    for detail in w.details:
        detail.v = 1 - (shared[0] + ((1 - detail.v) * w.h - edges[0]) * ratio) / w.h
        detail.height *= ratio
    w.pitch = pitch * ratio


def complete_core(w, spans, layouts):
    """Borrow hidden central glazing only when the flanking bays agree."""
    if len(spans) < 4 or len(spans) % 2:
        return
    for donor, other in layouts:
        if np.dot(w.face.normal, donor.face.normal) > -0.97 or len(other) != len(spans) + 1:
            continue
        mid = len(other) // 2
        flanks = np.array(other[:mid] + other[mid + 1 :]) / donor.w
        if np.max(np.abs(flanks - np.array(spans) / w.w)) > 0.06:
            continue
        a, b = other[mid]
        if (b - a) * donor.face.length / donor.w > 2.1 or donor.mask[:, a:b].mean() < 0.45:
            continue
        center = (spans[mid - 1][1] + spans[mid][0]) / 2
        shift = round(center - (a + b) / 2)
        if a + shift < spans[mid - 1][1] or b + shift > spans[mid][0]:
            continue
        if w.mask[:, a + shift : b + shift].sum() / (b - a) >= 3 * w.pitch:
            continue
        core = [
            e
            for e in donor.details
            if a <= e.u * donor.w < b and e.height > 0.12 * donor.pitch * donor.height / donor.h
        ]
        for item in core:
            w.details.append(
                item.model_copy(
                    update={
                        "id": f"{item.id}-core-{w.face.index}",
                        "facade_index": w.face.index,
                        "u": item.u + shift / w.w,
                        "width": item.width * w.face.length / donor.face.length,
                        "source": "inferred",
                        "fit_confidence": 0.22,
                    }
                )
            )
        w.counts[1] += sum(e.category == "Window" for e in core)
        return


def fit_unclassified(building, levels, samples_by_face, stacks):
    proposals = {}
    for face in building.facades:
        best = 0
        for sample in samples_by_face.get(face.index, [])[:3]:
            proposal = candidate(Wall(building, face, levels, sample))
            if proposal:
                score = proposal[0] * np.sqrt(sample[0]) * proposal[1].mask.mean()
                if score > best:
                    best = score
                    proposals[face.index] = proposal
    # Require a second independently photographed face with matching pitch.
    grids = {}
    for idx, (_, w, p, spans, solid) in proposals.items():
        if not any(
            other.view.id != w.view.id and abs((q / other.h) / (p / w.h) - 1) < 0.08
            for _, other, q, _, _ in proposals.values()
        ):
            continue
        grids[idx] = floor_grid(w, p, solid)
    layouts = []
    for idx, (base, trim, edges) in grids.items():
        _, w, _, spans, _ = proposals[idx]
        shared = (
            np.median(
                [grid / proposals[k][1].h for k, (_, _, grid) in grids.items() if len(grid) == len(edges)],
                axis=0,
            )
            * w.h
        )
        paint(w, spans, base, trim, edges, shared)
        layouts.append((w, None))
    sources = [(w, proposals[w.face.index][3]) for w, _ in layouts]
    for w, spans in sources:
        complete_core(w, spans, sources)
        stacks[w.face.index] = w.result()
    for w, _ in layouts:
        for target in building.facades:
            if target.index in stacks or np.dot(target.normal, w.face.normal) > -0.97:
                continue
            # A foreground building can pass the semantic building mask.
            # Require three working sides and no matching floor rhythm
            # before overriding high apparent coverage.
            weak = target.coverage < 0.18
            if not weak and len(layouts) == 3 and len(building.facades) == 4:
                weak = True
                for sample in samples_by_face.get(target.index, [])[:3]:
                    test = Wall(building, target, levels, sample)
                    fit = rhythm(test.gray, test.mask, levels)
                    if fit and fit[3] > 0.28 and abs((fit[0] / test.h) / (w.pitch / w.h) - 1) < 0.1:
                        weak = False
                        break
            if 0.92 < target.length / w.face.length < 1.08 and weak:
                stacks[target.index] = _mirror(w.face, target, stacks[w.face.index])
    return layouts
