"""Multiscale multi-view registration of wall-canvas stacks (v2).

All views of one wall are resampled onto the same metric canvas, but camera poses are imperfect, so the
views disagree by several decimetres up to a few metres of wall-plane error, plus small scale / rotation /
perspective residue. `register_views` estimates, for every view, a 3x3 transform (source pixel -> aligned
pixel) that registers it to a robust reference.

Method
  * Edge images only: gradient magnitude of log-intensity (a gain change in exposure is a constant offset in
    log space, so the edge map is exposure invariant), zero outside the (eroded) valid mask.
  * Coarse-to-fine pyramid. The coarsest level (about 4-8 px/m) does an exhaustive masked normalised
    cross-correlation search over translations up to `max_shift_m` of wall plane (FFT based, exact masked
    NCC, overlap-normalised). Finer levels refine translation to sub-pixel inside a small window.
  * The motion model starts as translation and escalates (Euclidean, affine, homography; ECC) only when the
    model demonstrably raises the masked edge correlation by a margin and satisfies sanity limits
    (bounded scale, rotation, shear, perspective; orientation and area preserved, so it cannot collapse or
    flip the image).
  * Reference: the strongest view (the anchor, never moved), then a leave-one-out weighted consensus of the
    registered views, which also registers views that barely overlap the anchor.
  * Per view quality = overlap-weighted NCC of edges after registration. Views that overlap the reference
    clearly yet correlate poorly even after registration are rejected (weight 0) or down-weighted.
Everything is deterministic and runs on CPU at a capped working resolution.
"""
from __future__ import annotations

import math
import os

import cv2
import numpy as np
from scipy import fft as sfft

MAX_SHIFT_M = 3.0
MAX_WORK_SIDE = 448            # longest side at the finest working level
COARSE_PPM = (4.0, 8.0)        # px/m range targeted for the coarsest level
SEARCH_GATE = 0.20             # minimum NCC for a coarse peak to be believed
SEARCH_MARGIN = 0.03           # a moved peak must beat the zero-shift score by this
MIN_OVERLAP_FRAC = 0.04        # of the smaller valid area, for a correlation to be trusted
REJECT_NCC = 0.12
DOWNWEIGHT_NCC = 0.25
JUDGE_OVERLAP = 0.12           # fraction of the view that must overlap the reference to judge it
MODEL_MARGIN = {"scale": 0.025, "euclid": 0.012, "affine": 0.02, "homography": 0.05}
MAX_ROT_DEG = 5.0
SCALE_RANGE = (0.88, 1.14)
MAX_SHEAR = 0.06
MAX_PERSP = 2.5e-3             # |h20|, |h21| in 1/px at the working level (per 1000 px = 2.5)


# ---------------------------------------------------------------------------------------------- transforms
def _scale_T(fx: float, fy: float) -> np.ndarray:
    """Pixel-centre-aware map from a coarser grid to a finer grid with scale (fx, fy)."""
    return np.array([[fx, 0, 0.5 * (fx - 1)], [0, fy, 0.5 * (fy - 1)], [0, 0, 1.0]], dtype=np.float64)


def _conj(T: np.ndarray, fx: float, fy: float) -> np.ndarray:
    """Express transform T (defined on a grid) on a grid that is (fx, fy) times finer."""
    S = _scale_T(fx, fy)
    return S @ T @ np.linalg.inv(S)


def warp_with_transform(img, T, shape, interp=cv2.INTER_LINEAR, border=0):
    """Warp `img` with the forward 3x3 transform `T` (source px -> output px) into `shape` (h, w[, ...])."""
    h, w = int(shape[0]), int(shape[1])
    T = np.asarray(T, dtype=np.float64)
    if np.allclose(T, np.eye(3), atol=1e-9) and img.shape[:2] == (h, w):
        return img.copy()
    if np.allclose(T[2], [0, 0, 1], atol=1e-12):
        return cv2.warpAffine(img, T[:2], (w, h), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=border)
    return cv2.warpPerspective(img, T, (w, h), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=border)


def _sane(T: np.ndarray, shape, max_shift_px: tuple[float, float]) -> bool:
    """Reject collapse / flip / extreme warps. T is forward (src -> dst) on a grid of `shape`."""
    h, w = shape
    if not np.all(np.isfinite(T)):
        return False
    A = T[:2, :2]
    det = float(np.linalg.det(A))
    if det <= 0.5:
        return False
    sv = np.linalg.svd(A, compute_uv=False)
    if sv[1] < SCALE_RANGE[0] or sv[0] > SCALE_RANGE[1]:
        return False
    rot = math.degrees(math.atan2(A[1, 0] - A[0, 1], A[0, 0] + A[1, 1]))
    if abs(rot) > MAX_ROT_DEG:
        return False
    if abs(T[2, 0]) > MAX_PERSP or abs(T[2, 1]) > MAX_PERSP:
        return False
    corners = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], dtype=np.float64).T
    mapped = T @ corners
    if np.any(mapped[2] <= 0.2):
        return False
    pts = (mapped[:2] / mapped[2]).T
    disp = pts - corners[:2].T
    if np.any(np.abs(disp[:, 0]) > max_shift_px[0] * 1.35 + 2) or np.any(np.abs(disp[:, 1]) > max_shift_px[1] * 1.35 + 2):
        return False
    x, y = pts[:, 0], pts[:, 1]
    area = 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    if not (0.8 * w * h <= area <= 1.25 * w * h):  # orientation preserved, no collapse
        return False
    # shear: skew between the mapped basis vectors
    c = float(np.dot(A[:, 0], A[:, 1]) / max(np.linalg.norm(A[:, 0]) * np.linalg.norm(A[:, 1]), 1e-9))
    return abs(c) <= MAX_SHEAR + 0.02


# ---------------------------------------------------------------------------------------------- edge maps
def _edge_map(rgb: np.ndarray, weight: np.ndarray):
    """Exposure-invariant edge strength + eroded validity mask at the resolution of the inputs."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    lg = np.log(gray + 12.0)
    lg = cv2.GaussianBlur(lg, (0, 0), 1.0)
    mag = np.hypot(cv2.Sobel(lg, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(lg, cv2.CV_32F, 0, 1, ksize=3))
    valid = weight > 0
    # Vegetation (excess green) carries dense, view-dependent edges that swamp the wall's own structure.
    f = rgb.astype(np.int16)
    green = ((2 * f[..., 1] - f[..., 0] - f[..., 2]) > 22) & (f[..., 1] > 50)
    green = cv2.dilate(cv2.morphologyEx(green.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)),
                       np.ones((7, 7), np.uint8)) > 0
    if green.mean() < 0.85:  # a wall that is genuinely green-painted stays usable
        valid = valid & ~green
    valid = cv2.erode(valid.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    if valid.sum() < 16:
        return np.zeros_like(mag), valid
    cap = float(np.percentile(mag[valid], 98.0))
    if cap < 1e-4:
        return np.zeros_like(mag), valid
    mag = np.minimum(mag, cap) / cap
    return np.where(valid, mag, 0.0).astype(np.float32), valid


def _pyramid(edge: np.ndarray, mask: np.ndarray, levels: int):
    out = [(edge, mask)]
    for _ in range(levels - 1):
        e, m = out[-1]
        e2 = cv2.pyrDown(e)
        m2 = cv2.pyrDown(m.astype(np.float32)) > 0.95
        e2 = np.where(m2, e2, 0.0).astype(np.float32)
        out.append((e2, m2))
    return out


# ---------------------------------------------------------------------------------------------- masked NCC
def _masked_ncc_map(a, am, b, bm, rx: int, ry: int, min_overlap: float):
    """NCC for every integer shift d (|dx|<=rx, |dy|<=ry) with a(x) ~ b(x - d), over the overlap only.

    Returns (map of shape (2*ry+1, 2*rx+1), overlap count map)."""
    h, w = a.shape
    H = sfft.next_fast_len(h + ry, real=True)
    W = sfft.next_fast_len(w + rx, real=True)
    amf, bmf = am.astype(np.float32), bm.astype(np.float32)
    af, bf = a.astype(np.float32) * amf, b.astype(np.float32) * bmf
    fft = lambda x: sfft.rfft2(x, s=(H, W))
    Fa, Fa2, Fam = fft(af), fft(af * af), fft(amf)
    Fb, Fb2, Fbm = fft(bf), fft(bf * bf), fft(bmf)

    def corr(F, G):  # sum_x f(x) g(x - d)
        full = sfft.irfft2(F * np.conj(G), s=(H, W))
        ys = np.arange(-ry, ry + 1) % H
        xs = np.arange(-rx, rx + 1) % W
        return full[np.ix_(ys, xs)]

    N = corr(Fam, Fbm)
    Sab = corr(Fa, Fb)
    Sa = corr(Fa, Fbm)
    Sb = corr(Fam, Fb)
    Saa = corr(Fa2, Fbm)
    Sbb = corr(Fam, Fb2)
    N, Sab, Sa, Sb, Saa, Sbb = (x.astype(np.float64) for x in (N, Sab, Sa, Sb, Saa, Sbb))
    Nsafe = np.maximum(N, 1e-9)
    num = Sab - Sa * Sb / Nsafe
    va = np.maximum(Saa - Sa * Sa / Nsafe, 0.0)
    vb = np.maximum(Sbb - Sb * Sb / Nsafe, 0.0)
    den = np.sqrt(va * vb)
    ncc = np.where((N >= min_overlap) & (den > 1e-6), num / np.maximum(den, 1e-9), -1.0)
    return ncc, N


def _best_shift(ncc, rx: int, ry: int, reg: float = 0.02):
    """Peak with a slight pull toward zero shift, sub-pixel by parabola. Returns (dx, dy, score, zero_score)."""
    yy, xx = np.mgrid[-ry:ry + 1, -rx:rx + 1]
    pen = reg * np.hypot(xx / max(rx, 1), yy / max(ry, 1))
    biased = ncc - pen
    iy, ix = np.unravel_index(int(np.argmax(biased)), biased.shape)
    score = float(ncc[iy, ix])
    sx = sy = 0.0
    if 0 < ix < ncc.shape[1] - 1:
        l, c, r = ncc[iy, ix - 1], ncc[iy, ix], ncc[iy, ix + 1]
        d = l - 2 * c + r
        if d < -1e-9 and min(l, r) > -0.99:
            sx = float(np.clip(0.5 * (l - r) / d, -0.5, 0.5))
    if 0 < iy < ncc.shape[0] - 1:
        u, c, dn = ncc[iy - 1, ix], ncc[iy, ix], ncc[iy + 1, ix]
        d = u - 2 * c + dn
        if d < -1e-9 and min(u, dn) > -0.99:
            sy = float(np.clip(0.5 * (u - dn) / d, -0.5, 0.5))
    return float(ix - rx) + sx, float(iy - ry) + sy, score, float(ncc[ry, rx])


def _score(ref_e, ref_m, src_e, src_m):
    """Overlap-weighted NCC (zero shift) of lightly blurred edges. Returns (ncc, overlap_px)."""
    a = cv2.GaussianBlur(ref_e, (0, 0), 1.2)
    b = cv2.GaussianBlur(src_e, (0, 0), 1.2)
    ov = ref_m & src_m
    n = int(ov.sum())
    if n < 24:
        return -1.0, n
    av, bv = a[ov].astype(np.float64), b[ov].astype(np.float64)
    av -= av.mean()
    bv -= bv.mean()
    den = float(np.linalg.norm(av) * np.linalg.norm(bv))
    if den < 1e-6:
        return -1.0, n
    return float(np.dot(av, bv) / den), n


def _shift_img(img, dx, dy, interp=cv2.INTER_LINEAR):
    M = np.array([[1, 0, dx], [0, 1, dy]], dtype=np.float64)
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=interp,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def _shift_mask(m, dx, dy):
    return _shift_img(m.astype(np.float32), dx, dy) > 0.95


# ---------------------------------------------------------------------------------------------- ECC escalation
def _ecc(ref_e, ref_m, src_e, src_m, W, motion):
    """ECC with W mapping ref coords -> src coords. Returns refined 3x3 W or None."""
    inb = cv2.warpPerspective(ref_m.astype(np.uint8), W.astype(np.float64), (src_e.shape[1], src_e.shape[0]),
                              flags=cv2.INTER_NEAREST) > 0
    mask = (inb & src_m).astype(np.uint8)
    if int(mask.sum()) < 64:
        return None
    init = W.astype(np.float32) if motion == cv2.MOTION_HOMOGRAPHY else W[:2].astype(np.float32)
    try:
        _, out = cv2.findTransformECC(
            cv2.GaussianBlur(ref_e, (0, 0), 1.0), cv2.GaussianBlur(src_e, (0, 0), 1.0), init, motion,
            (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 1e-4), mask, 5)
    except cv2.error:
        return None
    out = np.vstack([out, [0, 0, 1]]) if out.shape[0] == 2 else out
    return out.astype(np.float64)


def _escalate(ref_e, ref_m, src_e, src_m, t, max_shift_px):
    """Try Euclidean -> affine -> homography on top of translation t=(dx,dy) (forward). Returns forward 3x3, name."""
    shape = ref_e.shape
    T = np.array([[1, 0, t[0]], [0, 1, t[1]], [0, 0, 1.0]])
    best_T, name = T, "translation"
    best = _score(ref_e, ref_m, cv2.warpPerspective(src_e, T, shape[::-1]),
                  ref_m & (cv2.warpPerspective(src_m.astype(np.uint8), T, shape[::-1], flags=cv2.INTER_NEAREST) > 0))[0]
    mode = os.environ.get("V2_REG_MODELS", "scale")
    if mode == "translation":
        return best_T, name, best
    if mode == "scale":  # rectified wall plane: translation + uniform scale only
        chain = [("scale", cv2.MOTION_AFFINE)]
    else:
        chain = [("euclid", cv2.MOTION_EUCLIDEAN), ("affine", cv2.MOTION_AFFINE), ("homography", cv2.MOTION_HOMOGRAPHY)]
    for label, motion in chain:
        if label == "homography" and name != "affine":
            break
        W0 = np.linalg.inv(best_T)
        W = _ecc(ref_e, ref_m, src_e, src_m, W0, motion)
        if W is None:
            continue
        cand = np.linalg.inv(W)
        cand /= cand[2, 2]
        if label == "scale":
            sc_ = float(math.sqrt(max(np.linalg.det(cand[:2, :2]), 1e-6)))
            ctr = np.array([shape[1] / 2.0, shape[0] / 2.0, 1.0])
            c2 = (cand @ ctr)[:2]
            cand = np.array([[sc_, 0, c2[0] - sc_ * ctr[0]], [0, sc_, c2[1] - sc_ * ctr[1]], [0, 0, 1.0]])
        if not _sane(cand, shape, max_shift_px):
            continue
        w_e = cv2.warpPerspective(src_e, cand, shape[::-1])
        w_m = cv2.warpPerspective(src_m.astype(np.uint8), cand, shape[::-1], flags=cv2.INTER_NEAREST) > 0
        sc, n = _score(ref_e, ref_m, w_e, ref_m & w_m)
        if sc > best + MODEL_MARGIN[label]:
            best, best_T, name = sc, cand, label
    return best_T, name, best


# ---------------------------------------------------------------------------------------------- pair registration
def _register_pair(ref_pyr, src_pyr0, work_ppm, shape, max_shift_m, allow_escalate):
    """Register src (already pre-warped by its current transform) to ref. Returns (R 3x3 forward on level 0, model).

    ref_pyr / src_pyr0: lists of (edge, mask) per level (0 = finest working level)."""
    n_lev = len(ref_pyr)
    h0, w0 = shape
    ppm_c = work_ppm / (2 ** (n_lev - 1))
    t = np.zeros(2)
    ce, cm = ref_pyr[-1]
    se, sm = src_pyr0[-1]
    ch, cw = ce.shape
    rx = int(min(max(2, round(max_shift_m * ppm_c)), 0.4 * cw))
    ry = int(min(max(2, round(max_shift_m * ppm_c)), 0.4 * ch))
    min_ov = max(24.0, MIN_OVERLAP_FRAC * min(int(cm.sum()), int(sm.sum())))
    ncc, _ = _masked_ncc_map(ce, cm, se, sm, rx, ry, min_ov)
    dx, dy, sc, zero = _best_shift(ncc, rx, ry)
    confident = sc >= SEARCH_GATE and sc >= zero + SEARCH_MARGIN
    starts = [np.zeros(2)]
    if confident:
        starts = [np.array([dx, dy])]
        # a few runner-up peaks: coarse NCC can prefer a spurious peak (repetitive structure, scale residue)
        work = ncc.copy()
        yy, xx = np.mgrid[-ry:ry + 1, -rx:rx + 1]
        work[(np.abs(xx - dx) <= 2.5) & (np.abs(yy - dy) <= 2.5)] = -1.0
        for _ in range(2):
            iy, ix = np.unravel_index(int(np.argmax(work)), work.shape)
            if work[iy, ix] < max(SEARCH_GATE, sc - 0.12):
                break
            starts.append(np.array([float(ix - rx), float(iy - ry)]))
            work[(np.abs(xx - (ix - rx)) <= 2.5) & (np.abs(yy - (iy - ry)) <= 2.5)] = -1.0

    def refine(t):
        for lev in range(n_lev - 2, -1, -1):
            t = t * 2.0
            re, rm = ref_pyr[lev]
            se, sm = src_pyr0[lev]
            r = 2
            for _ in range(2 if lev == 0 else 1):
                s_sh, m_sh = _shift_img(se, t[0], t[1]), _shift_mask(sm, t[0], t[1])
                ncc, _ = _masked_ncc_map(cv2.GaussianBlur(re, (0, 0), 0.8), rm, cv2.GaussianBlur(s_sh, (0, 0), 0.8), m_sh,
                                         r, r, max(24.0, MIN_OVERLAP_FRAC * min(int(rm.sum()), int(m_sh.sum()))))
                ddx, ddy, s2, z2 = _best_shift(ncc, r, r, reg=0.0)
                if s2 > z2 and s2 > 0.05:
                    t = t + np.array([ddx, ddy])
        return t

    if len(starts) == 1:
        t = refine(starts[0])
    else:
        best_sc, t = -2.0, starts[0]
        e0, m0 = ref_pyr[0]
        for st in starts:
            cand = refine(st)
            s0 = _score(e0, m0, _shift_img(src_pyr0[0][0], cand[0], cand[1]),
                        m0 & _shift_mask(src_pyr0[0][1], cand[0], cand[1]))[0]
            if s0 > best_sc:
                best_sc, t = s0, cand
    max_px = (max_shift_m * work_ppm + 2, max_shift_m * work_ppm + 2)
    T = np.array([[1, 0, t[0]], [0, 1, t[1]], [0, 0, 1.0]])
    model = "translation"
    if allow_escalate and (confident or sc > 0.0):
        e_lev = 1 if n_lev >= 2 else 0
        re, rm = ref_pyr[e_lev]
        se, sm = src_pyr0[e_lev]
        f = float(2 ** e_lev)
        t_e = t / f
        mx = (max_px[0] / f + 2, max_px[1] / f + 2)
        Te, model_e, _ = _escalate(re, rm, se, sm, t_e, mx)
        if model_e != "translation":
            Tf = _conj(Te, f, f)
            if _sane(Tf, shape, max_px):
                # polish translation of the escalated model at the finest level
                T, model = Tf, model_e
                fe, fm = src_pyr0[0]
                w_e = warp_with_transform(fe, T, shape)
                w_m = warp_with_transform(fm.astype(np.uint8), T, shape, cv2.INTER_NEAREST) > 0
                r_e, r_m = ref_pyr[0]
                ncc, _ = _masked_ncc_map(cv2.GaussianBlur(r_e, (0, 0), 0.8), r_m, cv2.GaussianBlur(w_e, (0, 0), 0.8), w_m,
                                         2, 2, max(24.0, MIN_OVERLAP_FRAC * min(int(r_m.sum()), int(w_m.sum()))))
                ddx, ddy, s2, z2 = _best_shift(ncc, 2, 2, reg=0.0)
                if s2 > z2:
                    T = np.array([[1, 0, ddx], [0, 1, ddy], [0, 0, 1.0]]) @ T
    if not _sane(T, shape, max_px):
        return np.eye(3), "identity"
    return T, model


# ---------------------------------------------------------------------------------------------- main entry
def register_views(rgb_stack, weight_stack, wall_width_m, wall_height_m, max_shift_m: float = MAX_SHIFT_M,
                   passes: int = 2):
    """Register every view of (V,H,W,3)/(V,H,W) stacks to a robust reference.

    Returns (aligned_rgb, aligned_weight, transforms, info). `transforms[i]` is the forward 3x3 (source px ->
    aligned px, full-resolution canvas) that was applied to view i; apply it to any other per-view map with
    `warp_with_transform`. `info` = {"anchor": idx, "views": [{quality, ncc_before, ncc_after, model,
    overlap, rejected, downweight}]}. Rejected views get weight 0. The anchor is never moved."""
    rgb_stack = np.asarray(rgb_stack)
    weight_stack = np.asarray(weight_stack)
    n, H, W = weight_stack.shape
    aligned_rgb, aligned_w = rgb_stack.copy(), weight_stack.copy()
    transforms = [np.eye(3) for _ in range(n)]
    totals = weight_stack.reshape(n, -1).sum(axis=1)
    anchor = int(np.argmax(totals)) if n else 0
    info = {"anchor": anchor, "views": [dict(quality=1.0 if i == anchor else 0.0, ncc_before=None, ncc_after=None,
                                              model="identity", overlap=0.0, rejected=False, downweight=1.0)
                                        for i in range(n)]}
    if n < 2 or H < 40 or W < 40:
        return aligned_rgb, aligned_w, transforms, info

    # ---- working resolution
    sc = min(1.0, MAX_WORK_SIDE / float(max(H, W)))
    wh, ww = max(32, int(round(H * sc))), max(32, int(round(W * sc)))
    fx, fy = W / float(ww), H / float(wh)
    ppm = 0.5 * (ww / max(wall_width_m, 1.0) + wh / max(wall_height_m, 1.0))
    n_lev = 1
    while ppm / (2 ** (n_lev - 1)) > COARSE_PPM[1] and min(wh, ww) / (2 ** n_lev) >= 28:
        n_lev += 1
    edges, masks = [], []
    for i in range(n):
        rgb_w = cv2.resize(rgb_stack[i], (ww, wh), interpolation=cv2.INTER_AREA) if sc < 1 else rgb_stack[i]
        w_w = cv2.resize((weight_stack[i] > 0).astype(np.float32), (ww, wh), interpolation=cv2.INTER_AREA) if sc < 1 \
            else (weight_stack[i] > 0).astype(np.float32)
        e, m = _edge_map(rgb_w, np.where(w_w > 0.5, 1.0, 0.0))
        edges.append(e)
        masks.append(m)
    shape = (wh, ww)
    T_work = [np.eye(3) for _ in range(n)]
    models = ["identity"] * n
    ref_pyr_anchor = _pyramid(edges[anchor], masks[anchor], n_lev)
    valid_idx = [i for i in range(n) if i != anchor and masks[i].sum() >= 64]
    needs_full = set()

    def prewarped(i, T):
        e = warp_with_transform(edges[i], T, shape)
        m = warp_with_transform(masks[i].astype(np.uint8), T, shape, cv2.INTER_NEAREST) > 0
        return _pyramid(np.where(m, e, 0.0).astype(np.float32), m, n_lev)

    # ---- pass 1: against the anchor (translation, then model escalation)
    for i in valid_idx:
        ov = int((masks[i] & masks[anchor]).sum())
        if ov < MIN_OVERLAP_FRAC * min(int(masks[i].sum()), int(masks[anchor].sum())) or ov < 48:
            needs_full.add(i)
            continue
        T, model = _register_pair(ref_pyr_anchor, _pyramid(edges[i], masks[i], n_lev), ppm, shape, max_shift_m, True)
        T_work[i], models[i] = T, model

    # ---- pass 2+: against the leave-one-out weighted consensus (also reaches views that miss the anchor)
    live = set(range(n))
    for p in range(max(0, passes - 1) if n >= 3 else 0):
        warped = {}
        for j in range(n):
            T = T_work[j]
            e = warp_with_transform(edges[j], T, shape)
            m = warp_with_transform(masks[j].astype(np.uint8), T, shape, cv2.INTER_NEAREST) > 0
            warped[j] = (np.where(m, e, 0.0).astype(np.float32), m)
        for i in valid_idx:
            others = [j for j in live if j != i and (j == anchor or j not in needs_full or p > 0)]
            if not others:
                continue
            wsum = sum((2.0 if j == anchor else 1.0) * warped[j][1].astype(np.float32) for j in others)
            esum = sum((2.0 if j == anchor else 1.0) * warped[j][0] for j in others)
            cons_m = wsum > 0
            cons_e = np.where(cons_m, esum / np.maximum(wsum, 1e-6), 0.0).astype(np.float32)
            ref_pyr = _pyramid(cons_e, cons_m, n_lev)
            was_full = i in needs_full
            T0 = T_work[i]
            src_pyr = prewarped(i, T0)
            before = _score(cons_e, cons_m, warped[i][0], warped[i][1])[0]
            R, model = _register_pair(ref_pyr, src_pyr, ppm, shape, max_shift_m if was_full else min(max_shift_m, 1.2),
                                      False)
            cand = R @ T0
            e_c = warp_with_transform(edges[i], cand, shape)
            m_c = warp_with_transform(masks[i].astype(np.uint8), cand, shape, cv2.INTER_NEAREST) > 0
            after = _score(cons_e, cons_m, e_c, m_c & cons_m)[0]
            lim = (max_shift_m * ppm + 2,) * 2
            if after > before + 0.01 and _sane(cand, shape, lim):
                T_work[i] = cand
                warped[i] = (np.where(m_c, e_c, 0.0).astype(np.float32), m_c)
                models[i] = models[i] if model == "translation" else model
                needs_full.discard(i)

    # ---- final per-view scoring against the leave-one-out consensus (anchor-only for two views)
    final_w = {}
    for j in range(n):
        T = T_work[j]
        e = warp_with_transform(edges[j], T, shape)
        m = warp_with_transform(masks[j].astype(np.uint8), T, shape, cv2.INTER_NEAREST) > 0
        final_w[j] = (np.where(m, e, 0.0).astype(np.float32), m)
    for i in range(n):
        rec = info["views"][i]
        if i == anchor:
            continue
        others = [j for j in range(n) if j != i and not info["views"][j]["rejected"]]
        wsum = sum((2.0 if j == anchor else 1.0) * final_w[j][1].astype(np.float32) for j in others)
        esum = sum((2.0 if j == anchor else 1.0) * final_w[j][0] for j in others)
        cons_m = wsum > 0
        cons_e = np.where(cons_m, esum / np.maximum(wsum, 1e-6), 0.0).astype(np.float32)
        view_px = max(int(masks[i].sum()), 1)
        n_before, ov_b = _score(cons_e, cons_m, edges[i], masks[i])
        n_after, ov_a = _score(cons_e, cons_m, final_w[i][0], final_w[i][1] & cons_m)
        ov_frac = ov_a / float(view_px)
        rec.update(ncc_before=float(n_before), ncc_after=float(n_after), overlap=float(ov_frac), model=models[i])
        if n_after < n_before + 0.005 and T_work[i] is not None and models[i] != "identity":
            T_work[i], models[i] = np.eye(3), "identity"  # registration did not help: do not move the view
            rec.update(model="identity", ncc_after=float(n_before))
            n_after = n_before
            final_w[i] = (edges[i], masks[i])
        ov_id = ov_b / float(view_px)
        if ov_id > 0 and ov_frac < 0.6 * ov_id:  # moved mostly out of the overlap: the fit rests on a sliver
            n_after = n_after * ov_frac / (0.6 * ov_id)
        judged = max(ov_frac, ov_id) >= JUDGE_OVERLAP
        rec["quality"] = float(max(0.0, n_after) * min(1.0, ov_frac / 0.25)) if judged else 0.0
        if judged and n_after < REJECT_NCC:
            if os.environ.get("V2_REG_REJECT", "soft") == "hard" and n >= 4:
                rec["rejected"] = True
                rec["downweight"] = 0.0
            else:  # conservative: keep the view at reduced weight, never delete coverage
                rec["downweight"] = 0.3
        elif judged and n_after < DOWNWEIGHT_NCC:
            rec["downweight"] = float(np.clip(n_after / DOWNWEIGHT_NCC, 0.3, 1.0))
        if rec["downweight"] < 1.0 and n <= 3:
            rec["downweight"] = max(rec["downweight"], 0.6)  # too few views to judge

    # ---- apply to the full-resolution stacks
    for i in range(n):
        rec = info["views"][i]
        T_full = _conj(T_work[i], fx, fy) if (fx != 1.0 or fy != 1.0) else T_work[i].copy()
        if models[i] == "identity" or np.allclose(T_work[i], np.eye(3)):
            T_full = np.eye(3)
        transforms[i] = T_full
        if not np.allclose(T_full, np.eye(3)):
            aligned_rgb[i] = warp_with_transform(rgb_stack[i], T_full, (H, W), cv2.INTER_CUBIC)
            aligned_w[i] = warp_with_transform(weight_stack[i].astype(np.float32), T_full, (H, W))
        if rec["rejected"]:
            aligned_w[i] = np.zeros_like(aligned_w[i])
        elif rec["downweight"] < 1.0:
            aligned_w[i] = aligned_w[i] * rec["downweight"]
    return aligned_rgb, aligned_w, transforms, info
