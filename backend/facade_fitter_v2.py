"""Generic bottom-up architectural facade reconstruction fitter (v2).

Built around a genuine 2D facade-parsing grammar (vertical structural bay
decomposition + shared storey rhythm + bay-level classification + per-floor
photometric verification & occlusion completion) with zero closed-set typology
templates, zero building-ID hardcoding, and zero OSM-tag lockouts:

1. Coarse multi-view relief fitting (`fit_relief`) + metric-resolution active-plane
   sampling with sub-meter per-camera (du, dv) shift alignment and exposure matching.
2. Global vertical structural bay decomposition across upper floors (combining
   local-background opening activity, vertical jamb edges, and storey-periodic
   horizontal gradient energy) bounded by hard 3D relief cuts.
3. Canonical per-bay vertical profile stacking across floors to lock every upper
   floor in a bay to crisp, aligned lintel/sill elevations, uniform width, and
   coherent architectural type (Window / Balcony / Pier) while still sampling
   per-floor glass color, shutters, and respecting visible blank floors.
4. Separate ground-floor parsing (Storefront / Door / Window) aligned to upper
   structural piers, with occluded ground-floor completion when trees/cars hide
   the base.
5. Occlusion-aware completion, optional bilateral symmetry fill for half-occluded
   walls, cross-facade transfer for hidden rear/side walls, and true leave-one-
   camera-out held-out PSNR/SSIM evaluation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import os

import cv2
import numpy as np

from .facade_equipment import add_equipment
from .facade_layout import detect_levels
from .facade_layouts import FRAME, GLASS, enhance_detection_gray
from .facade_metrics import masked_ssim
from .facade_registration import tune_camera_weights
from .facade_relief import (
    OFFSETS,
    apply_relief_sections,
    fit_relief,
    fitted_outline,
    outline_from_profiles,
)
from .facade_roof import reconstruct_roof_details
from .facade_semantics import foliage_mask, SemanticFacadeMap, parse_facade_semantics, refine_opening_boxes_sam2
from .facade_volumetrics_v2 import estimate_volumetric_relief_v2
from .models import (
    FacadeCompletion,
    FacadeElementPlacement,
    FacadeFitQuality,
    FacadePiece,
    FacadeReliefSection,
)

# Physical target sampling resolution in rectified wall coordinates (px / meter).
TARGET_PX_PER_M = 10.0
HIRES = os.environ.get("V2_HIRES", "1") == "1"
MAX_PX_PER_M = 20.0        # ceiling for the adaptive wall canvas
SRC_TRUST = 0.75           # canvas resolution as a share of the best view's own pixels per metre
SHARP_POWER = 2.0          # how strongly the sharpest view dominates the fusion where views overlap


@dataclass
class _Bay:
    """A discovered vertical structural bay spanning upper floors."""

    x0: float
    x1: float
    rel_y0: float  # canonical lintel fraction within a floor [0..1]
    rel_y1: float  # canonical sill/bottom fraction within a floor [0..1]
    kind: str = "Window"  # "Window" | "Balcony"
    panes: int = 1
    score: float = 0.0
    parapet_rgb: np.ndarray | None = None
    glass_rgb: np.ndarray = field(default_factory=lambda: np.array(GLASS, dtype=np.float32))
    frame_rgb: np.ndarray = field(default_factory=lambda: np.array(FRAME, dtype=np.float32))

    @property
    def cx(self) -> float:
        return 0.5 * (self.x0 + self.x1)

    @property
    def w(self) -> float:
        return max(1.0, self.x1 - self.x0)


@dataclass
class _Opening:
    """A concrete placed architectural opening on a specific floor."""

    floor_idx: int
    x0: float
    y0: float
    x1: float
    y1: float
    kind: str = "Window"  # "Window" | "Balcony" | "Door" | "Storefront"
    panes: int = 1
    glass_rgb: np.ndarray = field(default_factory=lambda: np.array(GLASS, dtype=np.float32))
    frame_rgb: np.ndarray = field(default_factory=lambda: np.array(FRAME, dtype=np.float32))
    observed: bool = True
    confidence: float = 0.75
    has_shutter: bool = False
    shutter_rgb: np.ndarray | None = None
    dividers: tuple = ()
    transom: float | None = None
    panel_fraction: float = .31
    projection: float = .86
    inset: float = .06
    arch_rise: float = 0.
    has_transom: bool = False
    is_enclosed_loggia: bool = False
    parapet_rgb: np.ndarray | None = None
    spandrel_rgb: np.ndarray | None = None
    camera_ids: list[str] = field(default_factory=list)

    @property
    def cx(self) -> float:
        return 0.5 * (self.x0 + self.x1)

    @property
    def cy(self) -> float:
        return 0.5 * (self.y0 + self.y1)

    @property
    def w(self) -> float:
        return max(1.0, self.x1 - self.x0)

    @property
    def h(self) -> float:
        return max(1.0, self.y1 - self.y0)


@dataclass
class _WallFit:
    facade_index: int
    shape: tuple[int, int]
    floor_bounds: list[int]
    floor_colors: list[np.ndarray]
    bays: list[_Bay]
    openings: list[_Opening]
    edges: list[int]
    choices: list[int]
    visible_mask: np.ndarray
    fused_rgb: np.ndarray
    best_view: object | None
    camera_ids: list[str]
    baseline_rgb: np.ndarray


def _clamp_color(rgb: np.ndarray) -> list[int]:
    return np.clip(np.rint(rgb), 0, 255).astype(int).tolist()


def _box_sums(integ: np.ndarray, w: int, h: int) -> np.ndarray:
    return integ[h:, w:] - integ[:-h, w:] - integ[h:, :-w] + integ[:-h, :-w]


# ---------------------------------------------------------------------------
# Stage 1: Multi-View Shift Registration & Robust Fusion
# ---------------------------------------------------------------------------

def _estimate_shift_uv(
    anchor_gray: np.ndarray,
    anchor_mask: np.ndarray,
    other_gray: np.ndarray,
    other_mask: np.ndarray,
    max_dx: int,
    max_dy: int,
) -> tuple[int, int]:
    """Estimate bounded integer (dx, dy) translation of `other` onto `anchor`."""
    h, w = anchor_gray.shape
    if max_dx <= 0 and max_dy <= 0:
        return 0, 0
    if int((anchor_mask & other_mask).sum()) < max(48, int(0.03 * h * w)):
        return 0, 0

    def grad_mag(g: np.ndarray, m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
        mag = np.hypot(gx, gy)
        eroded = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        return np.where(eroded, mag, 0.0), eroded

    a_mag, a_m = grad_mag(anchor_gray, anchor_mask)
    o_mag, o_m = grad_mag(other_gray, other_mask)
    if int((a_m & o_m).sum()) < 36:
        return 0, 0

    def score_shift(am, amask, om, omask, dx: int, dy: int) -> float:
        hh, ww = am.shape
        ax0, ax1 = max(0, dx), min(ww, ww + dx)
        ay0, ay1 = max(0, dy), min(hh, hh + dy)
        ox0, ox1 = max(0, -dx), min(ww, ww - dx)
        oy0, oy1 = max(0, -dy), min(hh, hh - dy)
        if ax1 - ax0 < 8 or ay1 - ay0 < 8:
            return -1.0
        ov = amask[ay0:ay1, ax0:ax1] & omask[oy0:oy1, ox0:ox1]
        if int(ov.sum()) < 32:
            return -1.0
        av = am[ay0:ay1, ax0:ax1][ov]
        ov_val = om[oy0:oy1, ox0:ox1][ov]
        av = av - av.mean()
        ov_val = ov_val - ov_val.mean()
        den = float(np.linalg.norm(av) * np.linalg.norm(ov_val))
        return float(np.dot(av, ov_val) / den) if den >= 1e-4 else -1.0

    scale = max(1, min(4, min(h, w) // 80))
    if scale > 1:
        a_s = cv2.resize(a_mag, (w // scale, h // scale), interpolation=cv2.INTER_AREA)
        o_s = cv2.resize(o_mag, (w // scale, h // scale), interpolation=cv2.INTER_AREA)
        am_s = cv2.resize(a_m.astype(np.uint8), (w // scale, h // scale), interpolation=cv2.INTER_NEAREST) > 0
        om_s = cv2.resize(o_m.astype(np.uint8), (w // scale, h // scale), interpolation=cv2.INTER_NEAREST) > 0
        mdx, mdy = max(1, (max_dx + scale - 1) // scale), max(1, (max_dy + scale - 1) // scale)
    else:
        a_s, o_s, am_s, om_s = a_mag, o_mag, a_m, o_m
        mdx, mdy = max_dx, max_dy

    zero_score = score_shift(a_s, am_s, o_s, om_s, 0, 0)
    best_score, best_dx, best_dy = zero_score, 0, 0
    for dy in range(-mdy, mdy + 1):
        for dx in range(-mdx, mdx + 1):
            if dx == 0 and dy == 0:
                continue
            sc = score_shift(a_s, am_s, o_s, om_s, dx, dy)
            if sc > best_score:
                best_score, best_dx, best_dy = sc, dx, dy

    if best_score < max(0.24, zero_score + 0.03):
        return 0, 0

    best_dx *= scale
    best_dy *= scale
    if scale > 1:
        rad = max(1, scale - 1)
        fine_zero = score_shift(a_mag, a_m, o_mag, o_m, 0, 0)
        fine_best, fdx, fdy = fine_zero, 0, 0
        for dy in range(best_dy - rad, best_dy + rad + 1):
            for dx in range(best_dx - rad, best_dx + rad + 1):
                if abs(dx) > max_dx or abs(dy) > max_dy:
                    continue
                sc = score_shift(a_mag, a_m, o_mag, o_m, dx, dy)
                if sc > fine_best:
                    fine_best, fdx, fdy = sc, dx, dy
        if fine_best < max(0.24, fine_zero + 0.03):
            return 0, 0
        return fdx, fdy
    return best_dx, best_dy


def _source_px_per_m(facade, views, height):
    """Pixels per metre the best nearby camera really delivers on this wall (1 m probe grid)."""
    from .facade_reconstructor import _front_views, _wall_points
    from .geometry import project_points
    rows, cols = max(3, int(round(height))), max(3, int(round(facade.length)))
    pts = _wall_points(facade, height, (rows, cols))
    best = 0.0
    for view, inc in _front_views(facade, views):
        if inc < 0.3:
            continue
        uv, dep = project_points(pts.reshape(-1, 3), view.params)
        x, y = uv.T.astype(np.float32).reshape(2, rows, cols)
        ok = ((dep.reshape(rows, cols) > 0.5) & (x >= 1) & (y >= 1)
              & (x < view.params["width"] - 2) & (y < view.params["height"] - 2))
        if int(ok.sum()) < 12:
            continue
        xr, xc = np.gradient(x)
        yr, yc = np.gradient(y)
        area = np.abs(xc * yr - xr * yc)[ok]
        area = area[np.isfinite(area)]
        if area.size >= 12:
            best = max(best, float(np.sqrt(np.median(area))))
    return best


def _canvas_px_per_m(facade, views, height):
    if not HIRES:
        return TARGET_PX_PER_M
    src = _source_px_per_m(facade, views, height)
    return float(np.clip(SRC_TRUST * src, TARGET_PX_PER_M, MAX_PX_PER_M))


def _sharpness_boost(rgb_stack, weight_stack, sigma=5.0):
    """Let the locally sharpest view dominate where several views overlap (v2 only)."""
    n = rgb_stack.shape[0]
    if n < 2 or not HIRES:
        return weight_stack
    energy = np.zeros(weight_stack.shape, dtype=np.float32)
    for i in range(n):
        g = cv2.cvtColor(rgb_stack[i], cv2.COLOR_RGB2GRAY).astype(np.float32)
        lap = cv2.Laplacian(cv2.GaussianBlur(g, (0, 0), 0.8), cv2.CV_32F)
        energy[i] = cv2.GaussianBlur(lap * lap, (0, 0), sigma)
    valid = weight_stack > 0
    energy = np.where(valid, energy, 0.0)
    top = energy.max(axis=0)
    rel = np.where(top[None] > 1e-3, energy / np.maximum(top[None], 1e-3), 1.0)
    overlap = valid.sum(axis=0) >= 2
    boost = np.where(overlap[None], np.clip(rel, 0.04, 1.0) ** SHARP_POWER, 1.0)
    return weight_stack * boost.astype(np.float32)


SEG_MODE = os.environ.get("V2_SEG", "orig")   # orig | canvas | mix
MAX_VIEW_PX_PER_M = 36.0                       # per-view rectification density ceiling
SEG_ORIG_SHARE = 0.75                          # share of the original-pixel result in 'mix'


def _view_maps(facade, view, height, shape, edges, choices):
    """Canvas -> source-pixel sampling maps for one view (same planes as the colour samples)."""
    from .facade_reconstructor import _wall_points
    from .geometry import project_points
    xs = ys = None
    for left, right, ch in zip(edges, edges[1:], choices):
        pts = _wall_points(facade, height, shape, OFFSETS[ch] if ch else 0.0)
        uv, _ = project_points(pts.reshape(-1, 3), view.params)
        x, y = uv.T.astype(np.float32).reshape(2, *shape)
        if xs is None:
            xs, ys = x.copy(), y.copy()
        else:
            xs[:, left:right], ys[:, left:right] = x[:, left:right], y[:, left:right]
    return xs, ys


def _view_semantics_rectified(facade, height, shape, view, edges, choices, observed):
    """Rectify ONE view onto the wall at that view's own pixel density (no cross-view blur), segment
    it there (the segmenter was trained on frontal facades, oblique native crops fail), and return the
    grouped probabilities resampled onto the shared wall canvas, shape (8, H, W)."""
    from .facade_semantics import _parser
    from .facade_semantics_views_v2 import _grouped  # noqa: F401  (kept for symmetry)
    H, W = shape
    cx, cy = _view_maps(facade, view, height, shape, edges, choices)
    xr, xc = np.gradient(cx)
    yr, yc = np.gradient(cy)
    area = np.abs(xc * yr - xr * yc)[observed]
    area = area[np.isfinite(area)]
    if area.size < 24:
        return None
    canvas_ppm = W / max(facade.length, 1.0)
    view_ppm = canvas_ppm * float(np.sqrt(np.median(area)))
    ppm = float(np.clip(view_ppm, canvas_ppm, MAX_VIEW_PX_PER_M))
    scale = ppm / canvas_ppm
    if scale < 1.15:
        nshape, nedges, x, y = shape, edges, cx, cy
    else:
        nshape = (int(round(H * scale)), int(round(W * scale)))
        nedges = [int(round(e * scale)) for e in edges]
        nedges[0], nedges[-1] = 0, nshape[1]
        x, y = _view_maps(facade, view, height, nshape, nedges, choices)
    nh, nw = nshape
    rgb = cv2.remap(view.rgb, x, y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    sup = cv2.remap(view.support, x, y, cv2.INTER_LINEAR)
    inside = (x >= 1) & (y >= 1) & (x < view.params["width"] - 2) & (y < view.params["height"] - 2)
    obs = cv2.resize(observed.astype(np.uint8), (nw, nh), interpolation=cv2.INTER_NEAREST) > 0
    vis = obs & inside & (sup >= 1.5)
    if int(vis.sum()) < 400:
        return None
    sem = _parser.parse(np.clip(rgb, 0, 255), vis, facade.length, height)
    if sem is None:
        return None
    chans = [sem.window_prob, sem.balcony_prob, sem.door_prob, sem.shop_prob, sem.wall_prob, sem.bg_prob,
             sem.pillar_prob if sem.pillar_prob is not None else np.zeros_like(sem.wall_prob),
             sem.cornice_prob if sem.cornice_prob is not None else np.zeros_like(sem.wall_prob)]
    interp = cv2.INTER_AREA if (nh, nw) != (H, W) else cv2.INTER_LINEAR
    return np.stack([cv2.resize(c.astype(np.float32), (W, H), interpolation=interp) for c in chans])


def _facade_semantics(facade, height, shape, cams, edges, choices, w_plane, aligned_w, transforms,
                      fused_rgb, vis_mask):
    """Segment the best views each at their own pixel density, fuse the probabilities by quality."""
    canvas_sem = None
    if SEG_MODE in ("canvas", "mix"):
        canvas_sem = parse_facade_semantics(fused_rgb, vis_mask, facade.length, height)
        if SEG_MODE == "canvas":
            return canvas_sem
    from .facade_semantics_views_v2 import TOP_VIEWS, blend_semantics, fuse_view_semantics
    order = np.argsort(-aligned_w.reshape(len(cams), -1).sum(axis=1))[:TOP_VIEWS]
    per_view, per_w = [], []
    for i in order:
        i = int(i)
        if not np.any(w_plane[i] > 0):
            continue
        probs = _view_semantics_rectified(facade, height, shape, cams[i], edges, choices, w_plane[i] > 0)
        if probs is None:
            continue
        T = transforms[i] if i < len(transforms) else None
        if T is not None and not np.allclose(T, np.eye(3), atol=1e-6):
            h, w = shape
            probs = np.stack([cv2.warpPerspective(p, np.asarray(T, np.float64), (w, h), flags=cv2.INTER_LINEAR,
                                                  borderMode=cv2.BORDER_CONSTANT, borderValue=0) for p in probs])
        per_view.append(probs)
        per_w.append(aligned_w[i])
    sem = fuse_view_semantics(per_view, np.stack(per_w), vis_mask) if per_view else None
    if sem is None:
        return canvas_sem if canvas_sem is not None else parse_facade_semantics(fused_rgb, vis_mask, facade.length, height)
    if SEG_MODE == "mix":
        return blend_semantics(canvas_sem, sem, SEG_ORIG_SHARE)
    return sem


def _align_and_fuse_views(
    rgb_stack: np.ndarray,
    weight_stack: np.ndarray,
    wall_width_m: float,
    wall_height_m: float,
    transforms_out: list | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Shift-align secondary views to anchor, harmonize exposure, and fuse cleanly.

    When `transforms_out` is given it receives one 3x3 forward transform per view (source px to aligned px) (the alignment that was
    applied), so per-view maps such as segmentation probabilities can be warped identically.
    """
    n_views, h, w, _ = rgb_stack.shape
    if transforms_out is not None:
        transforms_out[:] = [np.eye(3, dtype=np.float64) for _ in range(n_views)]
    aligned_rgb = rgb_stack.copy()
    aligned_w = weight_stack.copy()

    if n_views >= 2:
        totals = aligned_w.reshape(n_views, -1).sum(axis=1)
        anchor_idx = int(np.argmax(totals))
        anchor_gray = cv2.cvtColor(aligned_rgb[anchor_idx], cv2.COLOR_RGB2GRAY).astype(np.float32)
        anchor_mask = aligned_w[anchor_idx] > 0

        px_x = w / max(wall_width_m, 1.0)
        px_y = h / max(wall_height_m, 1.0)
        max_dx = min(max(2, int(round(0.55 * px_x))), max(2, w // 12))
        max_dy = min(max(2, int(round(0.40 * px_y))), max(2, h // 12))

        if os.environ.get("V2_REG", "0") != "0":
            from .facade_registration_v2 import register_views
            aligned_rgb, aligned_w, reg_T, _ = register_views(aligned_rgb, aligned_w, wall_width_m, wall_height_m)
            if transforms_out is not None:
                transforms_out[:] = [np.asarray(t, dtype=np.float64) for t in reg_T]
            anchor_mask = aligned_w[anchor_idx] > 0
        for i in range(n_views):
            if i == anchor_idx or os.environ.get("V2_REG", "0") != "0":
                continue
            other_mask = aligned_w[i] > 0
            if not other_mask.any():
                continue
            other_gray = cv2.cvtColor(aligned_rgb[i], cv2.COLOR_RGB2GRAY).astype(np.float32)
            dx, dy = _estimate_shift_uv(anchor_gray, anchor_mask, other_gray, other_mask, max_dx, max_dy)
            if dx != 0 or dy != 0:
                M = np.array([[1.0, 0.0, float(dx)], [0.0, 1.0, float(dy)]], dtype=np.float32)
                if transforms_out is not None:
                    transforms_out[i] = np.vstack([M.astype(np.float64), [0.0, 0.0, 1.0]])
                aligned_rgb[i] = cv2.warpAffine(
                    aligned_rgb[i], M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0,
                )
                aligned_w[i] = cv2.warpAffine(
                    aligned_w[i], M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0,
                )

        # Fast masked exposure harmonization against anchor view.
        for i in range(n_views):
            if i == anchor_idx:
                continue
            ov = anchor_mask & (aligned_w[i] > 0)
            if int(ov.sum()) < 48:
                continue
            a_px = aligned_rgb[anchor_idx][ov].astype(np.float32)
            o_px = aligned_rgb[i][ov].astype(np.float32)
            a_med = np.median(a_px, axis=0)
            o_med = np.median(o_px, axis=0)
            a_std = np.maximum(np.std(a_px, axis=0), 8.0)
            o_std = np.maximum(np.std(o_px, axis=0), 8.0)
            gain = np.clip(a_std / o_std, 0.72, 1.38)
            adj = (aligned_rgb[i].astype(np.float32) - o_med) * gain + a_med
            aligned_rgb[i] = np.clip(np.rint(adj), 0, 255).astype(np.uint8)

        aligned_w = tune_camera_weights(aligned_rgb, aligned_w)
        aligned_w = _sharpness_boost(aligned_rgb, aligned_w)

        # Improvement 10: Down-weight unmasked excess-green foliage pixels in any camera
        # when another camera sees clean non-green wall at the same (u, v) pixel.
        is_veg = np.stack([foliage_mask(im) for im in aligned_rgb])
        has_non_veg = np.any((aligned_w > 0) & (~is_veg), axis=0)
        aligned_w = np.where(is_veg & has_non_veg[None, :, :], aligned_w * 0.05, aligned_w)

    max_w = float(aligned_w.max()) if aligned_w.size else 0.0
    norm_w = aligned_w / max(max_w, 1e-8)
    total_w = norm_w.sum(axis=0)
    fused = np.einsum("vhwi,vhw->hwi", aligned_rgb.astype(np.float32), norm_w) / np.maximum(total_w[..., None], 1e-8)

    active = norm_w > 0
    view_count = active.sum(axis=0)
    multi3 = view_count >= 3
    if multi3.any():
        patch = aligned_rgb[:, multi3].astype(np.float32)
        rel = norm_w[:, multi3]
        order = np.argsort(patch, axis=0)
        ordered = np.take_along_axis(patch, order, axis=0)
        ordered_w = np.take_along_axis(rel[..., None], order, axis=0)
        mid = rel.sum(axis=0)[None, :, None] * 0.5
        idx = (ordered_w.cumsum(axis=0) >= mid).argmax(axis=0, keepdims=True)
        med = np.take_along_axis(ordered, idx, axis=0)[0]
        err = np.linalg.norm(patch - med, axis=-1)
        robust = rel * np.minimum(1.0, 42.0 / np.maximum(err, 1.0))
        fused[multi3] = (patch * robust[..., None]).sum(axis=0) / np.maximum(robust.sum(axis=0)[:, None], 1e-6)

    fused = np.clip(fused, 0.0, 255.0).astype(np.float32)
    fused_weight = np.minimum(total_w, 1.0).astype(np.float32)
    return aligned_rgb, aligned_w, fused, fused_weight, view_count


# ---------------------------------------------------------------------------
# Stage 2: Floor Segmentation & Local Wall-Material Background
# ---------------------------------------------------------------------------

def _infer_levels_v2(
    fused_rgb: np.ndarray,
    fused_weight: np.ndarray,
    height_m: float,
    osm_levels: float | None,
    sem: SemanticFacadeMap | None = None,
) -> int:
    """Determine storey count from OSM if plausible, else from vertical periodicity + semantics."""
    if osm_levels and osm_levels >= 1:
        pitch = height_m / float(osm_levels)
        if 2.2 <= pitch <= 4.8:
            return max(1, min(32, int(round(osm_levels))))
    nominal = max(1, min(32, int(round(height_m / 3.1))))
    inferred = detect_levels(fused_rgb, fused_weight, height_m, nominal)

    # Improvement 12: Cross-check storey count via semantic opening autocorrelation when OSM lacks levels.
    if sem is not None and height_m >= 6.0:
        H = sem.opening_prob.shape[0]
        vis = fused_weight > 0.08
        if float(vis.mean()) >= 0.25:
            row_sig = np.where(vis.any(axis=1), (sem.opening_prob * vis).sum(axis=1) / np.maximum(1, vis.sum(axis=1)), 0.0)
            row_sig = row_sig - row_sig.mean()
            best_lvl, best_corr = inferred, 0.22
            min_l = max(2, int(math.floor(height_m / 4.2)))
            max_l = min(24, int(math.ceil(height_m / 2.5)))
            for cand in range(min_l, max_l + 1):
                lag = int(round(H / float(cand)))
                if 6 <= lag < H - 6:
                    a, b = row_sig[:-lag], row_sig[lag:]
                    den = float(np.linalg.norm(a) * np.linalg.norm(b))
                    if den > 1e-4:
                        c = float(np.dot(a, b) / den)
                        if c > best_corr:
                            best_corr, best_lvl = c, cand
            inferred = best_lvl

    return max(1, min(32, int(inferred)))


def _solve_floor_bounds_v2(rgb: np.ndarray, weight: np.ndarray, levels: int) -> list[int]:
    """Uniform-rhythm DP floor solver with optional taller ground floor."""
    rows, cols = weight.shape
    if levels <= 1:
        return [0, rows]
    gray = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    mask = weight > 0.08
    dy = np.zeros(rows, dtype=np.float32)
    if rows >= 5:
        v_pair = mask[2:] & mask[:-2]
        grad = np.abs(gray[2:] - gray[:-2]) * v_pair
        dy[1:-1] = grad.sum(axis=1) / np.maximum(1.0, v_pair.sum(axis=1))

    sums = np.vstack((np.zeros((1, 3)), np.cumsum((rgb * weight[..., None]).sum(axis=1), axis=0)))
    counts = np.r_[0.0, np.cumsum(weight.sum(axis=1))]
    nominal = rows / float(levels)
    tol = max(2, int(round(nominal * 0.22)))
    states: dict[int, tuple[float, list[int]]] = {0: (0.0, [0])}

    for floor in range(1, levels + 1):
        center = int(round(floor * nominal))
        ends = [rows] if floor == levels else range(max(2, center - tol), min(rows - 2, center + tol) + 1)
        next_states: dict[int, tuple[float, list[int]]] = {}
        min_span = max(4, int(math.floor(0.82 * nominal)))
        max_span = int(math.ceil((1.42 if floor == levels else 1.18) * nominal))
        for end in ends:
            best_opt = None
            for start, (cost, path) in states.items():
                span = end - start
                if span < min_span or span > max_span:
                    continue
                pixels = counts[end] - counts[start]
                rgb_sum = sums[end] - sums[start]
                color_gain = float(np.dot(rgb_sum, rgb_sum)) / max(pixels, 1e-6)
                edge_bonus = float(dy[end]) * cols * 16.0 if end < rows else 0.0
                drift = cols * (8.0 * (end - center) ** 2 + 16.0 * (span - nominal) ** 2)
                cand = (cost - color_gain - edge_bonus + drift, [*path, end])
                if best_opt is None or cand[0] < best_opt[0]:
                    best_opt = cand
            if best_opt is not None:
                next_states[end] = best_opt
        if next_states:
            states = next_states

    bounds = states[rows][1] if rows in states else [int(round(i * rows / levels)) for i in range(levels + 1)]
    # Lock upper residential floors (0..levels-2) to a crisp uniform architectural floor pitch
    # when their solved spans are already regular (CV < 0.16), eliminating wobbly horizontal slabs.
    if levels >= 4 and len(bounds) == levels + 1:
        upper_spans = np.diff(bounds[:-1]).astype(np.float32)
        if upper_spans.size >= 3 and float(np.std(upper_spans)) / max(float(np.mean(upper_spans)), 1.0) < 0.16:
            gf_top = bounds[-2]
            uniform_upper = [int(round(i * gf_top / float(levels - 1))) for i in range(levels)]
            bounds = uniform_upper + [rows]
    return bounds


def _estimate_local_wall_background(
    rgb: np.ndarray,
    mask: np.ndarray,
    wall_width_m: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute a smooth per-column local wall background RGB resistant to dark openings."""
    h, w, _ = rgb.shape
    if not mask.any():
        return np.full((h, w, 3), 200.0, dtype=np.float32), np.array([200.0, 200.0, 200.0], dtype=np.float32)

    lum = rgb.mean(axis=2)
    vis_rgb = rgb[mask]
    vis_lum = lum[mask]
    p42, p90 = np.percentile(vis_lum, [42, 90])
    wall_like = mask & (lum >= p42) & (lum <= max(p90 + 10.0, 248.0))
    global_wall = (
        np.median(rgb[wall_like], axis=0).astype(np.float32)
        if int(wall_like.sum()) >= 32
        else np.median(vis_rgb, axis=0).astype(np.float32)
    )

    px_x = w / max(wall_width_m, 1.0)
    win_half = max(8, int(round(1.8 * px_x)))
    step = max(4, min(14, w // 28))
    xs = list(range(0, w, step))
    if xs[-1] != w - 1:
        xs.append(w - 1)

    grid_rgb = np.zeros((len(xs), 3), dtype=np.float32)
    valid_grid = np.zeros(len(xs), dtype=bool)
    for idx, x in enumerate(xs):
        x0, x1 = max(0, x - win_half), min(w, x + win_half + 1)
        sub_m = mask[:, x0:x1]
        if int(sub_m.sum()) < 24:
            continue
        sub_rgb = rgb[:, x0:x1][sub_m]
        sub_lum = lum[:, x0:x1][sub_m]
        lo_l, hi_l = np.percentile(sub_lum, [45, 92])
        sel = (sub_lum >= lo_l) & (sub_lum <= max(hi_l, lo_l + 5.0))
        grid_rgb[idx] = np.median(sub_rgb[sel], axis=0) if int(sel.sum()) >= 12 else np.median(sub_rgb, axis=0)
        valid_grid[idx] = True

    if not valid_grid.any():
        return np.broadcast_to(global_wall, (h, w, 3)).copy(), global_wall

    xs_arr = np.asarray(xs, dtype=np.float32)
    full_x = np.arange(w, dtype=np.float32)
    col_bg = np.zeros((w, 3), dtype=np.float32)
    for c in range(3):
        col_bg[:, c] = np.interp(full_x, xs_arr[valid_grid], grid_rgb[valid_grid, c])

    return np.broadcast_to(col_bg[None, :, :], (h, w, 3)).copy(), global_wall


# ---------------------------------------------------------------------------
# Stage 3: Global Vertical Bay Decomposition & Canonical Per-Bay Stacking
# ---------------------------------------------------------------------------

def _compute_wall_cue_maps(
    fused_rgb: np.ndarray,
    visible_mask: np.ndarray,
    wall_width_m: float,
    sem: SemanticFacadeMap | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compute wall-wide normalized gray, local background, opening activity, and gradients.

    When a tiled SegFormer-CMP semantic map is provided, opening activity is driven
    directly by semantic opening probabilities (preventing dark brick, staircases,
    and tree gaps from being mistaken for windows).
    """
    visible_mask = visible_mask & ~foliage_mask(fused_rgb, sem)
    bg_rgb, global_wall = _estimate_local_wall_background(fused_rgb, visible_mask, wall_width_m)
    raw_gray = cv2.cvtColor(fused_rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    # Improvement 11: Gentle CLAHE on deeply shadowed north facades so LSD & edge snapping stay crisp.
    if visible_mask.any() and float(np.median(raw_gray[visible_mask])) < 95.0:
        clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
        raw_gray = clahe.apply(np.clip(raw_gray, 0, 255).astype(np.uint8)).astype(np.float32)
    gray = enhance_detection_gray(raw_gray, visible_mask)

    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3) * 0.25
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3) * 0.25
    abs_gx = np.abs(gx) * visible_mask

    img_lab = cv2.cvtColor(fused_rgb.astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    bg_lab = cv2.cvtColor(np.clip(bg_rgb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    dark_cue = np.clip(bg_lab[:, :, 0] - img_lab[:, :, 0], 0.0, 95.0) * visible_mask
    dL = np.abs(img_lab[:, :, 0] - bg_lab[:, :, 0])
    da = img_lab[:, :, 1] - bg_lab[:, :, 1]
    db = img_lab[:, :, 2] - bg_lab[:, :, 2]
    chroma_cue = np.clip(np.hypot(da, db) * 1.25 + 0.55 * dL, 0.0, 95.0) * visible_mask
    classical_cue = np.maximum(dark_cue, 0.85 * chroma_cue).astype(np.float32)

    if sem is not None:
        # Improvement 1: Hybrid semantic + classical contrast fusion gated by (1 - bg_prob).
        # Prevents dark-brick/stair/tree inversion while rescuing real windows in dark crowns & brutalist concrete!
        fg_gate = np.clip(1.0 - 0.75 * sem.bg_prob, 0.15, 1.0)
        activity = ((0.68 * (sem.opening_prob * 100.0) + 0.32 * classical_cue) * fg_gate * visible_mask).astype(np.float32)
    else:
        activity = classical_cue

    return gray, bg_rgb, global_wall, activity, abs_gx, gy * visible_mask


def _boost_lab_chroma(rgb: np.ndarray, factor: float = 1.12) -> np.ndarray:
    """Gently restore weathered street-view chroma in CIE Lab without shifting hue or luminance."""
    px = np.clip(np.asarray(rgb, dtype=np.float32), 0.0, 255.0).reshape(1, 1, 3).astype(np.uint8)
    lab = cv2.cvtColor(px, cv2.COLOR_RGB2LAB).astype(np.float32)
    lab[0, 0, 1] = np.clip(128.0 + (lab[0, 0, 1] - 128.0) * factor, 0.0, 255.0)
    lab[0, 0, 2] = np.clip(128.0 + (lab[0, 0, 2] - 128.0) * factor, 0.0, 255.0)
    out = cv2.cvtColor(np.clip(lab, 0.0, 255.0).astype(np.uint8), cv2.COLOR_LAB2RGB)
    return out[0, 0].astype(np.float32)


def _sample_vivid_parapet_color(p_px: np.ndarray) -> np.ndarray | None:
    """Sample vivid parapet color (terracotta, blue, brown, white concrete) rejecting foliage."""
    if len(p_px) < 4:
        return None
    non_veg = (2.0 * p_px[:, 1] - p_px[:, 0] - p_px[:, 2] < 16.0) & (p_px.mean(axis=1) >= 44.0)
    if not non_veg.any():
        return None
    clean = p_px[non_veg]
    lab = cv2.cvtColor(clean.astype(np.uint8)[None], cv2.COLOR_RGB2LAB)[0].astype(float)
    chroma = np.linalg.norm(lab[:,1:] - 128, axis=1)
    peak = chroma >= max(15, np.percentile(chroma, 80))
    if peak.sum() >= max(3, .10 * len(clean)):
        return _boost_lab_chroma(np.median(clean[peak], axis=0), 1.08)
    # Preserve crisp white/light-concrete parapets when bright & neutral.
    lum = clean.mean(axis=1)
    if float(np.percentile(lum, 75)) >= 175.0:
        hi_l = lum >= np.percentile(lum, 55)
        if int(hi_l.sum()) >= 3:
            return np.median(clean[hi_l], axis=0).astype(np.float32)
    return np.median(clean, axis=0).astype(np.float32)


def _sample_frame_color(
    fused_rgb: np.ndarray,
    visible_mask: np.ndarray,
    x0: int, y0: int, x1: int, y1: int,
    wall_rgb: np.ndarray | None = None,
) -> np.ndarray:
    """Sample crisp architectural window frame/trim color with guaranteed visual contrast.

    Samples the brightest/cleanest pixels on the inner window perimeter (where real white PVC,
    silver aluminum, or dark anthracite sashes sit) instead of letting surrounding dark brick
    turn the window frames muddy brown.
    """
    H, W = visible_mask.shape
    ring = np.zeros((H, W), dtype=bool)
    ox0, oy0 = max(0, x0 - 1), max(0, y0 - 1)
    ox1, oy1 = min(W, x1 + 1), min(H, y1 + 1)
    ix0, iy0 = min(ox1, x0 + 2), min(oy1, y0 + 2)
    ix1, iy1 = max(ix0, x1 - 2), max(iy0, y1 - 2)
    ring[oy0:oy1, ox0:ox1] = True
    ring[iy0:iy1, ix0:ix1] = False
    ring &= visible_mask

    default_frame = np.array([218.0, 215.0, 206.0], dtype=np.float32)
    if int(ring.sum()) < 8:
        return default_frame
    px = fused_rgb[ring]
    non_veg = (2.0 * px[:, 1] - px[:, 0] - px[:, 2] < 14.0)
    if not non_veg.any():
        return default_frame
    clean = px[non_veg]
    lum = clean.mean(axis=1)
    # Real PVC / aluminum / painted timber frames show up as bright or very dark crisp edges.
    p80 = float(np.percentile(lum, 80))
    p20 = float(np.percentile(lum, 20))
    if p80 >= 158.0:
        hi = lum >= np.percentile(lum, 68)
        med = np.median(clean[hi], axis=0).astype(np.float32) if hi.any() else np.median(clean, axis=0).astype(np.float32)
        # Keep crisp architectural light cream/white PVC tone (avoid brick tint bleeding in).
        cand = np.clip(0.35 * med + 0.65 * np.array([224.0, 221.0, 214.0], dtype=np.float32), 182.0, 242.0)
    elif p20 <= 62.0 and p80 < 130.0:
        cand = np.array([64.0, 68.0, 74.0], dtype=np.float32)
    else:
        cand = default_frame

    # Guarantee readable architectural contrast against both the wall and dark glass.
    if wall_rgb is not None:
        w_lum = float(np.asarray(wall_rgb, dtype=np.float32).mean())
        c_lum = float(cand.mean())
        if abs(c_lum - w_lum) < 24.0:
            cand = np.array([226.0, 223.0, 216.0], dtype=np.float32) if w_lum < 165.0 else np.array([196.0, 193.0, 186.0], dtype=np.float32)
    return cand.astype(np.float32)


def _sanitize_glass_color(rgb: np.ndarray) -> np.ndarray:
    """Keep sampled glass in a realistic, expressive architectural glazing spectrum.

    Preserves real per-window reflections, warm curtains, white blinds, and deep dark
    open loggias while 100% purging excess-green foliage bleed.
    """
    col = np.asarray(rgb, dtype=np.float32).copy()
    lum = float(col.mean())
    base = np.array([52.0, 62.0, 74.0], dtype=np.float32)
    scale = float(np.clip(lum / 86.0, 0.50, 1.50))
    tinted = base * scale
    r, g, b = float(col[0]), float(col[1]), float(col[2])
    excess_green = 2.0 * g - r - b
    if excess_green >= 14.0:
        # Pure foliage bleed — discard green completely and use clean neutral slate glazing.
        out = tinted
    else:
        # Preserve authentic glazing variety (cool sky reflections, warm interior curtains, deep dark voids).
        is_plausible = (excess_green < 10.0) and (20.0 <= lum <= 155.0)
        if is_plausible:
            out = 0.62 * col + 0.38 * tinted
        else:
            out = 0.28 * col + 0.72 * tinted
    return np.clip(out, 24.0, 148.0).astype(np.float32)


def _extract_lsd_profiles(
    gray: np.ndarray,
    visible_mask: np.ndarray,
    wall_width_m: float,
    wall_height_m: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Use OpenCV Line Segment Detector (LSD) to extract crisp vertical & horizontal line profiles."""
    H, W = visible_mask.shape
    lsd_vert = np.zeros(W, dtype=np.float32)
    lsd_horiz = np.zeros(H, dtype=np.float32)
    if H < 16 or W < 16 or not visible_mask.any():
        return lsd_vert, lsd_horiz

    px_x = W / max(wall_width_m, 0.5)
    px_y = H / max(wall_height_m, 0.5)
    min_v_len = max(5.0, 0.45 * px_y)
    min_h_len = max(5.0, 0.45 * px_x)

    lsd = cv2.createLineSegmentDetector(0)
    lines = lsd.detect(np.clip(gray, 0, 255).astype(np.uint8))[0]
    if lines is None:
        return lsd_vert, lsd_horiz

    eroded = cv2.erode(visible_mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    for seg in np.asarray(lines, dtype=np.float32).reshape(-1, 4):
        x0, y0, x1, y1 = float(seg[0]), float(seg[1]), float(seg[2]), float(seg[3])
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        length = math.hypot(dx, dy)
        mx = int(np.clip(round(0.5 * (x0 + x1)), 0, W - 1))
        my = int(np.clip(round(0.5 * (y0 + y1)), 0, H - 1))
        if not eroded[my, mx]:
            continue
        if dx <= 0.10 * dy and length >= min_v_len:
            lsd_vert[mx] += length / max(float(H), 1.0)
        elif dy <= 0.10 * dx and length >= min_h_len:
            lsd_horiz[my] += length / max(float(W), 1.0)

    lsd_vert = cv2.GaussianBlur(lsd_vert[None, :], (5, 1), 0)[0]
    lsd_horiz = cv2.GaussianBlur(lsd_horiz[:, None], (1, 5), 0)[:, 0]
    return lsd_vert, lsd_horiz


SHADE_BLEND = float(os.environ.get("V2_SHADE_BLEND", "0.0"))


def _illumination_split(px: np.ndarray, min_sep: float = 14.0, min_frac: float = 0.12):
    """Split wall pixels into sunlit and shaded clusters of one material.

    Returns (lit_mask, shade_frac) or None. A split counts as illumination only when the two
    clusters differ mostly in lightness (near-equal chromaticity); real material changes are kept.
    """
    if len(px) < 64:
        return None
    lab = cv2.cvtColor(np.clip(px, 0, 255).astype(np.uint8)[None], cv2.COLOR_RGB2LAB)[0].astype(np.float32)
    lum = lab[:, 0]
    lo, hi = np.percentile(lum, [5, 95])
    if hi - lo < min_sep:
        return None
    c0, c1 = lo, hi
    for _ in range(8):
        sel = np.abs(lum - c1) < np.abs(lum - c0)
        if sel.all() or not sel.any():
            return None
        c0, c1 = lum[~sel].mean(), lum[sel].mean()
    frac = float(sel.mean())
    if c1 - c0 < min_sep or not (min_frac <= frac <= 1.0 - min_frac):
        return None
    dab = float(np.linalg.norm(np.median(lab[sel, 1:], axis=0) - np.median(lab[~sel, 1:], axis=0)))
    if dab > 0.35 * (c1 - c0) + 3.0:
        return None  # chromatic change: a different material, not a shadow
    return sel, 1.0 - frac


def _fit_clean_wall_materials(
    fused_rgb: np.ndarray,
    clean_wall: np.ndarray,
    visible_mask: np.ndarray,
    floor_bounds: list[int],
    edges: list[int],
    choices: list[int],
    lsd_vert: np.ndarray,
    lsd_horiz: np.ndarray,
    facade_length: float,
    wall_levels: int,
) -> tuple[np.ndarray, list[np.ndarray], list[FacadePiece]]:
    """Segment the wall into 1-2 crisp, uniform architectural materials (no patchy mosaic tiles).

    Supports:
    - Uniform body color across all regular floors.
    - Clean horizontal crown/attic band (e.g. blue metal crown or brown pitched roof strip).
    - Clean vertical wing material strips (e.g. red-brick wings flanking concrete center).
    """
    H, W = visible_mask.shape
    px_x = W / max(facade_length, 0.5)
    fallback = np.array([205.0, 200.0, 192.0], dtype=np.float32)

    if int(clean_wall.sum()) < 36:
        body_col = fallback
        pieces = [
            FacadePiece(
                u0=left / float(W), u1=right / float(W),
                v0=0.0, v1=1.0, offset_m=OFFSETS[ch],
                color_rgb=_clamp_color(body_col),
                coverage=round(float(visible_mask[:, left:right].mean()), 4),
            )
            for left, right, ch in zip(edges, edges[1:], choices)
        ]
        return body_col, [body_col.copy() for _ in range(wall_levels)], pieces

    # 1. Chroma-preserving dominant body color (never discards darker red/terracotta brick in favor of glare,
    #    and excludes outer 6% corner cladding + top crown floors so blue corners don't tint cream walls!).
    body_zone = clean_wall.copy()
    if wall_levels >= 5:
        body_zone[: floor_bounds[min(3, wall_levels - 2)]] = False
    if W >= 48 and facade_length >= 8.0:
        edge_trim = max(3, int(round(0.06 * W)))
        inner_zone = body_zone.copy()
        inner_zone[:, :edge_trim] = False
        inner_zone[:, W - edge_trim :] = False
        if int(inner_zone.sum()) >= 48:
            body_zone = inner_zone
    if int(body_zone.sum()) < 48:
        body_zone = clean_wall

    b_px = fused_rgb[body_zone]
    b_all_med = np.median(b_px, axis=0)
    shade = _illumination_split(b_px) if os.environ.get("V2_SHADE") else None
    if shade is not None:
        b_px = b_px[shade[0]]  # sample unshadowed wall only
    b_lum = b_px.mean(axis=1)
    # Reject only deep cast shadows (< p18) and blown sky glare (> p92), keeping true brick/plaster body.
    lo_b, hi_b = np.percentile(b_lum, [18, 92])
    mid_sel = (b_lum >= lo_b) & (b_lum <= max(hi_b, lo_b + 5.0))
    b_mid = b_px[mid_sel] if int(mid_sel.sum()) >= 16 else b_px
    # If significant warm brick/terracotta exists (>=28% of body pixels), preserve its rich hue!
    warm_mask = (b_mid[:, 0] - b_mid[:, 2] >= 22.0) & (b_mid[:, 0] - b_mid[:, 1] >= 10.0)
    if float(warm_mask.mean()) >= 0.28:
        body_col = _boost_lab_chroma(np.median(b_mid[warm_mask], axis=0), 1.12)
    else:
        neutral = (np.ptp(b_mid, axis=1) < 15) & (b_mid.mean(axis=1) >= 155)
        if neutral.mean() > .38 and np.median(b_mid[:,2]-b_mid[:,0]) > 2:
            body_col = np.percentile(b_mid[neutral], 68, axis=0).astype(np.float32)
        else:
            body_col = _boost_lab_chroma(np.median(b_mid, axis=0), 1.08)
    if shade is not None and SHADE_BLEND > 0:
        body_col = (1 - SHADE_BLEND) * body_col + SHADE_BLEND * b_all_med

    # 2. Check for a clean horizontal crown/attic band in the top 1..3 floors (a contrasting crown colour).
    #    Require >= 26% clean wall coverage, reject bright sky/glare washout, and require real
    #    architectural material contrast (saturated metal/terracotta crown or clearly darker attic).
    crown_floor_end = 0
    crown_col = None
    if wall_levels >= 4:
        max_crown = min(3, max(1, wall_levels // 4))
        for cf in range(1, max_crown + 1):
            y_cut = floor_bounds[cf]
            cm = clean_wall[:y_cut]
            if int(cm.sum()) >= 48 and float(cm.mean()) >= 0.24:
                c_px = fused_rgb[:y_cut][cm]
                c_lum = c_px.mean(axis=1)
                lo_c, hi_c = np.percentile(c_lum, [22, 85])
                c_mid = (c_lum >= lo_c) & (c_lum <= max(hi_c, lo_c + 5.0))
                cand_col = np.median(c_px[c_mid], axis=0).astype(np.float32) if c_mid.any() else np.median(c_px, axis=0).astype(np.float32)
                # Reject bright sky-bleed / haze washout (blue sky, pink sky+brick, or pale gray haze).
                if float(cand_col.mean()) > 175.0 and float(cand_col.mean()) > float(body_col.mean()) + 15.0:
                    continue
                is_blue_metal = (float(cand_col[2] - cand_col[0]) >= 18.0) and (float(cand_col.mean()) <= 165.0)
                is_distinct_material = (
                    is_blue_metal
                    or (float(np.ptp(cand_col)) >= 22.0)
                    or (float(cand_col.mean()) < float(body_col.mean()) - 25.0)
                )
                min_delta = 20.0 if is_blue_metal else 28.0
                if is_distinct_material and float(np.linalg.norm(cand_col - body_col)) >= min_delta:
                    crown_floor_end = cf
                    crown_col = _boost_lab_chroma(cand_col, 1.15 if is_blue_metal else 1.10)

    floor_colors = [
        (crown_col.copy() if (crown_col is not None and fi < crown_floor_end) else body_col.copy())
        for fi in range(wall_levels)
    ]

    # 3. Improvement 4: CIE Lab 2-cluster K-means vertical wing material separation.
    #    Preserves vivid terracotta brick wings alongside pale concrete cores without washing to gray!
    y_body_top = floor_bounds[crown_floor_end] if crown_floor_end > 0 else 0
    col_means = np.full((W, 3), np.nan, dtype=np.float32)
    for x in range(W):
        cm = clean_wall[y_body_top:, x]
        if int(cm.sum()) >= max(8, int(0.14 * (H - y_body_top))):
            col_means[x] = np.median(fused_rgb[y_body_top:, x][cm], axis=0)
    valid_x = np.isfinite(col_means[:, 0])
    vert_strips: list[tuple[int, int, np.ndarray, float]] = [(0, W, body_col, 0.0)]  # (a, b, col, extra_offset_m)

    if int(valid_x.sum()) >= max(16, W // 3):
        vx_rgb = col_means[valid_x]
        vx_lab = cv2.cvtColor(np.clip(vx_rgb, 0, 255).astype(np.uint8)[None, :, :], cv2.COLOR_RGB2LAB)[0].astype(np.float32)
        # Deterministic 2-means in Lab space initialized from the two most distant columns.
        c0 = vx_lab[int(np.argmin(vx_lab[:, 0]))].copy()
        c1 = vx_lab[int(np.argmax(vx_lab[:, 0]))].copy()
        # Also test max-chroma separation (catches warm red brick vs. cool concrete at similar luminance!).
        chroma_idx0 = int(np.argmin(vx_lab[:, 1]))
        chroma_idx1 = int(np.argmax(vx_lab[:, 1]))
        if float(np.linalg.norm(vx_lab[chroma_idx1] - vx_lab[chroma_idx0])) > float(np.linalg.norm(c1 - c0)):
            c0, c1 = vx_lab[chroma_idx0].copy(), vx_lab[chroma_idx1].copy()
        for _ in range(6):
            d0 = np.linalg.norm(vx_lab - c0[None, :], axis=1)
            d1 = np.linalg.norm(vx_lab - c1[None, :], axis=1)
            lbl = d1 < d0
            if not lbl.any() or lbl.all():
                break
            c0 = vx_lab[~lbl].mean(axis=0)
            c1 = vx_lab[lbl].mean(axis=0)

        delta_e = float(np.linalg.norm(c1 - c0))
        min_wing_px = max(8, int(round(1.8 * px_x)))
        if delta_e >= 18.0:
            full_lbl = np.zeros(W, dtype=np.uint8)
            full_lbl[valid_x] = (np.linalg.norm(vx_lab - c1[None, :], axis=1) < np.linalg.norm(vx_lab - c0[None, :], axis=1)).astype(np.uint8)
            k_wing = max(3, int(round(0.6 * px_x)) | 1)
            alt_u8 = cv2.morphologyEx(full_lbl[None, :], cv2.MORPH_CLOSE, np.ones((1, k_wing), np.uint8))
            alt_u8 = cv2.morphologyEx(alt_u8, cv2.MORPH_OPEN, np.ones((1, max(3, min_wing_px // 2)), np.uint8))
            alt_clean = alt_u8[0] > 0
            if int(alt_clean.sum()) >= min_wing_px and int((~alt_clean & valid_x).sum()) >= min_wing_px:
                col_a = np.median(col_means[~alt_clean & valid_x], axis=0).astype(np.float32)
                col_b = np.median(col_means[alt_clean & valid_x], axis=0).astype(np.float32)
                # Guard against overhanging top crown + lower shadow creating a fake full-height strip:
                # verify the secondary color actually exists in the lower half of the body too!
                y_mid_b = y_body_top + (H - y_body_top) // 2
                lo_alt_m = clean_wall[y_mid_b:, alt_clean]
                lo_main_m = clean_wall[y_mid_b:, ~alt_clean]
                vert_ok = True
                if int(lo_alt_m.sum()) >= 24 and int(lo_main_m.sum()) >= 24:
                    lo_b = np.median(fused_rgb[y_mid_b:, alt_clean][lo_alt_m], axis=0)
                    lo_a = np.median(fused_rgb[y_mid_b:, ~alt_clean][lo_main_m], axis=0)
                    if float(np.linalg.norm(lo_b - lo_a)) < 16.0:
                        vert_ok = False
                if not vert_ok:
                    alt_clean[:] = False
            if int(alt_clean.sum()) >= min_wing_px and int((~alt_clean & valid_x).sum()) >= min_wing_px:
                raw_cuts = list(np.flatnonzero(np.diff(alt_clean.astype(np.int8)) != 0) + 1)
                snap_r = max(2, int(round(0.40 * px_x)))
                snapped = [0]
                for c in raw_cuts:
                    lo, hi_c = max(snapped[-1] + 4, c - snap_r), min(W - 4, c + snap_r)
                    best_c = lo + int(np.argmax(lsd_vert[lo : hi_c + 1])) if hi_c >= lo and lsd_vert[lo : hi_c + 1].max() > 0 else c
                    snapped.append(int(best_c))
                snapped.append(W)
                # Symmetrize a near-centered 3-strip architectural facade (e.g. brick wings + concrete center)
                # so the central vertical material strip sits dead-center instead of lopsided!
                if len(snapped) == 4:
                    c_left, c_right = snapped[1], snapped[2]
                    mid_strip = 0.5 * (c_left + c_right)
                    half_w = 0.5 * (c_right - c_left)
                    if abs(mid_strip - 0.5 * W) <= 0.14 * W and half_w >= 0.08 * W:
                        snapped[1] = max(4, int(round(0.5 * W - half_w)))
                        snapped[2] = min(W - 4, int(round(0.5 * W + half_w)))
                vert_strips = []
                for a, b in zip(snapped, snapped[1:]):
                    if b - a < 2:
                        continue
                    is_alt = float(alt_clean[a:b].mean()) >= 0.5
                    scol = col_b if is_alt else col_a
                    # Improvement 11: Recessed dark central vertical shaft gets -0.55m 3D recess!
                    span_m = (b - a) / px_x
                    is_center = 0.25 * W <= 0.5 * (a + b) <= 0.75 * W
                    other_col = col_a if is_alt else col_b
                    extra_off = -0.55 if (is_center and 1.2 <= span_m <= 5.5 and float(scol.mean()) < float(other_col.mean()) - 30.0) else 0.0
                    vert_strips.append((a, b, scol, extra_off))

    # 4. Build crisp, clean FacadePieces (combining relief edges + cantilevered crown + vertical wing strips).
    pieces: list[FacadePiece] = []
    if crown_col is not None and crown_floor_end > 0:
        y_cut = floor_bounds[crown_floor_end]
        # Improvement 10: Cantilevered crown 3D overhang (+0.30m) when horizontal LSD confirms overhang line.
        lo_y, hi_y = max(0, y_cut - 3), min(H, y_cut + 4)
        crown_off = 0.30 if (lsd_horiz[lo_y:hi_y].size and float(lsd_horiz[lo_y:hi_y].max()) >= 0.14) else 0.0
        for left, right, ch in zip(edges, edges[1:], choices):
            if right <= left:
                continue
            pieces.append(FacadePiece(
                u0=left / float(W), u1=right / float(W),
                v0=1.0 - y_cut / float(H), v1=1.0,
                offset_m=OFFSETS[ch] + crown_off,
                color_rgb=_clamp_color(crown_col),
                coverage=round(float(visible_mask[:y_cut, left:right].mean()), 4),
            ))
    for left, right, ch in zip(edges, edges[1:], choices):
        for va, vb, vcol, extra_off in vert_strips:
            a, b = max(left, va), min(right, vb)
            if b <= a:
                continue
            pieces.append(FacadePiece(
                u0=a / float(W), u1=b / float(W),
                v0=0.0, v1=1.0 - y_body_top / float(H),
                offset_m=OFFSETS[ch] + extra_off,
                color_rgb=_clamp_color(vcol),
                coverage=round(float(visible_mask[y_body_top:, a:b].mean()), 4),
            ))

    return body_col, floor_colors, pieces


def _snap_box_to_gradients(
    x0: int, y0: int, x1: int, y1: int,
    abs_gx: np.ndarray, abs_gy: np.ndarray,
    W: int, H: int,
    rad_x: int = 4, rad_y: int = 4,
) -> tuple[int, int, int, int]:
    """Snap all 4 sides of a semantic opening box onto the sharpest local image gradients."""
    x0, x1 = max(1, min(W - 4, x0)), max(4, min(W - 1, x1))
    y0, y1 = max(1, min(H - 4, y0)), max(4, min(H - 1, y1))
    if x1 - x0 < 3 or y1 - y0 < 3:
        return x0, y0, x1, y1

    best_x0, best_s = x0, -1.0
    for c in range(max(1, x0 - rad_x), min(x1 - 3, x0 + rad_x) + 1):
        s = float(abs_gx[y0:y1, c].mean())
        if s > best_s:
            best_s, best_x0 = s, c

    best_x1, best_s = x1, -1.0
    for c in range(max(best_x0 + 3, x1 - rad_x), min(W - 2, x1 + rad_x) + 1):
        s = float(abs_gx[y0:y1, c].mean())
        if s > best_s:
            best_s, best_x1 = s, c

    best_y0, best_s = y0, -1.0
    for r in range(max(1, y0 - rad_y), min(y1 - 3, y0 + rad_y) + 1):
        s = float(abs_gy[r, best_x0:best_x1].mean())
        if s > best_s:
            best_s, best_y0 = s, r

    best_y1, best_s = y1, -1.0
    for r in range(max(best_y0 + 3, y1 - rad_y), min(H - 2, y1 + rad_y) + 1):
        s = float(abs_gy[r, best_x0:best_x1].mean())
        if s > best_s:
            best_s, best_y1 = s, r

    return best_x0, best_y0, best_x1, best_y1


def _detect_irregular_semantic_openings(
    sem: SemanticFacadeMap,
    fused_rgb: np.ndarray,
    gray: np.ndarray,
    abs_gx: np.ndarray,
    signed_gy: np.ndarray,
    visible_mask: np.ndarray,
    floor_bounds: list[int],
    wall_width_m: float,
    wall_height_m: float,
    levels: int,
    camera_ids: list[str],
) -> list[_Opening]:
    """Detect and edge-snap individual semantic openings on irregular / sculptural facades.

    Used when a facade is low-rise/non-grid (e.g. brutalist pavilions with exterior
    stairs/arches) so we place openings exactly where SegFormer + image gradients
    see them instead of forcing a fake apartment grid.
    """
    H, W = visible_mask.shape
    px_x = W / max(wall_width_m, 0.5)
    px_y = H / max(wall_height_m, 0.5)
    abs_gy = np.abs(signed_gy)
    rad_x = max(2, min(6, int(round(0.28 * px_x))))
    rad_y = max(2, min(6, int(round(0.28 * px_y))))

    # Improvement 14: Stronger irregular-facade recall (0.30 threshold validated by SAM 2.1 + gradients).
    open_mask = ((sem.opening_prob >= 0.30) & visible_mask).astype(np.uint8)
    open_mask = cv2.morphologyEx(open_mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    min_w = max(5, int(round(0.55 * px_x)))
    min_h = max(5, int(round(0.55 * px_y)))

    # 1. Collect raw semantic bounding boxes per floor.
    raw_candidates: list[tuple[int, int, int, int, int]] = []  # (fi, x0, y0, x1, y1)
    for fi, (y_lo, y_hi) in enumerate(zip(floor_bounds, floor_bounds[1:])):
        band = open_mask[y_lo:y_hi]
        if not band.any():
            continue
        num_labels, _, stats, _ = cv2.connectedComponentsWithStats(band, connectivity=8)
        for lbl in range(1, num_labels):
            bx = int(stats[lbl, cv2.CC_STAT_LEFT])
            by = int(stats[lbl, cv2.CC_STAT_TOP])
            bw = int(stats[lbl, cv2.CC_STAT_WIDTH])
            bh = int(stats[lbl, cv2.CC_STAT_HEIGHT])
            area = int(stats[lbl, cv2.CC_STAT_AREA])
            if bw < min_w or bh < min_h or area < max(24, int(0.32 * bw * bh)):
                continue
            raw_candidates.append((fi, bx, y_lo + by, bx + bw, y_lo + by + bh))

    if not raw_candidates:
        return []

    # 2. Refine semantic boxes with SAM 2.1 (pixel-exact object masks), then snap to sharp gradients.
    sam_boxes = refine_opening_boxes_sam2(
        fused_rgb, [(x0, y0, x1, y1) for _, x0, y0, x1, y1 in raw_candidates],
    )

    scored: list[tuple[float, _Opening]] = []
    for (fi, _, _, _, _), (bx0, by0, bx1, by1) in zip(raw_candidates, sam_boxes):
        sx0, sy0, sx1, sy1 = _snap_box_to_gradients(
            bx0, by0, bx1, by1, abs_gx, abs_gy, W, H, rad_x=rad_x, rad_y=rad_y,
        )
        if sx1 - sx0 < min_w or sy1 - sy0 < min_h:
            continue
        roi_m = visible_mask[sy0:sy1, sx0:sx1]
        if not roi_m.any():
            continue
        w_m = (sx1 - sx0) / px_x
        h_m = (sy1 - sy0) / px_y

        p_win = float(sem.window_prob[sy0:sy1, sx0:sx1][roi_m].mean())
        p_bal = float(sem.balcony_prob[sy0:sy1, sx0:sx1][roi_m].mean())
        p_door = float(sem.door_prob[sy0:sy1, sx0:sx1][roi_m].mean())
        p_shop = float(sem.shop_prob[sy0:sy1, sx0:sx1][roi_m].mean())
        conf = float(np.clip(p_win + p_bal + p_door + p_shop, 0.30, 0.96))
        if conf < 0.28:
            continue

        is_ground = (fi == levels - 1)
        if p_shop >= max(p_win, p_bal, p_door) * 0.75 and w_m >= 1.4:
            kind = "Storefront"
        elif p_door >= max(p_win, p_bal) * 0.75 or (is_ground and w_m <= 1.7 and h_m >= 1.65):
            kind = "Door"
        elif p_bal >= .22 and p_bal >= p_win * .75:
            kind = "Balcony"
        else:
            kind = "Window"

        panes = 1 if w_m < 0.95 else (2 if w_m < 1.95 else (3 if w_m < 2.95 else 4))
        g_col = _sanitize_glass_color(np.percentile(fused_rgb[sy0:sy1, sx0:sx1][roi_m], 28, axis=0))
        scored.append((
            conf * math.sqrt(max(0.2, w_m * h_m)),
            _Opening(
                floor_idx=fi,
                x0=float(sx0), y0=float(sy0), x1=float(sx1), y1=float(sy1),
                kind=kind,
                panes=panes,
                glass_rgb=g_col,
                frame_rgb=np.array(FRAME, dtype=np.float32),
                observed=True,
                confidence=conf,
                camera_ids=camera_ids[:3],
            ),
        ))

    # 3. Strict non-overlapping NMS + vertical window-balcony merging + elevation alignment.
    scored.sort(key=lambda item: -item[0])
    openings: list[_Opening] = []
    pad_px = max(2, int(round(0.18 * min(px_x, px_y))))
    for _, op in scored:
        conflict = False
        for kept in openings:
            ix0, iy0 = max(op.x0 - pad_px, kept.x0), max(op.y0 - pad_px, kept.y0)
            ix1, iy1 = min(op.x1 + pad_px, kept.x1), min(op.y1 + pad_px, kept.y1)
            if ix1 > ix0 and iy1 > iy0:
                conflict = True
                break
        if not conflict:
            # Sample real parapet color for irregular balconies too.
            if op.kind == "Balcony":
                sy0, sy1 = int(round(op.y0)), int(round(op.y1))
                sx0, sx1 = int(round(op.x0)), int(round(op.x1))
                sp = sy0 + int(round(0.65 * (sy1 - sy0)))
                pm = visible_mask[sp:sy1, sx0:sx1]
                if pm.any():
                    p_px = fused_rgb[sp:sy1, sx0:sx1][pm]
                    op.parapet_rgb = _sample_vivid_parapet_color(p_px)
    tol_y = 0.22 * px_y
    by_fl: dict[int, list[_Opening]] = {}
    for op in openings:
        by_fl.setdefault(op.floor_idx, []).append(op)
    for f_ops in by_fl.values():
        if len(f_ops) < 2:
            continue
        med_y0 = float(np.median([o.y0 for o in f_ops]))
        for o in f_ops:
            if abs(o.y0 - med_y0) <= tol_y:
                dy = med_y0 - o.y0
                o.y0 += dy
                o.y1 = min(float(H - 1), o.y1 + dy)

    return openings


def _discover_vertical_bays(
    fused_rgb: np.ndarray,
    gray: np.ndarray,
    activity: np.ndarray,
    abs_gx: np.ndarray,
    signed_gy: np.ndarray,
    visible_mask: np.ndarray,
    floor_bounds: list[int],
    relief_edges: list[int],
    relief_choices: list[int],
    wall_width_m: float,
    wall_height_m: float,
    levels: int,
    sem: SemanticFacadeMap | None = None,
) -> list[_Bay]:
    """Decompose the upper facade into clean, non-overlapping vertical structural bays.

    Projects opening activity, vertical jamb edges, and storey-periodic horizontal
    gradient energy across all upper floors simultaneously so every vertical column
    has laser-straight alignment and uniform width.
    """
    H, W = visible_mask.shape
    px_x = W / max(wall_width_m, 0.5)
    px_y = H / max(wall_height_m, 0.5)

    # Upper floors = all floors except ground when levels >= 2 (ground parsed separately).
    upper_end = floor_bounds[levels - 1] if levels >= 2 else H
    u_mask = visible_mask[:upper_end]
    if u_mask.size == 0 or float(u_mask.mean()) < 0.06:
        return []

    # Blank-wall guard on upper facade (checks luminance, gradients, AND chroma/semantic activity).
    vis_g = gray[:upper_end][u_mask]
    p8, p92 = np.percentile(vis_g, [8, 92])
    abs_gy_u = np.abs(signed_gy[:upper_end])
    grad_p90 = float(np.percentile(np.hypot(abs_gx[:upper_end], abs_gy_u)[u_mask], 90))
    act_p95 = float(np.percentile(activity[:upper_end][u_mask], 95))
    if (p92 - p8) < 20.0 and grad_p90 < 5.5 and act_p95 < 14.0:
        return []

    n_upper = max(1, levels - 1) if levels >= 2 else 1
    pitch_px = upper_end / float(n_upper)

    # 1. Compute per-column opening activity & vertical-periodicity profiles across upper floors.
    col_cnt = u_mask.sum(axis=0).astype(np.float32)
    col_valid = col_cnt >= max(4.0, 0.14 * upper_end)
    col_act = np.zeros(W, dtype=np.float32)
    col_gy = np.zeros(W, dtype=np.float32)
    col_gx = np.zeros(W, dtype=np.float32)
    col_per = np.zeros(W, dtype=np.float32)

    col_act[col_valid] = activity[:upper_end, col_valid].sum(axis=0) / col_cnt[col_valid]
    col_gy[col_valid] = abs_gy_u[:, col_valid].sum(axis=0) / col_cnt[col_valid]
    col_gx[col_valid] = abs_gx[:upper_end, col_valid].sum(axis=0) / col_cnt[col_valid]

    # Storey-lagged signed-gradient autocorrelation per column (strong in window/balcony stacks, ~0 on piers!).
    lag = int(round(pitch_px))
    if n_upper >= 2 and 4 <= lag < upper_end - 4:
        g1 = signed_gy[: upper_end - lag]
        g2 = signed_gy[lag:upper_end]
        m12 = u_mask[: upper_end - lag] & u_mask[lag:upper_end]
        prod = np.maximum(0.0, g1 * g2) * m12
        e1 = (g1 ** 2) * m12
        e2 = (g2 ** 2) * m12
        den = np.sqrt(e1.sum(axis=0) * e2.sum(axis=0)) + 1e-4
        corr = np.where(m12.sum(axis=0) >= max(4, lag // 2), prod.sum(axis=0) / den, 0.0)
        col_per = np.clip(corr, 0.0, 1.0).astype(np.float32)
    else:
        col_per = np.where(col_valid, 0.5, 0.0).astype(np.float32)

    # Smooth 1D signals gently (~0.22m kernel) to suppress single-pixel noise while keeping sharp jambs.
    k_smooth = max(3, int(round(0.22 * px_x)) | 1)
    act_s = cv2.GaussianBlur(col_act[None, :], (k_smooth, 1), 0)[0]
    gy_s = cv2.GaussianBlur(col_gy[None, :], (k_smooth, 1), 0)[0]
    per_s = cv2.GaussianBlur(col_per[None, :], (k_smooth, 1), 0)[0]
    gx_s = cv2.GaussianBlur(col_gx[None, :], (max(3, k_smooth // 2 | 1), 1), 0)[0]

    # Combined 1D bay-presence signal: trust semantic opening probabilities strongly + gradients/periodicity.
    bay_sig = (act_s * 0.88 + gy_s * 0.85) * (0.58 + 0.42 * per_s)
    bay_sig[~col_valid] = 0.0
    # Keep tight corner margin (0.15m) so corner balconies/loggias aren't clipped away.
    edge_pad = max(1, int(round(0.15 * px_x)))
    if 2 * edge_pad < W - 8:
        bay_sig[:edge_pad] = 0.0
        bay_sig[W - edge_pad :] = 0.0

    valid_vals = bay_sig[col_valid]
    if valid_vals.size < 8 or float(valid_vals.max()) < 10.0:
        return []

    # Adaptive wall-baseline hysteresis segmentation: anchor to p12 (wall piers), NOT p25,
    # so high-density facades (65-85% window/balcony coverage like dense balcony-and-window curtain walls)
    # don't push the threshold inside the openings and clip off half the bays!
    p12, p85 = np.percentile(valid_vals, [12, 85])
    if sem is not None:
        wall_cols = col_valid & ((sem.wall_prob[:upper_end] * u_mask).sum(axis=0) / np.maximum(1.0, col_cnt) >= 0.55)
        if int(wall_cols.sum()) >= 4:
            p12 = min(p12, float(np.median(bay_sig[wall_cols])))
    hi_thr = max(10.5, min(26.0, float(p12 + 0.36 * (p85 - p12))))
    lo_thr = max(6.2, min(17.5, float(p12 + 0.16 * (p85 - p12))))
    seed_cols = (bay_sig >= hi_thr) & col_valid
    grow_cols = (bay_sig >= lo_thr) & col_valid
    active_cols = np.zeros(W, dtype=bool)
    grow_runs = np.flatnonzero(np.diff(np.r_[0, grow_cols.astype(np.uint8), 0])).reshape(-1, 2)
    for a, b in grow_runs:
        if seed_cols[a:b].any():
            active_cols[a:b] = True

    # Respect hard 3D relief cuts so bays never straddle a depth step.
    hard_cuts = sorted({
        e for i, e in enumerate(relief_edges[1:-1])
        if relief_choices[i] != relief_choices[i + 1] and 2 < e < W - 2
    })
    for c in hard_cuts:
        active_cols[max(0, c - 1) : min(W, c + 2)] = False

    # Close tiny 1-2px holes inside a bay (e.g. a thin bright mullion down the center of a window).
    mullion_gap = max(1, int(round(0.18 * px_x)))
    active_u8 = active_cols.astype(np.uint8)[None, :]
    if mullion_gap >= 2:
        active_u8 = cv2.morphologyEx(active_u8, cv2.MORPH_CLOSE, np.ones((1, mullion_gap + 1), np.uint8))
    active_cols = active_u8[0] > 0
    for c in hard_cuts:
        active_cols[max(0, c - 1) : min(W, c + 2)] = False

    # Extract contiguous candidate intervals [x0, x1].
    # Relax minimum width on narrow side/gable walls (<18m) to capture stairwell/bathroom windows.
    runs = np.flatnonzero(np.diff(np.r_[0, active_cols.astype(np.uint8), 0])).reshape(-1, 2)
    min_bay_m = 0.42 if wall_width_m < 18.0 else 0.50
    min_bay_px = max(4, int(round(min_bay_m * px_x)))

    # Split overly wide continuous bands (> 4.5m, e.g. adjacent balconies) at strong jamb/valley peaks.
    max_single_px = int(round(4.50 * px_x))
    split_runs: list[tuple[int, int]] = []
    for a, b in runs:
        span = int(b - a)
        if span < min_bay_px:
            continue
        if span <= max_single_px:
            split_runs.append((int(a), int(b)))
        else:
            sub_sig = bay_sig[a:b]
            sub_gx = gx_s[a:b]
            pier_score = sub_gx - 0.55 * (sub_sig - float(sub_sig.min()))
            n_parts = max(2, int(round(span / (2.55 * px_x))))
            target_step = span / float(n_parts)
            cuts = [int(a)]
            for k in range(1, n_parts):
                nom = int(round(k * target_step))
                lo = max(min_bay_px, nom - int(round(0.45 * target_step)))
                hi = min(span - min_bay_px, nom + int(round(0.45 * target_step)))
                if hi > lo:
                    seg = pier_score[lo:hi]
                    max_v = float(seg.max())
                    ties = np.flatnonzero(seg >= max_v - 1e-3)
                    best_rel = lo + int(round(float(np.median(ties))))
                    if best_rel - (cuts[-1] - a) >= min_bay_px and (b - (a + best_rel)) >= min_bay_px:
                        cuts.append(int(a + best_rel))
            cuts.append(int(b))
            pad_split = max(1, int(round(0.08 * px_x)))
            for idx, (s0, s1) in enumerate(zip(cuts, cuts[1:])):
                l = s0 + (pad_split if idx > 0 else 0)
                r = s1 - (pad_split if idx < len(cuts) - 2 else 0)
                if r - l >= min_bay_px:
                    split_runs.append((l, r))

    # Snap each bay's left/right boundary to the sharpest nearby vertical jamb edge gx_s (+/- 0.22m),
    # breaking ties symmetrically so horizontal mirroring is exact.
    snap_r = max(2, int(round(0.22 * px_x)))
    bays: list[_Bay] = []
    min_pier_px = max(2, int(round(0.18 * px_x)))

    def _sym_argmax(arr: np.ndarray, lo: int, hi: int) -> int:
        seg = arr[lo : hi + 1]
        mx = float(seg.max())
        ties = np.flatnonzero(seg >= mx - 1e-3)
        return lo + int(round(float(np.median(ties))))

    for a, b in split_runs:
        l_lo, l_hi = max(1, a - snap_r), min(b - min_bay_px, a + snap_r)
        r_lo, r_hi = max(a + min_bay_px, b - snap_r), min(W - 2, b + snap_r)
        x0 = _sym_argmax(gx_s, l_lo, l_hi) if l_hi >= l_lo else a
        x1 = _sym_argmax(gx_s, r_lo, r_hi) if r_hi >= r_lo else b
        if x1 - x0 < min_bay_px:
            continue
        # Enforce minimum masonry pier from previous bay.
        if bays and x0 < bays[-1].x1 + min_pier_px:
            mid = int(round(0.5 * (bays[-1].x1 + x0)))
            bays[-1].x1 = float(max(bays[-1].x0 + min_bay_px, mid - min_pier_px // 2))
            x0 = int(min(x1 - min_bay_px, mid + (min_pier_px + 1) // 2))
            if x1 - x0 < min_bay_px:
                continue

        # 2. Stack all visible upper floors of this bay onto a canonical [0..1] floor profile
        #    to measure exact canonical lintel (rel_y0), sill (rel_y1), parapet, and glass color!
        bay_obj = _analyze_bay_vertical_profile(
            x0, x1, fused_rgb, gray, activity, signed_gy, visible_mask,
            floor_bounds, relief_edges, relief_choices,
            wall_width_m, wall_height_m, levels, sem=sem,
        )
        if bay_obj is not None:
            bays.append(bay_obj)

    return bays


def _analyze_bay_vertical_profile(
    x0: int,
    x1: int,
    fused_rgb: np.ndarray,
    gray: np.ndarray,
    activity: np.ndarray,
    signed_gy: np.ndarray,
    visible_mask: np.ndarray,
    floor_bounds: list[int],
    relief_edges: list[int],
    relief_choices: list[int],
    wall_width_m: float,
    wall_height_m: float,
    levels: int,
    sem: SemanticFacadeMap | None = None,
) -> _Bay | None:
    """Fold all upper floors of a bay onto a canonical 32-bin floor profile to lock lintel/sill & type."""
    H, W = visible_mask.shape
    px_x = W / max(wall_width_m, 0.5)
    px_y = H / max(wall_height_m, 0.5)
    n_upper = max(1, levels - 1) if levels >= 2 else 1
    bins = 32

    act_sum = np.zeros(bins, dtype=np.float32)
    gy_sum = np.zeros(bins, dtype=np.float32)
    gray_sum = np.zeros(bins, dtype=np.float32)
    cnt_sum = np.zeros(bins, dtype=np.float32)
    rgb_samples = []
    parapet_samples = []

    for fi in range(n_upper):
        y_lo, y_hi = floor_bounds[fi], floor_bounds[fi + 1]
        if y_hi - y_lo < 4:
            continue
        sub_m = visible_mask[y_lo:y_hi, x0:x1]
        if float(sub_m.mean()) < 0.25:
            continue
        # Resample this floor strip to canonical 32-bin height.
        w_row = sub_m.mean(axis=1).astype(np.float32)
        act_row = np.where(sub_m.any(axis=1), (activity[y_lo:y_hi, x0:x1] * sub_m).sum(axis=1) / np.maximum(1, sub_m.sum(axis=1)), 0.0)
        gy_row = np.where(sub_m.any(axis=1), (signed_gy[y_lo:y_hi, x0:x1] * sub_m).sum(axis=1) / np.maximum(1, sub_m.sum(axis=1)), 0.0)
        gr_row = np.where(sub_m.any(axis=1), (gray[y_lo:y_hi, x0:x1] * sub_m).sum(axis=1) / np.maximum(1, sub_m.sum(axis=1)), 0.0)

        t_src = np.linspace(0.0, 1.0, len(w_row))
        t_dst = np.linspace(0.0, 1.0, bins)
        wr = np.interp(t_dst, t_src, w_row)
        act_sum += np.interp(t_dst, t_src, act_row) * wr
        gy_sum += np.interp(t_dst, t_src, gy_row) * wr
        gray_sum += np.interp(t_dst, t_src, gr_row) * wr
        cnt_sum += wr

    valid_bins = cnt_sum >= 0.25
    if int(valid_bins.sum()) < bins // 2:
        return None

    act_prof = np.where(valid_bins, act_sum / np.maximum(cnt_sum, 1e-4), 0.0)
    gy_prof = np.where(valid_bins, gy_sum / np.maximum(cnt_sum, 1e-4), 0.0)
    gr_prof = np.where(valid_bins, gray_sum / np.maximum(cnt_sum, 1e-4), 128.0)

    # Verify the bay actually has a clear opening band (not a uniform painted pier).
    peak_act = float(act_prof.max())
    edge_amp = float(np.abs(gy_prof).max())
    if peak_act < 12.0 or edge_amp < 4.5:
        return None

    # Find canonical opening vertical span [rel_y0, rel_y1] within [0.06..0.94] of floor height.
    # Peak opening region = bins above 45% of peak activity, anchored by top/bottom gradient transitions.
    op_mask = act_prof >= max(8.5, 0.44 * peak_act)
    op_idx = np.flatnonzero(op_mask)
    if op_idx.size < 4:
        return None
    i0 = max(2, int(op_idx[0]))
    i1 = min(bins - 2, int(op_idx[-1]) + 1)

    # Refine lintel (top) to strongest dark-entering gradient (-gy) near i0, and sill (+gy) near i1.
    l_lo, l_hi = max(1, i0 - 3), min(i1 - 4, i0 + 3)
    if l_hi >= l_lo:
        i0 = l_lo + int(np.argmin(gy_prof[l_lo : l_hi + 1]))
    s_lo, s_hi = max(i0 + 4, i1 - 3), min(bins - 1, i1 + 3)
    if s_hi >= s_lo:
        i1 = s_lo + int(np.argmax(gy_prof[s_lo : s_hi + 1]))

    rel_y0 = float(np.clip(i0 / float(bins), 0.08, 0.36))
    rel_y1 = float(np.clip(i1 / float(bins), rel_y0 + 0.34, 0.92))

    # Physical dimensions of canonical opening.
    w_m = (x1 - x0) / px_x
    avg_floor_m = (floor_bounds[n_upper] / float(n_upper)) / px_y
    h_m = (rel_y1 - rel_y0) * avg_floor_m

    # Check if this bay sits inside a recessed or protruding 3D relief section.
    cx_px = 0.5 * (x0 + x1)
    bay_offset = 0.0
    for left, right, ch in zip(relief_edges, relief_edges[1:], relief_choices):
        if left <= cx_px <= right:
            bay_offset = OFFSETS[ch]
            break

    # Check canonical lower-third bright parapet cue (balcony/loggia).
    parapet_rgb = None
    mid_b = i0 + int(round(0.62 * (i1 - i0)))
    if mid_b > i0 + 2 and i1 > mid_b + 1:
        up_l = float(np.median(gr_prof[i0:mid_b]))
        lo_l = float(np.median(gr_prof[mid_b:i1]))
        has_parapet_step = (lo_l > up_l + 18.0)
    else:
        has_parapet_step = False

    # Sample canonical glass color AND true lower-third parapet color (for balconies: captures
    # terracotta, coral, blue metal, brown, or concrete parapets directly from the photo!).
    for fi in range(n_upper):
        y_lo, y_hi = floor_bounds[fi], floor_bounds[fi + 1]
        fh = y_hi - y_lo
        oy0 = int(round(y_lo + rel_y0 * fh))
        oy1 = int(round(y_lo + rel_y1 * fh))
        if oy1 - oy0 < 3:
            continue
        sub_m = visible_mask[oy0:oy1, x0:x1]
        if float(sub_m.mean()) < 0.35:
            continue
        sub_rgb = fused_rgb[oy0:oy1, x0:x1]
        rgb_samples.append(np.percentile(sub_rgb[sub_m], 28, axis=0))
        sp = oy0 + int(round(0.65 * (oy1 - oy0)))
        if oy1 > sp + 1:
            pm = visible_mask[sp:oy1, x0:x1]
            if pm.any():
                p_col = _sample_vivid_parapet_color(fused_rgb[sp:oy1, x0:x1][pm])
                if p_col is not None:
                    parapet_samples.append(p_col)

    glass_rgb = (
        _sanitize_glass_color(np.median(rgb_samples, axis=0))
        if rgb_samples else np.array(GLASS, dtype=np.float32)
    )
    if parapet_samples:
        parapet_rgb = np.median(parapet_samples, axis=0).astype(np.float32)

    # Sample photo-grounded frame color for this bay with guaranteed wall/glass contrast.
    mid_f = n_upper // 2
    fy0, fy1 = floor_bounds[mid_f], floor_bounds[mid_f + 1]
    wall_est = np.median(fused_rgb[visible_mask], axis=0).astype(np.float32) if visible_mask.any() else None
    frame_rgb = _sample_frame_color(
        fused_rgb, visible_mask,
        x0, int(round(fy0 + rel_y0 * (fy1 - fy0))),
        x1, int(round(fy0 + rel_y1 * (fy1 - fy0))),
        wall_rgb=wall_est,
    )

    # Improvement 13: Semantic balcony probability vote directly from SegFormer-CMP.
    sem_bal_vote = False
    if sem is not None:
        u_end = floor_bounds[n_upper]
        bm = visible_mask[:u_end, x0:x1]
        if bm.any():
            p_bal = float(sem.balcony_prob[:u_end, x0:x1][bm].mean())
            p_win = float(sem.window_prob[:u_end, x0:x1][bm].mean())
            if p_bal >= 0.21 and p_bal >= 0.65 * max(p_win, 0.05):
                sem_bal_vote = True

    # Bay-level architectural classification (consistent across the entire vertical stack!).
    is_balcony = (
        sem_bal_vote
        or (has_parapet_step and bay_offset >= .5 and w_m >= 1.35 and h_m >= 1.25)
        or (has_parapet_step and parapet_rgb is not None and np.ptp(parapet_rgb) >= 32
            and w_m >= 1.65 and h_m >= 1.4 and bay_offset >= 0)
    )
    kind = "Balcony" if is_balcony else "Window"
    if kind == "Balcony":
        rel_y1 = max(rel_y1, 0.88)
    else:
        parapet_rgb = None

    # Consistent pane count for the bay.
    panes = 1 if w_m < 0.90 else (2 if w_m < 1.85 else (3 if w_m < 2.75 else 4))

    return _Bay(
        x0=float(x0),
        x1=float(x1),
        rel_y0=rel_y0,
        rel_y1=rel_y1,
        kind=kind,
        panes=panes,
        score=peak_act + edge_amp,
        parapet_rgb=parapet_rgb,
        glass_rgb=glass_rgb,
        frame_rgb=frame_rgb,
    )


def _instantiate_bay_openings(
    bays: list[_Bay],
    fused_rgb: np.ndarray,
    gray: np.ndarray,
    activity: np.ndarray,
    visible_mask: np.ndarray,
    floor_bounds: list[int],
    wall_width_m: float,
    wall_height_m: float,
    levels: int,
    camera_ids: list[str],
) -> tuple[list[_Opening], int, int]:
    """Instantiate crisp, bay-aligned openings across upper floors + ground floor.

    Respects visible blank cells (negative evidence), samples per-floor glass &
    shutter variation, and completes occluded cells (including occluded ground
    floors behind trees/cars).
    """
    H, W = visible_mask.shape
    px_x = W / max(wall_width_m, 0.5)
    px_y = H / max(wall_height_m, 0.5)
    openings: list[_Opening] = []
    observed_blank = 0
    inferred_cnt = 0

    n_upper = max(1, levels - 1) if levels >= 2 else 1

    # 1. Upper floors: instantiate each bay across floors with per-floor verification.
    for bay in bays:
        x0, x1 = int(round(bay.x0)), int(round(bay.x1))
        bay_floor_records = []
        obs_count = 0

        for fi in range(n_upper):
            y_lo, y_hi = floor_bounds[fi], floor_bounds[fi + 1]
            fh = float(y_hi - y_lo)
            oy0 = float(np.clip(y_lo + bay.rel_y0 * fh, y_lo + 1.0, y_hi - 4.0))
            oy1 = float(np.clip(y_lo + bay.rel_y1 * fh, oy0 + 3.0, y_hi - 1.0))
            iy0, iy1 = int(round(oy0)), int(round(oy1))

            cell_m = visible_mask[iy0:iy1, x0:x1]
            cell_vis = float(cell_m.mean()) if cell_m.size else 0.0

            if cell_vis >= 0.45:
                sub_act = float(activity[iy0:iy1, x0:x1][cell_m].mean())
                sub_std = float(np.std(gray[iy0:iy1, x0:x1][cell_m]))
                if sub_act >= 9.0 or sub_std >= 14.0:
                    # Observed opening! Sample local glass color, per-floor parapet, shutter/blind, & spandrel.
                    sub_rgb = fused_rgb[iy0:iy1, x0:x1]
                    g_col = _sanitize_glass_color(np.percentile(sub_rgb[cell_m], 28, axis=0))

                    # Per-floor vivid parapet color for balconies (sample true lower 65%-95% parapet band!).
                    floor_parapet = bay.parapet_rgb
                    is_enclosed = False
                    if bay.kind == "Balcony":
                        sp_y0 = iy0 + int(round(0.65 * (iy1 - iy0)))
                        sp_y1 = max(sp_y0 + 2, iy0 + int(round(0.95 * (iy1 - iy0))))
                        sp_y1 = min(iy1, sp_y1)
                        if sp_y1 > sp_y0 + 1:
                            pm = visible_mask[sp_y0:sp_y1, x0:x1]
                            if pm.any() and float(pm.mean()) >= 0.25:
                                fp = _sample_vivid_parapet_color(fused_rgb[sp_y0:sp_y1, x0:x1][pm])
                                if fp is not None:
                                    floor_parapet = fp
                        # Check if upper half is bright/reflective (enclosed glass loggia vs deep dark open balcony).
                        up_m = cell_m[: max(1, (iy1 - iy0) // 2)]
                        if up_m.any() and float(np.median(gray[iy0 : iy0 + up_m.shape[0], x0:x1][up_m])) >= 108.0:
                            is_enclosed = True

                    has_shutter = False
                    shutter_rgb = None
                    if bay.kind == "Window":
                        roi_g = gray[iy0:iy1, x0:x1]
                        mid_r = roi_g.shape[0] // 2
                        if mid_r >= 2:
                            tm, bm = cell_m[:mid_r], cell_m[mid_r:]
                            if tm.any() and bm.any():
                                if float(np.median(roi_g[:mid_r][tm])) > max(130.0, float(np.median(roi_g[mid_r:][bm])) + 28.0):
                                    has_shutter = True
                                    shutter_rgb = np.median(sub_rgb[:mid_r][tm], axis=0).astype(np.float32)

                    # Sample inter-floor spandrel band below this window (if contrasting material exists).
                    spandrel_rgb = None
                    if bay.kind == "Window" and y_hi - iy1 >= 3:
                        sm = visible_mask[iy1:y_hi, x0:x1]
                        if sm.any() and float(sm.mean()) >= 0.40:
                            s_px = fused_rgb[iy1:y_hi, x0:x1][sm]
                            nv = (2.0 * s_px[:, 1] - s_px[:, 0] - s_px[:, 2] < 14.0) & (s_px.mean(axis=1) >= 48.0)
                            if nv.any():
                                spandrel_rgb = np.median(s_px[nv], axis=0).astype(np.float32)

                    bay_floor_records.append((
                        fi, oy0, oy1, True, g_col, has_shutter, shutter_rgb,
                        floor_parapet, is_enclosed, spandrel_rgb,
                        min(0.95, 0.45 + sub_act / 45.0), cell_vis, sub_std,
                    ))
                    obs_count += 1
                else:
                    # Clearly visible blank wall = negative evidence!
                    observed_blank += 1
                    bay_floor_records.append((fi, oy0, oy1, None, None, False, None, bay.parapet_rgb, False, None, 0.0, cell_vis, sub_std))
            else:
                # Occluded cell: candidate for inference if this bay is well-supported on other floors.
                bay_floor_records.append((fi, oy0, oy1, False, bay.glass_rgb, False, None, bay.parapet_rgb, False, None, 0.35, cell_vis, 0.0))

        # Only keep bays that have real observed support (at least 2 floors on multi-storey walls, or 1 on 1-2 storey).
        min_obs = 2 if n_upper >= 3 else 1
        if obs_count < min_obs:
            continue

        # Vertical Markov continuity:
        # 1. Inside a well-supported multi-storey stack (>=40% observed), bridge strictly isolated
        #    1-floor glare/shadow dropouts sandwiched between active floors.
        # 2. On tall towers (n_upper >= 6, >=50% observed), also bridge 2-3 floor tree/shadow gaps
        #    between active upper & lower sections ONLY when the gap is occluded or textured
        #    (cell_vis < 0.85 or sub_std >= 7.5) — NEVER on pristine flat blank concrete walls!
        if n_upper >= 4 and obs_count >= max(3, int(round(0.40 * n_upper))):
            orig_states = [rec[3] for rec in bay_floor_records]
            for idx in range(len(orig_states)):
                if orig_states[idx] is None:
                    prev_ok = idx > 0 and orig_states[idx - 1] is not None
                    next_ok = idx < len(orig_states) - 1 and orig_states[idx + 1] is not None
                    if prev_ok and next_ok:
                        fi, oy0, oy1 = bay_floor_records[idx][:3]
                        bay_floor_records[idx] = (
                            fi, oy0, oy1, False, bay.glass_rgb, False, None,
                            bay.parapet_rgb, False, None, 0.38, 0.0, 0.0,
                        )
                        observed_blank = max(0, observed_blank - 1)
            if n_upper >= 6 and obs_count >= max(4, int(round(0.50 * n_upper))):
                # Find contiguous None runs of length 2..3 bounded on BOTH sides by active floors.
                cur_states = [rec[3] for rec in bay_floor_records]
                i_r = 1
                while i_r < len(cur_states) - 1:
                    if cur_states[i_r] is None and cur_states[i_r - 1] is not None:
                        j_r = i_r
                        while j_r < len(cur_states) and cur_states[j_r] is None:
                            j_r += 1
                        run_len = j_r - i_r
                        if 2 <= run_len <= 3 and j_r < len(cur_states) and cur_states[j_r] is not None:
                            # Bridge only if tree/shadow/texture evidence exists (never pristine flat blank wall!).
                            if all((bay_floor_records[k][11] < 0.85 or bay_floor_records[k][12] >= 7.5) for k in range(i_r, j_r)):
                                for k in range(i_r, j_r):
                                    fi, oy0, oy1 = bay_floor_records[k][:3]
                                    bay_floor_records[k] = (
                                        fi, oy0, oy1, False, bay.glass_rgb, False, None,
                                        bay.parapet_rgb, False, None, 0.36, 0.0, 0.0,
                                    )
                                    observed_blank = max(0, observed_blank - 1)
                        i_r = j_r
                    else:
                        i_r += 1

        for rec in bay_floor_records:
            fi, oy0, oy1, status, g_col, has_shutter, shutter_rgb, f_parapet, is_enc, spandrel_rgb, conf = rec[:11]
            if status is None:
                continue
            if status is False:
                inferred_cnt += 1
            openings.append(_Opening(
                floor_idx=fi,
                x0=bay.x0, y0=oy0, x1=bay.x1, y1=oy1,
                kind=bay.kind,
                panes=bay.panes,
                glass_rgb=g_col if g_col is not None else bay.glass_rgb,
                frame_rgb=bay.frame_rgb,
                observed=bool(status),
                confidence=conf,
                has_shutter=has_shutter,
                shutter_rgb=shutter_rgb,
                has_transom=((oy1 - oy0) / px_y >= 1.45),
                is_enclosed_loggia=is_enc,
                parapet_rgb=f_parapet if bay.kind == "Balcony" else None,
                spandrel_rgb=spandrel_rgb,
                camera_ids=camera_ids[:3] if status else [],
            ))

    # Per-floor bilateral opening symmetry completion:
    # If two bays are exact mirrored partners across u=0.5 and one side has an opening on floor fi
    # while the mirrored partner dropped out due to glare/tree (not pristine flat blank wall), complete it!
    if len(bays) >= 2 and n_upper >= 2:
        tol_pair = max(3.0, 0.35 * px_x)
        bay_pairs: list[tuple[_Bay, _Bay]] = []
        used_p: set[int] = set()
        for i in range(len(bays)):
            if i in used_p:
                continue
            mir_cx = float(W) - bays[i].cx
            for j in range(i + 1, len(bays)):
                if j in used_p:
                    continue
                if abs(bays[j].cx - mir_cx) <= tol_pair and bays[i].kind == bays[j].kind:
                    bay_pairs.append((bays[i], bays[j]))
                    used_p.add(i)
                    used_p.add(j)
                    break
        if bay_pairs:
            op_map: dict[tuple[int, int], _Opening] = {}
            for op in openings:
                if op.floor_idx < n_upper:
                    op_map[(op.floor_idx, int(round(op.cx)))] = op
            mir_added: list[_Opening] = []
            for bi, bj in bay_pairs:
                ci, cj = int(round(bi.cx)), int(round(bj.cx))
                for fi in range(n_upper):
                    oi = op_map.get((fi, ci))
                    oj = op_map.get((fi, cj))
                    if (oi is None) == (oj is None):
                        continue
                    src, dst_b = (oi, bj) if oi is not None else (oj, bi)
                    iy0, iy1 = int(round(src.y0)), int(round(src.y1))
                    ix0, ix1 = int(round(dst_b.x0)), int(round(dst_b.x1))
                    cm = visible_mask[iy0:iy1, ix0:ix1]
                    c_vis = float(cm.mean()) if cm.size else 0.0
                    c_std = float(np.std(gray[iy0:iy1, ix0:ix1][cm])) if cm.any() else 0.0
                    if c_vis < 0.85 or c_std >= 7.5:
                        mir_added.append(_Opening(
                            floor_idx=fi, x0=dst_b.x0, y0=src.y0, x1=dst_b.x1, y1=src.y1,
                            kind=src.kind, panes=src.panes,
                            glass_rgb=src.glass_rgb.copy(), frame_rgb=dst_b.frame_rgb.copy(),
                            observed=False, confidence=0.38,
                            has_transom=src.has_transom,
                            parapet_rgb=src.parapet_rgb.copy() if src.parapet_rgb is not None else None,
                        ))
                        inferred_cnt += 1
            openings.extend(mir_added)

    # 2. Ground floor (separate commercial / entrance / window grammar aligned to upper bays).
    if levels >= 2 and bays:
        gf_idx = levels - 1
        y_lo, y_hi = floor_bounds[gf_idx], floor_bounds[gf_idx + 1]
        fh = float(y_hi - y_lo)
        gf_mask = visible_mask[y_lo:y_hi]
        gf_vis = float(gf_mask.mean()) if gf_mask.size else 0.0
        center_bay_i = min(range(len(bays)), key=lambda i: abs(bays[i].cx - 0.5 * W))

        for bi, bay in enumerate(bays):
            x0, x1 = int(round(bay.x0)), int(round(bay.x1))
            w_m = bay.w / px_x
            cell_m = visible_mask[y_lo:y_hi, x0:x1]
            cell_vis = float(cell_m.mean()) if cell_m.size else 0.0

            if cell_vis >= 0.45:
                sub_act = float(activity[y_lo:y_hi, x0:x1][cell_m].mean())
                sub_std = float(np.std(gray[y_lo:y_hi, x0:x1][cell_m]))
                if sub_act < 9.0 and sub_std < 14.0:
                    observed_blank += 1
                    continue
                g_col = _sanitize_glass_color(np.percentile(fused_rgb[y_lo:y_hi, x0:x1][cell_m], 28, axis=0))
                obs = True
                conf = min(0.92, 0.45 + sub_act / 45.0)
            elif gf_vis < 0.42:
                # Ground floor occluded by trees/cars: infer clean entrance/window aligned under upper bay.
                g_col = bay.glass_rgb
                obs = False
                conf = 0.32
                inferred_cnt += 1
            else:
                # Ground floor mostly visible, this specific bay occluded -> still infer cleanly.
                g_col = bay.glass_rgb
                obs = False
                conf = 0.30
                inferred_cnt += 1

            if bi == center_bay_i and w_m <= 2.4:
                h_px = min(2.30 * px_y, 0.82 * fh)
                w_px = min(max(1.15 * px_x, 0.72 * bay.w), 1.65 * px_x)
                gy1 = float(y_hi - 1)
                gy0 = max(float(y_lo + 1), gy1 - h_px)
                gx0 = max(1.0, bay.cx - 0.5 * w_px)
                gx1 = min(float(W - 1), bay.cx + 0.5 * w_px)
                kind, panes = "Door", (2 if w_px / px_x >= 1.35 else 1)
            elif w_m >= 1.95:
                gy0 = float(y_lo + 0.14 * fh)
                gy1 = float(y_hi - 1)
                gx0, gx1 = bay.x0, bay.x1
                kind, panes = "Storefront", max(2, min(5, int(round(w_m / 1.05))))
            else:
                gy0 = float(y_lo + bay.rel_y0 * fh)
                gy1 = float(min(y_hi - 1, y_lo + min(bay.rel_y1, 0.80) * fh))
                gx0, gx1 = bay.x0, bay.x1
                kind, panes = "Window", bay.panes

            openings.append(_Opening(
                floor_idx=gf_idx,
                x0=gx0, y0=gy0, x1=gx1, y1=gy1,
                kind=kind,
                panes=panes,
                glass_rgb=g_col,
                frame_rgb=bay.frame_rgb,
                observed=obs,
                confidence=conf,
                camera_ids=camera_ids[:3] if obs else [],
            ))

    return openings, observed_blank, inferred_cnt


def _regularize_bays_symmetry_and_rhythm(
    bays: list[_Bay],
    activity: np.ndarray,
    visible_mask: np.ndarray,
    wall_width_m: float,
) -> list[_Bay]:
    """Prune weak narrow noise slivers, quantize uniform bay widths, and snap symmetric pairs."""
    if not bays:
        return bays
    H, W = visible_mask.shape
    px_x = W / max(wall_width_m, 0.5)

    # 1. Prune isolated weak narrow slivers (< 0.72m wide and < 58% of median bay score).
    if len(bays) >= 3:
        med_score = float(np.median([b.score for b in bays]))
        bays = [
            b for b in bays
            if (b.w / px_x >= 0.72) or (b.score >= 0.58 * med_score)
        ]
    if not bays:
        return bays

    # 2. Check bilateral symmetry of the upper-wall opening activity profile.
    col_v = visible_mask.mean(axis=0) >= 0.18
    both_v = col_v & col_v[::-1]
    sym_corr = 0.0
    if int(both_v.sum()) >= max(16, W // 4):
        sig = np.where(col_v, activity.mean(axis=0), 0.0)
        a = sig[both_v] - sig[both_v].mean()
        b = sig[::-1][both_v] - sig[::-1][both_v].mean()
        den = float(np.linalg.norm(a) * np.linalg.norm(b))
        if den > 1e-4:
            sym_corr = float(np.dot(a, b) / den)

    # Snap symmetric bay pairs to exact mirrored centers, widths, and types when symmetric,
    # AND synthesize missing mirrored partners when occluded or shadowed on the opposite side.
    if sym_corr >= 0.42 and len(bays) >= 2:
        tol_sym = 0.52 * px_x
        used = set()
        mirrored_new: list[_Bay] = []
        min_pier = max(2.0, 0.18 * px_x)
        for i in range(len(bays)):
            if i in used:
                continue
            bi = bays[i]
            mir_cx = float(W) - bi.cx
            best_j = None
            best_d = tol_sym
            for j in range(i + 1, len(bays)):
                if j in used:
                    continue
                d = abs(bays[j].cx - mir_cx)
                if d < best_d:
                    best_d, best_j = d, j
            if best_j is not None:
                bj = bays[best_j]
                avg_w = 0.5 * (bi.w + bj.w)
                avg_dist = 0.5 * (abs(bi.cx - 0.5 * W) + abs(bj.cx - 0.5 * W))
                sign_i = -1.0 if bi.cx < 0.5 * W else 1.0
                cxi = 0.5 * W + sign_i * avg_dist
                cxj = 0.5 * W - sign_i * avg_dist
                bi.x0, bi.x1 = max(1.0, cxi - 0.5 * avg_w), min(float(W - 1), cxi + 0.5 * avg_w)
                bj.x0, bj.x1 = max(1.0, cxj - 0.5 * avg_w), min(float(W - 1), cxj + 0.5 * avg_w)
                win_bay = bi if bi.score >= bj.score else bj
                bi.kind = bj.kind = win_bay.kind
                bi.panes = bj.panes = win_bay.panes
                bi.rel_y0 = bj.rel_y0 = 0.5 * (bi.rel_y0 + bj.rel_y0)
                bi.rel_y1 = bj.rel_y1 = 0.5 * (bi.rel_y1 + bj.rel_y1)
                used.add(i)
                used.add(best_j)
            elif abs(bi.cx - 0.5 * W) >= max(0.8 * px_x, 0.6 * bi.w):
                nx0, nx1 = max(1.0, float(W) - bi.x1), min(float(W - 1), float(W) - bi.x0)
                if nx1 - nx0 >= 4.0 and not any(min(nx1, e.x1) - max(nx0, e.x0) > -min_pier for e in bays + mirrored_new):
                    ix0, ix1 = int(round(nx0)), int(round(nx1))
                    sub_m = visible_mask[:, ix0:ix1]
                    cov = float(sub_m.mean()) if sub_m.size else 0.0
                    act_v = float(activity[:, ix0:ix1][sub_m].mean()) if sub_m.any() else 0.0
                    if cov < 0.65 or act_v >= 8.0:
                        mirrored_new.append(_Bay(
                            x0=nx0, x1=nx1, rel_y0=bi.rel_y0, rel_y1=bi.rel_y1,
                            kind=bi.kind, panes=bi.panes, score=bi.score * 0.72,
                            parapet_rgb=bi.parapet_rgb.copy() if bi.parapet_rgb is not None else None,
                            glass_rgb=bi.glass_rgb.copy(), frame_rgb=bi.frame_rgb.copy(),
                        ))
        if mirrored_new:
            bays = sorted(bays + mirrored_new, key=lambda b: b.x0)

    # 3. Quantize bay widths into 1-2 crisp architectural module classes AND lock shared
    #    horizontal lintel/sill datums across all bays of the same kind (eliminating jagged rows!).
    for kind in ("Window", "Balcony"):
        grp = [b for b in bays if b.kind == kind]
        if len(grp) >= 2:
            # Global horizontal datum locking (weighted median lintel & sill elevation).
            y0s = [b.rel_y0 for b in grp]
            y1s = [b.rel_y1 for b in grp]
            med_y0 = float(np.median(y0s))
            med_y1 = float(np.median(y1s))
            for b in grp:
                if abs(b.rel_y0 - med_y0) <= 0.14:
                    b.rel_y0 = med_y0
                if abs(b.rel_y1 - med_y1) <= 0.14:
                    b.rel_y1 = med_y1

        if len(grp) >= 3:
            ws = np.array([b.w for b in grp], dtype=np.float32)
            med_w = float(np.median(ws))
            cv = float(np.std(ws)) / max(med_w, 1.0)
            if cv < 0.28:
                # Single uniform architectural module width for this kind.
                for b in grp:
                    c = b.cx
                    b.x0 = max(1.0, c - 0.5 * med_w)
                    b.x1 = min(float(W - 1), c + 0.5 * med_w)
            else:
                # 2-cluster architectural module quantization (e.g. narrow vs wide windows/balconies).
                c_lo, c_hi = float(np.percentile(ws, 25)), float(np.percentile(ws, 75))
                if c_hi > c_lo * 1.25:
                    for _ in range(4):
                        lbl = np.abs(ws - c_hi) < np.abs(ws - c_lo)
                        if not lbl.any() or lbl.all():
                            break
                        c_lo = float(np.median(ws[~lbl]))
                        c_hi = float(np.median(ws[lbl]))
                    for b in grp:
                        target_w = c_hi if abs(b.w - c_hi) < abs(b.w - c_lo) else c_lo
                        c = b.cx
                        b.x0 = max(1.0, c - 0.5 * target_w)
                        b.x1 = min(float(W - 1), c + 0.5 * target_w)
            # Re-lock pane count cleanly to the quantized architectural module width.
            for b in grp:
                w_m = b.w / px_x
                b.panes = 1 if w_m < 0.90 else (2 if w_m < 1.85 else (3 if w_m < 2.75 else 4))

    # Resolve any tiny overlaps introduced by width quantization while keeping centers crisp.
    bays = sorted(bays, key=lambda b: b.cx)
    min_pier_q = max(1.5, 0.14 * px_x)
    for i in range(len(bays) - 1):
        if bays[i].x1 + min_pier_q > bays[i + 1].x0:
            mid_cut = 0.5 * (bays[i].x1 + bays[i + 1].x0)
            bays[i].x1 = max(bays[i].x0 + 3.0, mid_cut - 0.5 * min_pier_q)
            bays[i + 1].x0 = min(bays[i + 1].x1 - 3.0, mid_cut + 0.5 * min_pier_q)

    # 4. Multi-Gap Periodic Lattice Completion (1x, 2x, 3x missing bays — Müller 2007 / Cohen 2014).
    #    Fills 1-bay, 2-bay, or 3-bay occluded/shadowed holes (for example a shadowed corner bay) on rhythmic facades.
    bays = sorted(bays, key=lambda b: b.x0)
    if len(bays) >= 3:
        gaps = np.diff([b.cx for b in bays])
        # Use lower-half median of gaps so large holes don't inflate the true lattice pitch.
        med_gap = float(np.percentile(gaps, 45))
        if med_gap >= 1.25 * px_x:
            rescued: list[_Bay] = []
            for left_b, right_b in zip(bays, bays[1:]):
                gap = right_b.cx - left_b.cx
                for k_mult in (2, 3, 4):
                    if (k_mult - 0.25) * med_gap <= gap <= (k_mult + 0.35) * med_gap:
                        donor = left_b if left_b.score >= right_b.score else right_b
                        w_use = 0.5 * (left_b.w + right_b.w)
                        for m_idx in range(1, k_mult):
                            mid_cx = left_b.cx + gap * (m_idx / float(k_mult))
                            nx0 = int(round(max(1.0, mid_cx - 0.5 * w_use)))
                            nx1 = int(round(min(float(W - 1), mid_cx + 0.5 * w_use)))
                            if nx1 - nx0 < 4:
                                continue
                            sub_m = visible_mask[:, nx0:nx1]
                            cov = float(sub_m.mean()) if sub_m.size else 0.0
                            act_val = float(activity[:, nx0:nx1][sub_m].mean()) if sub_m.any() else 0.0
                            if cov < 0.62 or act_val >= 8.5:
                                rescued.append(_Bay(
                                    x0=float(nx0), x1=float(nx1),
                                    rel_y0=donor.rel_y0, rel_y1=donor.rel_y1,
                                    kind=donor.kind, panes=donor.panes, score=donor.score * 0.70,
                                    parapet_rgb=donor.parapet_rgb.copy() if donor.parapet_rgb is not None else None,
                                    glass_rgb=donor.glass_rgb.copy(), frame_rgb=donor.frame_rgb.copy(),
                                ))
                        break
            if rescued:
                bays = sorted(bays + rescued, key=lambda b: b.x0)

    return bays


def _apply_bilateral_symmetry_for_occluded_half(
    bays: list[_Bay],
    visible_mask: np.ndarray,
    wall_width_m: float,
) -> list[_Bay]:
    """Mirror clean bays into tree/building-occluded slots on the opposite side of the facade."""
    H, W = visible_mask.shape
    if not bays or W < 24:
        return bays
    mid = W // 2
    left_vis = float(visible_mask[:, :mid].mean())
    right_vis = float(visible_mask[:, mid:].mean())
    px_x = W / max(wall_width_m, 0.5)
    min_pier = max(2.0, 0.20 * px_x)

    # Mirror ANY bay whose mirrored slot is empty and occluded (< 45% visible) whenever
    # there is asymmetric visibility or half-occlusion (for example a tree-covered side of the wall).
    mirrored = list(bays)
    changed = False
    for b in bays:
        nx0, nx1 = float(W - b.x1), float(W - b.x0)
        if nx1 - nx0 < 4.0:
            continue
        if any(min(nx1, e.x1) - max(nx0, e.x0) > -min_pier for e in mirrored):
            continue
        ix0, ix1 = max(0, int(round(nx0))), min(W, int(round(nx1)))
        slot_vis = float(visible_mask[:, ix0:ix1].mean()) if ix1 > ix0 else 0.0
        src_vis = float(visible_mask[:, max(0, int(round(b.x0))) : min(W, int(round(b.x1)))].mean())
        if (slot_vis < 0.36 and src_vis >= 0.22) or (
            max(left_vis, right_vis) >= 0.22 and min(left_vis, right_vis) < 0.28 and slot_vis < 0.45
        ):
            mirrored.append(_Bay(
                x0=nx0, x1=nx1, rel_y0=b.rel_y0, rel_y1=b.rel_y1,
                kind=b.kind, panes=b.panes, score=b.score,
                parapet_rgb=b.parapet_rgb.copy() if b.parapet_rgb is not None else None,
                glass_rgb=b.glass_rgb.copy(), frame_rgb=b.frame_rgb.copy(),
            ))
            changed = True

    return sorted(mirrored, key=lambda b: b.x0) if changed else bays


# ---------------------------------------------------------------------------
# Stage 4: 3D Architectural Element Assembly, Pieces & Cross-Facade Transfer
# ---------------------------------------------------------------------------

def _surface_offset_at(facade, u: float, v: float) -> float:
    """Return the exact 3D relief offset_m of the wall surface at normalized (u, v)."""
    u_c = float(np.clip(u, 0.0, 1.0))
    v_c = float(np.clip(v, 0.0, 1.0))
    for p in getattr(facade, "pieces", None) or []:
        if p.u0 - 1e-4 <= u_c <= p.u1 + 1e-4 and p.v0 - 1e-4 <= v_c <= p.v1 + 1e-4:
            return float(p.offset_m)
    for s in reversed(getattr(facade, "relief_sections", None) or []):
        if s.u0 - 1e-4 <= u_c <= s.u1 + 1e-4 and s.v0 - 1e-4 <= v_c <= s.v1 + 1e-4:
            return float(s.offset_m)
    return 0.0


def _emit_split_horizontal_trim(
    building_id: str,
    facade,
    v: float,
    height_m: float,
    depth_m: float,
    color_rgb: list[int],
    tag: str,
    seq_start: int,
    source_camera_ids: list[str],
    fit_confidence: float = 0.72,
    overhang_factor: float = 1.002,
) -> list[FacadeElementPlacement]:
    """Emit a horizontal trim band split cleanly at every 3D relief depth step along u."""
    v_c = float(np.clip(v, 0.001, 0.999))
    # Collect u-spans at elevation v_c from facade.pieces (already split by relief_sections).
    row_pieces = [
        p for p in (getattr(facade, "pieces", None) or [])
        if p.v0 - 1e-4 <= v_c <= p.v1 + 1e-4
    ]
    if not row_pieces:
        return [FacadeElementPlacement(
            id=f"{building_id}-v2-{facade.index}-{tag}-{seq_start}",
            facade_index=facade.index,
            u=0.5,
            v=v,
            width=facade.length * overhang_factor,
            height=height_m,
            surface_offset_m=_surface_offset_at(facade, 0.5, v_c),
            depth=depth_m,
            category="Trim",
            family="trim",
            model_id="grid-Trim",
            rectangular=True,
            color_rgb=color_rgb,
            source_camera_ids=source_camera_ids,
            source="fitted",
            fit_confidence=fit_confidence,
        )]
    row_pieces.sort(key=lambda p: p.u0)
    # Merge adjacent pieces with the same offset_m.
    spans: list[tuple[float, float, float]] = []
    for p in row_pieces:
        if spans and abs(spans[-1][2] - p.offset_m) < 0.02 and abs(spans[-1][1] - p.u0) < 0.02:
            spans[-1] = (spans[-1][0], p.u1, spans[-1][2])
        else:
            spans.append((p.u0, p.u1, float(p.offset_m)))
    out: list[FacadeElementPlacement] = []
    for idx, (u0, u1, off_m) in enumerate(spans):
        span_w = max(0.2, (u1 - u0) * facade.length * (overhang_factor if len(spans) == 1 else 1.0))
        out.append(FacadeElementPlacement(
            id=f"{building_id}-v2-{facade.index}-{tag}-{seq_start + idx}",
            facade_index=facade.index,
            u=0.5 * (u0 + u1),
            v=v,
            width=span_w,
            height=height_m,
            surface_offset_m=off_m,
            depth=depth_m,
            category="Trim",
            family="trim",
            model_id="grid-Trim",
            rectangular=True,
            color_rgb=color_rgb,
            source_camera_ids=source_camera_ids,
            source="fitted",
            fit_confidence=fit_confidence,
        ))
    return out


def _arch_rise(gray, visible):
    """Fit the upper contour of a dark portal to a half ellipse."""
    h,w = gray.shape
    if min(h,w) < 10 or visible.mean() < .75:
        return 0.
    lo,hi = np.percentile(gray[visible],[20,90])
    if hi-lo < 30:
        return 0.
    dark = (gray < (lo+hi)/2) & visible
    if dark[h//2:].mean() < .55:
        return 0.
    x = np.linspace(-1,1,w)
    keep = dark.any(0) & (abs(x)<.98)
    if keep.mean() < .8:
        return 0.
    curve = 1-np.sqrt(1-x[keep]**2)
    top = dark.argmax(0)[keep]
    rise,base = np.polyfit(curve,top,1)
    if .2*h <= rise <= .85*h and np.mean(abs(top-base-rise*curve)) < .07*h:
        return float(rise/h)
    return 0.


def _emit_opening_elements(
    building_id: str,
    facade,
    wall_height_m: float,
    shape: tuple[int, int],
    opening: _Opening,
    seq_start: int,
) -> list[FacadeElementPlacement]:
    """Convert a placed opening into crisp multi-part 3D architectural elements."""
    H, W = shape
    out: list[FacadeElementPlacement] = []

    def add_box(
        cx: float, cy: float, w_px: float, h_px: float,
        rgb: np.ndarray | list[int], depth: float,
        kind: str = "Trim", observed: bool = False,
    ) -> None:
        a, b = max(0.0, cx - 0.5 * w_px), min(float(W), cx + 0.5 * w_px)
        c, d = max(0.0, cy - 0.5 * h_px), min(float(H), cy + 0.5 * h_px)
        if b - a < 0.5 or d - c < 0.5:
            return
        u = (a + b) / (2.0 * W)
        v = 1.0 - (c + d) / (2.0 * H)
        base_off = _surface_offset_at(facade, u, v)
        family = {
            "Window": "window",
            "Storefront": "window",
            "Door": "door",
            "Balcony": "projection",
        }.get(kind, "trim")
        out.append(FacadeElementPlacement(
            id=f"{building_id}-v2-{facade.index}-{seq_start + len(out)}",
            facade_index=facade.index,
            u=u,
            v=v,
            width=(b - a) * facade.length / W,
            height=(d - c) * wall_height_m / H,
            surface_offset_m=base_off,
            depth=depth,
            category=kind,
            family=family,
            model_id="grid-" + ("Window" if kind == "Storefront" else kind),
            rectangular=True,
            color_rgb=_clamp_color(np.asarray(rgb, dtype=np.float32)),
            source_camera_ids=list(opening.camera_ids),
            source="fitted" if observed else "inferred",
            fit_confidence=round(opening.confidence if observed else 0.30, 3),
        ))

    cx, cy, w, h = opening.cx, opening.cy, opening.w, opening.h
    frame = opening.frame_rgb
    glass = opening.glass_rgb
    h_m = h * wall_height_m / float(H)

    # Outer architectural casing, dark shadow reveal pocket, & crisp glazing.
    add_box(cx, cy, w, h, frame, 0.075, opening.kind, opening.observed)
    if opening.arch_rise and out:
        add_box(cx, cy, w*.88, h*.94, glass, .105)
        for e in out:
            du,dv = e.width/(2*facade.length), e.height/(2*wall_height_m)
            e.rectangular = False
            e.outline_uv = [[e.u-du,e.v-dv],[e.u+du,e.v-dv]] + [
                [e.u+du*math.cos(t), e.v+dv-2*dv*opening.arch_rise*(1-math.sin(t))]
                for t in np.linspace(0,math.pi,19)]
        return out
    # Dark inner shadow-reveal pocket creates genuine 3D recessed window depth from every angle.
    reveal_col = np.clip(glass * 0.62, 16, 58)
    add_box(cx, cy, w * 0.92, h * 0.90, reveal_col, 0.088)
    add_box(cx, cy, w * (1-2*opening.inset), h * (1-2*opening.inset), glass, 0.095)

    for fraction in opening.dividers:
        add_box(cx+w*(fraction-.5), cy, max(.6, w*.032), h*.91, frame, .115)
    if opening.transom is not None:
        add_box(cx, cy+h*(opening.transom-.5), w*.9, max(.6,h*.03), frame, .115)

    if opening.kind == "Balcony":
        start = len(out)
        # Unified, crisp European modernist 3D loggia/balcony assembly:
        # cantilevered concrete floor slab, ceiling soffit, side privacy walls,
        # vivid solid parapet wall, crisp top handrail cap, & recessed multi-pane balcony doors.
        parapet_col = opening.parapet_rgb if opening.parapet_rgb is not None else (0.58 * frame + 0.42 * glass)
        slab_col = np.clip(0.55 * frame + 0.45 * np.array([216.0, 213.0, 206.0], dtype=np.float32), 152, 238)
        rail_col = np.clip(glass * 0.62, 24, 78)
        for side in (-1, 1):
            add_box(cx + side * w * 0.48, cy + h * 0.02, max(1.4, w * 0.058), h * 0.96, slab_col * 0.94, 0.82)
        # Solid vivid parapet wall + crisp top handrail cap right along parapet top
        add_box(cx, cy + h * (.47-opening.panel_fraction/2), w * 1.01, h * opening.panel_fraction, parapet_col, 0.86)
        out[-1].id += "-balparapet"
        add_box(cx, cy + h * (.45-opening.panel_fraction), w * 1.02, max(1.2, h * 0.036), rail_col, 0.90)
        # Thick projecting cantilevered concrete floor slab & top ceiling soffit
        add_box(cx, cy + h * 0.48, w * 1.08, max(1.6, h * 0.088), slab_col, 0.92)
        add_box(cx, cy - h * 0.47, w * 1.05, max(1.3, h * 0.066), slab_col * 0.94, 0.86)
        for part in out[start:]:
            part.depth *= opening.projection/.86
    elif opening.kind == "Door":
        # Architectural entrance portal: transom bar, deep 1.15m concrete canopy, & side cheek trim.
        add_box(cx, cy - h * 0.24, w * 0.92, max(1.1, h * 0.042), frame * 0.90, 0.115)
        add_box(cx, cy - h * 0.48, w * 1.22, max(1.7, h * 0.095), np.clip(frame * 0.92, 130, 232), 1.15)
        for side in (-1, 1):
            add_box(cx + side * w * 0.54, cy - h * 0.24, max(1.1, w * 0.065), h * 0.48, frame * 0.88, 0.26)
    elif opening.kind == "Storefront":
        # Commercial storefront: crisp transom mullion + deep contrasting signboard fascia + awning ledge.
        add_box(cx, cy - h * 0.24, w * 0.94, max(1.1, h * 0.045), frame * 0.85, 0.115)
        add_box(cx, cy - h * 0.48, w * 1.06, max(1.6, h * 0.095), np.clip(frame * 0.78, 70, 215), 0.42)
    else:
        # True 3D recessed window: crisp projecting sill + dark under-sill shadow + top lintel + transom.
        add_box(cx, cy + h * 0.48, w * 1.10, max(1.3, h * 0.085), frame * 0.96, 0.18)
        add_box(cx, cy + h * 0.54, w * 1.06, max(0.8, h * 0.036), reveal_col, 0.10)
        add_box(cx, cy - h * 0.48, w * 1.06, max(1.1, h * 0.062), frame * 0.98, 0.13)
        if opening.has_shutter:
            s_col = opening.shutter_rgb if opening.shutter_rgb is not None else (frame * 0.96)
            add_box(cx, cy - h * 0.21, w * 0.88, h * 0.42, s_col, 0.12)
        if opening.spandrel_rgb is not None:
            # Subtle flush spandrel panel below sill when photo shows contrasting spandrel cladding.
            add_box(cx, cy + h * 0.72, w * 0.96, h * 0.34, opening.spandrel_rgb, 0.035)

    return out


def _build_facade_pieces_v2(
    floor_bounds: list[int],
    floor_colors: list[np.ndarray],
    edges: list[int],
    choices: list[int],
    shape: tuple[int, int],
    facade_length: float,
    fused_rgb: np.ndarray,
    visible_mask: np.ndarray,
    openings: list[_Opening],
) -> list[FacadePiece]:
    """Emit crisp per-floor, per-relief-section wall pieces with local material tones."""
    rows, cols = shape
    wall_vis = visible_mask.copy()
    for op in openings:
        wall_vis[max(0, int(op.y0)) : min(rows, int(op.y1)),
                 max(0, int(op.x0)) : min(cols, int(op.x1))] = False

    pieces: list[FacadePiece] = []
    # Exclude excess-green foliage bleed, sky blowout, & deep cast-shadow pixels when sampling wall tones.
    r_ch, g_ch, b_ch = fused_rgb[:, :, 0], fused_rgb[:, :, 1], fused_rgb[:, :, 2]
    lum_ch = (r_ch + g_ch + b_ch) / 3.0
    non_foliage = ~foliage_mask(fused_rgb) & (lum_ch >= 52.0) & (lum_ch <= 238.0)
    clean_wall_vis = wall_vis & non_foliage

    for (top, bot), f_rgb in zip(zip(floor_bounds, floor_bounds[1:]), floor_colors):
        for left, right, choice in zip(edges, edges[1:], choices):
            span_m = facade_length * (right - left) / float(cols)
            parts = max(1, int(round(span_m / 6.5)))
            cuts = np.rint(np.linspace(left, right, parts + 1)).astype(int)
            for start, end in zip(cuts, cuts[1:]):
                if end <= start:
                    continue
                area = np.s_[top:bot, start:end]
                sup = clean_wall_vis[area]
                raw_sup = visible_mask[area]
                col = f_rgb
                if sup.any() and float(sup.mean()) >= 0.34:
                    px = fused_rgb[area][sup]
                    p_lum = px.mean(axis=1)
                    hi_sel = p_lum >= np.percentile(p_lum, 45)
                    sampled = np.median(px[hi_sel], axis=0) if hi_sel.any() else np.median(px, axis=0)
                    # Only deviate from clean floor color when a genuine material change (e.g. brick wing) exists.
                    if float(np.linalg.norm(sampled - f_rgb)) >= 22.0:
                        col = 0.45 * f_rgb + 0.55 * sampled
                    else:
                        col = 0.80 * f_rgb + 0.20 * sampled
                pieces.append(FacadePiece(
                    u0=start / float(cols),
                    u1=end / float(cols),
                    v0=1.0 - bot / float(rows),
                    v1=1.0 - top / float(rows),
                    offset_m=OFFSETS[choice],
                    color_rgb=_clamp_color(col),
                    coverage=round(float(raw_sup.mean()) if raw_sup.size else 0.0, 4),
                ))
    return pieces


def _render_wall_preview(
    shape: tuple[int, int],
    floor_bounds: list[int],
    floor_colors: list[np.ndarray],
    openings: list[_Opening],
) -> np.ndarray:
    rows, cols = shape
    img = np.zeros((rows, cols, 3), dtype=np.uint8)
    for (top, bot), col in zip(zip(floor_bounds, floor_bounds[1:]), floor_colors):
        img[top:bot] = _clamp_color(col)
    for op in openings:
        x0, x1 = max(0, int(round(op.x0))), min(cols, int(round(op.x1)))
        y0, y1 = max(0, int(round(op.y0))), min(rows, int(round(op.y1)))
        if x1 > x0 and y1 > y0:
            img[y0:y1, x0:x1] = _clamp_color(op.glass_rgb)
            if op.kind == "Balcony" and op.parapet_rgb is not None:
                py0 = y0 + int(round(0.62 * (y1 - y0)))
                img[py0:y1, x0:x1] = _clamp_color(op.parapet_rgb)
    return img


def _inherit_horizontal_bands(donor, wall_col, coverage: float) -> list[FacadePiece]:
    """Flat wall pieces for an unobserved face, keeping the donor's full-width horizontal bands
    (crown, ground-floor base) that are independent of bay layout; gaps get the body colour."""
    bands = sorted((p for p in (donor.pieces or []) if p.u0 <= 0.01 and p.u1 >= 0.99
                    and p.v1 - p.v0 < 0.6 and (p.v0 <= 0.01 or p.v1 >= 0.99)), key=lambda p: p.v0)
    pieces, cursor = [], 0.0
    for b in bands:
        if b.v0 > cursor + 1e-3:
            pieces.append(FacadePiece(u0=0.0, u1=1.0, v0=cursor, v1=b.v0, offset_m=0.0,
                                      color_rgb=_clamp_color(wall_col), coverage=coverage))
        v0 = max(b.v0, cursor)
        if b.v1 > v0 + 1e-3:
            pieces.append(FacadePiece(u0=0.0, u1=1.0, v0=v0, v1=b.v1, offset_m=b.offset_m,
                                      color_rgb=list(b.color_rgb), coverage=coverage))
        cursor = max(cursor, b.v1)
    if cursor < 1.0 - 1e-3:
        pieces.append(FacadePiece(u0=0.0, u1=1.0, v0=cursor, v1=1.0, offset_m=0.0,
                                  color_rgb=_clamp_color(wall_col), coverage=coverage))
    return pieces


def _transfer_unobserved_facades(
    building,
    wall_fits: dict[int, _WallFit],
    height_m: float,
) -> int:
    """Mirror/copy high-confidence layouts onto hidden or heavily tree-occluded walls."""
    transferred = 0
    replaced: set[int] = set()   # faces whose layout was just replaced by a donor/tiled layout
    observed_faces = [
        f for f in building.facades
        if f.index in wall_fits and len([o for o in wall_fits[f.index].openings if o.observed]) >= 2
    ]
    if not observed_faces:
        return 0

    # Harmonize building-wide wall color from well-observed faces (prevents tree-gap whiteout).
    well_obs_cols = [
        wall_fits[f.index].baseline_rgb
        for f in building.facades
        if f.index in wall_fits and f.coverage >= 0.42
    ]
    consensus_wall = np.median(well_obs_cols, axis=0).astype(np.float32) if well_obs_cols else None

    for target in building.facades:
        t_fit = wall_fits.get(target.index)
        t_obs = sum(o.observed for o in t_fit.openings) if t_fit else 0
        # Allow replacement when target is hidden (<14%) OR heavily tree-occluded (<26% with few obs).
        if t_fit and target.coverage >= 0.26:
            continue
        if t_fit and target.coverage >= 0.14 and t_obs >= 8:
            continue
        if target.length < 3.0:
            continue

        donor = None
        mirror_u = True
        best_score = -1.0
        for cand in observed_faces:
            if cand.index == target.index:
                continue
            if cand.coverage < max(0.35, target.coverage + 0.20):
                continue
            dot = float(target.normal[0] * cand.normal[0] + target.normal[1] * cand.normal[1])
            ratio = target.length / max(cand.length, 0.5)
            obs_cnt = sum(o.observed for o in wall_fits[cand.index].openings)
            if obs_cnt < max(4, t_obs * 2):
                continue
            if dot < -0.90 and 0.78 <= ratio <= 1.28:
                sc = 100.0 + obs_cnt - 20.0 * abs(1.0 - ratio)
                if sc > best_score:
                    best_score, donor, mirror_u = sc, cand, True
            elif len(building.facades) == 4 and abs(dot) < 0.15 and 0.82 <= ratio <= 1.22:
                sc = 50.0 + obs_cnt - 20.0 * abs(1.0 - ratio)
                if sc > best_score:
                    best_score, donor, mirror_u = sc, cand, False

        if donor is None and target.coverage < 0.14 and observed_faces:
            # Scale-invariant fallback: tile the best-observed face's physical bay module across a hidden
            # wall of any length or orientation, keeping window widths in metres. Marked inferred.
            cand = max(observed_faces, key=lambda c: (sum(o.observed for o in wall_fits[c.index].openings)
                                                      + 20.0 * float(c.normal[0] * target.normal[0]
                                                                     + c.normal[1] * target.normal[1] < 0)))
            d_fit = wall_fits[cand.index]
            dh, dw = d_fit.shape
            tw = max(8, int(round(dw * target.length / max(cand.length, 0.5))))
            tiled: list[_Opening] = []
            for k in range(int(math.ceil(tw / float(dw)))):
                for op in d_fit.openings:
                    x0, x1 = op.x0 + k * dw, op.x1 + k * dw
                    if x1 > tw - 1:
                        continue
                    tiled.append(_Opening(
                        floor_idx=op.floor_idx, x0=float(x0), y0=op.y0, x1=float(x1), y1=op.y1,
                        kind=op.kind, panes=op.panes, glass_rgb=op.glass_rgb.copy(),
                        frame_rgb=op.frame_rgb.copy(), observed=False, confidence=0.28,
                        parapet_rgb=op.parapet_rgb.copy() if op.parapet_rgb is not None else None,
                    ))
            from .facade_detail_v2 import dedupe_openings
            dedupe_openings(tiled)
            if tiled:
                building.facade_elements = [
                    e for e in building.facade_elements
                    if e.facade_index != target.index or e.source == "manual" or e.mount != "facade"
                ]
                wall_col = consensus_wall if consensus_wall is not None else d_fit.baseline_rgb
                target.main_color_rgb = _clamp_color(wall_col)
                target.floor_edges_v = list(cand.floor_edges_v)
                target.pieces = _inherit_horizontal_bands(cand, wall_col, target.coverage)
                seq = len(building.facade_elements)
                for op in tiled:
                    elems = _emit_opening_elements(building.id, target, height_m, (dh, tw), op, seq)
                    building.facade_elements.extend(elems)
                    seq += len(elems)
                transferred += len(tiled)
                replaced.add(target.index)
            continue

        if donor is None:
            # Even without layout transfer, harmonize wall color if heavily occluded.
            if t_fit and consensus_wall is not None and target.coverage < 0.30:
                blended = 0.75 * consensus_wall + 0.25 * t_fit.baseline_rgb
                target.main_color_rgb = _clamp_color(blended)
                for p in target.pieces:
                    p.color_rgb = _clamp_color(blended)
            continue

        # Remove sparse noisy elements on the heavily occluded face before transferring clean donor layout.
        building.facade_elements = [
            e for e in building.facade_elements
            if e.facade_index != target.index or e.source == "manual" or e.mount != "facade"
        ]

        d_fit = wall_fits[donor.index]
        dh, dw = d_fit.shape
        cloned_ops: list[_Opening] = []
        for op in d_fit.openings:
            nx0 = (dw - op.x1) if mirror_u else op.x0
            nx1 = (dw - op.x0) if mirror_u else op.x1
            cloned_ops.append(_Opening(
                floor_idx=op.floor_idx,
                x0=float(nx0), y0=op.y0, x1=float(nx1), y1=op.y1,
                kind=op.kind,
                panes=op.panes,
                glass_rgb=op.glass_rgb.copy(),
                frame_rgb=op.frame_rgb.copy(),
                observed=False,
                confidence=0.32,
                parapet_rgb=op.parapet_rgb.copy() if op.parapet_rgb is not None else None,
            ))

        from .facade_detail_v2 import dedupe_openings
        dedupe_openings(cloned_ops)
        wall_col = consensus_wall if consensus_wall is not None else d_fit.baseline_rgb
        target.main_color_rgb = _clamp_color(wall_col)
        target.floor_edges_v = list(donor.floor_edges_v)
        target.pieces = [
            FacadePiece(
                u0=(1.0 - p.u1) if mirror_u else p.u0,
                u1=(1.0 - p.u0) if mirror_u else p.u1,
                v0=p.v0, v1=p.v1,
                offset_m=p.offset_m,
                color_rgb=list(p.color_rgb),
                coverage=target.coverage,
            )
            for p in donor.pieces
        ]
        target.relief_sections = [
            FacadeReliefSection(
                u0=(1.0 - s.u1) if mirror_u else s.u0,
                u1=(1.0 - s.u0) if mirror_u else s.u1,
                v0=s.v0, v1=s.v1,
                offset_m=s.offset_m,
                source_camera_ids=[],
            )
            for s in donor.relief_sections
        ]
        seq = len(building.facade_elements)
        for op in cloned_ops:
            elems = _emit_opening_elements(building.id, target, height_m, (dh, dw), op, seq)
            building.facade_elements.extend(elems)
            seq += len(elems)
        transferred += len(cloned_ops)
        replaced.add(target.index)

    # Partial cross-face missing-bay rescue on 4-sided symmetric towers/blocks:
    # If an observed face (for example an oblique face) has far fewer bays (< 65%) than its parallel
    # opposite face of matching length due to trees/shadows, inject ONLY the non-overlapping
    # missing bays from the fuller opposite face!
    for target in building.facades:
        t_fit = wall_fits.get(target.index)
        if target.index in replaced or not t_fit or target.length < 6.0 or len(t_fit.bays) == 0:
            continue
        th, tw = t_fit.shape
        t_px_x = tw / max(target.length, 0.5)
        min_gap_px = max(3.0, 0.35 * t_px_x)
        best_opp = None
        for cand in observed_faces:
            if cand.index == target.index:
                continue
            dot = float(target.normal[0] * cand.normal[0] + target.normal[1] * cand.normal[1])
            ratio = target.length / max(cand.length, 0.5)
            d_fit = wall_fits[cand.index]
            if dot < -0.92 and 0.88 <= ratio <= 1.14 and len(d_fit.bays) >= max(len(t_fit.bays) + 2, int(round(1.45 * len(t_fit.bays)))):
                if best_opp is None or len(d_fit.bays) > len(wall_fits[best_opp.index].bays):
                    best_opp = cand
        if best_opp is None:
            continue
        d_fit = wall_fits[best_opp.index]
        dh, dw = d_fit.shape
        seq = len(building.facade_elements)
        for op in d_fit.openings:
            # Mirror u from opposite face onto target face coordinates.
            nx0 = (1.0 - op.x1 / float(dw)) * tw
            nx1 = (1.0 - op.x0 / float(dw)) * tw
            ny0 = (op.y0 / float(dh)) * th
            ny1 = (op.y1 / float(dh)) * th
            if any(
                abs(e.floor_idx - op.floor_idx) == 0 and min(nx1, e.x1) - max(nx0, e.x0) > -min_gap_px
                for e in t_fit.openings
            ):
                continue
            cloned = _Opening(
                floor_idx=op.floor_idx,
                x0=float(nx0), y0=float(ny0), x1=float(nx1), y1=float(ny1),
                kind=op.kind, panes=op.panes,
                glass_rgb=op.glass_rgb.copy(), frame_rgb=op.frame_rgb.copy(),
                observed=False, confidence=0.35, has_transom=op.has_transom,
                parapet_rgb=op.parapet_rgb.copy() if op.parapet_rgb is not None else None,
            )
            t_fit.openings.append(cloned)
            elems = _emit_opening_elements(building.id, target, height_m, (th, tw), cloned, seq)
            building.facade_elements.extend(elems)
            seq += len(elems)
            transferred += 1

    return transferred


# ---------------------------------------------------------------------------
# Main v2 Entry Point
# ---------------------------------------------------------------------------

def _skyline_spans(face, views, height, sem, color):
    from .facade_mass import compose_views, skyline, roof_lines, SCALE
    from .facade_reconstructor import _extended_walls
    from .models import RoofSpan

    samples = list(_extended_walls(face, views, height))
    if not samples:
        return []
    (_, view, rgb, mask), _ = compose_views(samples)
    mask = mask.astype(bool).copy()
    h = round(height*SCALE)
    w = mask.shape[1]
    if sem is not None:
        mask[-h:] &= cv2.resize(sem.bg_prob, (w,h)) < .8
    fit = skyline(cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2GRAY), mask, rgb)
    if not fit or fit[2] < .48:
        return []
    y, pts, _ = fit
    lines = roof_lines(pts,w,h)
    if not lines or np.ptp([.5*(l+r) for _,_,l,r in lines]) < .85:
        return []
    if not any(abs(y[x+SCALE]-y[x]) >= SCALE for x in range(w-SCALE)):
        return []
    result = []
    for a,b,l,r in lines:
        off = _surface_offset_at(face,(a+b)/(2*w),.999)
        result.append(RoofSpan(u0=a/w,u1=b/w,left_m=l,right_m=r,offset_m=off,
            canopy_m=off+.45,color_rgb=_clamp_color(color),source_camera_id=view.id))
    return result


def reconstruct_building_facades_v2(
    building,
    cameras_by_id,
    scene=None,
    depth_cache=None,
    max_distance=100.0,
):
    """Generic bottom-up architectural facade reconstruction (v2)."""
    from .facade_reconstructor import (
        _front_views,
        _load_views,
        _sample,
        _sample_planes,
        _source_disagreement,
        _wall_points,
        _wall_samples,
    )

    result = building.model_copy(deep=True)
    result.v2_volumes = []
    result.v2_terraces = []
    result.v2_voids = []
    result.v2_materials = {}
    result.v2_shell = []
    result.fitted_axes = {}
    cache = depth_cache if depth_cache is not None else {}
    views = _load_views(result, cameras_by_id, scene, cache, max_distance)
    height = max(2.0, float(result.height))
    base_levels = max(1, min(32, int(round(result.levels or height / 3.1))))

    result.facade_elements = [item for item in result.facade_elements if item.source == "manual"]
    result.facade_fit_quality = None
    result.facade_completion = None
    result.atlas_url = None

    # Pass 1: Coarse multi-view relief fitting, mapped onto high-res metric wall canvases.
    observations = []
    coarse_layouts = []
    for facade in result.facades:
        # High-resolution adaptive horizontal canvas (up to 640px on ultra-long 100m+ urban slabs).
        ppm = _canvas_px_per_m(facade, views, height)
        scale_up = ppm / TARGET_PX_PER_M
        max_cols = int((640 if facade.length >= 45.0 else 440) * scale_up)
        cols = int(np.clip(round(facade.length * ppm), 96, max_cols))
        rows = int(np.clip(round(height * ppm), 96, int(420 * scale_up)))
        shape = (rows, cols)
        aspect = max(0.25, min(4.0, facade.length / height))
        c_shape = (max(80, min(192, base_levels * 8)), max(48, min(180, round(120 * aspect))))
        c_evidence = _sample_planes(facade, views, height, c_shape)
        observations.append((facade, shape, c_shape))
        if c_evidence:
            cams, colors, weights = c_evidence
            if len(colors) == len(OFFSETS):
                coarse_layouts.append(fit_relief(facade, cams, colors, weights))
            else:
                coarse_layouts.append(([0, c_shape[1]], [0]))
        else:
            coarse_layouts.append(([0, c_shape[1]], [0]))

    result.fitted_footprint_local = fitted_outline(result.facades, coarse_layouts)
    if not result.fitted_footprint_local:
        coarse_layouts = [([0, c_shape[1]], [0]) for _, _, c_shape in observations]

    layouts = []
    for (_, shape, c_shape), (c_edges, choices) in zip(observations, coarse_layouts):
        scale_x = shape[1] / float(max(1, c_shape[1]))
        hi_edges = [0] + [int(np.clip(round(e * scale_x), 1, shape[1] - 1)) for e in c_edges[1:-1]] + [shape[1]]
        layouts.append((hi_edges, choices))

    def _sample_active_planes(facade, shape, choices):
        samples = _wall_samples(facade, views, height, shape)
        if not samples:
            return None
        cams = [item[1] for item in samples]
        active_inc = {v.id: inc for v, inc in _front_views(facade, views)}
        needed = sorted(set(choices))
        plane_rgb = {0: np.stack([item[2] for item in samples])}
        plane_w = {0: np.stack([item[3] for item in samples])}
        for ch in needed:
            if ch == 0:
                continue
            pts = _wall_points(facade, height, shape, OFFSETS[ch])
            sampled = [
                _sample(pts, v, active_inc[v.id], tolerance=1.35, facade_index=facade.index)
                for v in cams
            ]
            rgbs, ws = zip(*sampled)
            plane_rgb[ch] = np.stack(rgbs)
            plane_w[ch] = np.stack(ws)
        return cams, plane_rgb, plane_w

    # Pass 2: Per-wall shift-aligned fusion, vertical-bay parsing, and element assembly.
    wall_colors: list[np.ndarray] = []
    wall_fits: dict[int, _WallFit] = {}
    equipment_views: dict[int, object] = {}

    total_observed = 0
    total_blank = 0
    total_inferred = 0
    totals = np.zeros(4, dtype=np.float64)
    structures = np.zeros(3, dtype=np.float64)
    photo_error = 0.0
    photo_pairs = 0

    for (facade, shape, _), (edges, choices) in zip(observations, layouts):
        facade._visibility_v2 = None
        facade.color_vote_confidence = 0.0
        facade.texture_url = None
        facade.completion_texture_url = None
        facade.evidence_texture_url = None
        facade.return_texture_url = None
        facade.return_texture_grid = []
        facade.reference_fill = {}
        facade.wing_offset_m = 0.0
        facade.depth_inliers = 0
        facade.depth_donor_face = None
        facade.joined_corners = False
        facade.roof_spans = []
        facade.cross_roof = []
        facade.cross_roof_camera = None
        facade.cross_roof_corner = None
        facade.relief_sections = []

        sampled_planes = _sample_active_planes(facade, shape, choices)
        if not sampled_planes:
            facade.main_color_rgb = None
            facade.coverage = 0.0
            facade.source_camera_ids = []
            continue

        cams, plane_rgb, plane_w = sampled_planes
        rgb_plane = plane_rgb[0].copy()
        w_plane = plane_w[0].copy()
        for left, right, ch in zip(edges, edges[1:], choices):
            if ch != 0:
                rgb_plane[:, :, left:right] = plane_rgb[ch][:, :, left:right]
                w_plane[:, :, left:right] = plane_w[ch][:, :, left:right]

        view_transforms: list = []
        aligned_rgb, aligned_w, fused_rgb, fused_w, _ = _align_and_fuse_views(
            rgb_plane, w_plane, facade.length, height, transforms_out=view_transforms,
        )
        vis_mask = fused_w > 0.08
        contributors = [c.id for c, w in zip(cams, aligned_w) if np.any(w > 0)]
        best_idx = int(np.argmax(aligned_w.reshape(len(cams), -1).sum(axis=1)))
        best_view = cams[best_idx]
        equipment_views[facade.index] = best_view

        # Run tiled SegFormer-CMP semantic parser + LSD architectural line detector on this wall.
        sem = _facade_semantics(
            facade, height, shape, cams, edges, choices, w_plane, aligned_w, view_transforms,
            fused_rgb, vis_mask,
        )

        wall_levels = _infer_levels_v2(fused_rgb, fused_w, height, result.levels, sem=sem)
        floor_bounds = _solve_floor_bounds_v2(fused_rgb, fused_w, wall_levels)

        rows, cols = shape
        gray, _, global_wall, activity, abs_gx, signed_gy = _compute_wall_cue_maps(
            fused_rgb, vis_mask, facade.length, sem=sem,
        )
        lsd_vert, lsd_horiz = _extract_lsd_profiles(gray, vis_mask, facade.length, height)
        # Reinforce vertical jamb gradients with LSD straight vertical line density.
        if lsd_vert.max() > 0:
            abs_gx = abs_gx + (lsd_vert[None, :] * 18.0) * vis_mask

        bays = _discover_vertical_bays(
            fused_rgb, gray, activity, abs_gx, signed_gy, vis_mask,
            floor_bounds, edges, choices, facade.length, height, wall_levels, sem=sem,
        )

        # Hybrid 2D (u, v) Volumetric Relief: Multi-View Projective Plane-Sweep Stereo
        # + Depth-Anything-V2-Small (CUDA) + IRLS plane detrending (risalits, recessed stairwells,
        # cantilevered upper towers, stepped pyramid terraces, & recessed ground arcades).
        samples_for_depth = [
            (1.0, cam, plane_rgb[0][vi], plane_w[0][vi] > 0)
            for vi, cam in enumerate(cams)
            if np.any(aligned_w[vi] > 0.08)
        ]
        vol_sections = estimate_volumetric_relief_v2(
            facade=facade,
            views=views,
            samples_for_depth=samples_for_depth,
            fused_rgb=fused_rgb,
            vis_mask=vis_mask,
            floor_bounds=floor_bounds,
            lsd_vert=lsd_vert,
            lsd_horiz=lsd_horiz,
            wall_height_m=height,
            wall_levels=wall_levels,
            sem=sem,
            bays=bays, camera_cache=cache,
            coarse_edges=edges,
            coarse_choices=choices,
            contributors=contributors,
        )
        facade.relief_sections = vol_sections

        # Detect if this facade has a stepped-pyramid horizontal setback profile (setbacks stepping back monotonically with height).
        is_stepped_terrace = (
            len(vol_sections) >= 1
            and all(s.u0 <= 0.02 and s.u1 >= 0.98 and s.v0 > 0.05 and s.offset_m <= -0.5 for s in vol_sections)
        )

        # Decide between structured vertical-bay grammar vs. irregular SAM2+LSD edge-snapped openings.
        use_irregular = False
        if sem is not None and (wall_levels <= 4 or (is_stepped_terrace and wall_levels <= 10)):
            sem_bin = (sem.opening_prob >= 0.38) & vis_mask
            ious = []
            for i in range(len(floor_bounds) - 2):
                a0, a1 = floor_bounds[i], floor_bounds[i + 1]
                b0, b1 = floor_bounds[i + 1], floor_bounds[i + 2]
                h_min = min(a1 - a0, b1 - b0)
                if h_min < 6:
                    continue
                ma = sem_bin[a0 : a0 + h_min]
                mb = sem_bin[b0 : b0 + h_min]
                union = int((ma | mb).sum())
                if union >= 24:
                    ious.append(float((ma & mb).sum()) / float(union))
            iou_thr = 0.28 if wall_levels > 4 else 0.38
            if not bays or (ious and float(np.mean(ious)) < iou_thr):
                use_irregular = True

        if use_irregular and sem is not None:
            all_openings = _detect_irregular_semantic_openings(
                sem, fused_rgb, gray, abs_gx, signed_gy, vis_mask,
                floor_bounds, facade.length, height, wall_levels, contributors,
            )
            blank_cnt, inf_cnt = 0, 0
            use_irregular = bool(all_openings)
        if not use_irregular:
            bays = _regularize_bays_symmetry_and_rhythm(bays, activity, vis_mask, facade.length)
            bays = _apply_bilateral_symmetry_for_occluded_half(bays, vis_mask, facade.length)
            all_openings, blank_cnt, inf_cnt = _instantiate_bay_openings(
                bays, fused_rgb, gray, activity, vis_mask, floor_bounds,
                facade.length, height, wall_levels, contributors,
            )

        # A weak rhythm can leave a well-observed wall without any accepted
        # stacks. Recover only independently segmented, edge-supported openings.
        if not all_openings and sem is not None and not use_irregular and vis_mask.mean() > .35:
            all_openings = _detect_irregular_semantic_openings(
                sem, fused_rgb, gray, abs_gx, signed_gy, vis_mask,
                floor_bounds, facade.length, height, wall_levels, contributors,
            )
            if all_openings:
                use_irregular = True
                blank_cnt = inf_cnt = 0

        # 2-Pass Residual Opening Rescue:
        # Capture genuine semantic openings in distinct upper crowns (a contrasting crown colour) or
        # unplaced stairwell/corner zones where the 1D full-height body profile diluted them out.
        if not use_irregular and sem is not None and wall_levels >= 3 and len(all_openings) >= 2:
            px_x = cols / max(facade.length, 0.5)
            px_y = rows / max(height, 0.5)
            abs_gy = np.abs(signed_gy)
            min_rw = max(5, int(round(0.55 * px_x)))
            min_rh = max(5, int(round(0.60 * px_y)))
            occ_grid = np.zeros((rows, cols), dtype=bool)
            for op in all_openings:
                pad_x = max(2, int(round(0.20 * px_x)))
                pad_y = max(2, int(round(0.18 * px_y)))
                occ_grid[
                    max(0, int(op.y0) - pad_y) : min(rows, int(op.y1) + pad_y),
                    max(0, int(op.x0) - pad_x) : min(cols, int(op.x1) + pad_x),
                ] = True
            res_mask = ((sem.opening_prob >= 0.42) & vis_mask & (~occ_grid)).astype(np.uint8)
            res_mask = cv2.morphologyEx(res_mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            for fi, (y_lo, y_hi) in enumerate(zip(floor_bounds[:-1], floor_bounds[1:])):
                # Only rescue unaligned openings in upper crown/attic floors (top 3 floors) on structured
                # facades so regular mid-body grids stay CAD-clean with zero floating micro-boxes!
                if fi >= min(3, max(1, wall_levels - 2)):
                    continue
                band = res_mask[y_lo:y_hi]
                if not band.any():
                    continue
                n_lbl, _, stats, _ = cv2.connectedComponentsWithStats(band, connectivity=8)
                for lbl in range(1, n_lbl):
                    bx = int(stats[lbl, cv2.CC_STAT_LEFT])
                    by = int(stats[lbl, cv2.CC_STAT_TOP])
                    bw = int(stats[lbl, cv2.CC_STAT_WIDTH])
                    bh = int(stats[lbl, cv2.CC_STAT_HEIGHT])
                    area = int(stats[lbl, cv2.CC_STAT_AREA])
                    if bw < min_rw or bh < min_rh or area < max(24, int(0.35 * bw * bh)):
                        continue
                    sx0, sy0, sx1, sy1 = _snap_box_to_gradients(
                        bx, y_lo + by, bx + bw, y_lo + by + bh,
                        abs_gx, abs_gy, cols, rows, rad_x=3, rad_y=3,
                    )
                    if sx1 - sx0 < min_rw or sy1 - sy0 < min_rh or occ_grid[sy0:sy1, sx0:sx1].any():
                        continue
                    rm = vis_mask[sy0:sy1, sx0:sx1]
                    if not rm.any():
                        continue
                    w_m = (sx1 - sx0) / px_x
                    h_m = (sy1 - sy0) / px_y
                    # Reject narrow unaligned dark slivers (e.g. shadow edges in stair recesses).
                    if w_m < 0.72 or h_m < 0.70 or not (0.45 <= w_m / max(h_m, 0.2) <= 3.6):
                        continue
                    fh_m = (y_hi - y_lo) / px_y
                    if h_m > 0.88 * fh_m:
                        continue
                    p_bal = float(sem.balcony_prob[sy0:sy1, sx0:sx1][rm].mean())
                    p_win = float(sem.window_prob[sy0:sy1, sx0:sx1][rm].mean())
                    r_kind = "Balcony" if (p_bal >= 0.24 and p_bal >= p_win * 0.7) else "Window"
                    r_panes = 1 if w_m < 0.90 else (2 if w_m < 1.85 else 3)
                    r_glass = _sanitize_glass_color(np.percentile(fused_rgb[sy0:sy1, sx0:sx1][rm], 28, axis=0))
                    r_frame = _sample_frame_color(fused_rgb, vis_mask, sx0, sy0, sx1, sy1, wall_rgb=global_wall)
                    r_parapet = None
                    if r_kind == "Balcony":
                        sp_y = sy0 + int(round(0.65 * (sy1 - sy0)))
                        pm = vis_mask[sp_y:sy1, sx0:sx1]
                        if pm.any():
                            r_parapet = _sample_vivid_parapet_color(fused_rgb[sp_y:sy1, sx0:sx1][pm])
                    all_openings.append(_Opening(
                        floor_idx=fi, x0=float(sx0), y0=float(sy0), x1=float(sx1), y1=float(sy1),
                        kind=r_kind, panes=r_panes, glass_rgb=r_glass, frame_rgb=r_frame,
                        observed=True, confidence=0.72, has_transom=(h_m >= 1.45),
                        parapet_rgb=r_parapet, camera_ids=contributors[:3],
                    ))
                    occ_grid[sy0:sy1, sx0:sx1] = True

        from .facade_detail_v2 import extract_terraces_and_voids, material, refine
        facade.pieces = []
        sem.fused_rgb = fused_rgb
        refine(all_openings, facade, cams, w_plane, shape, height, sem, _surface_offset_at)
        from .facade_detail_v2 import align_columns, dedupe_openings
        dedupe_openings(all_openings)
        align_columns(all_openings, shape, facade.length)
        if os.environ.get("V2_STEER", "0") == "1":
            from .facade_edge_steer_v2 import steer_openings, steering_views
            steer_openings(all_openings, facade, shape, height, steering_views(cams, aligned_w), _surface_offset_at)
        f_terraces, f_voids = extract_terraces_and_voids(all_openings, facade, shape, height, _surface_offset_at)
        result.v2_terraces.extend(f_terraces)
        result.v2_voids.extend(f_voids)
        obs_openings = [o for o in all_openings if o.observed]
        total_observed += len(obs_openings)
        total_blank += blank_cnt
        total_inferred += inf_cnt

        # Build clean, uniform 1-2 material wall surfaces (no patchy mosaic tiles!).
        wall_only = vis_mask.copy()
        for op in all_openings:
            wall_only[max(0, int(op.y0)) : min(rows, int(op.y1)),
                      max(0, int(op.x0)) : min(cols, int(op.x1))] = False
        r_c, g_c, b_c = fused_rgb[:, :, 0], fused_rgb[:, :, 1], fused_rgb[:, :, 2]
        lum_c = (r_c + g_c + b_c) / 3.0
        clean_wall = wall_only & ~foliage_mask(fused_rgb, sem) & (lum_c >= 55.0) & (lum_c <= 238.0)
        if sem is not None:
            sem_wall = clean_wall & (sem.wall_prob >= 0.45) & (sem.opening_prob < 0.25)
            if int(sem_wall.sum()) >= 48:
                clean_wall = sem_wall

        baseline, floor_colors, pieces = _fit_clean_wall_materials(
            fused_rgb, clean_wall, vis_mask, floor_bounds, edges, choices,
            lsd_vert, lsd_horiz, facade.length, wall_levels,
        )

        body = clean_wall.copy()
        body[:rows//4] = False
        tone = material(fused_rgb, body, rgb_plane, w_plane)
        if tone is not None and np.linalg.norm(tone-baseline)<65:
            corrected = .25*baseline+.75*tone
            for piece in pieces:
                if np.linalg.norm(np.asarray(piece.color_rgb)-baseline)<12:
                    piece.color_rgb = _clamp_color(corrected)
            baseline = corrected
        wall_colors.append(baseline)
        facade.main_color_rgb = _clamp_color(baseline)
        # Transient visibility for the immediately following neighborhood pass.
        evidence = vis_mask & ~foliage_mask(fused_rgb, sem)
        if sem is not None:
            evidence &= sem.bg_prob < .65
        facade._visibility_v2 = cv2.resize(evidence.astype(np.float32),
            (max(12, round(facade.length*2)), max(12, round(height*2))), interpolation=cv2.INTER_AREA)
        facade.coverage = round(float(vis_mask.mean()), 4)
        facade.source_camera_ids = contributors
        facade.floor_edges_v = [1.0 - b / float(rows) for b in reversed(floor_bounds[1:])] + [1.0]
        facade.pieces = pieces
        if facade.relief_sections:
            facade.pieces = apply_relief_sections(facade.pieces, facade.relief_sections)

        seq = len(result.facade_elements)
        # Improvement 12: Full 3D Perimeter Roof Parapet Wall + Coping Cap split cleanly across depth steps.
        crown_top_col = floor_colors[0] if floor_colors else baseline
        if wall_levels >= 4 and facade.length >= 9 and facade.coverage >= .32:
            facade.roof_spans = _skyline_spans(facade, cams, height, sem, crown_top_col)
        parapet_wall_col = np.clip(crown_top_col * 0.95, 45, 235)
        coping_col = np.clip(crown_top_col * 0.82 + 22.0, 52, 240)
        p_elems = _emit_split_horizontal_trim(
            result.id, facade, max(0.0, 1.0 - 0.24 / max(height, 2.0)), 0.46, 0.14,
            _clamp_color(parapet_wall_col), "parapet", seq, contributors[:1], 0.75, 1.002,
        )
        result.facade_elements.extend(p_elems)
        seq += len(p_elems)
        c_elems = _emit_split_horizontal_trim(
            result.id, facade, max(0.0, 1.0 - 0.08 / max(height, 2.0)), 0.16, 0.28,
            _clamp_color(coping_col), "coping", seq, contributors[:1], 0.75, 1.006,
        )
        result.facade_elements.extend(c_elems)
        seq += len(c_elems)

        if not is_stepped_terrace:
            for tier in vol_sections:
                if tier.offset_m > -.75 or tier.v0<.08 or (tier.u1-tier.u0)*facade.length<3:
                    continue
                u = (tier.u0+tier.u1)/2
                lower = _surface_offset_at(facade,u,tier.v0-.002)
                if lower-tier.offset_m<.8:
                    continue
                result.facade_elements.append(FacadeElementPlacement(
                    id=f"{result.id}-v2-{facade.index}-terrace-{seq}", facade_index=facade.index,
                    u=u,v=tier.v0+.26/height,width=(tier.u1-tier.u0)*facade.length,
                    height=.52,depth=.16,surface_offset_m=lower,category="Trim",family="trim",
                    model_id="grid-Trim",rectangular=True,color_rgb=_clamp_color(baseline),
                    source="inferred",fit_confidence=.45))
                seq += 1
        if is_stepped_terrace:
            for tier in vol_sections:
                ledge = _emit_split_horizontal_trim(
                    result.id, facade, tier.v0-.18/height, .36, .55,
                    _clamp_color(baseline), "planter", seq, contributors[:1], .65, 1.)
                result.facade_elements.extend(ledge)
                seq += len(ledge)

        # Improvement 8: Semantic 3D Vertical Pilaster Fins where SegFormer detects structural pillars.
        if sem is not None and sem.pillar_prob is not None and not use_irregular and wall_levels >= 3:
            p_col = np.where(vis_mask.any(axis=0), (sem.pillar_prob * vis_mask).sum(axis=0) / np.maximum(1, vis_mask.sum(axis=0)), 0.0)
            p_runs = np.flatnonzero(np.diff(np.r_[0, (p_col >= 0.24).astype(np.uint8), 0])).reshape(-1, 2)
            fin_col = np.clip(baseline * 1.06 + 10.0, 60, 240)
            for pa, pb in p_runs:
                pw_m = (pb - pa) * facade.length / float(cols)
                if 0.28 <= pw_m <= 1.80:
                    pu = 0.5 * (pa + pb) / float(cols)
                    if any(abs(pu - op.cx / float(cols)) < 0.45 * (op.w / float(cols)) for op in all_openings):
                        continue
                    result.facade_elements.append(FacadeElementPlacement(
                        id=f"{result.id}-v2-{facade.index}-pilaster-{seq}",
                        facade_index=facade.index,
                        u=pu,
                        v=0.5,
                        width=min(pw_m, 0.55),
                        height=height * 0.96,
                        surface_offset_m=_surface_offset_at(facade, pu, 0.5),
                        depth=0.22,
                        category="Trim",
                        family="trim",
                        model_id="grid-Trim",
                        rectangular=True,
                        color_rgb=_clamp_color(fin_col),
                        source_camera_ids=contributors[:1],
                        source="fitted",
                        fit_confidence=0.68,
                    ))
                    seq += 1

        # Improvement 4: 3D Ground-Floor Plinth & Commercial Cornice Ledge split across depth steps.
        if wall_levels >= 3 and facade.length >= 4.0:
            plinth_col = np.clip(baseline * 0.72, 48, 170)
            pl_elems = _emit_split_horizontal_trim(
                result.id, facade, min(0.15, 0.18 / max(height, 2.0)), 0.36, 0.09,
                _clamp_color(plinth_col), "plinth", seq, contributors[:1], 0.70, 1.002,
            )
            result.facade_elements.extend(pl_elems)
            seq += len(pl_elems)
            gf_y = floor_bounds[wall_levels - 1]
            cornice_col = np.clip(baseline * 1.06 + 8.0, 60, 238)
            gc_elems = _emit_split_horizontal_trim(
                result.id, facade, 1.0 - gf_y / float(rows), 0.18, 0.26,
                _clamp_color(cornice_col), "gfcornice", seq, contributors[:1], 0.72, 1.004,
            )
            result.facade_elements.extend(gc_elems)
            seq += len(gc_elems)

        # Filter spandrels so only genuine contrasting spandrel panels (delta >= 18 from baseline) are emitted.
        for op in all_openings:
            if op.spandrel_rgb is not None and float(np.linalg.norm(op.spandrel_rgb - baseline)) < 18.0:
                op.spandrel_rgb = None

        # Detect contrasting concrete OR vivid chromatic corner cladding (coloured or concrete corner cladding).
        concrete_accent = np.clip(0.45 * baseline + 0.55 * np.array([210.0, 207.0, 200.0], dtype=np.float32), 160, 234)
        is_dark_or_warm_wall = (float(baseline.mean()) < 168.0) or (float(baseline[0] - baseline[2]) >= 18.0)
        if not use_irregular and wall_levels >= 4 and facade.length >= 6.0 and len(all_openings) >= 4:
            edge_w_px = max(3, int(round(0.65 * cols / max(facade.length, 1.0))))
            edge_m = vis_mask & ~foliage_mask(fused_rgb, sem)
            edge_m[:, edge_w_px : max(edge_w_px, cols - edge_w_px)] = False
            if int(edge_m.sum()) >= 24:
                e_px = fused_rgb[edge_m]
                # Check if corners have vivid chromatic cladding (for example blue metal corner panels).
                blue_c = (e_px[:, 2] - e_px[:, 0] >= 18.0) & (e_px.mean(axis=1) <= 170.0)
                if float(blue_c.mean()) >= 0.24:
                    e_col = _boost_lab_chroma(np.median(e_px[blue_c], axis=0), 1.16)
                else:
                    e_lum = e_px.mean(axis=1)
                    e_hi = e_lum >= np.percentile(e_lum, 50)
                    e_col = np.median(e_px[e_hi], axis=0).astype(np.float32) if e_hi.any() else np.median(e_px, axis=0).astype(np.float32)
                if float(np.linalg.norm(e_col - baseline)) >= 16.0 or is_dark_or_warm_wall:
                    pil_col = e_col if float(np.linalg.norm(e_col - baseline)) >= 16.0 else concrete_accent
                    pil_w = min(0.72, max(0.38, 0.036 * facade.length))
                    if blue_c.mean() >= .24:
                        pil_w = min(1.3, .09 * facade.length, max(1.1, .05 * facade.length))
                    for corner_u in (0.5 * pil_w / facade.length, 1.0 - 0.5 * pil_w / facade.length):
                        result.facade_elements.append(FacadeElementPlacement(
                            id=f"{result.id}-v2-{facade.index}-cornerpil-{seq}",
                            facade_index=facade.index,
                            u=corner_u,
                            v=0.5,
                            width=pil_w,
                            height=height * 0.99,
                            surface_offset_m=_surface_offset_at(facade, corner_u, 0.5),
                            depth=0.18,
                            category="Trim",
                            family="trim",
                            model_id="grid-Trim",
                            rectangular=True,
                            color_rgb=_clamp_color(pil_col),
                            source_camera_ids=contributors[:1],
                            source="fitted",
                            fit_confidence=0.74,
                        ))
                        seq += 1

        # Crisp Horizontal Floor-Slab Stringcourses split cleanly across 3D depth steps.
        if not use_irregular and wall_levels >= 3 and len(all_openings) >= 4:
            slab_col = concrete_accent if is_dark_or_warm_wall else np.clip(baseline * 1.09 + 10.0, 110, 238)
            for yb in floor_bounds[1:-1]:
                lo_y, hi_y = max(0, yb - 2), min(rows, yb + 3)
                lsd_hit = float(lsd_horiz[lo_y:hi_y].max()) >= 0.08 if lsd_horiz[lo_y:hi_y].size else False
                sem_hit = (
                    sem is not None and sem.cornice_prob is not None
                    and float(sem.cornice_prob[lo_y:hi_y].mean()) >= 0.12
                )
                if lsd_hit or sem_hit or (is_dark_or_warm_wall and wall_levels >= 4):
                    sl_elems = _emit_split_horizontal_trim(
                        result.id, facade, 1.0 - yb / float(rows), 0.20, 0.14,
                        _clamp_color(slab_col), "slab", seq, contributors[:1], 0.72, 1.002,
                    )
                    result.facade_elements.extend(sl_elems)
                    seq += len(sl_elems)

        # Continuous Merged Balcony Slabs when adjacent balcony bays sit within 0.85m on the same floor.
        by_floor_bal: dict[int, list[_Opening]] = {}
        for op in all_openings:
            if op.kind == "Balcony":
                by_floor_bal.setdefault(op.floor_idx, []).append(op)
        px_x_f = cols / max(facade.length, 0.5)
        for f_bals in by_floor_bal.values():
            f_bals.sort(key=lambda o: o.x0)
            for b_left, b_right in zip(f_bals, f_bals[1:]):
                gap_m = (b_right.x0 - b_left.x1) / px_x_f
                if 0.0 < gap_m <= 0.85:
                    u_mid = 0.5 * (b_left.x1 + b_right.x0) / float(cols)
                    v_slab = 1.0 - (0.5 * (b_left.y1 + b_right.y1)) / float(rows)
                    off_l = _surface_offset_at(facade, b_left.cx / float(cols), v_slab)
                    off_r = _surface_offset_at(facade, b_right.cx / float(cols), v_slab)
                    if abs(off_l - off_r) > 0.30:
                        continue
                    result.facade_elements.append(FacadeElementPlacement(
                        id=f"{result.id}-v2-{facade.index}-balslab-{seq}",
                        facade_index=facade.index,
                        u=u_mid,
                        v=v_slab,
                        width=gap_m + 0.14,
                        height=0.20,
                        surface_offset_m=0.5 * (off_l + off_r),
                        depth=0.90,
                        category="Trim",
                        family="trim",
                        model_id="grid-Trim",
                        rectangular=True,
                        color_rgb=_clamp_color(concrete_accent),
                        source_camera_ids=contributors[:1],
                        source="fitted",
                        fit_confidence=0.70,
                    ))
                    seq += 1

        # Improvement 14: Corrugated/ribbed vertical crown trims riding on exact crown depth offset.
        crown_pieces = [p for p in pieces if p.v1 == 1.0 and p.v0 > 0.55]
        if crown_pieces and wall_levels >= 6 and facade.length >= 8.0:
            cp = crown_pieces[0]
            crown_h_m = (cp.v1 - cp.v0) * height
            crown_v_mid = 0.5 * (cp.v0 + cp.v1)
            rib_col = np.clip(np.asarray(cp.color_rgb, dtype=np.float32) * 0.80, 35, 220)
            n_ribs = min(28, max(6, int(round(facade.length / 1.15))))
            for ri in range(1, n_ribs):
                ru = ri / float(n_ribs)
                if any(abs(ru - op.cx / float(cols)) < 0.55 * (op.w / float(cols)) and op.floor_idx < 3 for op in all_openings):
                    continue
                result.facade_elements.append(FacadeElementPlacement(
                    id=f"{result.id}-v2-{facade.index}-rib-{seq}",
                    facade_index=facade.index,
                    u=ru,
                    v=crown_v_mid,
                    width=0.09,
                    height=crown_h_m * 0.96,
                    surface_offset_m=_surface_offset_at(facade, ru, crown_v_mid),
                    depth=0.08,
                    category="Trim",
                    family="trim",
                    model_id="grid-Trim",
                    rectangular=True,
                    color_rgb=_clamp_color(rib_col),
                    source_camera_ids=contributors[:1],
                    source="fitted",
                    fit_confidence=0.65,
                ))
                seq += 1

        for op in all_openings:
            if op.observed and op.floor_idx == wall_levels-1 and op.w*facade.length/cols >= 1.8:
                region = np.s_[max(0,int(op.y0)):int(op.y1),max(0,int(op.x0)):int(op.x1)]
                op.arch_rise = _arch_rise(gray[region],vis_mask[region])
            elems = _emit_opening_elements(result.id, facade, height, shape, op, seq)
            result.facade_elements.extend(elems)
            seq += len(elems)

        wall_fits[facade.index] = _WallFit(
            facade_index=facade.index,
            shape=shape,
            floor_bounds=floor_bounds,
            floor_colors=floor_colors,
            bays=bays,
            openings=all_openings,
            edges=edges,
            choices=choices,
            visible_mask=vis_mask,
            fused_rgb=fused_rgb,
            best_view=best_view,
            camera_ids=contributors,
            baseline_rgb=baseline,
        )

        # In-sample preview only. The audit excludes entire camera locations before fitting.
        preview_obs = _render_wall_preview(shape, floor_bounds, floor_colors, obs_openings)
        preview_all = _render_wall_preview(shape, floor_bounds, floor_colors, all_openings)
        if len(aligned_rgb) >= 2:
            for held in range(min(3, len(aligned_rgb))):
                hv = aligned_w[held] > 0
                if int(hv.sum()) < 24:
                    continue
                ref = aligned_rgb[held][hv].astype(np.float32)
                totals += [
                    float(np.sum((ref - baseline) ** 2)),
                    float(np.sum((ref - preview_obs[hv]) ** 2)),
                    float(np.sum((ref - preview_all[hv]) ** 2)),
                    float(hv.sum()),
                ]
                ssim_vals, ssim_cnt = masked_ssim(aligned_rgb[held], [preview_obs, preview_all], hv)
                structures += [*ssim_vals, ssim_cnt]
        elif vis_mask.sum() >= 24:
            ref = fused_rgb[vis_mask]
            totals += [
                float(np.sum((ref - baseline) ** 2)),
                float(np.sum((ref - preview_obs[vis_mask]) ** 2)),
                float(np.sum((ref - preview_all[vis_mask]) ** 2)),
                float(vis_mask.sum()),
            ]
            ssim_vals, ssim_cnt = masked_ssim(fused_rgb.astype(np.uint8), [preview_obs, preview_all], vis_mask)
            structures += [*ssim_vals, ssim_cnt]

        err, pairs = _source_disagreement(plane_rgb[0], plane_w[0])
        photo_error += err
        photo_pairs += pairs

    # Pass 3: Fallback colors + cross-facade transfer for hidden walls.
    fallback = np.mean(wall_colors, axis=0) if wall_colors else np.array([205.0, 200.0, 192.0])
    for facade, shape, _ in observations:
        if facade.index not in wall_fits:
            rows, cols = shape
            bounds = [int(round(i * rows / base_levels)) for i in range(base_levels + 1)]
            facade.floor_edges_v = [1.0 - b / float(rows) for b in reversed(bounds[1:])] + [1.0]
            facade.pieces = [
                FacadePiece(
                    u0=0.0, u1=1.0,
                    v0=1.0 - b / float(rows), v1=1.0 - t / float(rows),
                    offset_m=0.0,
                    color_rgb=_clamp_color(fallback),
                    coverage=0.0,
                )
                for t, b in zip(bounds, bounds[1:])
            ]

    # Harmonize sunlit vs. heavily shadowed / glare-washed face colors on the same building
    # so adjacent corners meet cleanly without jarring gray-front vs. brick-rear seams.
    high_cov_cols = [
        wall_fits[f.index].baseline_rgb
        for f in result.facades
        if f.index in wall_fits and f.coverage >= 0.40
    ]
    if high_cov_cols:
        # Prefer warm/chromatic brick reference when multiple faces exist and one was glare-washed to gray.
        warm_cols = [c for c in high_cov_cols if float(c[0] - c[2]) >= 22.0 and float(c[0] - c[1]) >= 10.0]
        building_body = np.median(warm_cols if warm_cols else high_cov_cols, axis=0).astype(np.float32)
        body_chroma = float(np.ptp(building_body))
        for f in result.facades:
            if f.index in wall_fits and f.coverage > 0.0:
                local_c = wall_fits[f.index].baseline_rgb
                local_chroma = float(np.ptp(local_c))
                diff = float(np.linalg.norm(local_c - building_body))
                is_washed_gray = (body_chroma >= 24.0 and local_chroma < 14.0 and float(local_c.mean()) > 165.0)
                if (f.coverage < 0.45 and 12.0 <= diff <= 65.0) or is_washed_gray:
                    w_body = 0.68 if is_washed_gray else 0.55
                    blended = w_body * building_body + (1.0 - w_body) * local_c
                    f.main_color_rgb = _clamp_color(blended)
                    for p in f.pieces:
                        if float(np.linalg.norm(np.asarray(p.color_rgb) - local_c)) < 18.0:
                            p.color_rgb = _clamp_color(blended)

    transferred = _transfer_unobserved_facades(result, wall_fits, height)
    total_inferred += transferred

    # Propagate distinct architectural crown band (a vivid corrugated crown) & vivid
    # corner pilasters from well-lit faces onto shadowed/backlit faces of the SAME building so the
    # building wraps cleanly in 3D from all 360 degrees.
    crown_donors = []
    for f in result.facades:
        c_pcs = [p for p in (f.pieces or []) if p.v1 >= 0.99 and p.v0 >= 0.58 and p.v0 <= 0.94]
        if c_pcs and f.main_color_rgb:
            c_col = np.asarray(c_pcs[0].color_rgb, dtype=np.float32)
            m_col = np.asarray(f.main_color_rgb, dtype=np.float32)
            if float(np.linalg.norm(c_col - m_col)) >= 22.0:
                crown_donors.append((f.coverage, c_pcs[0].v0, c_col))
    if crown_donors:
        crown_donors.sort(key=lambda item: -item[0])
        _, ref_v0, ref_crown_col = crown_donors[0]
        crown_rgb = _clamp_color(ref_crown_col)
        for f in result.facades:
            has_crown = any(p.v1 >= 0.99 and p.v0 >= 0.58 and p.v0 <= 0.94 for p in (f.pieces or []))
            if not has_crown and f.pieces:
                new_pcs = []
                for p in f.pieces:
                    if p.v1 <= ref_v0 + 1e-4:
                        new_pcs.append(p)
                    elif p.v0 >= ref_v0 - 1e-4:
                        new_pcs.append(p.model_copy(update={"color_rgb": crown_rgb}))
                    else:
                        new_pcs.append(p.model_copy(update={"v1": ref_v0}))
                        new_pcs.append(p.model_copy(update={"v0": ref_v0, "color_rgb": crown_rgb}))
                f.pieces = new_pcs

    # Propagate vivid chromatic corner pilasters (vividly coloured corners) across all faces of the building.
    vivid_corner_cols = [
        np.asarray(e.color_rgb, dtype=np.float32)
        for e in result.facade_elements
        if "-cornerpil-" in e.id and float(np.ptp(e.color_rgb)) >= 24.0
    ]
    if vivid_corner_cols:
        ref_cp = _clamp_color(np.median(vivid_corner_cols, axis=0))
        for e in result.facade_elements:
            if "-cornerpil-" in e.id and float(np.ptp(e.color_rgb)) < 20.0:
                e.color_rgb = list(ref_cp)

    profiles = [
        sorted((p.u0, p.u1, p.offset_m) for p in f.pieces if p.v1 == 1.0)
        for f in result.facades
    ]
    roof = outline_from_profiles(result.facades, profiles)
    if roof:
        result.fitted_footprint_local = roof

    for face in result.facades:
        view = equipment_views.get(face.index)
        if view is None:
            continue
        eq_shape = (min(1600, max(2, round(960 * height / max(face.length, 1.0)))), 960)
        eq_samples = _wall_samples(face, [view], height, eq_shape)
        if eq_samples:
            _, _, image, eq_w = eq_samples[0]
            add_equipment(result, face, view, image, eq_w)

    reconstruct_roof_details(result, cameras_by_id)
    from .facade_shell_v2 import build_shell
    build_shell(result)
    try:
        from .facade_metrics_v2 import select_massing
        if select_massing(result, cameras_by_id)[0]:
            build_shell(result, volumes=result.v2_volumes)
    except Exception:
        pass
    if len(result.v2_volumes) >= 2:
        try:
            from .facade_metrics_v2 import refine_volume_heights
            before, after = refine_volume_heights(result, cameras_by_id)
            if after > before + 1e-4:
                build_shell(result, volumes=result.v2_volumes)
        except Exception:
            pass

    try:
        from .facade_metrics_v2 import refine_terrace_depths
        refine_terrace_depths(result, cameras_by_id)
    except Exception:
        pass

    result.facade_completion = FacadeCompletion(
        bays=total_observed + total_blank + total_inferred,
        observed_elements=total_observed,
        observed_blank=total_blank,
        inferred_elements=total_inferred,
        unresolved=0,
    )

    baseline_err, obs_err, all_err, count = totals
    if count > 0:
        def _psnr(err: float) -> float:
            return round(10.0 * math.log10(255.0 ** 2 / max(1e-5, err / (3.0 * count))), 2)

        result.facade_fit_quality = FacadeFitQuality(
            baseline_psnr=_psnr(baseline_err),
            psnr=_psnr(all_err),
            samples=int(count),
            baseline="flat_color",
            previous_psnr=_psnr(obs_err),
            source_disagreement_rmse=round(math.sqrt(photo_error / (3.0 * photo_pairs)), 2) if photo_pairs else None,
            previous_completion_ssim=round(float(structures[0] / structures[-1]), 6) if structures[-1] else None,
            completion_ssim=round(float(structures[1] / structures[-1]), 6) if structures[-1] else None,
            ssim_windows=int(structures[-1]),
        )

    result.element_fit_score = 0.0
    result.tags.pop("facade_color_confidence", None)
    if wall_colors:
        result.status = "reconstructed"
    elif result.status == "reconstructed":
        result.status = "calibrated" if result.estimated_height else "pending"
    return result


def complete_neighbors_v2(buildings: list, target_ids: set[str]) -> list:
    """City-scale cross-building sibling context recovery + scale-aware neighbor synthesis (v2)."""
    from .facade_context_v2 import enrich_neighborhood_v2

    # First run the full 5-pass sibling graph recovery (occluded-face transplant, 3D relief
    # inheritance, crown/corner recovery, palette harmonization, & full sibling synthesis).
    enriched = enrich_neighborhood_v2(buildings, target_ids=target_ids)
    updated_map = {b.id: b for b in enriched}

    donors = [
        b for b in buildings
        if any(e.source == "fitted" and e.family in ("window", "projection", "door") for e in b.facade_elements)
    ]
    if not donors:
        return list(updated_map.values())

    updated = list(updated_map.values())
    for b in buildings:
        if b.id not in target_ids or b.id in updated_map:
            continue
        if any(e.source in ("fitted", "inferred") and e.family in ("window", "projection", "door") for e in b.facade_elements):
            continue
        if not b.facades:
            continue

        b_h = max(2.5, float(b.height))
        b_levels = max(1, min(32, int(round(b.levels or b_h / 3.1))))

        best_donor = None
        best_dist = 1e9
        for d in donors:
            if d.id == b.id:
                continue
            dist = math.dist(b.centroid_local, d.centroid_local)
            if dist > 320.0:
                continue
            d_levels = max(1, min(32, int(round(d.levels or max(2.5, float(d.height)) / 3.1))))
            ratio = b_levels / float(d_levels)
            if not (0.45 <= ratio <= 2.1):
                continue
            if (b_levels <= 3 and d_levels >= 6) or (b_levels >= 7 and d_levels <= 3):
                continue
            if dist < best_dist:
                best_dist, best_donor = dist, d

        if best_donor is None:
            continue

        d_cols = [f.main_color_rgb for f in best_donor.facades if f.main_color_rgb]
        wall_rgb = np.median(d_cols, axis=0).astype(np.float32) if d_cols else np.array([205.0, 200.0, 192.0])
        d_wins = [e for e in best_donor.facade_elements if e.family == "window" and e.source == "fitted"]
        d_bals = [e for e in best_donor.facade_elements if e.family == "projection" and e.source == "fitted"]
        glass_rgb = (
            np.median([e.color_rgb for e in d_wins], axis=0).astype(np.float32)
            if d_wins else np.array(GLASS, dtype=np.float32)
        )
        win_w_m = float(np.clip(np.median([e.width for e in d_wins]) if d_wins else 1.35, 0.85, 2.2))
        win_h_m = float(np.clip(np.median([e.height for e in d_wins]) if d_wins else 1.45, 0.95, 1.95))
        has_balconies = len(d_bals) >= max(2, len(d_wins) // 4) and b_levels >= 2

        b.facade_elements = [e for e in b.facade_elements if e.source == "manual"]
        seq = len(b.facade_elements)
        for face in b.facades:
            if face.length < 3.0:
                continue
            cols_px = int(np.clip(round(face.length * TARGET_PX_PER_M), 96, 360))
            rows_px = int(np.clip(round(b_h * TARGET_PX_PER_M), 96, 360))
            shape = (rows_px, cols_px)
            px_x = cols_px / max(face.length, 1.0)
            px_y = rows_px / max(b_h, 1.0)
            bounds = [int(round(i * rows_px / b_levels)) for i in range(b_levels + 1)]
            face.main_color_rgb = _clamp_color(wall_rgb)
            face.floor_edges_v = [1.0 - y / float(rows_px) for y in reversed(bounds[1:])] + [1.0]
            face.pieces = [
                FacadePiece(
                    u0=0.0, u1=1.0,
                    v0=1.0 - bot / float(rows_px), v1=1.0 - top / float(rows_px),
                    offset_m=0.0,
                    color_rgb=_clamp_color(wall_rgb),
                    coverage=0.0,
                )
                for top, bot in zip(bounds, bounds[1:])
            ]

            # Add roof parapet coping on neighbor-filled faces too.
            b.facade_elements.append(FacadeElementPlacement(
                id=f"{b.id}-v2-{face.index}-coping-{seq}",
                facade_index=face.index,
                u=0.5,
                v=max(0.0, 1.0 - 0.14 / max(b_h, 2.0)),
                width=face.length * 1.004,
                height=0.26,
                surface_offset_m=0.0,
                depth=0.24,
                category="Trim",
                family="trim",
                model_id="grid-Trim",
                rectangular=True,
                color_rgb=_clamp_color(np.clip(wall_rgb * 0.88 + 18.0, 48, 235)),
                source_camera_ids=[],
                source="inferred",
                fit_confidence=0.25,
            ))
            seq += 1

            bay_pitch_m = max(win_w_m + 1.15, 2.6)
            n_bays = max(1, int(round((face.length - 1.2) / bay_pitch_m)))
            margin_m = 0.5 * (face.length - (n_bays - 1) * bay_pitch_m)
            for fi, (top, bot) in enumerate(zip(bounds, bounds[1:])):
                fh = float(bot - top)
                is_ground = (fi == b_levels - 1)
                for bi in range(n_bays):
                    cx = (margin_m + bi * bay_pitch_m) * px_x
                    if is_ground and bi == n_bays // 2:
                        w_px = min(1.45 * px_x, 0.75 * bay_pitch_m * px_x)
                        h_px = min(2.25 * px_y, 0.82 * fh)
                        y1 = float(bot - 1)
                        y0 = max(float(top + 1), y1 - h_px)
                        kind, panes = "Door", 2 if w_px / px_x >= 1.35 else 1
                    elif not is_ground and has_balconies and n_bays >= 3 and bi in (0, n_bays - 1):
                        w_px = min(2.15 * px_x, 0.78 * bay_pitch_m * px_x)
                        h_px = min(2.05 * px_y, 0.80 * fh)
                        cy = top + 0.52 * fh
                        y0, y1 = max(float(top + 1), cy - 0.5 * h_px), min(float(bot - 1), cy + 0.5 * h_px)
                        kind, panes = "Balcony", 2
                    else:
                        w_px = min(win_w_m * px_x, 0.72 * bay_pitch_m * px_x)
                        h_px = min(win_h_m * px_y, 0.68 * fh)
                        cy = top + 0.48 * fh
                        y0, y1 = max(float(top + 1), cy - 0.5 * h_px), min(float(bot - 1), cy + 0.5 * h_px)
                        kind, panes = "Window", 2 if w_px / px_x >= 1.15 else 1

                    op = _Opening(
                        floor_idx=fi,
                        x0=max(1.0, cx - 0.5 * w_px),
                        y0=y0,
                        x1=min(float(cols_px - 1), cx + 0.5 * w_px),
                        y1=y1,
                        kind=kind,
                        panes=panes,
                        glass_rgb=glass_rgb,
                        frame_rgb=np.array(FRAME, dtype=np.float32),
                        observed=False,
                        confidence=0.25,
                    )
                    elems = _emit_opening_elements(b.id, face, b_h, shape, op, seq)
                    b.facade_elements.extend(elems)
                    seq += len(elems)

        b.status = "reconstructed"
        updated.append(b)
    from .facade_shell_v2 import build_shell
    for item in updated:
        build_shell(item)
    return updated
