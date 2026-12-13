"""Sample exposed concrete edges separately from shadowed glazing and wall paint."""

import cv2
import numpy as np

from .facade_layouts import color
from .geometry import project_points


def warm_runs(rgb, valid):
    """Keep contiguous horizontal color evidence, rejecting isolated flecks."""
    red, green, blue = cv2.split(rgb.astype(np.float32))
    warm = valid & (red - blue > 22) & (green - blue > 10) & (red >= green) & (green > 48)
    return valid & (cv2.morphologyEx(warm.astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 5), np.uint8)) > 0)


def match_edges(w, views, points):
    # Nearby views may see the thin leading edge in sunlight while the
    # selected geometry view sees only its gray underside.
    candidates = []
    for view, angle in views:
        uv, depth = project_points(points.reshape(-1, 3), view.params)
        x, y = uv.T.astype(np.float32).reshape(2, *points.shape[:2])
        mask = (cv2.remap(view.support, x, y, cv2.INTER_LINEAR) > 1) & (depth.reshape(x.shape) > 1)
        mask &= (
            np.hypot(points[:, :, 0] - view.params["x"], points[:, :, 2] - view.params["z"])
            <= view.max_distance
        )
        top = mask.argmax(0)
        rgb = cv2.remap(view.rgb, x, y, cv2.INTER_LINEAR)
        sky = rgb[np.maximum(0, top - 6), np.arange(w.w)].mean(1) > 135
        distance = np.arange(len(mask))[:, None] - top
        eligible = sky & (top > 6) & (top < 0.46 * w.h)
        expected = w.mask.argmax(0)
        eligible &= (expected < 7) | (abs(top - expected) < 0.15 * w.h)
        edge = mask & eligible & (distance >= 0) & (distance < 14)
        warm = warm_runs(rgb, edge)
        if warm.sum() < 40:
            continue
        candidates.append((angle, rgb, warm))
    for span in w.face.roof_spans:
        x = round(w.w * (span.u0 + span.u1) / 2)
        cols = slice(max(0, x - 18), min(w.w, x + 18))
        votes = []
        for angle, rgb, warm in candidates:
            local = warm[:, cols]
            if local.sum() >= 24 and local.any(0).sum() >= 10:
                votes.append((angle * np.sqrt(local.sum()), np.percentile(rgb[:, cols][local], 85, axis=0)))
        if votes:
            span.fascia_rgb = color(max(votes, key=lambda v: v[0])[1])


def terrace_color(w, a, b):
    # Require warm bands at multiple heights. Do not mix the glass and concrete into one median.
    rgb = w.rgb[:, a:b]
    warm = warm_runs(rgb, w.mask[:, a:b])
    rows = np.flatnonzero(warm.mean(1) > 0.24)
    if not len(rows):
        return
    if rows[-1] - rows[0] < 0.65 * w.pitch or len(rows) < 4:
        return
    return np.percentile(rgb[rows][warm[rows]], 80, axis=0)
