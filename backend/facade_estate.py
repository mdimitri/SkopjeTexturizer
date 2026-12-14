"""Recover untagged mid-rise apartment rows from masked roof and masonry evidence."""

from dataclasses import dataclass
from types import SimpleNamespace

import cv2
import numpy as np

from .facade_layouts import Wall

SCALE = 16
SEARCH_HEIGHT = 24


@dataclass
class Survey:
    height: float
    rows: int
    brick: np.ndarray
    concrete: np.ndarray
    camera: str
    repeat: float


def eligible(b):
    return (
        not b.levels
        and not b.tags.get("height")
        and b.tags.get("building") in {"apartments", "residential"}
        and 4 <= len(b.facades) <= 12
        and 9 <= b.height <= SEARCH_HEIGHT
        and 20 <= max(f.length for f in b.facades) <= 110
    )


def period(rgb, mask):
    g = rgb.mean(2)
    edge = (g[3:] - g[:-3]).clip(-65, 65)
    valid = mask[3:] & mask[:-3]
    scores = [(0.0, 0)]
    for k in range(round(2.45 * SCALE), round(4.2 * SCALE)):
        shared = valid[:-k] & valid[k:]
        if shared.sum() < 600:
            continue
        a, b = edge[:-k][shared], edge[k:][shared]
        scores.append((float((a * b).sum() / max(1, np.sqrt((a * a).sum() * (b * b).sum()))), k / SCALE))
    return max(scores)


def survey(samples):
    candidates = []
    for score, view, rgb, weights in samples:
        mask = weights > 0
        top = mask.argmax(0)
        sky = rgb[np.maximum(0, top - 6), np.arange(len(top))].mean(1) > 135
        good = sky & (top > 10) & (top < 0.45 * len(mask))
        if good.sum() < 1.25 * SCALE:
            continue
        h = SEARCH_HEIGHT - np.median(top[good]) / SCALE
        if not 14 < h < 22:
            continue
        red, green, blue = cv2.split(rgb.astype(np.float32))
        # A low billboard or shelter can occupy most of the nominal footprint.
        # Require warm masonry above the default roof height and neutral trim.
        upper = mask & (np.arange(len(mask))[:, None] < len(mask) / 2)
        brick = upper & (red - green > 24) & (green - blue < 28) & (red - blue > 32) & (red > 65)
        pale = upper & (np.ptp(rgb, axis=2) < 30) & (green > 95)
        if brick.sum() < 0.7 * SCALE**2 or pale.sum() < 0.3 * SCALE**2:
            continue
        corr, pitch = period(rgb, mask)
        n = round(h / pitch - 0.55) if corr > 0.17 else round((h - 1.6) / 3.12)
        if not 4 <= n <= 7 or not 2.6 < (h - 1.6) / n < 3.65:
            continue
        paint = np.percentile(rgb[brick], 67, axis=0)
        trim = np.percentile(rgb[pale], 60, axis=0)
        candidates.append(
            (
                good.sum() * np.sqrt(brick.sum()) * max(corr, 0.06) * max(score, 1) ** 0.15,
                Survey(float(h), n, paint, trim, view.id, corr),
            )
        )
    return max(candidates, key=lambda x: x[0])[1] if candidates else None


def neighborhood(target, scene, analyze):
    if not eligible(target) or not scene:
        return
    local = analyze(target)
    if not local:
        return
    # Sparse tree gaps can borrow a storey count only from nearby, similarly
    # oriented blocks with independent roof evidence and a matching height.
    matches = []
    for b in scene:
        if (
            b.id == target.id
            or not eligible(b)
            or np.linalg.norm(np.subtract(b.centroid_local, target.centroid_local)) > 140
        ):
            continue
        if max(abs(np.dot(target.facades[0].normal, f.normal)) for f in b.facades) < 0.98:
            continue
        other = analyze(b)
        if other and abs(local.height - other.height) < 2.6:
            matches.append(other)
    if not matches or max(s.repeat for s in [local, *matches]) < 0.17:
        return
    family = [local, *matches]
    rows = round(float(np.median([s.rows for s in family])))
    if abs(local.rows - rows) > 1:
        return
    height = 0.55 * local.height + 0.45 * np.median([s.height for s in family])
    brick = np.median([s.brick for s in family], axis=0)
    # Compensate for deep shade without baking the shadows into solid paint.
    brick = brick * np.clip(176 / max(brick[0], 1), 0.85, 2.4)
    concrete = np.percentile([s.concrete for s in family], 70, axis=0).clip(162, 218)
    # Retain local tint where direct lighting supports a reliable sample.
    if local.brick[0] > 130:
        brick = 0.64 * brick + 0.36 * local.brick

    return Survey(float(height), rows, brick, concrete, local.camera, local.repeat)


def terrace(w, x, cy, size, p, concrete, open_rail):
    w.opening(x, cy, size * 0.89, p * 0.76)
    offset = w.details[-1].surface_offset_m
    w.box(x, cy + 0.39 * p, size, 0.07 * p, concrete, 0.91)
    shade = concrete * 0.58 if open_rail else concrete
    w.box(x, cy + 0.22 * p, size, 0.28 * p, shade, 0.10, "Balcony")
    w.details[-1].surface_offset_m = offset + 0.79
    for sign in (-1, 1):
        w.box(x + sign * (size / 2 - 1), cy + 0.22 * p, 2, 0.29 * p, shade, 0.86)
    for k in (-0.25, 0, 0.25):
        w.box(x + k * size, cy + 0.22 * p, 1.4, 0.28 * p, concrete * 0.82, 0.06)
        w.details[-1].surface_offset_m = offset + 0.89
    w.box(x, cy + 0.07 * p, size, 0.036 * p, concrete * 1.07, 0.13)
    w.details[-1].surface_offset_m = offset + 0.79


def register_columns(w, count):
    """Align the stair and two light balcony strips to vertical material boundaries.

    Fold repeated apartments into a single signal so a hidden section cannot
    drift independently. Allow the stair core to sit off center.
    """
    r, g, b = cv2.split(w.rgb)
    valid = w.mask & (np.arange(w.h)[:, None] < 0.88 * w.h)
    light = valid & (np.ptp(w.rgb, axis=2) < 30) & (g > 110)
    red = valid & (r - g > 20) & (r - b > 30)
    if light.sum() < SCALE**2 or red.sum() < SCALE**2:
        return 0.5, 0.245
    signal = (light.sum(0) - 1.5 * red.sum(0)) / w.h
    phase = np.arange(w.w) * count / w.w % 1
    best = (0, 0.5, 0.245)
    for center in np.linspace(0.4, 0.6, 21):
        for spacing in np.linspace(0.20, 0.29, 10):
            dist = abs(phase - center)
            strip = (dist < 0.046) | (abs(dist - spacing) < 0.053)
            score = (
                signal[strip].sum() / max(strip.sum(), 1)
                - 0.6 * abs(center - 0.5)
                - 0.4 * abs(spacing - 0.245)
            )
            best = max(best, (score, float(center), float(spacing)))
    return best[1:]


def panels(w, plan, compact, irregular):
    brick, trim = plan.brick, plan.concrete
    base = 0.092
    p = w.h * (1 - base) / plan.rows
    w.pitch = p
    # One stairwell serves two mirrored flats. Fit whole modules between
    # physical corners rather than cutting an apartment at a wall end.
    count = max(1, round(w.face.length / (7.65 * w.height / (plan.rows + 0.55))))
    length = w.w / count
    end = w.face.length < 16.5
    center, spacing = register_columns(w, count)

    def warp(t):
        return float(
            np.interp(t, [0, 0.255, 0.5, 0.745, 1], [0, center - spacing, center, center + spacing, 1])
        )

    strips = []
    openings = []
    balconies = []
    for j in range(count):

        def strip(a, b, c, d, j=j):
            if not end:
                a, b = warp(a), warp(b)
            strips.append(((j + a) * length, (j + b) * length, c, d))

        if end:
            strip(0, 0.19, brick, 0)
            strip(0.19, 0.36, trim, 0.24)
            strip(0.36, 0.64, brick, -0.38)
            strip(0.64, 0.81, trim, 0.24)
            strip(0.81, 1, brick, 0)
            if compact:
                # Compact 1-module blocks (e.g. Jane Sandanski 14) carry outer corner terraces
                # in addition to the central terrace bay.
                balconies.extend([((j + 0.14) * length, length * 0.24), ((j + 0.86) * length, length * 0.24)])
                balconies.append(((j + 0.5) * length, length * 0.24))
            else:
                openings.extend([((j + t) * length, length * 0.11) for t in (0.1, 0.9)])
                balconies.append(((j + 0.5) * length, length * 0.26))
            continue
        pier = 0.065 if compact or irregular else 0.045
        strip(0, 0.20, brick, 0)
        strip(0.20, 0.31, trim, -0.34)
        strip(0.31, 0.5 - pier, brick, 0.35)
        strip(0.5 - pier, 0.5 + pier, trim, -0.54)
        strip(0.5 + pier, 0.69, brick, 0.35)
        strip(0.69, 0.80, trim, -0.34)
        strip(0.80, 1, brick, 0)
        if compact and count == 1:
            # Compact single-module blocks feature outer corner terraces as well as inner terraces.
            for t, size in ((0.145, 0.067), (0.38, 0.095)):
                for v in (t, 1 - t):
                    span = warp(v + size / 2) - warp(v - size / 2)
                    openings.append(((j + warp(v)) * length, min(span * length, 0.82 * p)))
            for t in (0.055, 0.945):
                balconies.append(((j + warp(t)) * length, max(0.095 * length, (warp(min(1.0, t + 0.05)) - warp(max(0.0, t - 0.05))) * length)))
        else:
            for t, size in ((0.046, 0.048), (0.145, 0.067), (0.38, 0.095)):
                for v in (t, 1 - t):
                    span = warp(v + size / 2) - warp(v - size / 2)
                    openings.append(((j + warp(v)) * length, min(span * length, 0.82 * p)))
        for t in (0.255, 0.745):
            balconies.append(((j + warp(t)) * length, (warp(t + 0.054) - warp(t - 0.054)) * length))
    w.surface(brick, [], strips)
    w.face.floor_edges_v = [0.0, *np.linspace(base, 1, plan.rows + 1)]
    w.face.pieces = [
        part
        for piece in w.face.pieces
        for part in (
            piece.model_copy(update={"v1": base, "color_rgb": (trim * 0.54).astype(int).tolist()}),
            piece.model_copy(update={"v0": base}),
        )
    ]
    # Do not let brick piers, green foliage or yellow advertising supply glazing.
    r, g, b = cv2.split(w.rgb)
    w.mask &= (r - b < 32) & (g - r < 19) & (g - b < 32)
    for i in range(plan.rows):
        cy = (i + 0.49) * p
        for x, size in openings:
            w.opening(x, cy - 0.05 * p, size, p * 0.56, panes=2 if size > 0.46 * p else 1)
            w.box(x, cy + 0.237 * p, size * 1.06, 0.034 * p, trim, 0.13)
        for x, size in balconies:
            terrace(w, x, cy, size, p, trim, compact)
        for a, b, _, depth in strips:
            if depth >= 0 and not compact:
                w.box((a + b) / 2, (i + 0.946) * p, b - a, 0.075 * p, trim, 0.18)
        if not end:
            for j in range(count):
                x = (j + center) * length
                if irregular:
                    for side in (-1, 1):
                        w.box(x + side * length * 0.047, cy + 0.01 * p, length * 0.024, p, trim * 0.32, 0.12)
                else:
                    w.opening(x, cy + 0.1 * p, length * 0.042, p * 0.53)

    if not end:
        for j in range(count):
            w.opening(
                (j + center) * length, w.h - 0.057 * w.h, 0.075 * length, 0.114 * w.h, "Door", inferred=True
            )
    for x, size in openings[::2]:
        w.box(x, w.h - 0.057 * w.h, size * 0.65, 0.032 * w.h, trim * 0.32, 0.08)
    for a, b, _, _ in strips:
        w.box((a + b) / 2, 0.048 * p, b - a, 0.096 * p, brick * 0.78 if compact else trim * 0.84, 0.44)


def fit_estate(building, plan, samples, stacks):
    layouts = []
    compact = max(f.length for f in building.facades) < 2 * building.height
    for face in building.facades:
        shape = round(building.height * SCALE), round(face.length * SCALE)
        views = samples(face, shape)
        # A silhouette can supply the height while another camera has the
        # better full-height view for glazing and stair alignment.
        sample = next((v for v in views if v[1].id == plan.camera and (v[3] > 0).mean() > 0.1), None)
        if sample is None:
            sample = max(views, key=lambda v: np.count_nonzero(v[3][: shape[0] // 2]), default=None)
        if sample is None or (sample[3][: shape[0] // 2] > 0).sum() < 0.5 * SCALE**2:
            sample = (0, SimpleNamespace(id=plan.camera), np.zeros((*shape, 3), np.uint8), np.zeros(shape))
        w = Wall(building, face, plan.rows, sample)
        w.mask &= np.ptp(w.rgb, axis=2) < 115
        panels(w, plan, compact, len(building.facades) > 4)
        stacks[face.index] = w.result()
        layouts.append((w, None))
    return layouts
