"""Geometry validity for v2: no two facade elements may occupy the same 3D space.

Every element is an axis-aligned box in facade coordinates (metres along the wall, up the wall,
and out of the wall). Two elements clip, or z-fight if coplanar, when their boxes intersect with
positive volume. Pairs are resolved generically, highest priority first:
  1. the lower-priority element is dropped only when its whole box lies inside the other's,
  2. otherwise it is cut back in the wall plane to the largest remaining rectangle,
  3. otherwise it is separated in depth so the boxes only touch.
"""
from __future__ import annotations

import numpy as np

EPS = 1e-3          # minimum overlap (m) in every axis for two boxes to count as clipping
GAP = 1.2e-2         # clearance left between separated boxes (m); larger than depth-buffer resolution at street distances
KEEP = 0.40         # smallest fraction of the face a cut-back rectangle may keep
_RANK = {"door": 3, "window": 3, "projection": 3}
_OPENINGS = frozenset(_RANK)


def _priority(e):
    return (_RANK.get(e.family, 1), float(e.fit_confidence or 0.0), e.width * e.height)


def _boxes(elements, length, height):
    out = np.zeros((len(elements), 6))
    for i, e in enumerate(elements):
        off = float(e.surface_offset_m or 0.0)
        out[i] = (e.u * length - e.width / 2, e.u * length + e.width / 2,
                  e.v * height - e.height / 2, e.v * height + e.height / 2, off, off + e.depth)
    return out


def _pairs(boxes):
    """Clipping pairs, found by a sweep along the wall so large facades stay fast."""
    n = len(boxes)
    if n < 2:
        return []
    order = np.argsort(boxes[:, 0], kind="stable")
    b = boxes[order]
    x0, x1 = b[:, 0], b[:, 1]
    reach = np.searchsorted(x0, x1 - EPS, side="left")   # first j whose x0 starts beyond i's right edge
    out = []
    for i in range(n - 1):
        j1 = int(reach[i])
        if j1 <= i + 1:
            continue
        c = b[i + 1:j1]
        ov = np.minimum(b[i, 1::2], c[:, 1::2]) - np.maximum(b[i, 0::2], c[:, 0::2])
        for k in np.flatnonzero((ov > EPS).all(axis=1)):
            a_, c_ = int(order[i]), int(order[i + 1 + k])
            out.append((a_, c_) if a_ < c_ else (c_, a_))
    return sorted(out)


def count_overlaps(building):
    """Number of clipping or coplanar element pairs in a building (0 means valid)."""
    total = 0
    for f in building.facades:
        els = [e for e in building.facade_elements if e.mount == "facade" and e.facade_index == f.index]
        total += len(_pairs(_boxes(els, f.length, building.height)))
    return total


def _set_rect(e, x0, x1, y0, y1, length, height):
    e.u, e.v = (x0 + x1) / 2 / length, (y0 + y1) / 2 / height
    e.width, e.height = x1 - x0, y1 - y0


def _resolve_pair(a, b, length, height):
    """Resolve one clipping pair in place. Returns True if b must be removed."""
    ba, bb = _boxes([a, b], length, height)
    ax0, ax1, ay0, ay1 = ba[:4]
    bx0, bx1, by0, by1 = bb[:4]
    face = (bx1 - bx0) * (by1 - by0)
    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
    inside = (bb[0] >= ba[0] - EPS and bb[1] <= ba[1] + EPS and bb[2] >= ba[2] - EPS
              and bb[3] <= ba[3] + EPS and bb[4] >= ba[4] - EPS and bb[5] <= ba[5] + EPS)
    if face <= 0 or inside:
        return True
    if not b.outline_uv:
        options = [(bx0, ax0, by0, by1), (ax1, bx1, by0, by1), (bx0, bx1, by0, ay0), (bx0, bx1, ay1, by1)]
        rects = [(x0, x1, y0, y1) for x0, x1, y0, y1 in options if x1 - x0 > 0.02 and y1 - y0 > 0.02]
        if rects:
            if b.family in _OPENINGS:
                # Openings keep their column centre so aligned stacks stay aligned: cut back symmetrically.
                mid = 0.5 * (bx0 + bx1)
                sym = []
                for x0, x1, y0, y1 in rects:
                    if x0 <= mid <= x1:
                        half = min(mid - x0, x1 - mid)
                        sym.append((mid - half, mid + half, y0, y1))
                rects = [r for r in sym if r[1] - r[0] > 0.02]
            if rects:
                x0, x1, y0, y1 = max(rects, key=lambda r: (r[1] - r[0]) * (r[3] - r[2]))
                if (x1 - x0) * (y1 - y0) >= KEEP * face:
                    _set_rect(b, x0, x1, y0, y1, length, height)
                    return False
    a_front = ba[5]
    if bb[4] >= ba[4]:
        b.surface_offset_m = a_front + GAP
    elif ba[4] - bb[4] - GAP >= 0.02:
        b.depth = ba[4] - bb[4] - GAP
    else:
        b.surface_offset_m = a_front + GAP
    return False


def resolve_overlaps(building, max_passes=4):
    """Make facade elements non-overlapping. Returns the number of pairs resolved."""
    resolved = 0
    drop = set()
    for f in building.facades:
        mine = [e for e in building.facade_elements
                if e.mount == "facade" and e.facade_index == f.index and e.source != "manual"]
        for _ in range(max_passes):
            live = [e for e in mine if id(e) not in drop]
            pairs = _pairs(_boxes(live, f.length, building.height))
            if not pairs:
                break
            for i, j in pairs:
                a, b = live[i], live[j]
                if id(a) in drop or id(b) in drop:
                    continue
                if _priority(a) < _priority(b):
                    a, b = b, a
                if _resolve_pair(a, b, f.length, building.height):
                    drop.add(id(b))
                resolved += 1
    if drop:
        building.facade_elements = [e for e in building.facade_elements if id(e) not in drop]
    return resolved
