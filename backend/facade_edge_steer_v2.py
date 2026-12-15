"""Steer fitted opening columns and rows onto the soft edge proxy of the original photos (v2).

There are no hand labels.  The soft, non-binary high-pass edge maps of the original photos
(`facade_edge_proxy_v2.EdgeProxy`) say where element outlines are.  For every column of
openings (shared vertical axis) the common left/right edge position is searched over a small
range, and for every row the common top/bottom position, maximising the summed soft edge
support over the best views.  A whole column or row moves together, so the structural
alignment of the fit is preserved; a prior keeps noise from moving anything.
"""
from __future__ import annotations

import math
import os

import cv2
import numpy as np

from .facade_edge_proxy_v2 import EdgeProxy

MAX_SHIFT_M = 0.45
STEP_M = 0.05
PRIOR = 0.06          # support penalty at the largest shift
MIN_GAIN = 0.015      # a shift must beat staying put by this much (support units, 0..1)
MIN_SEEN = 0.45       # share of an element's sample points that must be observable
COLUMN_TOL_M = 0.35
ROW_TOL_M = 0.30
N_POINTS = 7

_proxy_cache: dict = {}


def _proxy(view):
    key = view.id
    px = _proxy_cache.get(key)
    if px is None:
        px = EdgeProxy(view.rgb, view.support)
        if len(_proxy_cache) >= 8:
            _proxy_cache.pop(next(iter(_proxy_cache)))
        _proxy_cache[key] = px
    return px


def _clusters(values, tol):
    order = sorted(range(len(values)), key=lambda i: values[i])
    groups, means = [], []
    for i in order:
        if groups and abs(values[i] - means[-1]) < tol:
            groups[-1].append(i)
            means[-1] = float(np.mean([values[j] for j in groups[-1]]))
        else:
            groups.append([i])
            means.append(float(values[i]))
    return groups


def _support(points_xyz, views, field):
    """Mean soft edge support at 3D points (...,3) over the views; also the seen fraction."""
    from .geometry import project_points
    shape = points_xyz.shape[:-1]
    flat = points_xyz.reshape(-1, 3)
    acc = np.zeros(flat.shape[0], np.float64)
    cnt = np.zeros(flat.shape[0], np.float64)
    for px, params in views:
        uv, depth = project_points(flat, params)
        x = uv[:, 0].astype(np.float32)
        y = uv[:, 1].astype(np.float32)
        ok = (depth > 0.5) & (x >= 1) & (y >= 1) & (x < px.width - 2) & (y < px.height - 2)
        n = flat.shape[0]
        width = 256
        pad = (-n) % width
        xs = np.pad(np.where(ok, x, 0.0).astype(np.float32), (0, pad)).reshape(-1, width)
        ys = np.pad(np.where(ok, y, 0.0).astype(np.float32), (0, pad)).reshape(-1, width)
        sup = cv2.remap(getattr(px, field), xs, ys, cv2.INTER_LINEAR).reshape(-1)[:n]
        obs = cv2.remap(px.observed.astype(np.float32), xs, ys, cv2.INTER_LINEAR).reshape(-1)[:n] > 0.9
        seen = ok & obs
        acc += np.where(seen, sup, 0.0)
        cnt += seen
    return (acc / np.maximum(cnt, 1.0)).reshape(shape), (cnt > 0).reshape(shape)


def steer_openings(openings, facade, shape, height, views, offset_at):
    """Shift whole columns / rows of `_Opening`-like boxes (canvas px) onto photo edges.

    `views` is a list of (EdgeProxy, camera params).  Returns a small stats dict.
    """
    rows, cols = shape
    L = max(float(facade.length), 1.0)
    px_x, px_y = cols / L, rows / height
    scored = [o for o in openings if o.kind in ("Window", "Balcony", "Door") and o.observed
              and (o.x1 - o.x0) / px_x >= 0.3 and (o.y1 - o.y0) / px_y >= 0.3]
    stats = {"scored": len(scored), "du": [], "dv": []}
    if len(scored) < 3 or not views:
        return stats
    p0 = np.array([facade.p0[0], facade.p0[1]], np.float64)
    d = np.array([facade.p1[0] - facade.p0[0], facade.p1[1] - facade.p0[1]], np.float64)
    n = np.array([facade.normal[0], facade.normal[1]], np.float64)
    shifts = np.round(np.arange(-MAX_SHIFT_M, MAX_SHIFT_M + 1e-9, STEP_M), 4)

    def world(xm, ym, off):
        t = np.asarray(xm) / L
        px = p0[0] + t * d[0] + np.asarray(off) * n[0]
        pz = p0[1] + t * d[1] + np.asarray(off) * n[1]
        return np.stack([px, np.asarray(ym), pz], axis=-1)

    def geom(ops):
        x0 = np.array([o.x0 for o in ops]) / px_x
        x1 = np.array([o.x1 for o in ops]) / px_x
        ytop = height - np.array([o.y0 for o in ops]) / px_y
        ybot = height - np.array([o.y1 for o in ops]) / px_y
        off = np.array([offset_at(facade, (o.x0 + o.x1) / 2.0 / cols, 1.0 - (o.y0 + o.y1) / 2.0 / rows) for o in ops],
                       np.float64)
        return x0, x1, ybot, ytop, off

    t_pts = (np.arange(N_POINTS) + 0.5) / N_POINTS
    for axis in ("u", "v"):
        x0, x1, yb, yt, off = geom(scored)
        E, S = len(scored), len(shifts)
        if axis == "u":
            # two vertical sides, sample along the middle 70% of the height
            ys = yb[:, None] + (0.15 + 0.7 * t_pts)[None] * (yt - yb)[:, None]                 # (E,P)
            sides = np.stack([x0, x1], axis=1)                                                  # (E,2)
            xm = sides[:, None, :, None] + shifts[None, :, None, None]                          # (E,S,2,1)
            xm = np.broadcast_to(xm, (E, S, 2, N_POINTS))
            ym = np.broadcast_to(ys[:, None, None, :], (E, S, 2, N_POINTS))
            field = "sv"
        else:
            xs = x0[:, None] + (0.15 + 0.7 * t_pts)[None] * (x1 - x0)[:, None]
            sides = np.stack([yb, yt], axis=1)
            ym = sides[:, None, :, None] + shifts[None, :, None, None]
            ym = np.broadcast_to(ym, (E, S, 2, N_POINTS))
            xm = np.broadcast_to(xs[:, None, None, :], (E, S, 2, N_POINTS))
            field = "sh"
        offs = np.broadcast_to(off[:, None, None, None], (E, S, 2, N_POINTS))
        pts = world(xm, ym, offs)
        sup, seen = _support(pts, views, field)
        base_seen = seen[:, S // 2].mean(axis=(1, 2))
        curve_es = sup.mean(axis=3)                           # (E,S,2): per side
        good = base_seen >= MIN_SEEN
        members = [o for o in openings if o.kind in ("Window", "Balcony", "Door")]
        if axis == "u":
            centres = [float((o.x0 + o.x1) / 2.0 / px_x) for o in members]
            tol = COLUMN_TOL_M
        else:
            centres = [float(height - (o.y0 + o.y1) / 2.0 / px_y) for o in members]
            tol = ROW_TOL_M
        scored_ids = {id(o): i for i, o in enumerate(scored)}
        for grp in _clusters(centres, tol):
            idx = [scored_ids[id(members[g])] for g in grp if id(members[g]) in scored_ids and good[scored_ids[id(members[g])]]]
            if len(idx) < 2:
                continue
            deltas = []
            for side in (0, 1):
                curve = curve_es[idx][:, :, side].mean(axis=0) - PRIOR * np.abs(shifts) / MAX_SHIFT_M
                zero = curve[S // 2]
                best = int(np.argmax(curve))
                if os.environ.get('V2_STEER_DEBUG'):
                    print('STEER', axis, side, 'n', len(idx), 'zero', round(float(zero), 3), 'best', round(float(curve.max()), 3),
                          'at', float(shifts[best]), flush=True)
                deltas.append(float(shifts[best]) if (curve[best] >= zero + MIN_GAIN and best != S // 2) else 0.0)
            # never let a side cross the other: keep every member at least 0.3 m wide / tall
            lo, hi = deltas
            for g in grp:
                o = members[g]
                if axis == "u":
                    if (o.x1 + hi * px_x) - (o.x0 + lo * px_x) < 0.3 * px_x:
                        lo = hi = 0.0
                        break
                else:
                    if (o.y1 - lo * px_y) - (o.y0 - hi * px_y) < 0.3 * px_y:
                        lo = hi = 0.0
                        break
            if lo == 0.0 and hi == 0.0:
                continue
            for g in grp:
                o = members[g]
                if axis == "u":
                    o.x0 += lo * px_x
                    o.x1 += hi * px_x
                else:
                    o.y1 -= lo * px_y     # side 0 = bottom edge (world y): larger y_px
                    o.y0 -= hi * px_y     # side 1 = top edge
            stats["du" if axis == "u" else "dv"].append((lo, hi))
    return stats
    p0 = np.array([facade.p0[0], facade.p0[1]], np.float64)
    d = np.array([facade.p1[0] - facade.p0[0], facade.p1[1] - facade.p0[1]], np.float64)
    n = np.array([facade.normal[0], facade.normal[1]], np.float64)
    shifts = np.round(np.arange(-MAX_SHIFT_M, MAX_SHIFT_M + 1e-9, STEP_M), 4)

    def world(xm, ym, off):
        t = np.asarray(xm) / L
        px = p0[0] + t * d[0] + np.asarray(off) * n[0]
        pz = p0[1] + t * d[1] + np.asarray(off) * n[1]
        return np.stack([px, np.asarray(ym), pz], axis=-1)

    def geom(ops):
        x0 = np.array([o.x0 for o in ops]) / px_x
        x1 = np.array([o.x1 for o in ops]) / px_x
        ytop = height - np.array([o.y0 for o in ops]) / px_y
        ybot = height - np.array([o.y1 for o in ops]) / px_y
        off = np.array([offset_at(facade, (o.x0 + o.x1) / 2.0 / cols, 1.0 - (o.y0 + o.y1) / 2.0 / rows) for o in ops],
                       np.float64)
        return x0, x1, ybot, ytop, off

    t_pts = (np.arange(N_POINTS) + 0.5) / N_POINTS
    for axis in ("u", "v"):
        x0, x1, yb, yt, off = geom(scored)
        E, S = len(scored), len(shifts)
        if axis == "u":
            # two vertical sides, sample along the middle 70% of the height
            ys = yb[:, None] + (0.15 + 0.7 * t_pts)[None] * (yt - yb)[:, None]                 # (E,P)
            sides = np.stack([x0, x1], axis=1)                                                  # (E,2)
            xm = sides[:, None, :, None] + shifts[None, :, None, None]                          # (E,S,2,1)
            xm = np.broadcast_to(xm, (E, S, 2, N_POINTS))
            ym = np.broadcast_to(ys[:, None, None, :], (E, S, 2, N_POINTS))
            field = "sv"
        else:
            xs = x0[:, None] + (0.15 + 0.7 * t_pts)[None] * (x1 - x0)[:, None]
            sides = np.stack([yb, yt], axis=1)
            ym = sides[:, None, :, None] + shifts[None, :, None, None]
            ym = np.broadcast_to(ym, (E, S, 2, N_POINTS))
            xm = np.broadcast_to(xs[:, None, None, :], (E, S, 2, N_POINTS))
            field = "sh"
        offs = np.broadcast_to(off[:, None, None, None], (E, S, 2, N_POINTS))
        pts = world(xm, ym, offs)
        sup, seen = _support(pts, views, field)
        base_seen = seen[:, S // 2].mean(axis=(1, 2))
        curve_e = sup.mean(axis=(2, 3))                       # (E,S)
        good = base_seen >= MIN_SEEN
        if axis == "u":
            centres = [float((o.x0 + o.x1) / 2.0 / px_x) for o in openings if o.kind in ("Window", "Balcony", "Door")]
            members = [o for o in openings if o.kind in ("Window", "Balcony", "Door")]
            tol = COLUMN_TOL_M
        else:
            members = [o for o in openings if o.kind in ("Window", "Balcony", "Door")]
            centres = [float(height - (o.y0 + o.y1) / 2.0 / px_y) for o in members]
            tol = ROW_TOL_M
        scored_ids = {id(o): i for i, o in enumerate(scored)}
        for grp in _clusters(centres, tol):
            idx = [scored_ids[id(members[g])] for g in grp if id(members[g]) in scored_ids and good[scored_ids[id(members[g])]]]
            if len(idx) < 2:
                continue
            curve = curve_e[idx].mean(axis=0) - PRIOR * np.abs(shifts) / MAX_SHIFT_M
            zero = curve[S // 2]
            if os.environ.get('V2_STEER_DEBUG'):
                print('STEER', axis, 'n', len(idx), 'zero', round(float(zero), 3), 'best', round(float(curve.max()), 3), 'at', float(shifts[int(np.argmax(curve))]), flush=True)
            best = int(np.argmax(curve))
            if curve[best] < zero + MIN_GAIN or best == S // 2:
                continue
            delta = float(shifts[best])
            for g in grp:
                o = members[g]
                if axis == "u":
                    o.x0 += delta * px_x
                    o.x1 += delta * px_x
                else:
                    o.y0 -= delta * px_y
                    o.y1 -= delta * px_y
            stats["du" if axis == "u" else "dv"].append(delta)
    return stats


def steering_views(cams, weights, params_of=None, count=2):
    """Pick the best `count` views of a wall (by their fusion weight) and wrap them as proxies."""
    order = np.argsort(-weights.reshape(len(cams), -1).sum(axis=1))[:count]
    out = []
    for i in order:
        if not np.any(weights[int(i)] > 0):
            continue
        view = cams[int(i)]
        out.append((_proxy(view), view.params))
    return out
