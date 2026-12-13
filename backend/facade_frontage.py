"""Register complementary partial views and detect aligned openings on short walls."""

import itertools

import cv2
import numpy as np

from .facade_layouts import Wall


def features(rgb, mask):
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return cv2.SIFT_create(1500, contrastThreshold=0.015).detectAndCompute(g, mask.astype(np.uint8))


def register(target, source):
    a, da = target
    b, db = source
    if da is None or db is None or len(da) < 2:
        return
    matches = [m for m, n in cv2.BFMatcher().knnMatch(db, da, k=2) if m.distance < 0.78 * n.distance]
    if len(matches) < 5:
        return
    xy = np.float32([b[m.queryIdx].pt for m in matches])
    uv = np.float32([a[m.trainIdx].pt for m in matches])
    mat, inliers = cv2.estimateAffinePartial2D(xy, uv, ransacReprojThreshold=3)
    if (
        mat is None
        or inliers.sum() < max(6, 0.25 * len(matches))
        or abs(mat[1, 0]) > 0.08
        or not 0.78 < mat[0, 0] < 1.25
    ):
        return
    if np.ptp(xy[inliers.ravel() > 0, 0]) < 35:
        return
    return mat


def fuse(samples):
    _, view, rgb, weights = samples[0]
    h, w = weights.shape
    support = weights.copy()
    fused = rgb.copy()
    anchor = features(rgb, weights > 0)
    sources = [view]
    for _, other, image, confidence in samples[1:4]:
        mat = register(anchor, features(image, confidence > 0))
        if mat is None:
            continue
        aligned = cv2.warpAffine(image, mat, (w, h))
        weight = cv2.warpAffine(confidence, mat, (w, h), flags=cv2.INTER_NEAREST)
        better = weight > support * 1.25
        fused[better] = aligned[better]
        support[better] = weight[better]
        sources.append(other)
    return fused, support, sources


def lines(rgb, mask, p):
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (3, 3), 0.65)
    a = np.abs(g[2:] - g[:-2]).clip(0, 55) * (mask[2:] & mask[:-2])
    h = len(g)
    dy = np.pad(a, ((1, 1), (0, 0)))
    edge = cv2.dilate(dy, np.ones((3, 1), np.uint8))
    # Search for aligned lintel and sill edges.
    response = cv2.blur(edge, (round(p * 0.45), 1))
    candidates = []
    for gap in range(round(p * 0.32), round(p * 0.65)):
        paired = np.minimum(response[:-gap], response[gap:])
        scores = (paired - 19).clip(0).sum(axis=1)
        y = scores[: round(h - 1.74 * p)].argmax()
        candidates.append((scores[y], int(y), gap, paired[y]))
    return max(candidates, key=lambda r: r[0])


def frontage(building, face, levels, samples, stacks):
    if len(samples) < 2:
        return
    rgb, weights, sources = fuse(samples)
    if len(sources) < 2:
        return
    w = Wall(building, face, levels, (0, sources[0], rgb, weights))
    p = w.h * 3.4 / building.height
    if p < 18 or w.h < 2.8 * p or w.mask.mean() < 0.3:
        return
    strength, top, height, response = lines(rgb, w.mask, p)
    peaks = np.flatnonzero(np.diff(np.r_[False, response > 17, False])).reshape(-1, 2)
    spans = [(a, b) for a, b in peaks if b - a > 0.36 * p]
    if len(spans) < 3 or strength < 2 * w.w:
        return
    # Find the broad horizontal break between shopfront and residences.
    dy = np.abs(w.gray[3:] - w.gray[:-3]).clip(0, 50) * (w.mask[3:] & w.mask[:-3])
    start = top + height + round(0.24 * p)
    end = w.h - round(0.68 * p)
    if end <= start:
        return
    edge = dy.mean(1)
    ground = start + int(edge[start:end].argmax()) + 2
    if edge[ground - 2] < 8:
        return
    pitch = ground - top + 0.08 * p
    n = round(ground / pitch)
    if not 0.72 * p < pitch < 1.38 * p or n < 2:
        return
    base = np.percentile(rgb[w.mask], 72, axis=0)
    # Detect colored railing runs independently of window width.
    roi = np.s_[top + height : ground, :]
    panel = w.rgb[roi]
    red, green, blue = cv2.split(panel)
    chroma = (red - blue > 0.32 * red) & (red - green > 0.09 * red) & w.mask[roi]
    runs = cv2.morphologyEx(
        (chroma.mean(0) > 0.36).astype(np.uint8)[None, :],
        cv2.MORPH_CLOSE,
        np.ones((1, round(0.25 * p)), np.uint8),
    )[0]
    rails = [
        (a, b)
        for a, b in np.flatnonzero(np.diff(np.r_[False, runs > 0, False])).reshape(-1, 2)
        if b - a > 0.85 * p and any(a <= (l + r) / 2 <= b for l, r in spans)
    ]
    strips = []
    last = 0
    for a, b in rails:
        if a > last:
            strips.append((last, a, base, 0))
        color = np.median(panel[:, a:b][chroma[:, a:b]], axis=0)
        strips.append((a, b, color, min(1.05, 0.18 * (b - a) * face.length / w.w)))
        last = b
    if last < w.w:
        strips.append((last, w.w, base, 0))
    w.surface(base, [ground - i * pitch for i in range(n)], strips)
    for k in range(n):
        y = top + height / 2 - k * pitch
        for a, b in spans:
            count = max(1, round((b - a) / p))
            width = (b - a) / count
            for i in range(count):
                x = a + (i + 0.5) * width
                w.opening(x, y, width * 0.91, height)
        for a, b, shade, depth in strips:
            if not depth:
                continue
            center = (a + b) / 2
            w.box(center, y + 0.44 * pitch, b - a, 0.3 * pitch, shade * 1.14, 0.22)
            w.box(center, y + 0.26 * pitch, b - a, 0.04 * pitch, base * 0.42, 0.29)
    # Recover the irregular spacing of shop piers from upright edges.
    dx = np.abs(w.gray[ground:, 3:] - w.gray[ground:, :-3])
    score = (dx.clip(0, 55) * w.mask[ground:, 3:] * w.mask[ground:, :-3]).mean(0)
    cuts = [0, w.w]
    for x in np.argsort(-score):
        if score[x] < 13:
            break
        if min(abs(x + 1 - c) for c in cuts) > 0.45 * p:
            cuts.append(int(x + 1))
    cuts.sort()
    last_door = -w.w
    for a, b in itertools.pairwise(cuts):
        if b - a > 2 * p or w.mask[ground:, a:b].mean() < 0.3:
            continue
        door = b - a < 0.66 * p and a - last_door > 1.7 * p
        if door:
            last_door = a
        bottom = w.h if door else w.h - 0.21 * p
        w.opening(
            (a + b) / 2,
            (bottom + ground) / 2,
            0.89 * (b - a),
            bottom - ground,
            "Door" if door else "Window",
            inferred=door,
        )
    for e in w.details:
        e.source_camera_ids = [v.id for v in sources]
    stacks[face.index] = w.result()
    return w, None
