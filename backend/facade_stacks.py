"""Find stacks from coherent edges in a single rectified, visibility-tested view."""

from dataclasses import dataclass

import cv2
import numpy as np

from .models import FacadeElementPlacement
from .facade_layouts import enhance_detection_gray
from .facade_registration import harmonize_samples


@dataclass
class Stack:
    left: int
    right: int
    gradient: np.ndarray
    support: np.ndarray
    phase: float | None = None


def _columns(gray, valid, width):
    # A persistent upright edge has to survive at least part of several rows.
    # Combine fine (+/-1px) and wider (+/-3px) gradients so both crisp close details
    # and softly upsampled distant building edges respond consistently.
    dx_fine = np.abs(gray[:, 2:] - gray[:, :-2])
    seen = valid[:, 2:] & valid[:, :-2]
    if gray.shape[1] >= 7:
        dx_wide = np.zeros_like(dx_fine)
        w_valid = valid[:, 6:] & valid[:, :-6]
        dx_wide[:, 2:-2] = np.where(w_valid, np.abs(gray[:, 6:] - gray[:, :-6]), 0.0)
        dx = np.maximum(dx_fine, 0.85 * dx_wide).clip(0, 55)
    else:
        dx = dx_fine.clip(0, 55)
    strength = (dx * seen).sum(0) / np.maximum(len(gray)*.30, seen.sum(0))
    scale = gray.shape[1] / width
    peaks = []
    for k in np.argsort(-strength):
        if strength[k] < max(21, .53*strength.max()):
            break
        if all(abs(k+1-x) > .62*scale for x in peaks):
            peaks.append(int(k+1))
    peaks.sort()
    candidates = []
    for left, right in zip(peaks, peaks[1:]):
        if not 0.75*scale <= right-left <= 10.5*scale:
            continue
        pad = 1 if right - left < 9 else 2
        strip = np.s_[:, left+pad:right-pad]
        g, mask = gray[strip], valid[strip]
        if g.shape[1] < 3:
            continue
        active = mask[2:] & mask[:-2]
        dy_fine = (g[2:] - g[:-2]) * active
        if len(g) >= 5:
            dy_wide = np.zeros_like(dy_fine)
            w_act = mask[4:] & mask[:-4]
            dy_wide[1:-1] = np.where(w_act, (g[4:] - g[:-4]) * 0.85, 0.0)
            dy = np.where(np.abs(dy_wide) > np.abs(dy_fine), dy_wide, dy_fine).clip(-65, 65)
        else:
            dy = dy_fine.clip(-65, 65)
        gradient = np.pad(dy.mean(1), 1)
        support = mask.mean(1) > .55
        if support.mean() >= .24 and (abs(gradient) > 20).sum() >= 5:
            candidates.append(Stack(left, right, gradient, support))
    return candidates


def _rhythm(stacks, rows, levels):
    """Fit one shared floor pitch while tolerating per-bay phase shifts from 3D relief parallax."""
    nominal = rows/levels
    # Search fractional pitches to avoid accumulating pixel drift on tall walls.
    pitches = np.arange(.78*nominal, 1.36*nominal, .10)
    p, phase = np.meshgrid(pitches, np.arange(np.ceil(pitches.max())))
    valid_pair = phase < p
    p_flat, phase_flat = p[valid_pair], phase[valid_pair]
    grid = phase_flat[:, None] + p_flat[:, None]*np.arange(int(1.35*levels)+1)
    y = grid.round().astype(int)
    valid = y < rows-1
    y = y.clip(0, rows-1)
    scores, counts = [], []
    for stack in stacks:
        # Allow a one-sample discrepancy for antialiasing and edge thickness.
        gradient = stack.gradient
        dark = cv2.dilate(-gradient.astype(np.float32), np.ones((3, 1), np.uint8)).ravel()
        available = valid & stack.support[y]
        evidence = dark[y].clip(0, 48) * available
        hits = (evidence >= 19).sum(1)
        score = evidence.sum(1) / np.sqrt(np.maximum(available.sum(1), 1))
        scores.append(score)
        counts.append(hits)

    # First check joint (pitch, phase) alignment, then evaluate pitch-level consensus where
    # protruding/recessed bays may have shifted vertical phases due to 3D depth parallax.
    total = np.sum(scores, axis=0)
    winner = int(total.argmax())
    accepted = [s for s, score, hits in zip(stacks, scores, counts)
                if hits[winner] >= 3 and score[winner] >= 36]
    win_pitch = float(p_flat[winner])
    win_phase = float(phase_flat[winner])

    # Evaluate per-column best phase near the winning pitch (or across all pitches when joint
    # phase failed due to slight left/right phase drift or strong relief parallax).
    pitch_idx = np.round((p_flat - pitches[0]) / 0.10).astype(int)
    n_pitches = len(pitches)
    col_best_score = np.zeros((len(stacks), n_pitches), dtype=np.float32)
    col_best_hits = np.zeros((len(stacks), n_pitches), dtype=np.int32)
    col_best_phase = np.zeros((len(stacks), n_pitches), dtype=np.float32)
    for si, (score, hits) in enumerate(zip(scores, counts)):
        # Vectorized argmax per pitch bucket.
        for pi in range(n_pitches):
            sel = np.flatnonzero(pitch_idx == pi)
            if not len(sel):
                continue
            k = sel[int(score[sel].argmax())]
            col_best_score[si, pi] = score[k]
            col_best_hits[si, pi] = hits[k]
            col_best_phase[si, pi] = phase_flat[k]

    # Pick the pitch that maximizes total score across strongly periodic columns (each at its own phase).
    strong_mask = (col_best_hits >= 3) & (col_best_score >= 42.0)
    pitch_totals = (col_best_score * strong_mask).sum(axis=0)
    best_pi = int(pitch_totals.argmax())
    if strong_mask[:, best_pi].sum() >= 2:
        # Prefer pitch-level consensus whenever it rescues protruding/recessed bays missed by single-phase.
        parallax_accepted = []
        best_p_val = float(pitches[best_pi])
        # Allow +/- 8% local pitch tolerance for strongly protruding central cores or terraces.
        lo_pi = max(0, int(np.searchsorted(pitches, best_p_val * 0.92)))
        hi_pi = min(n_pitches, int(np.searchsorted(pitches, best_p_val * 1.08, side="right")))
        for si, s in enumerate(stacks):
            sub_scores = col_best_score[si, lo_pi:hi_pi]
            sub_hits = col_best_hits[si, lo_pi:hi_pi]
            sub_phases = col_best_phase[si, lo_pi:hi_pi]
            if not len(sub_scores):
                continue
            local_k = int(sub_scores.argmax())
            # Use exact shared pitch if strongly supported there; otherwise allow local parallax pitch.
            if col_best_hits[si, best_pi] >= 3 and col_best_score[si, best_pi] >= 42.0:
                s.phase = float(col_best_phase[si, best_pi])
                parallax_accepted.append(s)
            elif sub_hits[local_k] >= 3 and sub_scores[local_k] >= 52.0:
                s.phase = float(sub_phases[local_k])
                parallax_accepted.append(s)
        if len(parallax_accepted) > len(accepted) or len(accepted) < 2:
            accepted = parallax_accepted
            win_pitch = best_p_val
            # Anchor global phase on the widest (terrace/balcony) accepted stacks when present.
            wide_idx = [i for i, s in enumerate(stacks) if s in accepted and (s.right - s.left) >= 1.45 * win_pitch]
            anchor_idx = wide_idx or [i for i, s in enumerate(stacks) if s in accepted]
            win_phase = float(np.median([col_best_phase[i, best_pi] for i in anchor_idx]))

    if len(accepted) < 2:
        return None
    # A recessed matching bay can have a shifted edge phase in the photo.
    # Require its own periodic evidence before sharing the floor grid.
    for candidate in stacks:
        span = candidate.right-candidate.left
        if candidate in accepted or span < 1.45*win_pitch:
            continue
        if not any(.87 < span/(c.right-c.left) < 1.15 for c in accepted):
            continue
        yy = np.arange(0, rows-1, win_pitch)
        for shift in range(round(win_pitch)):
            pos = np.rint(yy+shift).astype(int)
            response = candidate.gradient[pos[pos < rows]]
            if max((response < -22).sum(), (response > 22).sum()) >= 3:
                candidate.phase = float(shift)
                accepted.append(candidate)
                break
        else:
            # Closed balconies often have weaker horizontal edges than open
            # ones. Require a matching pair around a measured central core.
            for other in accepted:
                mid = (other.left+other.right+candidate.left+candidate.right)/4
                if not .87 < span/(other.right-other.left) < 1.15:
                    continue
                if any(abs((s.left+s.right)/2-mid) < .20*win_pitch
                       and .7*win_pitch <= s.right-s.left < 1.4*win_pitch for s in accepted):
                    accepted.append(candidate)
                    break
    return accepted, win_pitch, win_phase


def detect_stacks(rgb, weight, width, levels):
    min_cov = min(0.18, 6.5 / max(float(width), 1.0))
    if levels < 4 or levels > 32 or len(rgb)/levels < 8 or (weight > 0).mean() < min_cov:
        return None
    raw_gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gray = enhance_detection_gray(raw_gray, weight > 0)
    columns = _columns(gray, weight > 0, width)
    if not columns:
        return None
    result = _rhythm(columns, len(gray), levels)
    if result is None:
        return None
    columns, pitch, phase = result
    columns.sort(key=lambda c: c.left)
    cols_total = gray.shape[1]

    # Filter out a false middle "wide balcony" stack when two true outer concrete terrace bays
    # flank a warm red-brick recessed core whose horizontal slab lines mimicked a balcony rhythm.
    wide_initial = [c for c in columns if (c.right - c.left) >= 1.45 * pitch]
    if len(wide_initial) >= 3:
        first_w, last_w = wide_initial[0], wide_initial[-1]
        wing_mask = np.zeros_like(weight > 0)
        if first_w.left >= 4:
            wing_mask[:, :first_w.left] = (weight[:, :first_w.left] > 0)
        if cols_total - last_w.right >= 4:
            wing_mask[:, last_w.right:] = (weight[:, last_w.right:] > 0)
        wing_px = rgb[wing_mask].astype(np.float32) if wing_mask.sum() >= 30 else rgb[weight > 0].astype(np.float32)
        wing_warmth = float(np.median(wing_px[:, 0] - wing_px[:, 2])) if len(wing_px) else 0.0
        filtered_cols = []
        for c in columns:
            if c not in (first_w, last_w) and (c.right - c.left) >= 1.45 * pitch and first_w.right <= c.left + 2 and c.right - 2 <= last_w.left:
                c_mask = weight[:, c.left:c.right] > 0
                if c_mask.sum() >= 30:
                    c_px = rgb[:, c.left:c.right][c_mask].astype(np.float32)
                    # Upper quartile of red-minus-blue captures the brick wall backing between dark windows.
                    c_warmth = float(np.percentile(c_px[:, 0] - c_px[:, 2], 72))
                    c_rg = float(np.percentile(c_px[:, 0] - c_px[:, 1], 72))
                    if c_warmth >= max(20.0, wing_warmth + 11.0) and c_rg >= 11.0:
                        continue
            filtered_cols.append(c)
        columns = filtered_cols

    # When one side of a paired-bay tower has a clear wide terrace stack (1.45..3.6*pitch) but its
    # symmetric counterpart on the opposite half was fragmented into narrow sub-columns by mullions
    # or foliage, unify the mirrored bay interval when periodic gradient evidence supports it.
    wide_cols = [c for c in columns if (c.right - c.left) >= 1.45 * pitch]
    if len(wide_cols) == 1:
        only = wide_cols[0]
        span = only.right - only.left
        only_mid = 0.5 * (only.left + only.right)
        if span <= 3.8 * pitch and abs(only_mid - 0.5 * cols_total) >= 0.10 * cols_total:
            ml = int(round(cols_total - only.right))
            mr = int(round(cols_total - only.left))
            # Shift slightly to align with fragmented sub-columns on the opposite side if present.
            frag = [
                c for c in columns
                if c is not only and (c.left + c.right) / 2 >= ml - 0.35 * span
                and (c.left + c.right) / 2 <= mr + 0.35 * span
                and (c.right - c.left) < 1.15 * pitch
            ]
            if len(frag) >= 2:
                f_lo = min(c.left for c in frag)
                f_hi = max(c.right for c in frag)
                if 0.65 * span <= (f_hi - f_lo) <= 1.35 * span:
                    ml, mr = f_lo, f_hi
                else:
                    f_mid = int(round(0.5 * (f_lo + f_hi)))
                    ml, mr = max(2, f_mid - span // 2), min(cols_total - 2, f_mid + (span - span // 2))
            if 2 <= ml < mr <= cols_total - 2 and (mr - ml) >= int(1.35 * pitch):
                m_valid = (weight[:, ml:mr] > 0)
                if m_valid.mean() >= 0.18:
                    sub_g = gray[:, ml:mr]
                    act = m_valid[2:] & m_valid[:-2]
                    dy_m = np.pad(((sub_g[2:] - sub_g[:-2]) * act).mean(1), 1)
                    if len(frag) >= 2 or (np.abs(dy_m) > 15).sum() >= 4:
                        columns = [
                            c for c in columns
                            if c is only or c.right <= ml + 2 or c.left >= mr - 2
                        ]
                        columns.append(Stack(ml, mr, dy_m, m_valid.mean(1) > 0.45, phase=only.phase))
                        columns.sort(key=lambda c: c.left)
                        wide_cols = [c for c in columns if (c.right - c.left) >= 1.45 * pitch]

    # Search intervening strips AND outer side margins for narrow window stacks
    # (including split-level stair landing windows and small windows touching extruded bays).
    infill = []
    search_intervals = [(first.right, second.left, True) for first, second in zip(columns, columns[1:])]
    if wide_cols:
        if columns[0] is wide_cols[0] and columns[0].left >= round(0.36 * pitch):
            search_intervals.append((0, columns[0].left, False))
        if columns[-1] is wide_cols[-1] and cols_total - columns[-1].right >= round(0.36 * pitch):
            search_intervals.append((columns[-1].right, cols_total, False))

    for a, b, is_inner in search_intervals:
        if b - a < .36 * pitch:
            continue
        contrasts = []
        for top in np.arange(max(0.0, phase - 0.5 * pitch), len(gray) - pitch, pitch):
            region = np.s_[round(top):round(top + pitch), a:b]
            colors_reg = rgb[region].astype(np.float32)
            if len(colors_reg) < 6:
                continue
            # Use per-column vertical luminance range (p88 - p12) across each storey period
            # so split-level stairwell landing windows respond just as strongly as slab-aligned ones.
            lum_reg = colors_reg.mean(axis=-1)
            hi_p = np.percentile(lum_reg, 88, axis=0)
            lo_p = np.percentile(lum_reg, 12, axis=0)
            high = np.median(colors_reg[:max(1, round(.45 * pitch))], axis=0)
            low = np.median(colors_reg[min(len(colors_reg) - 1, round(.67 * pitch)):], axis=0)
            step_c = np.maximum(np.linalg.norm(high - low, axis=1), (hi_p - lo_p) * 1.15)
            contrasts.append(np.where((weight[region] > 0).mean(0) > .80, step_c, -1))
        if len(contrasts) < 3:
            continue
        activity = np.asarray(contrasts)
        n = (activity >= 0).sum(0)
        # Subtract local median across the strip so uniform brick/concrete slab lines don't fire everywhere.
        med_col = np.where(n >= 3, np.sum(np.maximum(activity, 0), axis=0) / np.maximum(n, 1), 0.0)
        baseline_act = float(np.percentile(med_col[n >= 3], 30)) if np.any(n >= 3) else 0.0
        thr = max(24.0, baseline_act + 10.0)
        strong = (activity >= thr).sum(0) >= np.maximum(3, .48 * n)
        strong = cv2.morphologyEx(strong.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 1), np.uint8))
        runs = np.flatnonzero(np.diff(np.r_[0, strong.ravel(), 0])).reshape(-1, 2)
        bay_infill = []
        for x, y in runs:
            if max(4, .17 * pitch) <= y - x <= .88 * pitch:
                # For outer margins, only keep narrow window verticals touching/near the extruded bay edge.
                if not is_inner:
                    dist_to_bay = (b - y) if a == 0 else x
                    if dist_to_bay > 0.85 * pitch:
                        continue
                mask = weight[:, a + x:a + y] > 0
                # Estimate best local vertical phase for this narrow stack (e.g. split-level stair core).
                sub_g = gray[:, a + x:a + y]
                dy_sub = np.pad(((sub_g[2:] - sub_g[:-2]) * (mask[2:] & mask[:-2])).mean(1), 1)
                best_ph = None
                best_ph_sc = -1.0
                for sh in np.arange(0.0, pitch, 1.0):
                    yy = np.rint(np.arange(sh, len(gray) - 1, pitch)).astype(int)
                    yy = yy[yy < len(gray)]
                    sc = float(np.maximum(0.0, -dy_sub[yy]).sum())
                    if sc > best_ph_sc:
                        best_ph_sc = sc
                        best_ph = float(sh)
                bay_infill.append(Stack(int(a + x), int(a + y), dy_sub, mask.mean(1) > .50, phase=best_ph))
        # In a narrow central warm-brick recess between two wide terrace bays, coalesce split jamb/pane
        # runs into a single centered stairwell window vertical rather than twin slivers.
        if is_inner and len(bay_infill) >= 2 and (b - a) <= 2.35 * pitch:
            first_w = next((c for c in columns if c.right == a), None)
            second_w = next((c for c in columns if c.left == b), None)
            if (first_w and second_w and (first_w.right - first_w.left) >= 1.45 * pitch
                    and (second_w.right - second_w.left) >= 1.45 * pitch):
                mid_mask = weight[:, a:b] > 0
                if mid_mask.sum() >= 30:
                    mid_px = rgb[:, a:b][mid_mask].astype(np.float32)
                    if float(np.percentile(mid_px[:, 0] - mid_px[:, 2], 72)) >= 20.0:
                        u_l = min(s.left for s in bay_infill)
                        u_r = max(s.right for s in bay_infill)
                        if (u_r - u_l) <= 1.05 * pitch:
                            # Center cleanly in the brick recess if near-centered.
                            w_s = min(int(round(0.62 * pitch)), max(5, u_r - u_l))
                            c_mid = int(round(0.5 * (a + b))) if abs(0.5 * (u_l + u_r) - 0.5 * (a + b)) < 0.22 * (b - a) else int(round(0.5 * (u_l + u_r)))
                            nl = max(a + 1, c_mid - w_s // 2)
                            nr = min(b - 1, nl + w_s)
                            m_sub = weight[:, nl:nr] > 0
                            g_sub = gray[:, nl:nr]
                            dy_c = np.pad(((g_sub[2:] - g_sub[:-2]) * (m_sub[2:] & m_sub[:-2])).mean(1), 1)
                            bay_infill = [Stack(int(nl), int(nr), dy_c, m_sub.mean(1) > .50, phase=bay_infill[0].phase)]
        # Enforce bilateral symmetry for side windows inside a central recess between two wide bays.
        if is_inner and len(bay_infill) == 1:
            first_w = next((c for c in columns if c.right == a), None)
            second_w = next((c for c in columns if c.left == b), None)
            if (first_w and second_w and (first_w.right - first_w.left) >= 1.45 * pitch
                    and (second_w.right - second_w.left) >= 1.45 * pitch):
                s = bay_infill[0]
                # Only mirror into a pair if it is clearly off-center (> 0.24 of recess width);
                # a single centered stairwell window in a narrow brick recess stays single and centered!
                if (b - a) >= 1.35 * pitch and abs((s.left + s.right) / 2 - (a + b) / 2) > 0.24 * (b - a):
                    mirror_l = a + b - s.right
                    mirror_r = a + b - s.left
                    if mirror_l >= a and mirror_r <= b:
                        m_mask = weight[:, mirror_l:mirror_r] > 0
                        bay_infill.append(Stack(int(mirror_l), int(mirror_r), np.zeros(len(gray)), m_mask.mean(1) > .50, phase=s.phase))
        infill.extend(bay_infill)

    # Mirror an outer small window vertical touching one extruded terrace bay onto the opposite side when symmetric.
    if len(wide_cols) == 2:
        left_outer = [s for s in infill if s.right <= wide_cols[0].left]
        right_outer = [s for s in infill if s.left >= wide_cols[1].right]
        if len(left_outer) == 1 and not right_outer:
            s = left_outer[0]
            gap = wide_cols[0].left - s.right
            sw = s.right - s.left
            ml = wide_cols[1].right + gap
            mr = ml + sw
            if mr <= cols_total - 2:
                m_mask = weight[:, ml:mr] > 0
                infill.append(Stack(int(ml), int(mr), np.zeros(len(gray)), m_mask.mean(1) > .50, phase=s.phase))
        elif len(right_outer) == 1 and not left_outer:
            s = right_outer[0]
            gap = s.left - wide_cols[1].right
            sw = s.right - s.left
            mr = wide_cols[0].left - gap
            ml = mr - sw
            if ml >= 2:
                m_mask = weight[:, ml:mr] > 0
                infill.append(Stack(int(ml), int(mr), np.zeros(len(gray)), m_mask.mean(1) > .50, phase=s.phase))
    return columns + infill, pitch, phase


def _panes(rgb, mask):
    """Split an opening on strong vertical transitions supported over its height."""
    gray = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2GRAY)
    grad = abs(gray[:, 2:]-gray[:, :-2]) * (mask[:, 2:] & mask[:, :-2])
    strength = np.minimum(grad, 72).mean(0)
    cuts = [0, gray.shape[1]]
    for k in np.argsort(-strength):
        if strength[k] < 21 or len(cuts) >= 7:
            break
        if min(abs(k+1-c) for c in cuts) >= max(4, .11*gray.shape[1]):
            cuts.append(int(k+1))
    cuts.sort()
    panels = []
    for left, right in zip(cuts, cuts[1:]):
        pixels = rgb[:, left:right][mask[:, left:right]]
        if len(pixels) >= .4*len(gray)*(right-left):
            panels.append((left, right, np.median(pixels, axis=0)))
    return panels if len(panels) > 1 else []


def _wall_materials(face, columns, image, valid):
    """Keep tall solid wall strips (concrete wings, brick recesses) uniform from top to bottom."""
    rows, cols = valid.shape
    wide = sorted((c for c in columns if c.right - c.left >= .14 * cols), key=lambda c: c.left)
    if len(wide) < 2:
        return
    boundaries = [0, *[x for c in wide for x in (c.left, c.right)], cols]
    regions = []
    wing_tones = []
    for idx_r, (left, right) in enumerate(zip(boundaries[::2], boundaries[1::2])):
        if right - left < 5:
            continue
        mask = valid[:, left:right].copy()
        for c in columns:
            if left <= c.left and c.right <= right:
                mask[:, c.left - left:c.right - left] = False
        # Exclude bottom 12% ground shadow/podium when sampling vertical wall material color,
        # and discard dark foliage-shadow fringe pixels (bottom 25% luminance) for clean uniform tone.
        upper_cut = max(8, int(round(rows * 0.86)))
        upper_mask = mask[:upper_cut]
        use_mask = upper_mask if upper_mask.sum() >= rows * 1.2 else mask
        if use_mask.sum() < rows * 1.2:
            continue
        px = image[:len(use_mask), left:right][use_mask].astype(np.float32)
        lum = px.mean(axis=-1)
        lit = lum >= np.percentile(lum, 28)
        color = np.median(px[lit] if lit.any() else px, axis=0)
        regions.append((left / cols, right / cols, color))
        if idx_r == 0 or right == cols:
            wing_tones.append(color)

    if not regions:
        return
    # Symmetrize outer concrete wing shades so sunlit and shaded side verticals match cleanly.
    if len(wing_tones) == 2 and np.linalg.norm(wing_tones[0] - wing_tones[1]) < 42.0:
        shared_wing = 0.5 * (wing_tones[0] + wing_tones[1])
        regions = [
            (a, b, shared_wing if (a == 0.0 or b == 1.0) else tone)
            for a, b, tone in regions
        ]
    else:
        shared_wing = wing_tones[0] if wing_tones else None

    # Also unify the structural backing behind the wide terrace bays to the concrete wing tone.
    bay_regions = [(c.left / cols, c.right / cols, shared_wing) for c in wide] if shared_wing is not None else []
    all_regions = regions + bay_regions

    pieces = []
    for part in face.pieces:
        cuts = sorted({part.u0, part.u1, *(x for a, b, _ in all_regions for x in (a, b)
                                           if part.u0 < x < part.u1)})
        for a, b in zip(cuts, cuts[1:]):
            color = part.color_rgb
            for start, stop, tone in all_regions:
                if start - 1e-5 <= a and b <= stop + 1e-5:
                    # Carry vertical material (concrete wing or central brick recess) uniformly top-to-bottom!
                    color = np.rint(tone).clip(0, 255).astype(int).tolist()
                    break
            pieces.append(part.model_copy(update={"u0": a, "u1": b, "color_rgb": color}))
    face.pieces = pieces
    if shared_wing is not None:
        face.main_color_rgb = np.rint(shared_wing).clip(0, 255).astype(int).tolist()


def compatible_grid(reference, other, width):
    """Reject parallax or ownership errors before borrowing a different view."""
    columns, pitch, phase = reference
    candidates, other_pitch, other_phase = other
    if abs(other_pitch/pitch-1) > .09 or abs((phase-other_phase+pitch/2) % pitch-pitch/2) > .24*pitch:
        return False
    matches = 0
    for c in columns:
        # A stair core can resolve as one window or several smaller panes.
        # Use the same broad balcony boundaries as the geometry generator.
        if c.right-c.left < 1.45*pitch:
            continue
        if not any(abs((c.left+c.right)-(d.left+d.right)) <= .10*width
                   and .68 < (d.right-d.left)/(c.right-c.left) < 1.45 for d in candidates):
            return False
        matches += 1
    return matches >= 2


def _mullions(image, valid, starts, pitch, left, right):
    """Pool thin light frame ridges across storeys before averaging pane color."""
    profiles = []
    for y in starts:
        region = np.s_[max(0, round(y+1)):round(y+.45*pitch), left:right]
        if valid[region].mean() > .9:
            profiles.append(image[region].mean(axis=(0, 2)))
    if len(profiles) < 3 or right-left < 10:
        return []
    profile = np.median(profiles, axis=0)
    peaks = []
    for k in range(3, len(profile)-3):
        baseline = max(profile[k-3:k-1].mean(), profile[k+2:k+4].mean())
        if profile[k] > baseline+15 and profile[k] == max(profile[k-2:k+3]):
            peaks.append((k+left+.5, profile[k]))
    return peaks


def fit_stacks(building, face, samples, visibility):
    """Use the best coherent grid. Blending unregistered views erases thin rails."""
    levels = int(round(building.levels or building.height/3.2))
    winner = None
    grids = {}
    for confidence, view, rgb, weight in samples[:3]:
        result = detect_stacks(rgb, weight, face.length, levels)
        if result is None:
            continue
        grids[view.id] = result
        columns, pitch, phase = result
        score = confidence * sum((s.right-s.left)*s.support.mean() for s in columns)
        if winner is None or score > winner[0]:
            winner = score, view, weight, columns, pitch, phase
    if winner is None:
        return None
    _, view, weight, columns, pitch, phase = winner
    rows, cols = weight.shape
    samples = [s for s in samples[:3] if s[1] is view or s[1].id not in grids
               or compatible_grid(grids[view.id], grids[s[1].id], cols)]
    anchor = next(i for i, sample in enumerate(samples) if sample[1] is view)
    images = np.stack([s[2] for s in samples])
    weights = np.stack([s[3] for s in samples])
    if anchor == weights.sum(axis=(1, 2)).argmax():
        images, weights = harmonize_samples(images, weights)
    valid = weights[anchor] > 0
    known = cv2.resize(visibility.astype(np.uint8), (cols, rows), interpolation=cv2.INTER_NEAREST)
    # Estimate the rail top from the opposite polarity transition in each storey.
    # Allow top-floor starts down to -0.42*pitch so top-floor terraces below a thin roof parapet are kept.
    starts = np.arange(phase - pitch, rows, pitch)
    starts = starts[(starts >= -.42 * pitch) & (starts + .82 * pitch <= rows)]
    if not len(starts):
        return None
    wall_base_rgb = np.median(images[anchor][valid], axis=0) if valid.any() else np.array([155.0, 155.0, 155.0])
    fractions = np.arange(.44, .74, .015)
    indices = np.rint(starts[:, None] + fractions*pitch).astype(int).clip(0, rows-1)
    response = sum(np.maximum(0, c.gradient[indices]).sum(0) for c in columns)
    split = float(fractions[response.argmax()])
    details = []
    confirmed = []
    observed = inferred = 0
    for k, column in enumerate(columns):
        left, right = column.left, column.right
        span = right-left
        balcony = span >= 1.45*pitch
        # Respect a column's own vertical phase when a protruding stairwell or split-level
        # landing is significantly offset from the main terrace slab rhythm.
        col_starts = starts
        if column.phase is not None and abs((column.phase - phase + pitch/2) % pitch - pitch/2) > 0.16 * pitch:
            local_starts = np.arange(column.phase - pitch, rows, pitch)
            local_starts = local_starts[(local_starts >= -.42*pitch) & (local_starts + .82*pitch <= rows)]
            if len(local_starts):
                col_starts = local_starts
        bars = [] if balcony else _mullions(images[anchor], valid, col_starts, pitch, left, right)
        # A continuous rectangle must clear all of the existing relief panels.
        offset = max((part.offset_m for part in face.pieces
                      if part.u1 > left/cols and part.u0 < right/cols), default=0.)
        cells = []
        for j, y in enumerate(col_starts):
            bounds = [max(0, round(y)), round(y+split*pitch), min(rows, round(y+pitch))]
            if bounds[1] - bounds[0] < max(3, int(0.22 * pitch)):
                continue
            area = np.s_[bounds[0]:bounds[2], left:right]
            source = anchor
            if valid[area].mean() < .55:
                source = int(np.argmax(weights[:, area[0], area[1]].sum(axis=(1, 2))))
            mask = weights[source] > 0
            image = images[source]
            seen = mask[area]
            if seen.mean() < .35:
                if known[area].mean() < .42 and y + pitch < rows - .25 * pitch:
                    cells.append((j, y, None, [], view.id))
                continue
            pixels = image[area][seen]
            ptp_val = float(np.mean(np.ptp(np.percentile(pixels, [10, 90], axis=0), axis=0)))
            med_px = np.median(pixels, axis=0)
            # Reject truly blank wall patches (preserving blank-wall negative evidence), while keeping
            # low-contrast enclosed/shuttered mid-level terraces that differ from the plain wall paint.
            if ptp_val < 10.0 and float(np.linalg.norm(med_px - wall_base_rgb)) < 14.0:
                continue
            if ptp_val < 22.0 and not balcony and float(np.linalg.norm(med_px - wall_base_rgb)) < 18.0:
                continue
            colors = []
            for a, b in zip(bounds, bounds[1:]):
                patch = np.s_[a:b, left+1:right-1]
                part = image[patch][mask[patch]]
                colors.append(np.median(part if len(part) else pixels, axis=0))
            opening = np.s_[bounds[0]:bounds[1], left+1:right-1]
            panels = _panes(image[opening], mask[opening])
            # When a mid-level balcony was enclosed with bright blinds, PVC frames, or brick + windows,
            # ensure its upper window zone renders crisp framed dark-tinted glass panes rather than an opaque slab.
            if balcony and (right - left - 2) >= 10:
                open_px = image[opening][mask[opening]] if mask[opening].any() else pixels
                c0 = colors[0]
                panels_opaque = bool(panels) and all(
                    float(p[2].mean()) > 104.0 or float(p[2][0] - p[2][2]) > 20.0 for p in panels
                )
                single_opaque = (not panels) and (
                    float(c0.mean()) > 104.0 or float(c0[0] - c0[2]) > 20.0
                )
                if panels_opaque or single_opaque:
                    dark_ref = np.percentile(open_px, 18, axis=0)
                    glass_base = np.clip(0.32 * dark_ref + 0.68 * np.array([54.0, 68.0, 78.0]), 38.0, 102.0)
                    frame_shade = np.array([218.0, 216.0, 210.0])
                    w_open = right - left - 2
                    if panels and len(panels) >= 2:
                        panels = [
                            (
                                pa + 1 if pb - pa >= 5 else pa,
                                pb - 1 if pb - pa >= 5 else pb,
                                np.clip(0.25 * pcol + 0.75 * glass_base, 38.0, 106.0),
                            )
                            for pa, pb, pcol in panels
                        ]
                    else:
                        n_panes = 4 if w_open >= 32 else (3 if w_open >= 20 else 2)
                        pw = w_open / n_panes
                        panels = []
                        for pi in range(n_panes):
                            pa = int(round(pi * pw))
                            pb = int(round((pi + 1) * pw))
                            if pb - pa >= 3:
                                inset = 1 if pb - pa >= 5 else 0
                                panels.append((pa + inset, pb - inset, glass_base))
                    colors[0] = frame_shade
            cells.append((j, y, np.array(colors), panels, samples[source][1].id))
        donors = [colors for _, _, colors, _, _ in cells if colors is not None]
        if len(donors) < 3:
            continue
        confirmed.append(column)
        patterns = [cell[3] for cell in cells if cell[3]]
        for j, y, colors, panels, camera_id in cells:
            hidden = colors is None
            if hidden:
                colors = .65*np.median(donors, axis=0) + .35*donors[j % len(donors)]
                if patterns:
                    panels = patterns[j % len(patterns)]
                inferred += 1
            else:
                observed += 1

            def place(tag, family, a, b, top, bottom, depth, color):
                top, bottom = max(0, top), min(rows, bottom)
                if bottom <= top:
                    return
                details.append(FacadeElementPlacement(
                    id=f"{building.id}-fac{face.index}-stack{k}-{j}-{tag}",
                    model_id=f"stack-{tag}", category=tag, family=family,
                    facade_index=face.index, u=(a+b)/(2*cols), v=1-(top+bottom)/(2*rows),
                    width=(b-a)*face.length/cols, height=(bottom-top)*building.height/rows,
                    depth=depth, surface_offset_m=offset, rectangular=True,
                    color_rgb=np.rint(color).clip(0, 255).astype(int).tolist(),
                    source_camera_ids=[camera_id], source="inferred" if hidden else "fitted",
                    fit_confidence=.3 if hidden else .74))

            # Front parapet, inset opening, and the exposed edge of the floor slab.
            end = y+split*pitch
            place("Window", "window", left+1, right-1, y, end, .055, colors[0])
            for index, (a, b, color) in enumerate(panels):
                place(f"Pane{index}", "trim", left+1.25+a, left+.75+b, y+.55, end-.55, .08, color)
            if balcony:
                for side, x in enumerate([left, right-1.1]):
                    place(f"Pier{side}", "trim", x, x+1.1, y, y+pitch, .46, colors[1]*.92)
                place("Balcony", "projection", left, right, end, y+.93*pitch, .42, colors[1])
                place("Rail", "trim", left, right, end, end+.05*pitch, .455, colors[1]*.65)
                place("Slab", "trim", left, right, y+.93*pitch, y+pitch, .45, colors[1]*.77)
            else:
                place("Sill", "trim", left, right, end, end+.05*pitch, .12, colors[1])
                for index, (x, lightness) in enumerate(bars):
                    place(f"Mullion{index}", "trim", x-.38, x+.38, y, end, .105,
                          np.full(3, lightness))
                if bars:
                    for side, x in enumerate([left, right-1]):
                        place(f"Jamb{side}", "trim", x, x+1, y, y+pitch, .16, colors[1]*1.18)
    if len(confirmed) < 2:
        return None
    _wall_materials(face, confirmed, images[anchor], valid)

    # When trees occlude part of the facade, reuse the confirmed observed stack module
    # to tile cleanly across unobserved horizontal gaps on the same wall.
    confirmed_sorted = sorted(confirmed, key=lambda c: c.left)
    u_lo = confirmed_sorted[0].left / cols
    u_hi = confirmed_sorted[-1].right / cols
    if u_hi - u_lo < 0.72 and len(confirmed_sorted) >= 2:
        col_centers = [0.5 * (c.left + c.right) / cols for c in confirmed_sorted]
        col_widths = [(c.right - c.left) / cols for c in confirmed_sorted]
        gaps = [b - a for a, b in zip(col_centers, col_centers[1:]) if b - a > 0.01]
        med_gap = float(np.median(gaps)) if gaps else max(col_widths) * 1.4
        module_stride = max((col_centers[-1] - col_centers[0]) + med_gap, 0.08)
        base_details = list(details)
        existing_u = list(col_centers)
        extra = []
        rep_idx = 0
        for direction in (-1, 1):
            step = 1
            while step <= 8:
                shift = direction * step * module_stride
                placed_any = False
                for c_idx, c in enumerate(confirmed_sorted):
                    new_u = col_centers[c_idx] + shift
                    half_w = 0.5 * col_widths[c_idx]
                    if new_u - half_w < 0.015 or new_u + half_w > 0.985:
                        continue
                    if any(abs(new_u - eu) < max(0.03, 0.75 * col_widths[c_idx]) for eu in existing_u):
                        continue
                    px0 = max(0, int(round((new_u - half_w) * cols)))
                    px1 = min(cols, max(px0 + 1, int(round((new_u + half_w) * cols))))
                    # Only tile into genuinely unobserved / tree-occluded gaps.
                    if float(known[:, px0:px1].mean()) >= 0.30:
                        continue
                    src_u = col_centers[c_idx]
                    col_items = [e for e in base_details if abs(e.u - src_u) <= half_w + 0.015]
                    if not col_items:
                        continue
                    for item in col_items:
                        item_u = item.u + shift
                        if not (0.01 <= item_u <= 0.99):
                            continue
                        extra.append(item.model_copy(update={
                            "id": f"{item.id}-tile{rep_idx}",
                            "u": item_u,
                            "source": "inferred",
                            "fit_confidence": 0.28,
                        }))
                        if item.family in ("window", "projection"):
                            inferred += 1
                    existing_u.append(new_u)
                    rep_idx += 1
                    placed_any = True
                if not placed_any and abs(shift) > 0.95:
                    break
                step += 1
        if extra:
            details.extend(extra)
    return details, observed, inferred
