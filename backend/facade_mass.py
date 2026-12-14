"""Fit stepped apartment wings in a rectified image at 14 pixels per metre."""

import itertools
from types import SimpleNamespace

import cv2
import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import find_peaks

from .facade_depth import measure_bay_depths
from .facade_finishes import terrace_color
from .facade_layouts import Wall, color
from .facade_visibility import not_occluded_by_other_building
from .facade_wings import _symmetrize_stacks, floating_panels, mass_profile, terrace_returns, wrap_terrace
from .geometry import project_points
from .models import RoofSpan


SCALE = 14
EXTRA = 1.35


def _local_wall_brightness(g, m, y):
    """Estimate smooth local wall luminance across columns so shadowed bays match sunlit ones."""
    h, w = g.shape
    ok = m & (np.arange(h)[:, None] > y + 18)
    step = max(8, min(20, w // 24))
    xs = np.arange(0, w, step)
    if xs[-1] != w - 1:
        xs = np.append(xs, w - 1)
    vals = np.full(len(xs), np.nan, dtype=np.float32)
    half = 42
    for i, x in enumerate(xs):
        lo, hi = max(0, x - half), min(w, x + half)
        sub_m = ok[:, lo:hi]
        if sub_m.sum() >= 60:
            vals[i] = float(np.percentile(g[:, lo:hi][sub_m], 85))
    valid = np.isfinite(vals)
    if not valid.any():
        return np.full(w, 200.0, dtype=np.float32)
    filled = np.interp(np.arange(w), xs[valid], vals[valid])
    return np.clip(filled, 75.0, 240.0).astype(np.float32)


def signal(g, m, y, *, normalize=False):
    h, _l = g.shape
    ok = m & (np.arange(h)[:, None] > y + 20)
    cnt = ok.sum(0)
    dy = np.abs(g[4:] - g[:-4]) * (ok[4:] & ok[:-4])
    if normalize:
        scale = (200.0 / _local_wall_brightness(g, m, y))[None, :]
        dy = dy * scale
    v = np.minimum(cv2.blur(dy, (7, 3)), 60).sum(0) / np.maximum(30, cnt)
    v *= np.minimum(1.0, cnt / 42.0)
    return cv2.GaussianBlur(v[None, :], (0, 0), 2.5)[0]


def skyline(g, m, rgb=None):
    h, l = g.shape
    raw = m.argmax(0)
    x = np.arange(l)
    above = g[np.maximum(0, raw - 6), x]
    below = np.minimum.reduce(
        [g[np.minimum(h - 1, raw + d), x] for d in (1, 2, 4, 7)]
    )
    contrast = (above - below) > 15
    if rgb is not None:
        rgb_f = rgb.astype(np.float32)
        rgb_above = rgb_f[np.maximum(0, raw - 6), x]
        rgb_below = rgb_f[np.minimum(h - 1, raw + 4), x]
        contrast = contrast | (np.linalg.norm(rgb_above - rgb_below, axis=-1) > 20)
    valid = (raw > 6) & (raw < h * 0.46) & (above > 135) & contrast
    if valid.mean() < 0.30:
        return
    y = median_filter(np.interp(x, x[valid], raw[valid]), size=11)
    pts = cv2.approxPolyDP(np.column_stack([x, y]).astype("float32"), 6, False)[:, 0].astype(int)
    return y, pts, float(valid.mean())


def detect(g, m, y, bay_edges=()):
    v = signal(g, m, y, normalize=True)
    peaks = find_peaks(np.pad(v, (1, 1)), height=9.0, distance=16, prominence=2.5)[0] - 1
    edges = sorted({0, len(v), *(int(e) for e in bay_edges if 0 < e < len(v))})
    spans = []
    for j, x in enumerate(peaks):
        x = int(x)
        bay_lo = max(e for e in edges if e <= x)
        bay_hi = min(e for e in edges if e > x)
        # Skip thin return-wall seam artifacts immediately hugging a deep bay step.
        if (bay_lo > 0 and x - bay_lo < 4) or (bay_hi < len(v) and bay_hi - x < 4):
            continue
        lo = max(bay_lo, int(peaks[j - 1]) if j else 0)
        hi = min(bay_hi - 1, int(peaks[j + 1]) if j + 1 < len(peaks) else len(v) - 1)
        t = max(7.5, 0.62 * v[x])
        a = b = x
        while a > lo and v[a - 1] > t and x - a < 50:
            a -= 1
        while b < hi and v[b + 1] > t and b - x < 50:
            b += 1
        if j and peaks[j - 1] >= bay_lo:
            a = max(a, lo + int(np.argmin(v[lo:x])))
        if j + 1 < len(peaks) and peaks[j + 1] < bay_hi:
            b = min(b, x + int(np.argmin(v[x:hi])))
        if b - a < 7:
            continue
        # Merge touching spans within the SAME depth bay sharing a continuous plateau.
        if spans and spans[-1][0] >= bay_lo and a - spans[-1][1] <= 3 and b - spans[-1][0] <= 90:
            seam_min = float(v[max(0, spans[-1][1] - 2) : min(len(v), a + 3)].min())
            if seam_min >= 0.72 * min(spans[-1][2], float(v[x])):
                prev_a, _, prev_val = spans.pop()
                spans.append((prev_a, int(b), max(prev_val, round(float(v[x])))))
                continue
        spans.append((int(a), int(b), round(float(v[x]))))
    return spans


def _has_periodic_floors(w, a, b, y, pitch):
    """Verify at least two distinct repeating contrast bands along the column."""
    h = w.h
    start = min(h - 1, max(0, int(np.median(y[a:b])) + 16))
    roi = w.gray[start:, a:b]
    mask = w.mask[start:, a:b]
    if roi.size == 0:
        return False
    valid = mask.mean(1) > 0.55
    if valid.sum() < max(36, int(pitch * 1.1)):
        return False
    profile = np.where(valid, roi.mean(1), np.nan)
    finite = np.isfinite(profile)
    if finite.sum() < 24:
        return False
    wall_level = float(np.percentile(profile[finite], 85))
    darkness = np.where(finite, np.clip((wall_level - profile) * (200.0 / max(75.0, wall_level)), 0, 120), 0.0)
    darkness = cv2.GaussianBlur(darkness[:, None].astype(np.float32), (1, 5), 0).ravel()
    peaks = find_peaks(darkness, height=16, distance=max(20, int(pitch * 0.65)), prominence=8)[0]
    if len(peaks) >= 2 and np.any(np.abs(np.diff(peaks) - pitch) < max(9.0, 0.24 * pitch)):
        return True
    # Also accept strong repeating vertical gradients (e.g. bright parapet / dark glass).
    dy = np.abs(roi[4:] - roi[:-4]).mean(1) * (valid[4:] & valid[:-4])
    dy = dy * (200.0 / max(75.0, wall_level))
    e_peaks = find_peaks(dy, height=18, distance=max(18, int(pitch * 0.55)), prominence=8)[0]
    return len(e_peaks) >= 3


def recover_verticals(w, spans, y, bay_edges=()):
    """Search ALL uncovered margins and interior gaps for shadowed, recessed, or edge verticals."""
    width = w.w
    v_norm = signal(w.gray, w.mask, y, normalize=True)
    # Build crisp local darkness-vs-wall curve to resolve closely spaced window verticals.
    h = w.h
    ok = w.mask & (np.arange(h)[:, None] > y + 18)
    wall_lum = _local_wall_brightness(w.gray, w.mask, y)
    dark_col = (np.clip(wall_lum[None, :] - w.gray, 0, 100) * ok).sum(0) / np.maximum(24, ok.sum(0))
    dark_col = dark_col * (200.0 / wall_lum) * np.minimum(1.0, ok.sum(0) / 36.0)
    dark_col = cv2.GaussianBlur(dark_col[None, :], (0, 0), 1.8)[0]

    # Collect all uncovered intervals across [0, width]: left margin, interior gaps, right margin,
    # split at major bay depth seams so recovered openings stay inside one depth plane.
    raw_intervals = []
    if not spans:
        raw_intervals.append((0, width))
    else:
        if spans[0][0] >= 14:
            raw_intervals.append((0, spans[0][0]))
        for (_, left, _), (right, _, _) in itertools.pairwise(spans):
            if right - left >= 14:
                raw_intervals.append((left, right))
        if width - spans[-1][1] >= 14:
            raw_intervals.append((spans[-1][1], width))

    seam_set = sorted(int(e) for e in bay_edges if 0 < e < width)
    intervals = []
    for lo, hi in raw_intervals:
        cuts = [lo, *(e for e in seam_set if lo < e < hi), hi]
        for a, b in itertools.pairwise(cuts):
            # Leave a 3 px buffer off deep return-wall seams to avoid foreshortened return artifacts.
            if a in seam_set:
                a += 3
            if b in seam_set:
                b -= 3
            if b - a >= 13:
                intervals.append((a, b))

    recovered = []
    for lo, hi in intervals:
        seg_v = v_norm[lo:hi]
        seg_d = dark_col[lo:hi]
        # Combine locally normalized vertical gradient with local darkness contrast.
        combined = seg_v + 0.35 * seg_d
        peaks = find_peaks(np.pad(combined, (1, 1)), height=6.5, distance=13, prominence=1.6)[0] - 1
        cand_spans = []
        for idx, rel_x in enumerate(peaks):
            x = lo + int(rel_x)
            left_bound = lo + (int(peaks[idx - 1]) if idx else 0)
            right_bound = lo + (int(peaks[idx + 1]) if idx + 1 < len(peaks) else len(combined) - 1)
            peak_val = float(combined[rel_x])
            thresh = max(5.0, 0.56 * peak_val)
            a = b = x
            while a > left_bound and (v_norm[a - 1] + 0.35 * dark_col[a - 1]) > thresh and x - a < 36:
                a -= 1
            while b < right_bound and (v_norm[b + 1] + 0.35 * dark_col[b + 1]) > thresh and b - x < 36:
                b += 1
            if idx:
                valley = left_bound + int(np.argmin(combined[left_bound - lo : x - lo]))
                a = max(a, valley)
            if idx + 1 < len(peaks):
                valley = x + int(np.argmin(combined[x - lo : right_bound - lo]))
                b = min(b, valley)
            if b - a < 8:
                a = max(lo, x - 6)
                b = min(hi, x + 6)
            if b - a < 10:
                continue
            # Do not spawn a phantom edge slice attached to an adjacent primary span without a wall pier.
            abut_left = any(0 <= a - sb <= 3 and v_norm[max(0, sb - 2) : min(width, a + 3)].min() > 0.7 * sv for _, sb, sv in spans)
            abut_right = any(0 <= sa - b <= 3 and v_norm[max(0, b - 2) : min(width, sa + 3)].min() > 0.7 * sv for sa, _, sv in spans)
            if abut_left or abut_right:
                continue
            p, c = pitch_for(w, a, b)
            if c < 0.17:
                continue
            if not _has_periodic_floors(w, a, b, y, p):
                continue
            strength = max(round(float(v_norm[x])), 10)
            cand_spans.append((int(a), int(b), int(strength)))

        # Keep non-overlapping candidates inside this interval.
        for a, b, val in cand_spans:
            if any(not (b <= ea + 2 or a >= eb - 2) for ea, eb, _ in recovered):
                continue
            recovered.append((a, b, val))
    return recovered


def narrow(w, spans, y):
    """Backward-compatible wrapper returning recovered verticals across all gaps and margins."""
    return recover_verticals(w, spans, y)


def roof_lines(pts, width, h):
    # Replace nearly vertical silhouette edges with a discontinuity between
    # neighboring eaves. Ignore small antennas and segmentation noise.
    lines = []
    for (a, y), (b, z) in itertools.pairwise(pts):
        if b - a < 23 or abs(z - y) > 0.55 * (b - a):
            continue
        slope = np.clip((z - y) / (b - a), -0.32, 0.32)
        if abs(slope) < 0.075:
            slope = 0.0
        lines.append((a, b, (y + z) / 2, slope))
    if len(lines) < 2:
        return []
    if len(lines) == 2:
        step_px = abs(lines[0][2] - lines[1][2])
        sloped = any(abs(s) >= 0.075 for _, _, _, s in lines)
        if step_px < 0.85 * SCALE and not sloped:
            return []
    result = []
    start = 0
    for i, (a, b, mid, slope) in enumerate(lines):
        end = width if i == len(lines) - 1 else (b + lines[i + 1][0]) // 2

        # A projecting eave appears taller when back-projected onto the
        # OSM plane. Regularize the mid-height, preserving the local slope.
        center = h + 0.55 * (h * (EXTRA - 1) - mid)
        delta = min((b - a) * 0.5, (end - start) * 0.5) * slope
        limits = np.clip([center + delta, center - delta], 0.81 * h, 1.18 * h) / SCALE
        result.append((start, end, *limits))
        start = end
    return result


def propose(w):
    fit = skyline(w.gray, w.mask, w.rgb)
    if not fit:
        return
    y, pts, quality = fit
    roof = roof_lines(pts, w.w, round(w.h / EXTRA))
    if not roof:
        return
    # Require genuine roofline stepping or sloping (flat-roofed stepped blocks
    # have vertical eave jumps between bays rather than tilted roof edges).
    jump = np.abs(y[14:] - y[:-14])
    eaves = [(a + b) / 2 for _, _, a, b in roof]
    has_slope = any(abs(b - a) > 0.7 for _, _, a, b in roof)
    has_step = (max(eaves) - min(eaves)) >= 0.75 and len(jump) > 0 and jump.max() >= 1.0 * SCALE
    if not len(jump) or (not has_slope and not has_step):
        return
    spans = detect(w.gray, w.mask, y)
    all_spans = sorted(spans + recover_verticals(w, spans, y))
    if len(all_spans) < 3:
        return
    # A blank or noisy skyline alone is insufficient to replace a fit.
    if sum(pitch_for(w, a, b)[1] > 0.20 for a, b, _ in all_spans) < 3:
        return
    return quality, y, roof, all_spans


def materials(w, y):
    pixels = w.rgb[w.mask]
    neutral = pixels[np.ptp(pixels, axis=1) < 32]
    base = np.percentile(neutral if len(neutral) > 100 else pixels, 91, axis=0)
    # Measure upper-storey and full-height chromatic cladding separately from window glass and sky.
    rows = np.arange(w.h)[:, None] - y
    upper = w.mask & (rows > 19) & (rows < 100)
    body = w.mask & (rows > 19) & (np.arange(w.h)[:, None] < 0.90 * w.h)
    r, g, b = w.rgb[:, :, 0], w.rgb[:, :, 1], w.rgb[:, :, 2]
    blue = (b - r > 21) & (w.gray < 150)
    dark = (w.gray < base.mean() * 0.68) & (np.ptp(w.rgb, axis=2) < 30)
    # Yellow-ochre extrusions (e.g. Asnom 2/126, 4/124) and red-brick walls (e.g. Sandanski 5)
    warm = (r - b > 26) & (r > 102) & (g > 52) & (w.gray > 68)
    # Olive/sage-green extruded bays (e.g. Sandanski 15/17/19)
    green = (g - r > 4.5) & (g - b > 12.0) & (g > 65) & (w.gray < 195)

    def fraction(mask, region=upper):
        return cv2.blur((mask & region).sum(0).astype("float32")[None, :], (31, 1))[0] / np.maximum(
            25, cv2.blur(region.sum(0).astype("float32")[None, :], (31, 1))[0]
        )

    labels = np.where(
        fraction(blue) > 0.35,
        2,
        np.where(
            fraction(green, body) > 0.28,
            4,
            np.where(
                fraction(warm, body) > 0.34,
                3,
                np.where(fraction(dark) > 0.58, 1, 0),
            ),
        ),
    )
    labels = median_filter(labels, size=29)
    palette = [base]
    for mask, reg in ((dark, upper), (blue, upper), (warm, body), (green, body)):
        data = w.rgb[reg & mask]
        palette.append(np.median(data, axis=0) if len(data) else base)
    return base, labels, palette, upper


def pitch_for(w, a, b):
    # Signed vertical autocorrelation favors matching slab tops over
    # alternating lintels and sills. Constrain the lag in physical metres.
    g = w.gray[:, a:b]
    m = w.mask[:, a:b]
    if g.shape[1] < 2:
        return 42, 0.0
    dy = (g[4:] - g[:-4]).clip(-60, 60) * (m[4:] & m[:-4])
    d = cv2.blur(dy, (min(14, b - a), 3))
    scores = []
    for lag in range(34, 54):
        x, y = d[:-lag], d[lag:]
        scores.append(float((x * y).sum() / max(1, np.linalg.norm(x) * np.linalg.norm(y))))
    return 34 + int(np.argmax(scores)), max(scores)


def _is_balcony_span(w, a, b, value, corr, y):
    """Classify a detected vertical as terrace/balcony vs window using geometry and normalized contrast."""
    span_w = b - a
    if span_w < 30:
        return False
    if span_w >= 40 and (value >= 12 or corr > 0.38):
        return True
    if (value >= 16 or (value >= 12 and corr > 0.50)) and (
        span_w >= 35 or value >= 20 or a <= 4 or b >= w.w - 4
    ):
        return True
    # Wide recessed/shadowed terraces (>= 2.5 m) show strong floor-periodic slab/recess banding.
    if span_w >= 35 and corr > 0.35:
        start = min(w.h - 1, max(0, int(np.median(y[a:b])) + 18))
        roi = w.gray[start:, a:b]
        mask = w.mask[start:, a:b]
        valid = mask.mean(1) > 0.55
        if valid.sum() >= 60:
            row_mean = roi.mean(1)[valid]
            if np.percentile(row_mean, 85) - np.percentile(row_mean, 15) >= 35:
                return True
    return False


def _complete_occluded_stacks(w, stacks, roof, y):
    """Fill genuinely unobservable column gaps by continuing the same bay's repeated rhythm."""
    if len(stacks) < 2:
        return stacks
    h = w.h
    ok = w.mask & (np.arange(h)[:, None] > y + 18)
    col_cov = ok.sum(0) / np.maximum(1.0, h - (y + 18))

    additions = []
    for lo, hi, _, _ in roof:
        bay_stacks = [s for s in stacks if lo <= (s[0] + s[1]) / 2 < hi]
        if len(bay_stacks) < 2:
            continue
        # Only extrapolate when the bay has a consistent repeated window/balcony spacing.
        centers = np.array([(s[0] + s[1]) / 2 for s in bay_stacks])
        gaps = np.diff(centers)
        valid_gaps = gaps[(gaps >= 16) & (gaps <= 110)]
        if not len(valid_gaps):
            continue
        step = float(np.median(valid_gaps))
        if len(valid_gaps) >= 2 and np.std(valid_gaps) > 0.25 * step:
            continue
        med_w = float(np.median([s[1] - s[0] for s in bay_stacks]))
        med_p = float(np.median([s[3] for s in bay_stacks]))
        balcony_vote = sum(s[2] for s in bay_stacks) > len(bay_stacks) / 2

        # Step left and right from observed anchors inside the same bay, filling ONLY unobservable columns.
        candidates = []
        anchor = float(centers[0])
        pos = anchor - step
        while pos >= lo + med_w * 0.45:
            candidates.append(pos)
            pos -= step
        pos = float(centers[-1]) + step
        while pos <= hi - med_w * 0.45:
            candidates.append(pos)
            pos += step
        for c0, c1 in itertools.pairwise(centers):
            n_missing = round((c1 - c0) / step) - 1
            if 1 <= n_missing <= 4:
                for k in range(1, n_missing + 1):
                    candidates.append(c0 + k * (c1 - c0) / (n_missing + 1))

        for cx in candidates:
            a = max(lo, int(round(cx - med_w / 2)))
            b = min(hi, int(round(cx + med_w / 2)))
            if b - a < 10:
                continue
            if any(not (b <= s[0] + 2 or a >= s[1] - 2) for s in stacks + additions):
                continue
            # Strictly only fill genuinely obstructed/unobservable columns (never blank observed wall).
            if float(col_cov[a:b].mean()) < 0.22:
                additions.append((a, b, balcony_vote, med_p))
    return sorted(stacks + additions)


def _column_quality(rgb, mask, score):
    """Per-column observation quality combining visibility, interiority, sky clarity, and edge detail."""
    h, w = mask.shape
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    raw = mask.argmax(0)
    x = np.arange(w)
    above = gray[np.maximum(0, raw - 6), x]
    below = np.minimum.reduce([gray[np.minimum(h - 1, raw + d), x] for d in (1, 2, 4, 7)])
    rgb_f = rgb.astype(np.float32)
    rgb_diff = np.linalg.norm(rgb_f[np.maximum(0, raw - 6), x] - rgb_f[np.minimum(h - 1, raw + 4), x], axis=-1)
    sky_ok = (raw > 6) & (raw < h * 0.46) & (above > 135) & ((above - below > 15) | (rgb_diff > 20))
    col_h = mask.sum(0).astype(np.float32)
    dist = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
    mean_dist = (dist * mask).sum(0) / np.maximum(1.0, col_h)
    # Reward genuine vertical architectural contrast over uniform/occluded blobs.
    dy = np.abs(gray[4:] - gray[:-4]) * (mask[4:] & mask[:-4])
    detail = np.minimum(dy, 50.0).sum(0) / np.maximum(30.0, col_h)
    detail_boost = 0.65 + 0.65 * np.minimum(1.0, detail / 10.0)
    q = (
        col_h
        * (1.0 + 0.45 * sky_ok.astype(np.float32))
        * np.minimum(1.0, mean_dist / 6.0)
        * detail_boost
        * (max(score, 1.0) ** 0.06)
    )
    q_smooth = cv2.blur(q[None, :].astype(np.float32), (15, 1))[0]
    return q_smooth, col_h, raw, sky_ok


def compose_views(samples):
    """Fuse complementary front-facing views into one clean rectified canvas without ghosting."""
    if len(samples) <= 1:
        return samples[0], [samples[0][1].id]

    stats = [_column_quality(rgb, mask, score) for score, _, rgb, mask in samples]

    # Choose the anchor view with the broadest combined skyline and column visibility.
    def anchor_rank(idx):
        q, col_h, _, sky_ok = stats[idx]
        covered = col_h >= 40
        extent = (np.flatnonzero(covered)[-1] - np.flatnonzero(covered)[0]) / len(col_h) if covered.any() else 0.0
        return float(sky_ok.mean()) * 0.55 + float(covered.mean()) * 0.30 + extent * 0.15 + float(q.mean()) * 1e-4

    anchor_idx = max(range(len(samples)), key=anchor_rank)
    score0, view0, rgb0, mask0 = samples[anchor_idx]
    fused_rgb = rgb0.copy()
    fused_mask = mask0.astype(bool).copy()
    fused_q, fused_h, anchor_raw, anchor_sky = stats[anchor_idx]
    fused_q = fused_q.copy()
    fused_h = fused_h.copy()
    h, w = fused_mask.shape
    contributing = [view0.id]

    order = sorted([i for i in range(len(samples)) if i != anchor_idx], key=anchor_rank, reverse=True)
    for idx in order:
        _, view, rgb, mask = samples[idx]
        mask_b = mask.astype(bool)
        q, col_h, raw, sky_ok = stats[idx]

        # Align donor vertically to the anchor using shared valid skyline columns.
        both_sky = anchor_sky & sky_ok
        dy = 0
        if both_sky.sum() >= 20:
            dy = int(np.clip(round(float(np.median(anchor_raw[both_sky] - raw[both_sky]))), -16, 16))
        if dy != 0:
            mat = np.float32([[1, 0, 0], [0, 1, dy]])
            rgb_s = cv2.warpAffine(rgb, mat, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            mask_s = cv2.warpAffine(
                mask_b.astype(np.uint8), mat, (w, h), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT
            ) > 0
        else:
            rgb_s, mask_s = rgb, mask_b

        # Switch entire contiguous column spans where the donor clearly sees better than the anchor.
        better = ((q > fused_q * 1.32) & (col_h >= 44)) | ((fused_h < 34) & (col_h >= 34))
        better_u8 = cv2.morphologyEx(better.astype(np.uint8)[None, :], cv2.MORPH_CLOSE, np.ones((1, 9), np.uint8))
        better_u8 = cv2.morphologyEx(better_u8, cv2.MORPH_OPEN, np.ones((1, 7), np.uint8))[0] > 0

        changed = False
        if better_u8.any():
            fused_rgb[:, better_u8] = rgb_s[:, better_u8]
            fused_mask[:, better_u8] = mask_s[:, better_u8]
            fused_q[better_u8] = q[better_u8]
            fused_h[better_u8] = col_h[better_u8]
            anchor_sky = anchor_sky | (sky_ok & better_u8)
            anchor_raw = np.where(better_u8, np.clip(raw + dy, 0, h - 1), anchor_raw)
            changed = True

        # Also fill strictly missing pixels behind local foreground obstructions (e.g. trees).
        fill = (~fused_mask) & mask_s
        if fill.sum() >= 150:
            fused_rgb[fill] = rgb_s[fill]
            fused_mask[fill] = True
            changed = True

        if changed and view.id not in contributing:
            contributing.append(view.id)

    return (score0, view0, fused_rgb, fused_mask), contributing


def _reproject_bays_to_depths(face, height, roof, depths, samples, base_rgb, base_mask):
    """Re-sample each stepped bay onto its measured 3D depth plane from the best observing view."""
    h, w = base_mask.shape
    views = [s for s in samples if hasattr(s[1], "params") and s[1].params]
    if not views:
        return base_rgb, base_mask

    rect_rgb = base_rgb.copy()
    rect_mask = base_mask.copy()
    p0 = np.asarray(face.p0, dtype=np.float64)
    along = np.asarray(face.p1, dtype=np.float64) - p0
    nrm = np.asarray(face.normal, dtype=np.float64)
    v_grid = 1.0 - (np.arange(h) + 0.5) / h

    for lo, hi, _, _ in roof:
        lo_i, hi_i = max(0, int(lo)), min(w, int(hi))
        bw = hi_i - lo_i
        if bw < 12:
            continue
        z_m = float(np.median(depths[lo_i:hi_i]))
        if abs(z_m) < 0.35:
            continue
        u_grid = (np.arange(lo_i, hi_i) + 0.5) / w
        uu, vv = np.meshgrid(u_grid, v_grid)
        pts = np.stack(
            (
                p0[0] + uu * along[0] + z_m * nrm[0],
                vv * (height * EXTRA),
                p0[1] + uu * along[1] + z_m * nrm[1],
            ),
            axis=-1,
        )
        bay_mid = p0 + ((lo_i + hi_i) / (2.0 * w)) * along + z_m * nrm

        best_col_q = np.zeros(bw, dtype=np.float32)
        bay_rgb = np.zeros((h, bw, 3), dtype=np.uint8)
        bay_mask = np.zeros((h, bw), dtype=bool)
        filled_any = False

        for score, view, _, _ in views:
            params = view.params
            dx, dz = params["x"] - bay_mid[0], params["z"] - bay_mid[1]
            dist = float(np.hypot(dx, dz))
            inc = float((dx * nrm[0] + dz * nrm[1]) / max(dist, 0.5))
            if inc <= 0.16 or dist > getattr(view, "max_distance", 100.0):
                continue
            uv, depth = project_points(pts.reshape(-1, 3), params)
            x = uv[:, 0].astype(np.float32).reshape(h, bw)
            y = uv[:, 1].astype(np.float32).reshape(h, bw)
            depth_2d = depth.reshape(h, bw)
            inside = (
                (depth_2d > 0.5)
                & (x >= 1)
                & (y >= 1)
                & (x < params["width"] - 2)
                & (y < params["height"] - 2)
            )
            supp = cv2.remap(view.support, x, y, cv2.INTER_LINEAR)
            rgb_v = cv2.remap(view.rgb, x, y, cv2.INTER_LINEAR)
            occ_ok = not_occluded_by_other_building(
                view.depth, view.building_id, depth_2d, x, y, params["width"], params["height"],
            )
            m_v = inside & (supp > 1.0) & occ_ok
            if m_v.mean() < 0.14:
                continue
            col_h = m_v.sum(0).astype(np.float32)
            q = col_h * (inc ** 1.5) * (max(score, 1.0) ** 0.06) / max(8.0, dist ** 0.35)
            q = cv2.blur(q[None, :].astype(np.float32), (11, 1))[0]
            take = q > best_col_q * 1.15
            if not filled_any:
                take = col_h > 20
            if take.any():
                bay_rgb[:, take] = rgb_v[:, take]
                bay_mask[:, take] = m_v[:, take]
                best_col_q[take] = q[take]
                filled_any = True
            # Fill remaining unmasked holes inside this bay.
            hole = (~bay_mask) & m_v
            if hole.any():
                bay_rgb[hole] = rgb_v[hole]
                bay_mask[hole] = True

        if filled_any and bay_mask.mean() >= 0.25:
            rect_rgb[:, lo_i:hi_i] = bay_rgb
            rect_mask[:, lo_i:hi_i] = bay_mask
    return rect_rgb, rect_mask


def _recover_from_secondary_views(w, spans, y, samples):
    """Harvest strongly periodic verticals visible in secondary views inside uncovered gaps."""
    if not samples or len(samples) < 2:
        return []
    width = w.w
    intervals = []
    ordered = sorted(spans)
    if not ordered:
        intervals.append((0, width))
    else:
        if ordered[0][0] >= 16:
            intervals.append((0, ordered[0][0]))
        for (_, left, _), (right, _, _) in itertools.pairwise(ordered):
            if right - left >= 16:
                intervals.append((left, right))
        if width - ordered[-1][1] >= 16:
            intervals.append((ordered[-1][1], width))
    intervals = [
        (lo, hi)
        for lo, hi in intervals
        if w.mask[:, lo:hi].mean() < 0.35
    ]
    if not intervals:
        return []

    found = []
    for score, view, rgb, mask in samples:
        if view.id == w.view.id:
            continue
        sub_w = Wall(SimpleNamespace(id=w.building_id, height=w.height), w.face, w.levels, (score, view, rgb, mask))
        sub_sky = skyline(sub_w.gray, sub_w.mask, sub_w.rgb)
        sub_y = sub_sky[0] if sub_sky else y
        for lo, hi in intervals:
            if sub_w.mask[:, lo:hi].mean() < 0.35:
                continue
            # Run recovery strictly inside this uncovered interval on the secondary view.
            fake_spans = []
            if lo > 0:
                fake_spans.append((0, lo, 20))
            if hi < width:
                fake_spans.append((hi, width, 20))
            cands = recover_verticals(sub_w, fake_spans, sub_y)
            for a, b, val in cands:
                if a < lo or b > hi:
                    continue
                _, c = pitch_for(sub_w, a, b)
                if c < 0.25:
                    continue
                if any(not (b <= ea + 3 or a >= eb - 3) for ea, eb, _ in ordered + found):
                    continue
                found.append((a, b, val))
    return found


def recessed_eaves(w, roof, depths, returns):
    """Recover small paired roof steps inside an established twin-wing recess."""
    if len(returns) != 2 or not np.allclose(depths, depths[::-1], atol=.05):
        return roof, {}
    edges = np.flatnonzero(abs(np.diff(depths)) > 3.8) + 1
    if len(edges) != 2:
        return roof, {}
    lo, hi = map(int, edges)
    core = next((r for r in roof if r[:2] == (lo, hi)), None)
    if core is None or hi-lo < 6*SCALE:
        return roof, {}
    raw = w.mask.argmax(0)
    x = np.arange(w.w)
    valid = ((raw > 6) & (raw < .55*w.h) &
             (w.gray[np.maximum(0, raw-6), x] > 135) &
             (w.gray[np.maximum(0, raw-6), x]-w.gray[np.minimum(w.h-1,raw+4),x] > 18))
    mid = w.w//2
    if valid[lo:mid].mean() < .6:
        return roof, {}
    # Use the left silhouette as the template, rejecting thin pipes and noise.
    trace = median_filter(np.interp(x, x[valid], raw[valid]), size=9)
    jump = np.abs(trace[lo+10:mid]-trace[lo:mid-10])
    peaks = find_peaks(jump, height=5, distance=17)[0]+lo+5
    cuts = [lo] + [int(i) for i in peaks if lo+10 <= i <= mid-9] + [mid]
    if len(cuts) < 4:
        return roof, {}
    # Leave the wings fixed. End the recess at the inside ends of both rails.
    step = depths[0] - depths[lo]
    depths[lo:hi] = depths[0] - min(4.5, .70*step)
    samples = [np.median(trace[a:b]) for a,b in itertools.pairwise(cuts)]
    datum = np.median(samples)
    cap, parts = {}, []
    for (a,b), level in zip(itertools.pairwise(cuts), samples):
        rise = float(np.clip((datum-level)/SCALE, -.65, .65))
        height = min(core[2]+rise, max(roof[0][2],roof[-1][3])-.35)
        for start,end in ((a,b),(w.w-b,w.w-a)):
            parts.append((start,end,height,height))
            cap[start] = max(0., .35+rise)
    if w.w % 2:
        parts.append((mid,mid+1,height,height))
        cap[mid] = cap[cuts[-2]]
    return sorted([r for r in roof if r != core] + parts), cap


def paint(w, y, roof, spans, *, bay_depths=None, samples=None, contributing_ids=None):
    base, labels, palette, upper = materials(w, y)
    width = w.w
    pitch = w.pitch = w.h / EXTRA / w.levels

    if samples and len(samples) >= 2:
        sec_spans = _recover_from_secondary_views(w, spans, y, samples)
        if sec_spans:
            spans = sorted(spans + sec_spans)

    def build_stacks(wall, wall_y, raw_spans):
        built = []
        for a, b, value in raw_spans:
            p, c = pitch_for(wall, a, b)
            if c < 0.10 and value < 14:
                continue
            balcony = _is_balcony_span(wall, a, b, value, c, wall_y)
            if built and balcony and built[-1][2] and a - built[-1][1] < 10 and b - built[-1][0] < 86:
                a = built.pop()[0]
            built.append((a, b, balcony, p if c > 0.20 else pitch))
        return built

    stacks = build_stacks(w, y, spans)
    # A lower-contrast window beside a strong balcony edge can appear
    # as a shoulder without a distinct local maximum.
    energy = signal(w.gray, w.mask, y, normalize=True)
    extras = []
    for (_, left, _, _), (right, _, _, _) in itertools.pairwise(stacks):
        strong = np.flatnonzero(energy[left + 6 : right - 6] > 9.5) + left + 6
        if not len(strong):
            continue
        for group in np.split(strong, np.flatnonzero(np.diff(strong) > 1) + 1):
            if 13 <= len(group) <= 38:
                a, b = int(group[0]), int(group[-1] + 1)
                p, c = pitch_for(w, a, b)
                if c > 0.16:
                    extras.append((a, b, False, p))
    stacks = sorted(stacks + extras)
    cuts = {0, width}
    roof, stacks, depths = mass_profile(w, roof, stacks, labels, bay_depths=bay_depths)
    is_symmetric = (
        len(depths) > 4
        and np.allclose(depths, depths[::-1], atol=0.05)
        and float(np.ptp(depths)) >= 1.5
    )

    # Re-rectify each bay onto its measured 3D depth plane only when stereo NCC confidence
    # confirms well-calibrated camera poses; merge detections without dropping verified stacks.
    stereo_ncc = (
        float(np.mean([val[1] for val in bay_depths.values() if val is not None]))
        if bay_depths
        else 0.0
    )
    if samples and bay_depths and stereo_ncc >= 0.34 and np.ptp(depths) >= 0.75:
        rect_rgb, rect_mask = _reproject_bays_to_depths(
            w.face, w.height, roof, depths, samples, w.rgb.astype(np.uint8), w.mask
        )
        w.rgb = rect_rgb.astype(np.float32)
        w.gray = cv2.cvtColor(w.rgb, cv2.COLOR_RGB2GRAY)
        w.mask = rect_mask
        rect_sky = skyline(w.gray, w.mask, w.rgb)
        if rect_sky:
            y = rect_sky[0]
        base, labels, palette, upper = materials(w, y)
        step_edges = tuple(int(e) for e in np.flatnonzero(np.abs(np.diff(depths)) >= 1.0) + 1)
        rect_primary = detect(w.gray, w.mask, y, bay_edges=step_edges)
        rect_spans = sorted(rect_primary + recover_verticals(w, rect_primary, y, bay_edges=step_edges))
        if len(rect_spans) >= 3:
            rect_stacks = build_stacks(w, y, rect_spans)
            if is_symmetric:
                edge_hits = np.flatnonzero(np.abs(np.diff(depths)) >= 1.0)
                if len(edge_hits):
                    sym_edge = int(edge_hits[0] + 1)
                    stacks = _symmetrize_stacks(_retain_columns(rect_stacks, stacks), width, sym_edge)
            else:
                stacks = _retain_columns(rect_stacks, stacks)

    stacks = _bridge_visible_gaps(stacks, signal(w.gray, w.mask, y), w.mask)
    # Infer verticals inside genuinely unobservable columns from the same bay's measured rhythm.
    stacks = _complete_occluded_stacks(w, stacks, roof, y)
    if is_symmetric:
        edge_hits = np.flatnonzero(np.abs(np.diff(depths)) >= 1.0)
        if len(edge_hits):
            stacks = _symmetrize_stacks(stacks, width, int(edge_hits[0] + 1))

    returns = terrace_returns(w, stacks, depths)
    roof, cap_extra = recessed_eaves(w, roof, depths, returns)
    if is_symmetric and len(returns) == 2:
        mid = width//2
        labels[-mid:] = labels[:mid][::-1]
    hanging = floating_panels(w, labels, stacks, roof)
    # The eave was originally back-projected onto the footprint plane.
    # Remove the residual apparent rise of large forward projections without
    # pushing a physically taller wing eave below a recessed central roof.
    if hasattr(w.view, "params") and not bay_depths:
        params = w.view.params
        distance = np.dot(np.array([params["x"], params["z"]]) - w.face.p0, w.face.normal)
        cam_y = float(params.get("y", 2.5))
        recessed_top = max(
            (max(left, right) for lo, hi, left, right in roof if depths[(lo + hi) // 2] < -0.5),
            default=None,
        )
        adjusted = []
        for lo, hi, left, right in roof:
            d_mid = float(depths[(lo + hi) // 2])
            drop = min(
                0.08 * w.height,
                max(0.0, d_mid - 1.5) * 0.45 * max(0.0, w.height - cam_y) / max(distance, 1.0),
            )
            if recessed_top is not None and d_mid > 0.5 and min(left, right) > recessed_top:
                margin = min(0.6, 0.5 * (min(left, right) - recessed_top))
                drop = min(drop, max(0.0, min(left, right) - (recessed_top + margin)))
            adjusted.append((lo, hi, left - drop, right - drop))
        roof = adjusted
    for a, b, balcony, _ in stacks:
        if balcony:
            depths[a:b] = depths[(a + b) // 2] + np.clip(0.22 * (b - a) / SCALE, 0.45, 1.1)
            cuts.update((a, b))
        else:
            depths[a:b] = depths[(a + b) // 2]
            cuts.update((a, b))
    # Broad changes of cladding define a distinct upper volume.
    cuts.update(np.flatnonzero(np.diff(labels)) + 1)
    cuts.update(np.flatnonzero(np.diff(hanging)) + 1)
    cuts.update(a for a, _, _, _ in roof)
    cuts = sorted(cuts)
    strips = []
    w.face.roof_spans = []
    for a, b in itertools.pairwise(cuts):
        idx = int(labels[a])
        depth = depths[a]
        shade = palette[idx]
        # Full-height chromatic bay cladding (yellow-ochre, red brick, olive green) carries down the wall strip.
        strip_color = shade if idx in (3, 4) else base
        strips.append((a, b, strip_color, depth))
        lo, hi, left, right = next(line for line in roof if line[0] <= a < line[1])

        z0, z1 = np.interp([a, b], [lo, hi], [left, right])
        fascia_c = color(shade * 0.78) if idx == 4 else None
        w.face.roof_spans.append(
            RoofSpan(
                u0=a / width,
                u1=b / width,
                left_m=z0,
                right_m=z1,
                canopy_m=(depths[lo:hi] + hanging[lo:hi]).max() + 0.62 + cap_extra.get(lo, 0.),
                overhang_m=hanging[a],
                soffit_m=round(((left + right) / 2) * SCALE / pitch - 2) * pitch / SCALE if hanging[a] else 0,
                offset_m=depth,
                color_rgb=color(shade),
                fascia_rgb=fascia_c,
                source_camera_id=w.view.id,
            )
        )
    w.height *= EXTRA
    w.surface(base, [], strips)
    if contributing_ids and len(contributing_ids) > 1:
        for sec in w.face.relief_sections:
            sec.source_camera_ids = list(contributing_ids)
    w.face.floor_edges_v = np.linspace(0, 1, w.levels + 1).tolist()
    pieces = []
    deck = min(w.height / EXTRA, min(min(s.left_m, s.right_m) for s in w.face.roof_spans) - 0.4)
    # Use one horizontal cut across adjacent panels to close all returns.
    clad = upper & (labels > 0)
    bottom = np.percentile(np.nonzero(clad)[0], 95) if clad.any() else w.h * 0.44
    cap = float(np.clip((w.h - bottom) / SCALE / deck, 0.59, 0.98))
    for piece, section in zip(w.face.pieces, w.face.roof_spans):
        upper_color = color(base) if section.overhang_m else section.color_rgb
        pieces.extend(
            [
                piece.model_copy(update={"v1": cap}),
                piece.model_copy(update={"v0": cap, "color_rgb": upper_color}),
            ]
        )
    w.face.pieces = pieces
    for a, b, balcony, local_pitch in stacks:
        x = (a + b) / 2
        roof_height = min(
            min(s.left_m, s.right_m) for s in w.face.roof_spans if s.u1 > a / width and s.u0 < b / width
        )
        # Leave clearance below the lowest corner of the sloping canopy.
        n = max(1, int((roof_height - 0.42) * SCALE / pitch + (0.10 if balcony else 0.23)))
        p = pitch
        ochre = terrace_color(w, a, b) if balcony else None
        rail = base * 0.88 if ochre is None else ochre
        for i in range(n - 1):
            cy = w.h - (n - i - 0.53) * p
            # Sample through the apparent pitch of the projecting bay, then
            # snap geometry to the shared floor grid.
            photo_y = y[int(x)] + (i + 0.65) * local_pitch
            inferred = photo_y > w.h - 0.5 * p
            if inferred:
                photo_y = cy
            first = len(w.details)
            span = (b - a) * 0.91
            w.opening(
                x,
                photo_y,
                span if balcony else min(span, 2.1 * SCALE),
                (0.76 if balcony else 0.52) * p,
                inferred=inferred,
            )
            if balcony:
                # Exposed concrete reveals on either side of the opening.
                for sign in (-1, 1):
                    w.box(x + sign * 0.47 * (b - a), photo_y, 0.055 * (b - a), 0.86 * p, base * 0.97, 0.26)
            for detail in w.details[first:]:
                detail.v += (photo_y - cy) / w.h
            if not balcony:
                continue
            # Independent projecting slab, solid parapet and side returns.
            shade = palette[labels[int(x)]] if ochre is None and i < 3 and labels[int(x)] else rail
            slab = base * 0.86 if ochre is None else ochre * 0.88
            w.box(x, cy + 0.36 * p, b - a, 0.095 * p, slab, 1.05)
            w.box(x, cy + 0.22 * p, b - a, 0.21 * p, shade, 0.13, "Balcony")
            w.details[-1].surface_offset_m += 0.92
            for sign in (-1, 1):
                if a in returns and sign == returns[a][1]:
                    continue
                w.box(x + sign * 0.47 * (b - a), cy + 0.22 * p, 0.06 * (b - a), 0.22 * p, shade, 1.0)
            w.box(x, cy + 0.08 * p, b - a, 0.035 * p, shade * 0.75, 0.08)
            w.details[-1].surface_offset_m += 0.95
            if a in returns:
                wrap_terrace(w, a, b, returns[a], cy, p, shade, base, slab)
    for e in w.details:
        e.v *= EXTRA
        if hanging[min(width - 1, int(e.u * width))]:
            section = next(s for s in w.face.roof_spans if s.u0 <= e.u < s.u1)
            if e.v * w.height / EXTRA >= section.soffit_m:
                e.surface_offset_m += section.overhang_m


def _merit(wall, fit, face, score):
    spans = fit[-1]
    supported = [(a, b) for a, b, _ in spans if pitch_for(wall, a, b)[1] > 0.20]
    if not supported:
        return 0.0
    extent = (supported[-1][1] - supported[0][0]) / wall.w
    density = min(1.0, len(supported) * 3 / face.length)
    return float(fit[0] * np.sqrt(wall.mask.mean()) * (max(score, 1.0) ** 0.08) * extent * density)


def _bridge_visible_gaps(stacks, energy, mask):
    """Continue a measured window rhythm only across a local edge response."""
    added = []
    for first, middle, last in zip(stacks, stacks[1:], stacks[2:]):
        if any(s[2] for s in (first, middle, last)):
            continue
        x, y, z = [(a+b)/2 for a, b, _, _ in (first, middle, last)]
        step, gap = sorted((y-x, z-y))
        if not 22 <= step <= 52 or abs(gap-2*step) > .46*step:
            continue
        left, right = (first, middle) if y-x > z-y else (middle, last)
        center = round((left[0]+left[1]+right[0]+right[1])/4)
        half = min(12, round(step*.29), center-left[1]-3, right[0]-center-3)
        if half < 5 or any(a <= center <= b for a,b,_,_ in added):
            continue
        band = slice(center-half, center+half)
        if energy[band].mean() >= 5 and mask[:, band].mean(1).sum() >= 60:
            added.append((center-half, center+half, False, middle[3]))
    return sorted(stacks + added)


def _retain_columns(rectified, original):
    """Prefer parallax-corrected positions without replacing whole bays by count."""
    merged = list(rectified)
    for a, b, balcony, pitch in original:
        if all((b <= lo + 2 or a >= hi - 2) and abs(a+b-lo-hi) >= 38
               for lo, hi, _, _ in merged):
            merged.append((a, b, balcony, pitch))
    return sorted(merged)


def _local_shift(primary, other, a, b, visible):
    """Align the local recess instead of assuming that it lies on the roof plane."""
    rows = np.flatnonzero(visible)
    y0 = int(rows[0])
    y1 = min(y0+140, int(rows[-1]))
    x0, x1 = max(0, a-30), min(primary.w, b+30)
    patch = other.gray[y0:y1, x0:x1]
    left, top = max(0, x0-6*SCALE), max(0, y0-3*SCALE)
    search = primary.gray[top:y1+3*SCALE, left:x1+6*SCALE]
    scores = cv2.matchTemplate(search, patch, cv2.TM_CCOEFF_NORMED)
    _, peak, _, (dx, dy) = cv2.minMaxLoc(scores)
    shift = left+dx-x0
    if peak < .52 or primary.mask[top+dy:top+dy+y1-y0, a+shift:b+shift].mean() < .5:
        return 0
    return shift


def _merge_view_columns(primary, spans, candidates):
    """Retain locally periodic openings that lost a whole-wall comparison."""
    merged = list(spans)
    proposals = []
    for other, fit in candidates:
        if other is primary:
            continue
        # A cropped photograph can support a stack without showing the roof.
        local = fit[-1] if fit else detect(other.gray, other.mask, other.mask.argmax(0))
        for a, b, strength in local:
            visible = other.mask[:, a:b].mean(axis=1) > .6
            if visible.sum() < 76:
                continue
            lag, corr = pitch_for(other, a, b)
            if corr < .22 or (visible[lag:] & visible[:-lag]).sum() < lag:
                continue
            quality = corr * min(strength, 25) * visible.mean()**.5
            shift = _local_shift(primary, other, a, b, visible)
            proposals.append((quality, other, a+shift, b+shift, strength, shift))

    provenance = []
    for _, other, a, b, strength, shift in sorted(proposals, key=lambda x: (-x[0], x[1].view.id)):
        x = (a+b)//2
        if any(lo-9 <= x <= hi+9 or abs(lo+hi-2*x) < 38 for lo, hi, _ in merged):
            continue
        left = max([a] + [hi+3 for _,hi,_ in merged if hi < x])
        right = min([b] + [lo-3 for lo,_,_ in merged if lo > x])
        if right-left < max(10, .72*(b-a)):
            continue
        merged.append((left, right, strength))
        provenance.append((left, right, other.view.id))
        for channel in ("gray", "rgb", "mask"):
            getattr(primary, channel)[:, left:right] = getattr(other, channel)[:, left-shift:right-shift]
    return sorted(merged), provenance


def fit_wings(building, face, levels, samples, stacks):
    sample_list = list(samples)
    if not sample_list:
        return

    candidates = []
    contributing_ids = None
    if len(sample_list) > 1:
        fused_sample, contributing_ids = compose_views(sample_list)
        fused_wall = Wall(building, face, levels, fused_sample)
        fused_fit = propose(fused_wall)
        if fused_fit:
            # Prefer the multi-view composite when it covers more of the facade cleanly.
            candidates.append((_merit(fused_wall, fused_fit, face, fused_sample[0]) * 1.15, fused_wall, fused_fit, True))

    crops = []
    for score, view, img, mask in sample_list:
        wall = Wall(building, face, levels, (score, view, img, mask))
        fit = propose(wall)
        crops.append((wall, fit))
        if fit:
            candidates.append((_merit(wall, fit, face, score), wall, fit, False))

    if not candidates:
        return
    _, w, (_, y, roof, spans), is_fused = max(candidates, key=lambda item: item[0])

    w.building = building
    spans, provenance = _merge_view_columns(w, spans, crops)

    # Measure multi-view 3D bay depths directly from parallax when distinct camera positions exist.
    bays = [(lo, hi) for lo, hi, _, _ in roof]
    bay_depths = measure_bay_depths(face, bays, sample_list, building.height * EXTRA) if len(sample_list) >= 2 else None

    paint(
        w,
        y,
        roof,
        spans,
        bay_depths=bay_depths,
        samples=sample_list if len(sample_list) >= 2 else None,
        contributing_ids=contributing_ids if is_fused else None,
    )
    for detail in w.details:
        for lo, hi, camera in provenance:
            if lo <= detail.u * w.w < hi:
                detail.source_camera_ids = [camera]
                break
    stacks[face.index] = w.result()
    return w, None
