"""Soft high-pass edge proxy for judging where fitted facade elements should sit.

There are no hand labels.  Instead a multiscale, contrast-normalised, orientation
separated edge-energy map of the ORIGINAL photo stands in for "where element
outlines are".  Fitted boxes projected into the photo are scored by how much
soft edge energy lies along their outline (tolerance given by a soft distance
weighting, never a hard threshold), and strong edge energy that is not explained
by any element is reported as "missed edge".  Only pixels the camera really
sees (verified building mask with support > 1.5, i.e. not foliage/sky/other)
count.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import cv2
import numpy as np

SUPPORT_MIN = 1.5          # same visibility rule as the fitter (distance to mask border, px)
_SIGMAS = (0.8, 1.6, 3.2)  # edge scales in pixels at 1600 px width
_HP_SIGMA = 12.0           # background removed by the high-pass
_CONTRAST_FLOOR = 0.03     # intensity floor of the local-contrast normalisation
_G0_FLOOR = 0.03           # floor of the soft saturation scale (normalised gradient units)


def usable_cameras(cameras):
    """Keep only cameras that are real captures: image file exists and a verified
    YOLO building mask is available.  Cameras with an empty image_path are
    impossible captures and are dropped.  Accepts a dict (id -> camera) or an
    iterable of cameras and returns the same kind of container."""
    from .segmentation import load_verified_mask

    def ok(cam):
        path = getattr(cam, "image_path", "") or ""
        if not path or not os.path.isfile(path):
            return False
        try:
            return load_verified_mask(cam) is not None
        except Exception:
            return False

    if isinstance(cameras, dict):
        return {k: c for k, c in cameras.items() if ok(c)}
    return [c for c in cameras if ok(c)]


def _smoothstep(x, lo, hi):
    t = np.clip((np.asarray(x, np.float32) - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def edge_energy(rgb: np.ndarray, valid: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
    """Return (vertical_edges, horizontal_edges): soft maps in [0, 1].

    `vertical_edges` responds to intensity changes along x (vertical lines),
    `horizontal_edges` to changes along y.  Multiscale gradient of the
    high-passed, locally contrast-normalised luminance; the saturation scale is
    a robust per-image statistic over `valid` pixels so values are comparable
    between photos."""
    img = np.asarray(rgb)
    if img.ndim == 3:
        gray = (0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]).astype(np.float32)
    else:
        gray = img.astype(np.float32)
    if gray.max() > 1.5:
        gray = gray / 255.0
    scale = max(1.0, gray.shape[1] / 1600.0)
    # Log luminance: edges of equal relative contrast respond equally in shade and sun.
    # Gradients of this are taken directly (no large-radius high-pass, which makes
    # halo ghost edges beside big contrast steps).
    logi = np.log(gray + 0.04)
    gx_best = np.zeros_like(gray)
    gy_best = np.zeros_like(gray)
    for sigma in _SIGMAS:
        s = sigma * scale
        blurred = cv2.GaussianBlur(logi, (0, 0), s)
        gx = np.abs(cv2.Sobel(blurred, cv2.CV_32F, 1, 0, ksize=3)) * s * 0.25
        gy = np.abs(cv2.Sobel(blurred, cv2.CV_32F, 0, 1, ksize=3)) * s * 0.25
        np.maximum(gx_best, gx, out=gx_best)
        np.maximum(gy_best, gy, out=gy_best)
    sel = np.ones(gray.shape, bool) if valid is None else np.asarray(valid, bool)
    if sel.sum() < 100:
        sel = np.ones(gray.shape, bool)
    both = np.maximum(gx_best, gy_best)
    g0 = max(float(np.percentile(both[sel], 85)), _G0_FLOOR)
    # mild local contrast normalisation: edges inside very busy texture count a bit less
    local = np.sqrt(cv2.GaussianBlur(both * both, (0, 0), _HP_SIGMA * scale))
    den = np.sqrt(g0 * g0 + (0.5 * local) ** 2)
    gx_best, gy_best = gx_best / den * g0, gy_best / den * g0
    # Keep ridges only: a response must be close to the maximum of its own
    # neighbourhood across the edge (soft, so thick/blurred edges survive).
    r = int(math.ceil(2.5 * _SIGMAS[-1] * scale))
    peak_x = cv2.dilate(gx_best, np.ones((1, 2 * r + 1), np.uint8))
    peak_y = cv2.dilate(gy_best, np.ones((2 * r + 1, 1), np.uint8))
    ev = _smoothstep(gx_best / g0, 0.4, 2.0) * _smoothstep(gx_best / (peak_x + 1e-6), 0.55, 0.9)
    eh = _smoothstep(gy_best / g0, 0.4, 2.0) * _smoothstep(gy_best / (peak_y + 1e-6), 0.55, 0.9)
    return ev, eh


def _soft_max_shift(energy: np.ndarray, sigma: float, axis: int) -> np.ndarray:
    """Gaussian-weighted maximum along one axis: max_d exp(-d^2/2s^2) * E(p + d).
    A soft distance transform of the edge map (no binary threshold)."""
    r = max(1, int(math.ceil(2.5 * sigma)))
    pad = [(0, 0), (0, 0)]
    pad[axis] = (r, r)
    padded = np.pad(energy, pad, mode="edge")
    out = np.zeros_like(energy)
    h, w = energy.shape
    for d in range(-r, r + 1):
        weight = math.exp(-0.5 * (d / sigma) ** 2)
        if axis == 1:
            part = padded[:, r + d:r + d + w]
        else:
            part = padded[r + d:r + d + h, :]
        np.maximum(out, part * weight, out=out)
    return out


class EdgeProxy:
    """Edge maps of one photo plus its observability (mask support)."""

    def __init__(self, rgb: np.ndarray, support: np.ndarray, tol_px: Optional[float] = None):
        self.rgb = rgb
        self.support = np.asarray(support, np.float32)
        self.height, self.width = self.support.shape[:2]
        self.observed = self.support >= SUPPORT_MIN
        self.ev, self.eh = edge_energy(rgb, self.observed)
        # Outline tolerance: a fraction of the image width, never below ~1.5 px.
        self.tol = float(tol_px) if tol_px else float(np.clip(0.004 * self.width, 1.5, 6.0))
        self.sv = _soft_max_shift(self.ev, self.tol, 1)   # vertical lines: search along x
        self.sh = _soft_max_shift(self.eh, self.tol, 0)   # horizontal lines: search along y

    @property
    def energy(self) -> np.ndarray:
        return np.maximum(self.ev, self.eh)

    # ------------------------------------------------------------------ scoring
    def _sample_polygon(self, polygon) -> List[dict]:
        pts = np.asarray(polygon, np.float64)
        n = len(pts)
        sides = []
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            vec = b - a
            length = float(np.hypot(*vec))
            if length < 1.0:
                continue
            steps = int(min(600, max(2, math.ceil(length))))
            t = (np.arange(steps) + 0.5) / steps
            xy = a[None] + t[:, None] * vec[None]
            xi = np.clip(np.round(xy[:, 0]).astype(int), 0, self.width - 1)
            yi = np.clip(np.round(xy[:, 1]).astype(int), 0, self.height - 1)
            inside = ((xy[:, 0] >= 0) & (xy[:, 0] <= self.width - 1)
                      & (xy[:, 1] >= 0) & (xy[:, 1] <= self.height - 1))
            seen = inside & self.observed[yi, xi]
            wv = abs(vec[1]) / length
            support = wv * self.sv[yi, xi] + (1.0 - wv) * self.sh[yi, xi]
            sides.append({"vertical": abs(vec[1]) > abs(vec[0]), "length": length,
                          "seen": seen, "support": support})
        return sides

    def score_outline(self, polygon, min_seen: float = 0.5) -> Optional["OutlineScore"]:
        """Mean soft edge support along a projected outline, separately for
        vertical and horizontal sides, over the samples the camera really sees.
        None when less than `min_seen` of the outline is observed."""
        sides = self._sample_polygon(polygon)
        if not sides:
            return None
        total = sum(len(s["seen"]) for s in sides)
        seen_total = sum(int(s["seen"].sum()) for s in sides)
        if total == 0 or seen_total / total < min_seen:
            return None

        def mean_of(kind):
            vals = [s["support"][s["seen"]] for s in sides if s["vertical"] == kind and s["seen"].any()]
            return float(np.concatenate(vals).mean()) if vals else float("nan")

        vert, horiz = mean_of(True), mean_of(False)
        pool = np.concatenate([s["support"][s["seen"]] for s in sides if s["seen"].any()])
        return OutlineScore(vert, horiz, float(pool.mean()), seen_total / total, int(seen_total))

    # --------------------------------------------------------------- missed edge
    def missed_edge(self, facade_polygon, element_polygons: Sequence, strong=(0.35, 0.7),
                    erode_px: Optional[float] = None) -> "MissedEdge":
        """Strong edge energy inside the facade polygon (seen pixels only) that is
        not near any element: distance to the filled element polygons is turned into
        a soft 'explained' weight, so unexplained energy = where elements are missing
        or boxes are misaligned."""
        region = np.zeros((self.height, self.width), np.uint8)
        cv2.fillPoly(region, [np.round(np.asarray(facade_polygon, np.float64)).astype(np.int32)], 1)
        erode = int(round(erode_px if erode_px is not None else 2.0 * self.tol + 2))
        if erode > 0:
            region = cv2.erode(region, np.ones((2 * erode + 1, 2 * erode + 1), np.uint8))
        region = (region > 0) & self.observed
        cover = np.zeros((self.height, self.width), np.uint8)
        for poly in element_polygons:
            cv2.fillPoly(cover, [np.round(np.asarray(poly, np.float64)).astype(np.int32)], 1)
        dist = cv2.distanceTransform((cover == 0).astype(np.uint8), cv2.DIST_L2, 3)
        explained = np.exp(-0.5 * np.minimum(dist / (2.0 * self.tol), 30.0) ** 2)
        strong_w = _smoothstep(self.energy, *strong) * region
        total = float(strong_w.sum())
        missed_map = strong_w * (1.0 - explained)
        ratio = float(missed_map.sum() / total) if total > 1e-6 else float("nan")
        return MissedEdge(ratio, total, int(region.sum()), missed_map)


@dataclass
class OutlineScore:
    vertical: float
    horizontal: float
    combined: float
    seen_fraction: float
    samples: int


@dataclass
class MissedEdge:
    ratio: float
    strong_mass: float
    region_pixels: int
    missed_map: np.ndarray = field(repr=False)


# ---------------------------------------------------------------- aggregation
def robust_summary(values: Iterable[float]) -> Dict[str, float]:
    """Median, 10 % trimmed mean and inter-quartile range; NaNs ignored."""
    v = np.array([x for x in values if x is not None and np.isfinite(x)], np.float64)
    if v.size == 0:
        return {"n": 0, "median": float("nan"), "trimmed_mean": float("nan"), "q25": float("nan"), "q75": float("nan")}
    v.sort()
    k = int(0.1 * v.size)
    core = v[k:v.size - k] if v.size - 2 * k > 0 else v
    return {"n": int(v.size), "median": float(np.median(v)), "trimmed_mean": float(core.mean()),
            "q25": float(np.percentile(v, 25)), "q75": float(np.percentile(v, 75))}


def aggregate_element_scores(scores: Dict[str, Sequence[Tuple[OutlineScore, float]]]) -> Dict[str, float]:
    """Per-element observed-weighted mean over views, then robust stats over elements."""
    per_element = []
    for entries in scores.values():
        w = np.array([max(s.seen_fraction * s.samples, 1e-6) for s, _ in entries])
        c = np.array([s.combined for s, _ in entries])
        per_element.append(float((w * c).sum() / w.sum()))
    return robust_summary(per_element)


# ------------------------------------------------------- geometry-side helpers
def project_facade_polygon(building, facade, params) -> Optional[np.ndarray]:
    """Projected quad (ground..roof) of one facade wall, or None if behind the camera."""
    from .geometry import project_points
    h = float(building.height)
    pts = np.array([[facade.p0[0], 0, facade.p0[1]], [facade.p1[0], 0, facade.p1[1]],
                    [facade.p1[0], h, facade.p1[1]], [facade.p0[0], h, facade.p0[1]]], np.float64)
    uv, depth = project_points(pts, params)
    if np.any(depth <= 0.3):
        return None
    return np.asarray(uv, np.float64)


def _single_element_building(building, elements):
    return building.model_copy(update={"facade_elements": list(elements)})


def suggest_box_shift(building, element, views: Sequence,
                      max_shift_m: float = 0.5, step_m: float = 0.05, prior: float = 0.15,
                      min_gain: float = 0.03) -> Optional[dict]:
    """Best small per-side shift of one rectangular fitted box maximising edge support.

    `views` is a sequence of (EdgeProxy, CameraCapture) pairs (the best views).
    Each side (left/right/bottom/top) is moved independently within +-max_shift_m
    in `step_m` increments; the score of a side is its soft edge support summed
    over views, minus `prior` * |shift| / max_shift (so noise does not move boxes).
    A side only moves when it gains at least `min_gain` over staying put.

    Returns None for non-rectangular / non-facade elements, else a dict with
    left/right/bottom/top shifts (m, positive = toward +u / +up), the resulting
    width/height scale, du_m, dv_m (centre shift), and the supports before/after."""
    from .geometry import project_facade_elements
    if element.mount != "facade" or element.outline_uv:
        return None
    face = next((f for f in building.facades if f.index == element.facade_index), None)
    if face is None:
        return None
    length = max(0.01, math.hypot(face.p1[0] - face.p0[0], face.p1[1] - face.p0[1]))
    H = max(0.5, float(building.height))
    pairs = list(views)
    if not pairs:
        return None
    shifts = np.round(np.arange(-max_shift_m, max_shift_m + 1e-9, step_m), 4)
    candidates, tags = [], []
    for side in ("left", "right", "bottom", "top"):
        for s in shifts:
            e = element.model_copy(deep=True)
            if side == "left":
                e.width, e.u = element.width - s, element.u + (s / 2) / length
            elif side == "right":
                e.width, e.u = element.width + s, element.u + (s / 2) / length
            elif side == "bottom":
                e.height, e.v = element.height - s, element.v + (s / 2) / H
            else:
                e.height, e.v = element.height + s, element.v + (s / 2) / H
            if e.width < 0.2 or e.height < 0.2:
                continue
            e.id = f"{side}|{s}"
            candidates.append(e)
            tags.append((side, float(s)))
    tmp = _single_element_building(building, candidates)
    side_index = {"left": (3, 0), "right": (1, 2), "bottom": (0, 1), "top": (3, 2)}
    table: Dict[str, Dict[float, float]] = {k: {} for k in side_index}
    for px, cam in pairs:
        projected = {p["id"]: p["polygon"] for p in project_facade_elements(tmp, cam)}
        for e, (side, s) in zip(candidates, tags):
            poly = projected.get(e.id)
            if poly is None:
                continue
            a, b = side_index[side]
            line = [poly[a], poly[b]]
            samp = px._sample_polygon(line)
            if not samp:
                continue
            seg = samp[0]
            if not seg["seen"].any():
                continue
            val = float(seg["support"][seg["seen"]].mean())
            table[side][s] = table[side].get(s, 0.0) + val / len(pairs)
    result = {"element_id": element.id}
    deltas = {}
    base = {}
    for side, vals in table.items():
        if 0.0 not in vals:
            deltas[side] = 0.0
            base[side] = float("nan")
            continue
        base[side] = vals[0.0]
        best_s, best_v = 0.0, vals[0.0]
        for s, v in vals.items():
            adj = v - prior * abs(s) / max_shift_m
            if adj > best_v + min_gain and adj > vals[0.0] + min_gain:
                best_s, best_v = s, adj
        deltas[side] = best_s
    new_w = element.width - deltas["left"] + deltas["right"]
    new_h = element.height - deltas["bottom"] + deltas["top"]
    result.update({
        "shift_m": deltas,
        "du_m": (deltas["left"] + deltas["right"]) / 2.0,
        "dv_m": (deltas["bottom"] + deltas["top"]) / 2.0,
        "width_scale": new_w / element.width,
        "height_scale": new_h / element.height,
        "support_before": base,
        "support_after": {k: table[k].get(deltas[k], float("nan")) for k in table},
    })
    return result
