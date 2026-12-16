"""Fit independent repeated bays using a shared floor frequency and local edge phases."""

import itertools
from dataclasses import dataclass

import cv2
import numpy as np

from .facade_layouts import Wall


@dataclass
class Bay:
    left: int
    right: int
    phase: float
    strength: float
    hits: int
    shade: np.ndarray
    kind: str = ""
    depth: float = 0.0
    inferred: bool = False


def rhythm(g, mask, levels):
    h = len(g)
    p = h / levels
    reach = max(1, round(0.055 * p))
    valid = mask[2 * reach :] & mask[: -2 * reach]
    delta = np.clip(g[: -2 * reach] - g[2 * reach :], -60, 60) * valid
    delta = np.pad(delta, ((reach, reach), (0, 0)))
    dy = cv2.blur(delta, (round(0.34 * p), max(1, round(0.05 * p))))
    # Search subpixel spacings. A single high contrast silhouette cannot
    # vote for a pitch as its strongest response is removed at every x.
    best = None
    sparse = dy[:, ::6].copy()
    padded = np.pad(sparse, ((0, 2 * round(p)), (0, 0)))
    for pitch in np.arange(0.76 * p, 1.21 * p, 0.4):
        rows = np.rint(np.arange(round(pitch))[:, None] + pitch * np.arange(round(h / pitch) + 1)).astype(int)
        data = padded[rows]
        score = np.maximum(data, 0).sum(axis=1) - data.max(axis=1)
        strength = score.max(0)
        lag = round(pitch)
        merit = np.sum(np.maximum(strength - 45, 0)) * max(0, np.sum(sparse[:-lag] * sparse[lag:]))
        if best is None or merit > best[0]:
            best = merit, pitch, rows
    merit, pitch, rows = best
    # Reject aliases (e.g. every third row votes but intervening rows
    # have no edge). Test signed gradients one whole storey apart.
    lag = round(pitch)
    first, second = dy[:-lag], dy[lag:]
    corr = float(np.sum(first * second) / max(1, np.linalg.norm(first) * np.linalg.norm(second)))
    if corr < 0.14 or merit <= 0:
        return None
    return pitch, rows, dy, corr


def bays(w, p, rows, dy):
    g, m = w.gray, w.mask
    h, width = g.shape
    r = max(1, round(0.04 * p))
    dx = np.abs(g[:, 2 * r :] - g[:, : -2 * r]) * (m[:, 2 * r :] & m[:, : -2 * r])
    # Ground-floor shop fronts, cars and signs need not share the apartment grid.
    v = np.pad(np.minimum(dx[: round(h - 2.7 * p)], 40).mean(0), (r, r))
    peaks = []
    for x in np.argsort(-v):
        if v[x] < max(3, 0.34 * v.max()):
            break
        if 6 <= x <= width - 6 and all(abs(x - y) > 0.66 * p for y in peaks):
            peaks.append(int(x))
    peaks = sorted([0, *peaks, width])
    for a, b in itertools.pairwise(peaks):
        if b - a < 6:
            continue
        profile = dy[:, a + 2 : b - 2].mean(1)
        evidence = np.pad(profile, (0, h))[rows]
        score = np.maximum(evidence, 0).sum(1) - evidence.max(1)
        phase = score.argmax()
        area = np.s_[: round(h - p), a:b]
        pixels = w.rgb[area][m[area]]
        shade = np.median(pixels, axis=0) if len(pixels) else np.median(w.rgb[m], axis=0)
        yield Bay(a, b, phase, score[phase], int((evidence[phase] > 10).sum()), shade)


def propose(w):
    min_cov = min(0.22, 8.0 / max(float(w.face.length), 1.0))
    if w.mask.mean() < min_cov:
        return None
    fit = rhythm(w.gray, w.mask, w.levels)
    if fit is None:
        return None
    pitch, rows, dy, corr = fit
    strips = list(bays(w, pitch, rows, dy))
    for bay in strips:
        span = bay.right - bay.left
        if bay.strength < 52 or bay.hits < 4 or not 0.44 * pitch < span < 3.4 * pitch:
            continue
        # A continuous colored pier with only a narrow slab edge is
        # material evidence, not a row of openings.
        region = np.s_[:, bay.left : bay.right]
        pixels = w.rgb[region][w.mask[region]]
        if len(pixels) and np.mean(np.ptp(pixels, axis=1) > 26) > 0.6:
            bay.kind = "Panel"
        elif span > 1.38 * pitch:
            bay.kind = "Balcony"
        else:
            bay.kind = "Window"
    supported = [b for b in strips if b.kind in ("Window", "Balcony")]
    if len(supported) < 2:
        return None
    # Rescue low-contrast stacks only with independent local evidence
    # at the same phase and width as a confirmed opening.
    for bay in strips:
        if bay.kind or bay.strength < 28 or bay.hits < 2:
            continue
        for donor in supported:
            phase = abs((bay.phase - donor.phase + pitch / 2) % pitch - pitch / 2)
            # A balcony can register at the top or bottom of its parapet.
            tolerance = 0.25 if donor.kind == "Balcony" and bay.right - bay.left > 1.4 * pitch else 0.10
            if phase < tolerance * pitch and 0.8 < (bay.right - bay.left) / (donor.right - donor.left) < 1.24:
                bay.kind = donor.kind
                bay.inferred = True
                break
    return corr * sum(b.strength for b in supported), pitch, strips


def _projection_depth(span_m):
    """Estimate the step from the recessed wall to a projecting bay in metres."""
    return min(3.2, 0.42 * span_m)


def paint(w, pitch, strips):
    base = np.percentile(w.rgb[w.mask], 72, axis=0)
    # Anchor the rhythm at a broad ground-storey break when visible.
    delta = np.abs(w.gray[:-4] - w.gray[4:]).clip(0, 40) * (w.mask[:-4] & w.mask[4:])
    edge = delta.mean(1)
    lo, hi = round(w.h - 1.85 * w.pitch), round(w.h - 0.72 * w.pitch)
    distance = np.abs(np.arange(lo, hi) + 2 - (w.h - w.pitch)) / w.pitch
    ground = lo + int((edge[lo:hi] / (1 + distance**2)).argmax()) + 2
    if edge[ground - 2] < 8:
        ground = round(w.h - w.pitch)
    # Reserve one level for the podium. A foreshortened side view can
    # otherwise add an extra row compared with the front.
    n = min(w.levels - 1, round(ground / pitch))
    pitch = ground / n
    w.pitch = pitch
    # Paired colored piers adjacent to openings define projecting strips.
    # Width and position are measured; depth is a bounded prior.
    panels = [k for k, b in enumerate(strips) if b.kind == "Panel"]
    if len(panels) >= 2:
        for k in panels:
            bay = strips[k]
            neighbor = k - 1 if bay.left < w.w / 2 else k + 1
            if 0 <= neighbor < len(strips) and strips[neighbor].kind == "Window":
                span = bay.right - bay.left + strips[neighbor].right - strips[neighbor].left
                bay.depth = strips[neighbor].depth = _projection_depth(span * w.face.length / w.w)
    for k in range(1, len(strips) - 1):
        bay = strips[k]
        if (
            bay.kind == "Window"
            and strips[k - 1].kind == strips[k + 1].kind == "Panel"
            and bay.shade.mean() < 0.78 * base.mean()
        ):
            bay.kind = "Recess"
    for bay in strips:
        if bay.kind == "Balcony":
            bay.depth = _projection_depth((bay.right - bay.left) * w.face.length / w.w)
    colors = []
    for b in strips:
        shade = b.shade if b.kind == "Panel" else 0.45 * b.shade + 0.55 * base
        colors.append((b.left, b.right, shade, b.depth))
    w.surface(base, np.arange(1, n + 1) * pitch, colors)
    for b in strips:
        if not b.kind:
            continue
        span = b.right - b.left
        x = (b.left + b.right) / 2
        for y in (np.arange(n) + 0.5) * pitch:
            if b.kind == "Recess":
                w.box(x, y, span, 0.88 * pitch, b.shade, 0.055, "Balcony", False)
                w.box(x, y + 0.22 * pitch, span, 0.07 * pitch, base * 0.7, 0.16)
            elif b.kind != "Panel":
                balcony = b.kind == "Balcony"
                w.opening(
                    x,
                    y,
                    span * (0.96 if balcony else 0.86),
                    pitch * (0.91 if balcony else 0.59),
                    b.kind,
                    inferred=b.inferred,
                )
            w.box(x, y + 0.46 * pitch, span, 0.075 * pitch, base * 1.14, 0.13)
        if b.depth:
            # The shadowed ground storey lies behind the projecting piers.
            # Keep its infill inferred unless a door is independently located.
            w.box(x, (ground + w.h) / 2, span, w.h - ground, base * 0.42, 0.03)
            for column in (b.left + 0.06 * span, b.right - 0.06 * span):
                w.box(column, (ground + w.h) / 2, 0.1 * span, w.h - ground, base, 0.32)


def fit_repetition(building, face, levels, samples, stacks):
    best = None
    for sample in samples[:3]:
        w = Wall(building, face, levels, sample)
        candidate = propose(w)
        if candidate is None:
            continue
        strength, pitch, strips = candidate
        merit = strength * np.sqrt(sample[0])
        if best is None or merit > best[0]:
            best = merit, w, pitch, strips
    if best is None:
        return None
    _, w, pitch, strips = best
    paint(w, pitch, strips)
    stacks[face.index] = w.result()
    return w, None
