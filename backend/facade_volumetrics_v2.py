"""Hybrid 3D Volumetric Facade Relief & Skyline Step Engine for Fitter v2.

Combines three complementary, generic, literature-grounded 3D geometry cues:
1. Multi-View Projective Plane-Sweep Stereo (`measure_bay_depths`):
   Measures true metric signed depth [-4.5m .. +4.5m] across calibrated street-view
   cameras with >= 5.5 deg baseline using normalized high-pass NCC + silhouette IoU.
2. Monocular Dense Depth (`depth-anything/Depth-Anything-V2-Small-hf` on CUDA):
   Produces a dense per-pixel relative depth field even from a SINGLE photo or
   narrow-baseline capture. Robust IRLS plane detrending removes perspective tilt
   and isolates true architectural relief (protruding risalits, recessed stairwells,
   cantilevered upper towers, stepped pyramid terraces, recessed ground arcades).
3. 2D (u, v) Piecewise-Constant Architectural Step-Plane Solver:
   Calibrates monocular relief to metric stereo when available (or conservative
   architectural scale when single-view), snaps depth boundaries to LSD vertical/
   horizontal structural seams and floor bounds, and emits clean 2D
   `FacadeReliefSection(u0, u1, v0, v1, offset_m)` volumes that `viewer3d.js`
   renders with automatic shaded side and horizontal terrace return walls.
"""

from __future__ import annotations

import logging
import math
import threading

import cv2
import numpy as np

from .facade_semantics import foliage_mask
from .facade_depth import measure_bay_depths
from .models import FacadeReliefSection

logger = logging.getLogger(__name__)

DEPTH_MODEL_ID = "depth-anything/Depth-Anything-V2-Small-hf"


class _MonocularDepthEstimator:
    """Thread-safe lazy CUDA loader for Depth-Anything-V2-Small."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._processor = None
        self._model = None
        self._device = "cpu"
        self._failed = False

    def _ensure_loaded(self) -> bool:
        if self._model is not None:
            return True
        if self._failed:
            return False
        with self._lock:
            if self._model is not None:
                return True
            if self._failed:
                return False
            try:
                import torch
                from transformers import AutoImageProcessor, AutoModelForDepthEstimation

                self._device = "cuda" if torch.cuda.is_available() else "cpu"
                try:
                    proc = AutoImageProcessor.from_pretrained(DEPTH_MODEL_ID, local_files_only=True)
                    mod = AutoModelForDepthEstimation.from_pretrained(DEPTH_MODEL_ID, local_files_only=True)
                except Exception:
                    proc = AutoImageProcessor.from_pretrained(DEPTH_MODEL_ID)
                    mod = AutoModelForDepthEstimation.from_pretrained(DEPTH_MODEL_ID)
                self._processor = proc
                self._model = mod.to(self._device).eval()
                logger.info("Loaded monocular depth model %s on %s", DEPTH_MODEL_ID, self._device)
                return True
            except Exception as exc:
                logger.warning("Monocular depth model unavailable (%s); using stereo-only relief.", exc)
                self._failed = True
                return False

    def predict(self, rgb: np.ndarray, visible_mask: np.ndarray) -> np.ndarray | None:
        """Predict dense relative inverse-depth map (higher = closer / protruding) in [0, 1]."""
        if not self._ensure_loaded():
            return None
        H, W = visible_mask.shape
        if H < 24 or W < 24 or int(visible_mask.sum()) < 96:
            return None
        try:
            import torch
            import torch.nn.functional as F
            from PIL import Image

            img_u8 = np.clip(rgb, 0, 255).astype(np.uint8)
            # Telea-inpaint unobserved border holes so Depth-Anything doesn't see harsh black cliffs.
            hole = (~visible_mask).astype(np.uint8) * 255
            if hole.any() and visible_mask.any():
                img_u8 = cv2.inpaint(img_u8, hole, 3, cv2.INPAINT_TELEA)

            pil = Image.fromarray(img_u8)
            with self._lock, torch.no_grad():
                inputs = self._processor(images=pil, return_tensors="pt").to(self._device)
                pred = self._model(**inputs).predicted_depth
                up = F.interpolate(
                    pred.unsqueeze(1), size=(H, W), mode="bilinear", align_corners=False,
                )[0, 0].detach().cpu().numpy().astype(np.float32)

            vals = up[visible_mask]
            lo, hi = float(np.percentile(vals, 4)), float(np.percentile(vals, 96))
            if hi - lo < 1e-4:
                return None
            norm = np.clip((up - lo) / (hi - lo), 0.0, 1.0)
            return norm.astype(np.float32)
        except Exception as exc:
            logger.debug("Depth-Anything inference failed: %s", exc)
            return None


_DEPTH_ESTIMATOR = _MonocularDepthEstimator()


def _detrend_depth_plane(depth_map: np.ndarray, valid_mask: np.ndarray) -> np.ndarray:
    """Fit a robust IRLS linear plane a*u + b*v + c to `depth_map` and return residual relief.

    Positive residual = closer to camera (protruding risalit / cantilever / balcony tower).
    Negative residual = farther from camera (recessed stairwell / setback terrace / arcade).
    """
    H, W = depth_map.shape
    ys, xs = np.nonzero(valid_mask)
    if len(xs) < 48:
        return np.zeros_like(depth_map, dtype=np.float32)

    # Subsample uniformly for fast IRLS plane fitting.
    step = max(1, len(xs) // 2400)
    u = xs[::step].astype(np.float64) / max(W - 1, 1)
    v = ys[::step].astype(np.float64) / max(H - 1, 1)
    z = depth_map[ys[::step], xs[::step]].astype(np.float64)

    A = np.column_stack([u, v, np.ones_like(u)])
    w = np.ones_like(z)
    coef = np.array([0.0, 0.0, float(np.median(z))], dtype=np.float64)
    for _ in range(5):
        Aw = A * w[:, None]
        try:
            coef, _, _, _ = np.linalg.lstsq(Aw, z * w, rcond=None)
        except np.linalg.LinAlgError:
            break
        res = np.abs(z - A @ coef)
        mad = max(float(np.median(res)) * 1.4826, 0.025)
        w = 1.0 / np.maximum(1.0, (res / (1.5 * mad)) ** 2)

    uu, vv = np.meshgrid(
        np.linspace(0.0, 1.0, W, dtype=np.float32),
        np.linspace(0.0, 1.0, H, dtype=np.float32),
    )
    plane = coef[0] * uu + coef[1] * vv + coef[2]
    residual = (depth_map - plane).astype(np.float32)
    # Zero out unobserved pixels & subtract median so main wall body sits near 0.
    med_res = float(np.median(residual[valid_mask]))
    residual = np.where(valid_mask, residual - med_res, 0.0)
    return residual.astype(np.float32)


def _snap_vertical_seams(
    depth_1d: np.ndarray,
    valid_1d: np.ndarray,
    lsd_vert: np.ndarray,
    wall_width_m: float,
    max_zones: int = 9,
) -> list[int]:
    """Find crisp vertical depth-step boundaries (risalit / recessed shaft edges)."""
    W = len(depth_1d)
    px_x = W / max(wall_width_m, 0.5)
    min_zone_px = max(10, int(round(2.4 * px_x)))
    if W < 2 * min_zone_px:
        return [0, W]

    smooth = cv2.GaussianBlur(depth_1d[None, :].astype(np.float32), (0, 0), max(1.2, 0.35 * px_x))[0]
    grad = np.abs(np.diff(smooth, prepend=smooth[0]))
    # Boost gradient where LSD confirms a genuine vertical structural edge.
    lsd_norm = lsd_vert / max(float(lsd_vert.max()), 1e-4)
    edge_score = grad * (1.0 + 1.4 * lsd_norm)
    edge_score[~valid_1d] = 0.0

    # Suppress margins within 1.4m of wall corners.
    margin = max(6, int(round(1.4 * px_x)))
    edge_score[:margin] = 0.0
    edge_score[max(margin, W - margin) :] = 0.0

    # Pick prominent peaks separated by >= min_zone_px.
    nz = edge_score[edge_score > 0]
    if nz.size < 8:
        return [0, W]
    thr = max(float(np.percentile(nz, 86)), float(nz.mean()) + 1.15 * float(nz.std()))
    order = np.argsort(-edge_score)
    cuts: list[int] = []
    for idx in order:
        if edge_score[idx] < thr:
            break
        if any(abs(int(idx) - c) < min_zone_px for c in cuts):
            continue
        cuts.append(int(idx))
        if len(cuts) >= max_zones - 1:
            break

    cuts = sorted(cuts)
    return [0] + cuts + [W]


def _quantize_offset_m(val_m: float, step_m: float = 0.25, max_abs_m: float = 3.25) -> float:
    """Snap metric offset to clean architectural 0.25m increments with deadzone near 0."""
    if abs(val_m) < 0.32:
        return 0.0
    clamped = float(np.clip(val_m, -max_abs_m, max_abs_m))
    return round(round(clamped / step_m) * step_m, 2)


def estimate_volumetric_relief_v2(
    facade,
    views: list,
    samples_for_depth: list,
    fused_rgb: np.ndarray,
    vis_mask: np.ndarray,
    floor_bounds: list[int],
    lsd_vert: np.ndarray,
    lsd_horiz: np.ndarray,
    wall_height_m: float,
    wall_levels: int,
    sem=None,
    coarse_edges: list[int] | None = None,
    coarse_choices: list[int] | None = None,
    contributors: list[str] | None = None,
    bays=(),
    camera_cache=None,
) -> list[FacadeReliefSection]:
    """Estimate 2D (u, v) volumetric facade relief sections from stereo + monocular depth.

    Detects:
    - Vertical projecting risalits / balcony towers & recessed stairwells (Novo Lisice, Kenef, Zeleni)
    - Cantilevered upper-floor projecting towers / wings (Asnom Kuli)
    - Stepped horizontal pyramid setbacks across floor tiers (Vlae Piramidi)
    - Recessed ground-floor arcades / colonnades (Vlae Piramidi, Zeleni)
    Returns a clean, non-overlapping list of `FacadeReliefSection` objects (empty if wall is truly flat).
    """
    H, W = vis_mask.shape
    if H < 24 or W < 24 or float(vis_mask.mean()) < 0.14 or facade.length < 4.5:
        return []

    px_x = W / max(facade.length, 0.5)
    cams_list = list(contributors or [])

    # Exclude obvious foliage & sky background when analyzing wall depth so trees don't masquerade as risalits!
    r_c, g_c, b_c = fused_rgb[:, :, 0], fused_rgb[:, :, 1], fused_rgb[:, :, 2]
    non_foliage = ~foliage_mask(fused_rgb, sem)
    struct_mask = vis_mask & non_foliage
    if sem is not None:
        struct_mask = struct_mask & (sem.bg_prob < 0.45)
    if int(struct_mask.sum()) < max(96, int(0.10 * H * W)):
        struct_mask = vis_mask & non_foliage
    if int(struct_mask.sum()) < 64:
        return []

    # 1. Run Depth-Anything-V2-Small on CUDA (works even with 1 single photo!).
    mono_raw = _DEPTH_ESTIMATOR.predict(fused_rgb, vis_mask)
    mono_res = _detrend_depth_plane(mono_raw, struct_mask) if mono_raw is not None else None

    if camera_cache is not None:
        prior = camera_prior(facade,samples_for_depth,wall_height_m,(H,W),camera_cache)
        if prior is not None:
            mono_res = prior if mono_res is None else .6*mono_res+.4*prior

    # 2. Build candidate vertical zones from monocular depth steps + structural width.
    if mono_res is not None:
        col_cnt = struct_mask.sum(axis=0)
        col_valid = col_cnt >= max(6, int(0.12 * H))
        col_prof = np.where(col_valid, (mono_res * struct_mask).sum(axis=0) / np.maximum(col_cnt, 1), 0.0)
        v_cuts = _snap_vertical_seams(col_prof, col_valid, lsd_vert, facade.length, max_zones=11)
    else:
        n_zones = max(2, min(10, int(round(facade.length / 5.5))))
        v_cuts = [int(round(x)) for x in np.linspace(0, W, n_zones + 1)]

    # On very long slabs (>= 28m) where monocular depth found < 3 zones, subdivide evenly for stereo sweep.
    if len(v_cuts) <= 2 and facade.length >= 24.0:
        n_zones = max(3, min(10, int(round(facade.length / 7.0))))
        v_cuts = [int(round(x)) for x in np.linspace(0, W, n_zones + 1)]

    if len(bays) >= 3:
        piers = [round((a.x1+b.x0)/2) for a,b in zip(bays,bays[1:])]
        cuts = {min(piers, key=lambda x: abs(x-edge)) for edge in v_cuts[1:-1]}
        cuts.update(x for x,a,b in zip(piers,bays,bays[1:]) if a.kind != b.kind)
        v_cuts = [0]
        for x in sorted(cuts):
            if min(x-v_cuts[-1], W-x) >= 1.8*px_x:
                v_cuts.append(x)
        v_cuts.append(W)

    # 3. Multi-View Projective Plane-Sweep Stereo (`measure_bay_depths`) on candidate vertical zones!
    stereo_bays = [(a, b) for a, b in zip(v_cuts, v_cuts[1:]) if b - a >= max(12, int(round(2.0 * px_x)))]
    stereo_depths: dict[tuple[int, int], tuple[float, float]] = {}
    if len(samples_for_depth) >= 2 and stereo_bays:
        try:
            stereo_depths = measure_bay_depths(
                facade,
                stereo_bays,
                samples_for_depth,
                wall_height_m,
                offsets=np.arange(-3.5, 3.51, 0.5),
            )
        except Exception as exc:
            logger.debug("measure_bay_depths failed on facade %s: %s", facade.index, exc)
            stereo_depths = {}

    # 4. Calibrate monocular residual depth to metric meters using stereo inliers (when >= 2 bays agree),
    #    or conservative architectural scale when single-view / narrow-baseline.
    mono_scale_m = 0.0
    mono_bias_m = 0.0
    stereo_pairs_m: list[tuple[float, float, float]] = []  # (mono_val, stereo_m, conf)
    if mono_res is not None and stereo_depths:
        for (a, b), (z_m, conf) in stereo_depths.items():
            sm = struct_mask[:, a:b]
            if int(sm.sum()) >= 32 and conf >= 0.30:
                m_val = float(np.median(mono_res[:, a:b][sm]))
                stereo_pairs_m.append((m_val, float(z_m), float(conf)))

    if len(stereo_pairs_m) >= 2:
        ms = np.array([p[0] for p in stereo_pairs_m], dtype=np.float64)
        zs = np.array([p[1] for p in stereo_pairs_m], dtype=np.float64)
        ws = np.array([p[2] for p in stereo_pairs_m], dtype=np.float64)
        if float(np.ptp(ms)) >= 0.05 and float(np.ptp(zs)) >= 0.45:
            # Weighted linear fit z_m = a * mono + b (enforce positive correlation a > 0).
            m_bar = float(np.average(ms, weights=ws))
            z_bar = float(np.average(zs, weights=ws))
            cov = float(np.sum(ws * (ms - m_bar) * (zs - z_bar)))
            var = float(np.sum(ws * (ms - m_bar) ** 2))
            if cov > 0 and var > 1e-5:
                mono_scale_m = float(np.clip(cov / var, 1.5, 14.0))
                mono_bias_m = float(z_bar - mono_scale_m * m_bar)

    # Single-view / uncalibrated fallback: only activate monocular relief when the depth map shows
    # genuine strong bimodal/stepped architectural relief (p92 - p08 >= 0.24), never on flat walls!
    if mono_scale_m == 0.0 and mono_res is not None:
        m_vals = mono_res[struct_mask]
        span = float(np.percentile(m_vals, 92) - np.percentile(m_vals, 8))
        if span >= 0.24:
            # Map the observed relief span conservatively into ~1.8m..2.8m total architectural step depth.
            target_span_m = float(np.clip(1.6 + 2.8 * (span - 0.24), 1.6, 3.0))
            mono_scale_m = target_span_m / max(span, 0.20)
            mono_bias_m = 0.0

    # 5. Detect 2D Volumetric Architectural Archetypes:
    #    (A) Stepped Horizontal Pyramid Setbacks (e.g. Vlae Piramidi: upper floors step monotonically back!)
    sections: list[FacadeReliefSection] = []
    is_stepped_pyramid = False
    # Detrending removes a staircase's overall slope. Require repeated discrete
    # jumps between flat storeys before using the undetrended signal.
    terrace = mono_res
    terrace_scale = mono_scale_m
    if mono_raw is not None and wall_levels >= 4:
        bands = [mono_raw[a:b][struct_mask[a:b]] for a,b in zip(floor_bounds,floor_bounds[1:])]
        if all(len(x) >= 36 for x in bands):
            profile = np.array([np.median(x) for x in bands])
            steps = np.diff(profile)
            if (steps > .13).sum() >= 2 and steps.min() > -.06 and np.median(
                    [np.ptp(np.percentile(x,[20,80])) for x in bands]) < .10:
                terrace = mono_raw
                terrace_scale = min(7., 3.5/max(.25,float(np.ptp(profile))))
    if terrace is not None and terrace_scale > 0 and wall_levels >= 3:
        floor_depths: list[float] = []
        floor_valid_cnt = 0
        for y0, y1 in zip(floor_bounds, floor_bounds[1:]):
            fm = struct_mask[y0:y1]
            if int(fm.sum()) >= 36:
                floor_depths.append(float(np.median(terrace[y0:y1][fm])) * terrace_scale + mono_bias_m)
                floor_valid_cnt += 1
            else:
                floor_depths.append(np.nan)
        # Check if upper floors are clearly recessed behind lower floors (stepped terrace profile)
        # with strong horizontal LSD terrace lines!
        if floor_valid_cnt >= max(3, wall_levels - 2):
            valid_fd = [d for d in floor_depths if np.isfinite(d)]
            top_d = float(np.mean(valid_fd[: max(1, len(valid_fd) // 3)]))
            bot_d = float(np.mean(valid_fd[-max(1, len(valid_fd) // 3) :]))
            # In a stepped pyramid, bottom projects forward (larger depth) and top steps back (>= 1.1m).
            if bot_d - top_d >= 1.05:
                # Verify monotonic or near-monotonic setback trend (Spearman/Pearson with floor index).
                idx_v = np.array([i for i, d in enumerate(floor_depths) if np.isfinite(d)], dtype=np.float64)
                val_v = np.array([d for d in floor_depths if np.isfinite(d)], dtype=np.float64)
                corr = float(np.corrcoef(idx_v, val_v)[0, 1]) if len(idx_v) >= 3 and np.std(val_v) > 1e-3 else 0.0
                if corr >= 0.72:
                    is_stepped_pyramid = True
                    # Quantize into 2..4 crisp architectural terrace tiers (never noisy 1-floor jitter).
                    base_d = float(np.percentile(val_v, 80))
                    tier_offsets = [
                        _quantize_offset_m(
                            min(0., d - base_d) if np.isfinite(d) else 0.0, step_m=0.5, max_abs_m=3.5,
                        )
                        for d in floor_depths
                    ]
                    # Enforce non-increasing setback as you go UP (fi=0 is top, fi=levels-1 is ground).
                    for fi in range(len(tier_offsets) - 2, -1, -1):
                        tier_offsets[fi] = min(tier_offsets[fi], tier_offsets[fi + 1])
                    # Merge adjacent floors with identical tier offset.
                    fi = 0
                    while fi < len(tier_offsets):
                        fj = fi + 1
                        while fj < len(tier_offsets) and tier_offsets[fj] == tier_offsets[fi]:
                            fj += 1
                        off = tier_offsets[fi]
                        if off != 0.0:
                            v0 = 1.0 - floor_bounds[fj] / float(H)
                            v1 = 1.0 - floor_bounds[fi] / float(H)
                            sections.append(FacadeReliefSection(
                                u0=0.0, u1=1.0, v0=round(v0, 4), v1=round(v1, 4),
                                offset_m=off, source_camera_ids=cams_list[:3],
                            ))
                        fi = fj

    #    (B) Vertical Volumetric Risalits / Projecting Wings / Recessed Stairwells
    #        + Upper-Floor Cantilevered Towers (e.g. Asnom Kuli, Novo Lisice, Kenef, Zeleni).
    if not is_stepped_pyramid:
        # Compute metric depth per vertical zone by fusing stereo + calibrated monocular depth.
        zone_offsets: list[tuple[int, int, float, float]] = []  # (a, b, full_off_m, upper_extra_m)
        raw_z: list[float] = []
        for a, b in zip(v_cuts, v_cuts[1:]):
            z_stereo = stereo_depths.get((a, b))
            sm = struct_mask[:, a:b]
            m_val = float(np.median(mono_res[:, a:b][sm])) * mono_scale_m + mono_bias_m if (mono_res is not None and mono_scale_m > 0 and int(sm.sum()) >= 24) else None

            if z_stereo is not None and m_val is not None:
                # Fuse calibrated monocular & metric stereo weighted by stereo NCC confidence.
                w_st = float(np.clip((z_stereo[1] - 0.20) / 0.45, 0.35, 0.85))
                z_m = w_st * z_stereo[0] + (1.0 - w_st) * m_val
            elif z_stereo is not None:
                z_m = z_stereo[0]
            elif m_val is not None:
                z_m = m_val
            else:
                z_m = 0.0
            raw_z.append(float(z_m))

        # Re-center offsets relative to the weighted median plane so the main wall sits at 0.0m!
        zone_ws = np.array([max(1, b - a) for a, b in zip(v_cuts, v_cuts[1:])], dtype=np.float64)
        order_z = np.argsort(raw_z)
        cum_w = np.cumsum(zone_ws[order_z])
        base_z = float(raw_z[order_z[int(np.searchsorted(cum_w, 0.5 * cum_w[-1]))]]) if raw_z else 0.0

        # Check upper-vs-lower cantilever inside each vertical zone (catches Asnom's cantilevered upper wings!).
        y_split = floor_bounds[min(max(2, wall_levels // 3), max(1, wall_levels - 2))] if wall_levels >= 5 else 0
        for (a, b), z_m in zip(zip(v_cuts, v_cuts[1:]), raw_z):
            rel_z = z_m - base_z
            full_off = _quantize_offset_m(rel_z, step_m=0.25, max_abs_m=2.75)
            upper_extra = 0.0
            if mono_res is not None and mono_scale_m > 0 and y_split > 0 and wall_levels >= 6:
                m_up = struct_mask[:y_split, a:b]
                m_lo = struct_mask[y_split:, a:b]
                if int(m_up.sum()) >= 24 and int(m_lo.sum()) >= 36:
                    d_up = float(np.median(mono_res[:y_split, a:b][m_up])) * mono_scale_m
                    d_lo = float(np.median(mono_res[y_split:, a:b][m_lo])) * mono_scale_m
                    if d_up - d_lo >= 0.75:
                        upper_extra = _quantize_offset_m(min(1.5, d_up - d_lo), step_m=0.25, max_abs_m=1.5)
            zone_offsets.append((a, b, full_off, upper_extra))

        # Merge adjacent zones with identical (full_off, upper_extra) so we emit minimal clean volumes.
        merged: list[tuple[int, int, float, float]] = []
        for a, b, fo, ue in zone_offsets:
            if merged and merged[-1][2] == fo and merged[-1][3] == ue:
                pa, _, pfo, pue = merged[-1]
                merged[-1] = (pa, b, pfo, pue)
            else:
                merged.append((a, b, fo, ue))

        # Bilateral symmetry cleanup for volumetric relief when opposite halves mirror cleanly.
        if len(merged) >= 3:
            # Check if left and right outer zones have similar relief magnitude.
            la, lb, lfo, lue = merged[0]
            ra, rb, rfo, rue = merged[-1]
            if lfo != 0.0 and rfo != 0.0 and (lfo * rfo > 0) and abs(lfo - rfo) <= 0.5:
                avg_fo = _quantize_offset_m(0.5 * (lfo + rfo), step_m=0.25, max_abs_m=2.75)
                merged[0] = (la, lb, avg_fo, lue)
                merged[-1] = (ra, rb, avg_fo, rue)

        for a, b, fo, ue in merged:
            u0 = round(a / float(W), 4)
            u1 = round(b / float(W), 4)
            if fo != 0.0:
                sections.append(FacadeReliefSection(
                    u0=u0, u1=u1, v0=0.0, v1=round(1-y_split/H,4) if ue else 1.0,
                    offset_m=fo, source_camera_ids=cams_list[:3],
                ))
            if ue != 0.0 and y_split > 0:
                v_split = round(1.0 - y_split / float(H), 4)
                sections.append(FacadeReliefSection(
                    u0=u0, u1=u1, v0=v_split, v1=1.0,
                    offset_m=round(fo + ue, 2), source_camera_ids=cams_list[:3],
                ))

    #    (C) Recessed Ground-Floor Arcade / Commercial Colonnade (e.g. Vlae Piramidi, Zeleni):
    #        If ground floor is clearly deeper than floor above AND has dark arched/storefront bays,
    #        recess the ground floor by -0.60m..-1.0m to create genuine colonnade depth!
    if mono_res is not None and mono_scale_m > 0 and wall_levels >= 3 and not is_stepped_pyramid:
        gf_y0, gf_y1 = floor_bounds[wall_levels - 1], floor_bounds[wall_levels]
        up_y0, up_y1 = floor_bounds[wall_levels - 2], floor_bounds[wall_levels - 1]
        gm = struct_mask[gf_y0:gf_y1]
        um = struct_mask[up_y0:up_y1]
        if int(gm.sum()) >= 36 and int(um.sum()) >= 36:
            d_gf = float(np.median(mono_res[gf_y0:gf_y1][gm])) * mono_scale_m
            d_up = float(np.median(mono_res[up_y0:up_y1][um])) * mono_scale_m
            if d_up - d_gf >= 0.70:
                gf_off = _quantize_offset_m(max(-1.25, d_gf - d_up), step_m=0.25, max_abs_m=1.25)
                if gf_off <= -0.50:
                    v_gf_top = round(1.0 - gf_y0 / float(H), 4)
                    for section in sections:
                        section.v0 = max(section.v0, v_gf_top)
                    sections.append(FacadeReliefSection(
                        u0=0.0, u1=1.0, v0=0.0, v1=v_gf_top,
                        offset_m=gf_off, source_camera_ids=cams_list[:3],
                    ))

    # If neither stereo nor monocular produced relief, fall back to coarse_choices if any were non-zero.
    if not sections and coarse_edges is not None and coarse_choices is not None and len(coarse_choices) > 0:
        from .facade_relief import OFFSETS
        for left, right, ch in zip(coarse_edges, coarse_edges[1:], coarse_choices):
            if OFFSETS[ch] != 0.0:
                sections.append(FacadeReliefSection(
                    u0=round(left / float(W), 4),
                    u1=round(right / float(W), 4),
                    v0=0.0, v1=1.0,
                    offset_m=OFFSETS[ch],
                    source_camera_ids=cams_list[:3],
                ))

    if camera_cache is not None and len(samples_for_depth)>=2:
        local = local_sweep(facade,samples_for_depth,wall_height_m,floor_bounds,v_cuts)
        return joint_sections(sections,local,v_cuts,floor_bounds,cams_list)
    return sections


def camera_prior(face, samples, height, shape, cache):
    """Reuse perspective depth across walls. Reject unreliable edge-on views."""
    from .facade_reconstructor import _wall_points
    from .geometry import project_points
    if not samples:
        return None
    points = _wall_points(face,height,shape).reshape(-1,3)
    num = np.zeros(shape,np.float32)
    den = np.zeros_like(num)
    for _,view,_,valid in samples[:3]:
        key = ("v2-depth",view.id)
        if key not in cache:
            cache[key] = _DEPTH_ESTIMATOR.predict(view.rgb,np.ones(view.rgb.shape[:2],bool))
            old = [k for k in cache if isinstance(k,tuple) and k[0]=="v2-depth"]
            if len(old)>12:
                del cache[old[0]]
        depth = cache[key]
        if depth is None:
            continue
        uv,z = project_points(points,view.params)
        x,y = uv.T.astype(np.float32).reshape(2,*shape)
        d = cv2.remap(depth,x,y,cv2.INTER_LINEAR)
        m = valid & (z.reshape(shape)>1) & (d>0)
        if m.sum()<96:
            continue
        residual = _detrend_depth_plane(d,m)
        scale = np.percentile(abs(residual[m]),90)
        if scale<.012:
            continue
        num[m] += np.clip(residual[m]*min(4,.25/scale),-.6,.6)
        den[m] += 1
    return num/np.maximum(den,1) if den.any() else None


def local_sweep(face,samples,height,bounds,cuts):
    """Robust local stereo costs at floor and pier intersections."""
    from .facade_depth import _camera, _warp_to_plane
    views = []
    for _,view,rgb,mask in samples[:5]:
        cam = _camera(view,face,height)
        if cam[2]<7:
            continue
        gray = cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)
        views.append((gray-cv2.GaussianBlur(gray,(0,0),2),mask,cam))
    if len(views)<2:
        return {}
    h,w = views[0][1].shape
    stride = max(1,round(w/320))
    y,x = np.mgrid[:h:stride,:w:stride].astype(np.float32)
    idx = np.searchsorted(bounds[1:],y,side="right")*(len(cuts)-1)+np.searchsorted(cuts[1:],x,side="right")
    n = (len(bounds)-1)*(len(cuts)-1)
    def sums(arr):
        return np.bincount(idx.ravel(),weights=arr.ravel(),minlength=n)
    offsets = np.arange(-8.,5.01,.5)
    costs = []
    gpu = _batch_warps(views,x,y,offsets)
    for k,z in enumerate(offsets):
        warped = ([(a[k,0],a[k,1]>.99) for a in gpu] if gpu is not None else
                  [_warp_to_plane(im,m,cam,z,x,y) for im,m,cam in views])
        score = np.zeros(n)
        count = np.zeros(n)
        for i,(a,ma) in enumerate(warped):
            if a is None:
                continue
            for j,(b,mb) in enumerate(warped[:i]):
                if b is None:
                    continue
                ca,cb = views[i][2],views[j][2]
                if abs(math.atan2((ca[0]-.5)*face.length,ca[2])-math.atan2((cb[0]-.5)*face.length,cb[2]))<.09:
                    continue
                m = ma & mb
                den = np.sqrt(sums(m*a*a)*sums(m*b*b))
                valid = (sums(m)>=40)&(den>800)
                score += valid*sums(m*a*b)/np.maximum(den,1)
                count += valid
        costs.append(np.where(count>0,score/np.maximum(count,1),-1))
    result = {}
    for k,row in enumerate(np.array(costs).T):
        best = row.argmax()
        if best==0 or best==len(row)-1 or row[best]<.48:
            continue
        if row[best]-max(row[abs(offsets-offsets[best])>1])<.1:
            continue
        l,m,r = row[best-1:best+2]
        delta = np.clip(.25*(r-l)/max(1e-5,2*m-l-r),-.25,.25)
        result[divmod(k,len(cuts)-1)] = round(float(offsets[best]+delta)*4)/4
    return result


def joint_sections(sections, local, cuts, bounds, contributors):
    """Keep contiguous stereo-supported patches and preserve other macro planes."""
    if not local:
        return sections
    out = []
    w,h = cuts[-1],bounds[-1]
    for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
        for j,(l,r) in enumerate(zip(cuts,cuts[1:])):
            u,v = (l+r)/(2*w),1-(a+b)/(2*h)
            z = next((s.offset_m for s in sections if s.u0<=u<s.u1 and s.v0<=v<s.v1),0)
            d = local.get((i,j))
            if d is not None and any(abs(local.get(t,100)-d)<=.5 for t in
                    [(i-1,j),(i+1,j),(i,j-1),(i,j+1)]):
                z = d
            if z:
                out.append(FacadeReliefSection(u0=l/w,u1=r/w,v0=1-b/h,v1=1-a/h,
                    offset_m=z,source_camera_ids=contributors[:3]))
    return out


def _batch_warps(views,x,y,offsets):
    # Bound device allocations on long slabs. Smaller batches are faster on CPU.
    if x.size<16000 or x.size>120000 or any(cam[2]<=max(offsets)+2 for _,_,cam in views):
        return None
    try:
        import torch
        if not torch.cuda.is_available():
            return None
        result = []
        with torch.inference_mode():
            points = torch.as_tensor(np.stack([x,y],-1),device="cuda")
            z = torch.as_tensor(offsets,dtype=torch.float32,device="cuda")[:,None,None,None]
            for im,m,(u,v,d) in views:
                h,w = im.shape
                center = points.new_tensor([u*w,(1-v)*h])
                grid = center+(points-center)*(float(d)/(float(d)-z))
                grid = grid*points.new_tensor([2/(w-1),2/(h-1)])-1
                src = torch.as_tensor(np.stack([im,m]),device="cuda",dtype=torch.float32)
                result.append(torch.nn.functional.grid_sample(
                    src.expand(len(offsets),-1,-1,-1),grid,align_corners=True).cpu().numpy())
        return result
    except (ImportError,RuntimeError) as exc:
        logger.debug("Using CPU stereo warp: %s",exc)
        return None
