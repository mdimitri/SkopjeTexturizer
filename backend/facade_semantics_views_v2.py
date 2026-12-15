"""Facade semantics from ORIGINAL photo pixels, fused across views (v2).

The canvas-based parser (`facade_semantics.parse_facade_semantics`) runs the segmenter on the
resampled, fused and blurred wall canvas, which throws away most of what a close camera saw.
Here the segmenter runs on the native-resolution crop of each good view, the class probabilities
are warped onto the metric wall canvas with the very same sampling maps that produced the colour
samples (and the same alignment transform), and the per-view probabilities are fused with
quality weights and a robust agreement term.
"""
from __future__ import annotations

import logging
import math
import os

import cv2
import numpy as np

from .facade_semantics import (
    SemanticFacadeMap, _parser,
    _BALCONY_IDS, _BG_IDS, _CORNICE_IDS, _DOOR_IDS, _PILLAR_IDS, _SHOP_IDS, _WALL_IDS, _WINDOW_IDS,
)

logger = logging.getLogger(__name__)

TILE = 512            # native-pixel tile fed to the segmenter
TILE_OVERLAP = 128
MAX_CROP_SIDE = 2400  # longer crops are shrunk so the tile count stays bounded
TOP_VIEWS = int(os.environ.get("V2_SEG_VIEWS", "3"))
AGREE_SCALE = 0.35    # probability distance at which a view's vote is down-weighted by 1/e

_CLASS_GROUPS = (_WINDOW_IDS, _BALCONY_IDS, _DOOR_IDS, _SHOP_IDS, _WALL_IDS, _BG_IDS, _PILLAR_IDS, _CORNICE_IDS)

_crop_cache: dict[tuple, np.ndarray] = {}


def _grouped(probs13: np.ndarray) -> np.ndarray:
    out = np.zeros((len(_CLASS_GROUPS),) + probs13.shape[1:], dtype=np.float32)
    for k, ids in enumerate(_CLASS_GROUPS):
        for cid in ids:
            if cid < probs13.shape[0]:
                out[k] += probs13[cid]
    return out


def parse_native_crop(rgb_u8: np.ndarray) -> np.ndarray | None:
    """Tiled segmenter pass at native resolution. Returns grouped probabilities (8, h, w)."""
    if not _parser._ensure_loaded():
        return None
    h, w = rgb_u8.shape[:2]
    if h < 48 or w < 48:
        return None
    step = TILE - TILE_OVERLAP

    def spans(total):
        if total <= TILE:
            return [(0, total)]
        n = int(math.ceil((total - TILE) / step)) + 1
        return [(min(i * step, total - TILE), min(i * step, total - TILE) + TILE) for i in range(n)]

    acc = np.zeros((13, h, w), dtype=np.float32)
    wacc = np.zeros((h, w), dtype=np.float32)
    for y0, y1 in spans(h):
        wy = np.maximum(np.hanning(y1 - y0 + 2)[1:-1], 0.12).astype(np.float32)
        for x0, x1 in spans(w):
            wx = np.maximum(np.hanning(x1 - x0 + 2)[1:-1], 0.12).astype(np.float32)
            tile = _parser._infer_tile(np.ascontiguousarray(rgb_u8[y0:y1, x0:x1]))
            w2 = wy[:, None] * wx[None, :]
            acc[:, y0:y1, x0:x1] += tile * w2[None]
            wacc[y0:y1, x0:x1] += w2
    probs = acc / np.maximum(wacc[None], 1e-6)
    return _grouped(probs)


def view_semantics_on_canvas(view, x: np.ndarray, y: np.ndarray, observed: np.ndarray, key) -> np.ndarray | None:
    """Segment the view's native crop and warp the grouped probabilities onto the wall canvas.

    `x`, `y` are the canvas-to-source sampling maps (float32, shape of the canvas).
    Returns (8, H, W) probabilities or None.
    """
    H, W = x.shape
    img = view.rgb
    ih, iw = img.shape[:2]
    if not observed.any():
        return None
    xs, ys = x[observed], y[observed]
    x0 = int(max(0, math.floor(float(xs.min())) - 16))
    y0 = int(max(0, math.floor(float(ys.min())) - 16))
    x1 = int(min(iw, math.ceil(float(xs.max())) + 17))
    y1 = int(min(ih, math.ceil(float(ys.max())) + 17))
    if x1 - x0 < 48 or y1 - y0 < 48:
        return None
    shrink = min(1.0, MAX_CROP_SIDE / float(max(x1 - x0, y1 - y0)))
    ck = (key, x0, y0, x1, y1, round(shrink, 3))
    probs = _crop_cache.get(ck)
    if probs is None:
        crop = np.ascontiguousarray(img[y0:y1, x0:x1])
        if shrink < 1.0:
            crop = cv2.resize(crop, None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA)
        probs = parse_native_crop(crop)
        if probs is None:
            return None
        if len(_crop_cache) > 48:
            _crop_cache.pop(next(iter(_crop_cache)))
        _crop_cache[ck] = probs
    mx = ((x - x0) * shrink).astype(np.float32)
    my = ((y - y0) * shrink).astype(np.float32)
    warped = np.stack([cv2.remap(probs[k], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                       for k in range(probs.shape[0])])
    return warped


def fuse_view_semantics(per_view: list[np.ndarray], weights: np.ndarray, visible: np.ndarray) -> SemanticFacadeMap | None:
    """Fuse (8,H,W) per-view probabilities by quality weight with a robust agreement term."""
    if not per_view:
        return None
    P = np.stack(per_view)                               # (V, 8, H, W)
    w = np.stack([np.asarray(a, np.float32) for a in weights]) if isinstance(weights, list) else weights.astype(np.float32)
    w = w / max(float(w.max()), 1e-8)                    # (V, H, W)
    V = P.shape[0]
    if V >= 3:
        # Weighted median per class, then down-weight views far from it.
        order = np.argsort(P, axis=0)
        sortedP = np.take_along_axis(P, order, axis=0)
        sortedW = np.take_along_axis(np.broadcast_to(w[:, None], P.shape), order, axis=0)
        csum = np.cumsum(sortedW, axis=0)
        half = 0.5 * csum[-1:]
        idx = np.argmax(csum >= half, axis=0)[None]
        med = np.take_along_axis(sortedP, idx, axis=0)[0]                  # (8,H,W)
        dist = np.abs(P - med[None]).max(axis=1)                            # (V,H,W)
        w = w * np.exp(-dist / AGREE_SCALE)
    tot = w.sum(axis=0)
    fused = np.einsum("vkhw,vhw->khw", P, w) / np.maximum(tot[None], 1e-8)
    seen = (tot > 1e-6) & visible
    fused = np.where(seen[None], fused, 0.0).astype(np.float32)
    return SemanticFacadeMap(
        window_prob=fused[0], balcony_prob=fused[1], door_prob=fused[2], shop_prob=fused[3],
        wall_prob=fused[4], bg_prob=fused[5], pillar_prob=fused[6], cornice_prob=fused[7],
    )


def blend_semantics(a: SemanticFacadeMap, b: SemanticFacadeMap | None, share_b: float) -> SemanticFacadeMap:
    """Blend two semantic maps (share_b of the second) wherever the first has no data keep the second."""
    if b is None:
        return a
    out = {}
    for name in ("window_prob", "balcony_prob", "door_prob", "shop_prob", "wall_prob", "bg_prob",
                 "pillar_prob", "cornice_prob"):
        pa, pb = getattr(a, name), getattr(b, name)
        if pa is None or pb is None:
            out[name] = pa if pb is None else pb
            continue
        out[name] = (1.0 - share_b) * pa + share_b * pb
    return SemanticFacadeMap(**out)
