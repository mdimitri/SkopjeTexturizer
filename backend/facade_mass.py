"""Fit stepped apartment wings in a rectified image at 14 pixels per metre."""

import itertools

import cv2
import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import find_peaks

from .facade_finishes import terrace_color
from .facade_layouts import Wall, color
from .facade_wings import floating_panels, mass_profile, terrace_returns, wrap_terrace
from .models import RoofSpan


def signal(g, m, y):
    h, _l = g.shape
    ok = m & (np.arange(h)[:, None] > y + 22)
    dy = np.abs(g[4:] - g[:-4]) * (ok[4:] & ok[:-4])
    v = np.minimum(cv2.blur(dy, (9, 3)), 60).sum(0) / np.maximum(90, ok.sum(0))
    return cv2.GaussianBlur(v[None, :], (0, 0), 4)[0]


def skyline(g, m):
    h, l = g.shape
    raw = m.argmax(0)
    x = np.arange(l)
    above = g[np.maximum(0, raw - 6), x]
    below = g[np.minimum(h - 1, raw + 7), x]
    valid = (raw > 6) & (raw < h * 0.46) & (above > 135) & (above - below > 19)
    if valid.mean() < 0.48:
        return
    y = median_filter(np.interp(x, x[valid], raw[valid]), size=11)
    pts = cv2.approxPolyDP(np.column_stack([x, y]).astype("float32"), 6, False)[:, 0].astype(int)
    return y, pts, valid.mean()


def detect(g, m, y):
    v = signal(g, m, y)
    peaks = find_peaks(np.pad(v, (1, 1)), height=9, distance=22, prominence=3)[0] - 1
    spans = []
    for j, x in enumerate(peaks):
        lo = peaks[j - 1] if j else 0
        hi = peaks[j + 1] if j + 1 < len(peaks) else len(v) - 1
        t = max(8, 0.63 * v[x])
        a = b = x
        while a > lo and v[a - 1] > t and x - a < 41:
            a -= 1
        while b < hi and v[b + 1] > t and b - x < 41:
            b += 1
        if j:
            a = max(a, lo + np.argmin(v[lo:x]))
        if j + 1 < len(peaks):
            b = min(b, x + np.argmin(v[x:hi]))
        if b - a < 7:
            continue
        spans.append((a, b, round(v[x])))
    return spans


def narrow(w, spans, y):
    # Search for missed narrow verticals between stronger stacks.
    out = []
    for (_, left, _), (right, _, _) in itertools.pairwise(spans):
        if right - left < 28:
            continue
        proposals = []
        for x in range(left + 12, right - 11, 3):
            start = int(y[x]) + 16
            roi = w.gray[start:, x - 10 : x + 10]
            valid = w.mask[start:, x - 10 : x + 10].mean(1) > 0.72
            if valid.sum() < 72:
                continue
            center = roi[:, 6:14].mean(1)
            sides = np.minimum(roi[:, :4].mean(1), roi[:, -4:].mean(1))
            contrast = (sides - center).clip(0, 70) * valid
            peaks = find_peaks(contrast, height=18, distance=30, prominence=12)[0]
            if len(peaks) < 2:
                continue
            p, c = pitch_for(w, x - 6, x + 6)
            if c < 0.16 or not np.any(abs(np.diff(peaks) - p) < 8):
                continue
            proposals.append((c * contrast.sum(), x))
        if proposals:
            x = max(proposals)[1]
            out.append((x - 6, x + 6, 10))
    return out


SCALE = 14
EXTRA = 1.35


def roof_lines(pts, width, h):
    # Replace nearly vertical silhouette edges with a discontinuity between
    # neighboring eaves. Ignore small antennas and segmentation noise.
    lines = []
    for (a, y), (b, z) in itertools.pairwise(pts):
        if b - a < 23 or abs(z - y) > 0.55 * (b - a):
            continue
        slope = np.clip((z - y) / (b - a), -0.32, 0.32)
        if abs(slope) < 0.075:
            slope = 0.0
        lines.append((a, b, (y + z) / 2, slope))
    if len(lines) < 3:
        return []
    result = []
    start = 0
    for i, (a, b, mid, slope) in enumerate(lines):
        end = width if i == len(lines) - 1 else (b + lines[i + 1][0]) // 2

        # A projecting eave appears taller when back-projected onto the
        # OSM plane. Regularize the mid-height, preserving the local slope.
        center = h + 0.55 * (h * (EXTRA - 1) - mid)
        delta = min((b - a) * 0.5, (end - start) * 0.5) * slope
        limits = np.clip([center + delta, center - delta], 0.81 * h, 1.18 * h) / SCALE
        result.append((start, end, *limits))
        start = end
    return result


def propose(w):
    fit = skyline(w.gray, w.mask)
    if not fit:
        return
    y, pts, quality = fit
    roof = roof_lines(pts, w.w, round(w.h / EXTRA))
    if not roof:
        return
    # Test the observed discontinuity before regularizing the eave heights.
    jump = np.abs(y[14:] - y[:-14])
    if not len(jump) or jump.max() < 1.2 * SCALE or not any(abs(b - a) > 0.7 for _, _, a, b in roof):
        return
    spans = detect(w.gray, w.mask, y)
    if sum(b - a >= 30 and v >= 14 for a, b, v in spans) < 2:
        return
    # A blank or noisy skyline alone is insufficient to replace a fit.
    if sum(pitch_for(w, a, b)[1] > 0.22 for a, b, _ in spans) < 3:
        return
    return quality, y, roof, sorted(spans + narrow(w, spans, y))


def materials(w, y):
    pixels = w.rgb[w.mask]
    neutral = pixels[np.ptp(pixels, axis=1) < 32]
    base = np.percentile(neutral if len(neutral) > 100 else pixels, 91, axis=0)
    # Measure upper-storey cladding separately from window glass and sky.
    rows = np.arange(w.h)[:, None] - y
    upper = w.mask & (rows > 19) & (rows < 100)
    blue = (w.rgb[:, :, 2] - w.rgb[:, :, 0] > 21) & (w.gray < 150)
    dark = (w.gray < base.mean() * 0.68) & (np.ptp(w.rgb, axis=2) < 30)

    def fraction(mask):
        return cv2.blur((mask & upper).sum(0).astype("float32")[None, :], (31, 1))[0] / np.maximum(
            25, cv2.blur(upper.sum(0).astype("float32")[None, :], (31, 1))[0]
        )

    labels = np.where(fraction(blue) > 0.35, 2, np.where(fraction(dark) > 0.58, 1, 0))
    labels = median_filter(labels, size=29)
    palette = [base]
    for mask in (dark, blue):
        data = w.rgb[upper & mask]
        palette.append(np.median(data, axis=0) if len(data) else base)
    return base, labels, palette, upper


def pitch_for(w, a, b):
    # Signed vertical autocorrelation favors matching slab tops over
    # alternating lintels and sills. Constrain the lag in physical metres.
    g = w.gray[:, a:b]
    m = w.mask[:, a:b]
    dy = (g[4:] - g[:-4]).clip(-60, 60) * (m[4:] & m[:-4])
    d = cv2.blur(dy, (min(14, b - a), 3))
    scores = []
    for lag in range(34, 54):
        x, y = d[:-lag], d[lag:]
        scores.append(float((x * y).sum() / max(1, np.linalg.norm(x) * np.linalg.norm(y))))
    return 34 + np.argmax(scores), max(scores)


def paint(w, y, roof, spans):
    base, labels, palette, upper = materials(w, y)
    width = w.w
    pitch = w.pitch = w.h / EXTRA / w.levels
    stacks = []
    for a, b, value in spans:
        p, c = pitch_for(w, a, b)
        if c < 0.10 and value < 16:
            continue
        balcony = (
            b - a >= 30
            and (value >= 18 or (value >= 14 and c > 0.5))
            and (b - a >= 40 or value >= 22 or a == 0)
        )
        if stacks and balcony and stacks[-1][2] and a - stacks[-1][1] < 10 and b - stacks[-1][0] < 86:
            a = stacks.pop()[0]
        stacks.append((a, b, balcony, p if c > 0.22 else pitch))
    # A lower-contrast window beside a strong balcony edge can appear
    # as a shoulder without a distinct local maximum.
    energy = signal(w.gray, w.mask, y)
    extras = []
    for (_, left, _, _), (right, _, _, _) in itertools.pairwise(stacks):
        strong = np.flatnonzero(energy[left + 7 : right - 7] > 11) + left + 7
        if not len(strong):
            continue
        for group in np.split(strong, np.flatnonzero(np.diff(strong) > 1) + 1):
            if 17 <= len(group) <= 38:
                a, b = group[0], group[-1] + 1
                p, c = pitch_for(w, a, b)
                if c > 0.16:
                    extras.append((a, b, False, p))
    stacks = sorted(stacks + extras)
    cuts = {0, width}
    roof, stacks, depths = mass_profile(w, roof, stacks, labels)
    returns = terrace_returns(w, stacks, depths)
    hanging = floating_panels(w, labels, stacks, roof)
    # The eave was originally back-projected onto the footprint plane.
    # Remove the residual apparent rise of large forward projections.
    if hasattr(w.view, "params"):
        params = w.view.params
        distance = np.dot(np.array([params["x"], params["z"]]) - w.face.p0, w.face.normal)
        adjusted = []
        for lo, hi, left, right in roof:
            drop = min(0.1 * w.height, max(0, depths[lo] - 1.5) * 0.8 * w.height / max(distance, 1))
            adjusted.append((lo, hi, left - drop, right - drop))
        roof = adjusted
    for a, b, balcony, _ in stacks:
        if balcony:
            depths[a:b] = depths[(a + b) // 2] + np.clip(0.22 * (b - a) / SCALE, 0.45, 1.1)
            cuts.update((a, b))
        else:
            depths[a:b] = depths[(a + b) // 2]
            cuts.update((a, b))
    # Broad changes of cladding define a distinct upper volume.
    cuts.update(np.flatnonzero(np.diff(labels)) + 1)
    cuts.update(np.flatnonzero(np.diff(hanging)) + 1)
    cuts.update(a for a, _, _, _ in roof)
    cuts = sorted(cuts)
    strips = []
    w.face.roof_spans = []
    for a, b in itertools.pairwise(cuts):
        idx = labels[a]
        depth = depths[a]
        shade = palette[idx]
        strips.append((a, b, base, depth))
        lo, hi, left, right = next(line for line in roof if line[0] <= a < line[1])

        z0, z1 = np.interp([a, b], [lo, hi], [left, right])
        w.face.roof_spans.append(
            RoofSpan(
                u0=a / width,
                u1=b / width,
                left_m=z0,
                right_m=z1,
                canopy_m=(depths[lo:hi] + hanging[lo:hi]).max() + 0.62,
                overhang_m=hanging[a],
                soffit_m=round(((left + right) / 2) * SCALE / pitch - 2) * pitch / SCALE if hanging[a] else 0,
                offset_m=depth,
                color_rgb=color(shade),
                source_camera_id=w.view.id,
            )
        )
    w.height *= EXTRA
    w.surface(base, [], strips)
    w.face.floor_edges_v = np.linspace(0, 1, w.levels + 1).tolist()
    pieces = []
    deck = min(w.height / EXTRA, min(min(s.left_m, s.right_m) for s in w.face.roof_spans) - 0.4)
    # Use one horizontal cut across adjacent panels to close all returns.
    clad = upper & (labels > 0)
    bottom = np.percentile(np.nonzero(clad)[0], 95) if clad.any() else w.h * 0.44
    cap = float(np.clip((w.h - bottom) / SCALE / deck, 0.59, 0.98))
    for piece, section in zip(w.face.pieces, w.face.roof_spans):
        upper_color = color(base) if section.overhang_m else section.color_rgb
        pieces.extend(
            [
                piece.model_copy(update={"v1": cap}),
                piece.model_copy(update={"v0": cap, "color_rgb": upper_color}),
            ]
        )
    w.face.pieces = pieces
    for a, b, balcony, local_pitch in stacks:
        x = (a + b) / 2
        roof_height = min(
            min(s.left_m, s.right_m) for s in w.face.roof_spans if s.u1 > a / width and s.u0 < b / width
        )
        # Leave clearance below the lowest corner of the sloping canopy.
        n = max(1, int((roof_height - 0.42) * SCALE / pitch + (0.10 if balcony else 0.23)))
        p = pitch
        ochre = terrace_color(w, a, b) if balcony else None
        rail = base * 0.88 if ochre is None else ochre
        for i in range(n - 1):
            cy = w.h - (n - i - 0.53) * p
            # Sample through the apparent pitch of the projecting bay, then
            # snap geometry to the shared floor grid.
            photo_y = y[int(x)] + (i + 0.65) * local_pitch
            inferred = photo_y > w.h - 0.5 * p
            if inferred:
                photo_y = cy
            first = len(w.details)
            span = (b - a) * 0.91
            w.opening(
                x,
                photo_y,
                span if balcony else min(span, 2.1 * SCALE),
                (0.76 if balcony else 0.52) * p,
                inferred=inferred,
            )
            if balcony:
                # Exposed concrete reveals on either side of the opening.
                for sign in (-1, 1):
                    w.box(x + sign * 0.47 * (b - a), photo_y, 0.055 * (b - a), 0.86 * p, base * 0.97, 0.26)
            for detail in w.details[first:]:
                detail.v += (photo_y - cy) / w.h
            if not balcony:
                continue
            # Independent projecting slab, solid parapet and side returns.
            shade = palette[labels[int(x)]] if ochre is None and i < 3 and labels[int(x)] else rail
            slab = base * 0.86 if ochre is None else ochre * 0.88
            w.box(x, cy + 0.36 * p, b - a, 0.095 * p, slab, 1.05)
            w.box(x, cy + 0.22 * p, b - a, 0.21 * p, shade, 0.13, "Balcony")
            w.details[-1].surface_offset_m += 0.92
            for sign in (-1, 1):
                if a in returns and sign == returns[a][1]:
                    continue
                w.box(x + sign * 0.47 * (b - a), cy + 0.22 * p, 0.06 * (b - a), 0.22 * p, shade, 1.0)
            w.box(x, cy + 0.08 * p, b - a, 0.035 * p, shade * 0.75, 0.08)
            w.details[-1].surface_offset_m += 0.95
            if a in returns:
                wrap_terrace(w, a, b, returns[a], cy, p, shade, base, slab)
    for e in w.details:
        e.v *= EXTRA
        if hanging[min(width - 1, int(e.u * width))]:
            section = next(s for s in w.face.roof_spans if s.u0 <= e.u < s.u1)
            if e.v * w.height / EXTRA >= section.soffit_m:
                e.surface_offset_m += section.overhang_m


def fit_wings(building, face, levels, samples, stacks):
    best = None
    for score, view, img, mask in samples:
        wall = Wall(building, face, levels, (score, view, img, mask))
        fit = propose(wall)
        if fit:
            # Prefer repeated, spatially distributed stacks over a close crop
            # dominated by one wing. Saturate support at one bay per 3 m.
            spans = fit[-1]
            supported = [(a, b) for a, b, _ in spans if pitch_for(wall, a, b)[1] > .22]
            extent = (supported[-1][1] - supported[0][0]) / wall.w
            density = min(1., len(supported) * 3 / face.length)
            merit = fit[0] * np.sqrt(wall.mask.mean()) * score**.08 * extent * density
            if best is None or merit > best[0]:
                best = merit, wall, fit
    if not best:
        return
    _, w, (_, y, roof, spans) = best
    paint(w, y, roof, spans)
    stacks[face.index] = w.result()
    return w, None
