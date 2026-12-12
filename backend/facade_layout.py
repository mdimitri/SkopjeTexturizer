"""Local Manhattan constraints on rectified walls. Coordinates are metric, not screen pixels."""

from dataclasses import dataclass

import cv2
import numpy as np
from shapely.geometry import Polygon


def detect_levels(rgb, weight, height, prior):
    """Vote for a storey period using signed horizontal edges at matching x.

    Require agreement in separate strips and at two successive translations.
    Neither foreground silhouettes nor unobserved (zero weight) edges can vote.
    """
    rows, cols = weight.shape
    if prior < 3 or cols < 12:
        return prior
    gray = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2GRAY)
    edge = np.clip(np.diff(gray, axis=0), -60, 60)
    valid = np.minimum(weight[:-1], weight[1:]) > .18
    scores = {}
    for count in range(max(3, round(height / 4.4), prior - 3),
                       min(32, rows // 6, int(height / 2.3), prior + 3) + 1):
        lag = round(rows / count)
        shared = valid[:-2*lag] & valid[lag:-lag] & valid[2*lag:]
        a, b, c = [shared * arr for arr in (edge[:-2*lag], edge[lag:-lag], edge[2*lag:])]
        votes = []
        for strip in np.array_split(np.arange(cols), 6):
            if shared[:, strip].sum() < max(12, .35 * lag * len(strip)):
                continue
            x, y, z = (arr[:, strip] for arr in (a, b, c))
            norms = [np.linalg.norm(arr) for arr in (x, y, z)]
            if min(norms) < 12 * np.sqrt(len(strip)):
                continue
            votes.append(min((x*y).sum()/norms[0], (y*z).sum()/norms[2]) / norms[1])
        if len(votes) >= 3:
            scores[count] = float(np.median(votes)) - .035 * abs(count - prior)
    if not scores:
        return prior
    best = max(scores, key=scores.get)
    second = max((s for n, s in scores.items() if n != best), default=0)
    return best if scores[best] > max(.38, second + .10) else prior


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float
    kind: str
    plane: float | None
    floor: int | None


def aligned_centers(boxes):
    """Use bounded groups, avoiding transitive chains between adjacent bays."""
    targets = [[b.x, b.y] for b in boxes]
    for axis in (0, 1):
        def coordinate(b):
            return b.x if axis == 0 else b.y

        remaining = sorted(range(len(boxes)), key=lambda i: coordinate(boxes[i]))
        while remaining:
            i = remaining.pop(0)
            a = boxes[i]
            group = [i]
            for j in remaining:
                b = boxes[j]
                delta = coordinate(b) - coordinate(a)
                if delta > (.44 if axis == 0 else .24):
                    break
                if a.kind != b.kind or not (.68 <= b.h/a.h <= 1.47):
                    continue
                if axis == 0:
                    if (a.plane != b.plane or not .72 <= b.w/a.w <= 1.39
                            or delta > max(.12, .38 * min(a.w, b.w))
                            or any(abs(boxes[k].y-b.y) < 1.75 or
                                   (b.floor is not None and boxes[k].floor == b.floor) for k in group)):
                        continue
                elif (a.floor != b.floor or delta > .22 * min(a.h, b.h)
                      or any(abs(boxes[k].x-b.x) < .5*(boxes[k].w+b.w) for k in group)):
                    continue
                group.append(j)
            if len(group) < 2:
                continue
            values = [coordinate(boxes[k]) for k in group]
            center = float(np.median(values))
            limit = .22 if axis == 0 else .14
            if len(group) == 2:
                limit = min(limit, .11)
            elif values[-1] - values[0] <= 2*limit:
                # Project the robust estimate into the feasible interval so
                # that both ends of a slightly leaning stack can participate.
                center = min(max(center, values[-1]-limit), values[0]+limit)
            for k in group:
                if abs(center - coordinate(boxes[k])) <= limit + 1e-8:
                    targets[k][axis] = center
                    if k != i:
                        remaining.remove(k)
    return targets


def align_details(floors, shape, width, height, cuts=()):
    """Keep subpixel centers after raster fitting. Never merge across a wall break."""
    rows, cols = shape
    sx, sy = width / cols, height / rows
    items, boxes = [], []
    for index, floor in enumerate(floors):
        for r in floor.details:
            if any(r.x < cut < r.x+r.width for cut in cuts):
                continue
            items.append((floor, r))
            kind = "wide" if r.width*sx >= 2 and r.width*sx >= 1.6*r.height*sy else "detail"
            boxes.append(Box((r.x+r.width/2)*sx, (floor.top+r.y+r.height/2)*sy,
                             r.width*sx, r.height*sy, kind, sum(r.x >= c for c in cuts), index))
    for (floor, r), (x, y) in zip(items, aligned_centers(boxes)):
        left, top = round(x/sx-r.width/2, 8), round(y/sy-r.height/2-floor.top, 8)
        if left == r.x and top == r.y:
            continue
        if left < 0 or left+r.width > cols or top < 0 or top+r.height > floor.bottom-floor.top:
            continue
        if any(min(left, r.x) < c < max(left, r.x)+r.width for c in cuts):
            continue
        if any(p is not r and left < p.x+p.width and p.x < left+r.width
               and top < p.y+p.height and p.y < top+r.height for p in floor.details):
            continue

        r.x, r.y = left, top


def _level_band(element, scale):
    """Level long runs independently on a folded strip, retaining its returns."""
    p = np.asarray(element.outline_uv) * scale
    result = p.copy()
    for i, (dx, dy) in enumerate(np.roll(p, -1, axis=0) - p):
        j = (i+1) % len(p)
        if abs(dx) >= 1 and abs(dy) <= min(.42, .16*abs(dx)):
            result[[i, j], 1] = (p[i, 1]+p[j, 1])/2
    shape = Polygon(result)
    if shape.is_valid and .9 <= shape.area / max(Polygon(p).area, .001) <= 1.1:
        element.outline_uv = (result / scale).tolist()
        element.v = (result[:, 1].min()+result[:, 1].max()) / (2*scale[1])
        element.height = np.ptp(result[:, 1])


def _rectangle(element, scale):
    """Average opposite edge coordinates. Keep bent bands and clipped corners."""
    points = np.asarray(element.outline_uv) * scale
    if len(points) > 4 and element.category in ("Window", "Air-conditioning unit", "Balcony"):
        # Corner ownership produces staircase contours. Limit expansion to the
        # observed bounds and preserve area, leaving strongly clipped shapes alone.
        poly = Polygon(points)
        fraction = poly.area / max(poly.envelope.area, .001)
        if fraction >= .74:
            w, h = np.ptp(points, axis=0) * np.sqrt(fraction)
            x, y = poly.envelope.centroid.coords[0]
            return Box(x, y, w, h, element.category, element.surface_offset_m, None)
    if len(points) != 4 or element.category == "Storefront canopy":
        return None
    edges = np.roll(points, -1, axis=0) - points
    # A short end cap can be oblique even when the long edges agree.
    i, axis = np.unravel_index(abs(edges).argmax(), edges.shape)
    major = (np.arange(4) + i + axis) % 2
    run = abs(edges[np.arange(4), major])
    drift = abs(edges[np.arange(4), 1-major])
    if np.any(drift > np.maximum(.15, .29 * run)) and (
            drift.max() > .42 or (drift > .29*run).sum() > 2):
        return None
    center = points.mean(axis=0)
    w = abs(edges[major == 0, 0]).mean()
    h = abs(edges[major == 1, 1]).mean()
    if min(w, h) < .04 or Polygon(points).area < .82*w*h:
        return None
    if element.family == "trim" and (w < 3*h or np.ptp(points[:, 1]) > h + .42):
        return None
    return Box(*center, w, h, element.category, element.surface_offset_m, None)


def align_observations(elements, face, height):
    """Regularize measured openings before any inferred copies are generated."""
    scale = np.array([face.length, height])
    items, boxes = [], []
    for e in elements:
        if e.facade_index != face.index or e.source != "fitted" or not e.source_observation_id:
            continue
        box = _rectangle(e, scale)
        if box is None:
            if e.family == "trim" and len(e.outline_uv) >= 4:
                _level_band(e, scale)
            continue
        # A reviewed opening may straddle a provisional floor boundary. Its
        # measured separation is stronger evidence than a guessed floor ID.
        items.append(e)
        boxes.append(box)
    targets = aligned_centers(boxes)
    for i, b in enumerate(boxes):
        if b.kind == "Roller shutter":
            # Keep partially lowered shutters attached to their own window.
            parents = [k for k, p in enumerate(boxes) if p.kind == "Window"
                       and abs(p.x-b.x) < .2*p.w and abs(p.y-b.y) <= .6*p.h
                       and .65 < b.w/p.w < 1.35]
            if len(parents) == 1:
                k = parents[0]
                targets[i] = [targets[k][0], b.y + targets[k][1] - boxes[k].y]
    for e, b, (x, y) in zip(items, boxes, targets):
        if e.family == "trim":
            x = b.x
        if x-b.w/2 < 0 or x+b.w/2 > face.length:
            x = b.x
        if y-b.h/2 < 0 or y+b.h/2 > height:
            y = b.y
        for section in face.relief_sections:
            if any(min(x,b.x) < edge*face.length < max(x,b.x) for edge in (section.u0, section.u1)):
                x = b.x
            if any(min(y,b.y) < edge*height < max(y,b.y) for edge in (section.v0, section.v1)):
                y = b.y
        e.u, e.v = x/face.length, y/height
        e.width, e.height = b.w, b.h
        e.outline_uv = [[(x+dx*b.w)/face.length, (y+dy*b.h)/height]
                        for dx, dy in ((-.5, -.5), (-.5, .5), (.5, .5), (.5, -.5))]
