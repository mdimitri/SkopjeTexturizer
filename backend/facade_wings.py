"""Separate building-scale returns from local balcony and cladding relief."""

import numpy as np


def terrace_returns(w, stacks, depths):
    """Find the inward balcony on a projecting wing flanking a deep step."""
    returns = {}
    scale = w.w / w.face.length
    for edge in np.flatnonzero(abs(np.diff(depths)) > 3.8) + 1:
        sign = 1 if depths[edge - 1] > depths[edge] else -1
        front = depths[edge - 1 if sign == 1 else edge]
        if front < 2.0:
            continue
        # A gap between the last visible rail and the break includes
        # foreshortened side-wall pixels on an oblique camera.
        candidates = []
        for a, b, balcony, _ in stacks:
            gap = (edge - b if sign == 1 else a - edge) / scale
            # Perspective can push the rail slightly across the eave break.
            if (balcony and -min(1.25, .35*(b-a)/scale) <= gap <= 4
                    and abs(depths[(a + b) // 2] - front) < 0.7):
                candidates.append((gap, a, b))
        if not candidates:
            continue
        _, a, b = min(candidates)
        if min(edge, w.w - edge) < 2 * scale:
            continue
        corner = max(edge, b) if sign == 1 else min(edge, a)
        returns[a] = (int(corner), sign, front)
    return returns


def wrap_terrace(w, a, b, corner, cy, pitch, shade, base, slab):
    """Extend slab, parapet and handrail around a corner in wall-local axes."""
    edge, sign, front = corner
    scale = w.w / w.face.length
    reach = 1.05 * scale
    end = edge + sign * reach
    start = b if sign == 1 else a
    depth = next(s.offset_m for s in w.face.relief_sections if s.u0 <= (a + b) / 2 / w.w < s.u1)
    run = min(4.5, max(2.4, (b - a) / scale))

    def part(x, width, y, height, offset, length, tint):
        w.box(x, cy + y * pitch, width, height * pitch, tint, length)
        w.details[-1].surface_offset_m = float(offset)

    for y, h, offset, thickness, tint in (
        (0.36, 0.095, 0, 1.05, slab),
        (0.22, 0.21, 0.92, 0.13, shade),
        (0.08, 0.035, 0.95, 0.08, shade * 0.75),
    ):
        part((start + end) / 2, abs(end - start), y, h, depth + offset, thickness, tint)
        # Take the slab back to the return wall; the rail follows its outside edge.
        side = reach if offset == 0 else thickness * scale
        part(end - sign * side / 2, side, y, h, front - run, run + depth + offset - front, tint)
    if abs(start - edge) >= 1 and depth > front:
        part((start + edge) / 2, abs(start - edge), 0.36, 0.095, front, depth - front, slab)
    part(edge + sign * reach / 2, reach, 0.22, 0.21, front - run, 0.13, shade)
    # Glazing behind the side parapet, with a central mullion.
    part(edge + sign * 0.025 * scale, 0.05 * scale, -0.02, 0.72, front - run * 0.91, run * 0.82, base * 0.54)
    part(edge + sign * 0.05 * scale, 0.1 * scale, -0.02, 0.72, front - run * 0.5, 0.1, base)


def _symmetrize_stacks(stacks, width, edge, seed_pairs=()):
    """Fold both halves of wings and central bay into exact bilateral symmetry without overlaps."""
    canonical = list(seed_pairs)
    axial = []
    # Rectified walls use 14 px/m. A percentage alone merges adjacent
    # windows several metres apart on long apartment blocks.
    tol = min(17., max(12., .036 * width))

    def add_canonical(a, b, balcony, pitch):
        cx = (a + b) / 2
        if abs(cx - width / 2) < max(8.0, 0.022 * width) and a < width / 2 < b:
            half_w = (b - a) / 2
            if not any(abs((x + z) / 2 - width / 2) < tol for x, z, _, _ in axial):
                axial.append((round(width / 2 - half_w), round(width / 2 + half_w), balcony, pitch))
            return
        if cx > width / 2:
            a, b = width - b, width - a
            cx = (a + b) / 2
        if b - a < 8 or cx >= width / 2 - 4:
            return
        for i, (ca, cb, ck, cp) in enumerate(canonical):
            overlap = min(cb, b) - max(ca, a)
            if abs((ca + cb) / 2 - cx) < tol or overlap > 0.25 * min(cb - ca, b - a):
                canonical[i] = (
                    round((ca + a) / 2),
                    round((cb + b) / 2),
                    ck or balcony,
                    (cp + pitch) / 2,
                )
                return
        canonical.append((int(round(a)), int(round(b)), bool(balcony), float(pitch)))

    for a, b, balcony, pitch in stacks:
        cx = (a + b) / 2
        # Clamp spans to their own side of the wing step boundary so nothing straddles the return wall.
        if cx < edge:
            add_canonical(a, min(b, edge - 1), balcony, pitch)
        elif cx > width - edge:
            add_canonical(max(a, width - edge + 1), b, balcony, pitch)
        else:
            add_canonical(max(a, edge + 1), min(b, width - edge - 1), balcony, pitch)

    mirrored = [(width - b, width - a, k, p) for a, b, k, p in canonical]
    return sorted(canonical + axial + mirrored)


def paired_wings(w, roof, stacks, labels):
    """Require opposing pitches, a lower link and repeated flanking openings."""
    width = w.w
    left = [r for r in roof if r[1] < 0.4 * width and r[2] - r[3] > 0.8]
    right = [r for r in roof if r[0] > 0.6 * width and r[3] - r[2] > 0.8]
    if not left or not right:
        return
    a, b, high, low = max(left, key=lambda r: r[1] - r[0])
    c, d, low2, high2 = max(right, key=lambda r: r[1] - r[0])
    if abs(b + c - width) > 0.08 * width or abs(high - high2) > 1.3 or abs(low - low2) > 1.3:
        return
    if min(b - a, d - c) < 0.12 * width or min(high, high2) - max(r[2] for r in roof if b <= r[0] < c) < 1.6:
        return
    pairs = []
    for x, z, balcony, p in stacks:
        if z > b:
            continue
        matches = [
            (u, v, q)
            for u, v, kind, q in stacks
            if u >= c
            and (kind == balcony or (balcony and v >= width-2 and v-u >= 28))
            and abs((x + z + u + v) / 2 - width) < 0.06 * width
            and 0.55 < (z - x) / (v - u) < 1.8
        ]
        if not matches:
            continue
        u, v, q = min(matches, key=lambda t: abs(x + z + t[0] + t[1] - 2 * width))
        pairs.append((round((x + width - v) / 2), round((z + width - u) / 2), balcony, (p + q) / 2))
    if sum(s[2] for s in pairs) < 2 or not any(not s[2] for s in pairs):
        return
    edge = round((b + width - c) / 2)
    outer = round((a + width - d) / 2)
    high, low = (high + high2) / 2, (low + low2) / 2
    link = np.median([r[2] for r in roof if b <= r[0] < c])
    half = [(outer, edge, high, low)]
    if outer:
        eave = (roof[0][2] + roof[-1][3]) / 2
        half.insert(0, (0, outer, eave, eave))
    roof = (
        half
        + [(edge, width - edge, link, link)]
        + [(width - v, width - u, r, l) for u, v, l, r in reversed(half)]
    )
    # Look for short projecting rails either side of a dark stairwell
    # within colored cladding. Do not copy the large outer balcony widths.
    core = labels[b:c]
    if np.mean(core == 2) > 0.28 and np.mean(core == 1) > 0.05:
        flank = [s for s in stacks if b < s[0] < 0.45 * width and labels[s[0]] == 2]
        if flank:
            rail = max(flank, key=lambda s: s[0])
            size = round(
                np.clip((rail[1] - rail[0]) * 1.6, 1.8 * width / w.face.length, 2.7 * width / w.face.length)
            )
            end = width // 2 - round(0.85 * width / w.face.length)
            if end - size > edge:
                pairs.append((end - size, end, True, rail[3]))
                labels[end - size : end] = labels[width - end : width - end + size] = 2
    # Collect center stacks from BOTH left and right halves so verticals seen only on
    # the right half of the recessed core are never dropped.
    center_limit = min((x for x, _, _, _ in pairs if x > edge), default=width // 2)
    center_stacks = [
        s for s in stacks
        if edge < s[0] and s[1] < width - edge
        and (s[1] < center_limit or s[0] > width - center_limit)
    ]
    all_stacks = _symmetrize_stacks(center_stacks, width, edge, seed_pairs=pairs)
    if any(k and edge < x < width - edge for x, _, k, _ in all_stacks):
        labels[edge : width - edge] = 2
    return roof, all_stacks, edge


def _building_depth(w):
    """Estimate front-to-back building thickness (m) perpendicular to w.face."""
    b = getattr(w, "building", None)
    fp = getattr(b, "footprint_local", None) if b is not None else None
    if not fp or len(fp) < 3:
        return None
    pts = np.asarray(fp, dtype=np.float64)
    p0 = np.asarray(w.face.p0, dtype=np.float64)
    n = np.asarray(w.face.normal, dtype=np.float64)
    d = float(np.percentile((pts - p0) @ (-n), 90))
    return d if d >= 6.0 else None


def _max_wing_step(w):
    """Cap twin-wing recess depth so mirrored front+rear steps never pinch the core."""
    depth = _building_depth(w)
    if depth is None:
        return 8.0
    # Each mirrored recess consumes 45% of the step. Preserve at least
    # 60% of the footprint depth as an uninterrupted central block.
    return min(8.0, depth * .40 / .90)


def symmetric_wings(w, roof, stacks, labels, bay_depths=None):
    """Detect general bilaterally symmetric twin-wing facades (flat or sloped roofs, any finish)."""
    width = w.w
    if len(roof) < 2:
        return None

    # Merge contiguous flat roof spans at the same elevation (e.g. a split central bay).
    merged_roof = []
    for lo, hi, l, r in roof:
        if (
            merged_roof
            and abs(l - r) < 0.4
            and abs(merged_roof[-1][2] - merged_roof[-1][3]) < 0.4
            and abs((l + r) / 2 - (merged_roof[-1][2] + merged_roof[-1][3]) / 2) < 0.6
        ):
            p_lo, p_hi, p_l, p_r = merged_roof[-1]
            tot = (p_hi - p_lo) + (hi - lo)
            avg = ((p_hi - p_lo) * (p_l + p_r) / 2 + (hi - lo) * (l + r) / 2) / max(1, tot)
            merged_roof[-1] = (p_lo, hi, avg, avg)
        else:
            merged_roof.append((lo, hi, l, r))
    if len(merged_roof) < 2:
        return None

    # Find the lowest central bay flanked by higher left and right wings.
    eaves = [(lo, hi, (l + r) / 2, l, r) for lo, hi, l, r in merged_roof]
    b = c = center_eave = left_eave = right_eave = None
    left_spans = right_spans = None

    if len(merged_roof) >= 3:
        center_cands = [
            item for item in eaves
            if 0.14 * width <= item[0] <= 0.44 * width
            and 0.56 * width <= item[1] <= 0.86 * width
            and abs(item[0] + item[1] - width) <= 0.13 * width
        ]
        if center_cands:
            b, c, center_eave, _, _ = min(center_cands, key=lambda item: item[2])
            left_spans = [item for item in eaves if item[1] <= b + 2]
            right_spans = [item for item in eaves if item[0] >= c - 2]
    elif len(merged_roof) == 2:
        # On close Street View shots of tall blocks, one projecting wing's roof can clip at
        # the top of the camera frame (out-of-frame black pixels above the mask). Recover
        # symmetry only when the opposite wing is top-clipped AND confirmed by mirrored openings.
        def _is_top_clipped(lo_c, hi_c):
            if not hasattr(w, "mask") or not hasattr(w, "gray") or hi_c <= lo_c:
                return False
            sub_m = w.mask[:, lo_c:hi_c]
            if sub_m[:12].mean() > 0.10:
                return True
            raw = sub_m.argmax(0)
            xs = np.arange(lo_c, hi_c)
            above = w.gray[np.maximum(0, raw - 6), xs]
            return float((above < 30).mean()) > 0.30

        (a0, a1, am, al, ar), (b0, b1, bm, bl, br) = eaves
        if 0.16 * width <= a1 <= 0.42 * width and am - bm >= 1.5 and _is_top_clipped(width - a1, width):
            b, c, center_eave = a1, width - a1, bm
            left_spans = [(a0, a1, am, al, ar)]
            right_spans = [(c, width, am, ar, al)]
        elif 0.58 * width <= b0 <= 0.84 * width and bm - am >= 1.5 and _is_top_clipped(0, width - b0):
            b, c, center_eave = width - b0, b0, am
            left_spans = [(0, b, bm, br, bl)]
            right_spans = [(b0, b1, bm, bl, br)]

    if not left_spans or not right_spans or b is None:
        return None

    def weighted_eave(spans):
        tot = sum(hi - lo for lo, hi, _, _, _ in spans)
        return sum((hi - lo) * mid for lo, hi, mid, _, _ in spans) / max(1, tot)

    left_eave = weighted_eave(left_spans)
    right_eave = weighted_eave(right_spans)
    if min(left_eave, right_eave) - center_eave < 1.1:
        return None
    if abs(left_eave - right_eave) > 3.8:
        return None

    # Require opening symmetry across the outer wings so asymmetric facades stay untouched.
    left_wing = [s for s in stacks if (s[0] + s[1]) / 2 <= b + 6]
    right_wing = [s for s in stacks if (s[0] + s[1]) / 2 >= c - 6]
    if not left_wing or not right_wing:
        return None
    pairs = []
    for x, z, balcony, p in left_wing:
        matches = [
            (u, v, kind, q)
            for u, v, kind, q in right_wing
            if abs((x + z + u + v) / 2 - width) < 0.08 * width
            and (0.35 < (z - x) / max(1, v - u) < 2.8 or min(z - x, v - u) < 16)
        ]
        if not matches:
            continue
        u, v, kind, q = min(matches, key=lambda t: abs(x + z + t[0] + t[1] - 2 * width))
        pairs.append((round((x + width - v) / 2), round((z + width - u) / 2), balcony or kind, (p + q) / 2))

    # Require strong symmetric wing confirmation (>=2 mirrored balconies OR >=3 mirrored pairs).
    if len(pairs) < 2 or (sum(s[2] for s in pairs) < 2 and len(pairs) < 3):
        return None

    edge = round((b + width - c) / 2)
    # Symmetrize wing roof profiles (preserving any observed outer slope).
    left_main = max(left_spans, key=lambda item: item[1] - item[0])
    right_main = max(right_spans, key=lambda item: item[1] - item[0])
    l_slope = left_main[3] - left_main[4]
    r_slope = right_main[4] - right_main[3]
    if abs(l_slope) > 0.7 and abs(r_slope) < 0.4:
        wing_hi, wing_lo = left_main[3], left_main[4]
    elif abs(r_slope) > 0.7 and abs(l_slope) < 0.4:
        wing_hi, wing_lo = right_main[4], right_main[3]
    else:
        wing_hi = (left_main[3] + right_main[4]) / 2
        wing_lo = (left_main[4] + right_main[3]) / 2

    sym_roof = [
        (0, edge, wing_hi, wing_lo),
        (edge, width - edge, center_eave, center_eave),
        (width - edge, width, wing_lo, wing_hi),
    ]

    # Combine stereo, perspective roofline drop, and architectural wing proportions.
    max_step = _max_wing_step(w)
    step_arch = min(max_step, edge * w.face.length / width * 0.64)
    step_persp = 0.0
    view = getattr(w, "view", None)
    if view is not None and hasattr(view, "params") and view.params:
        params = view.params
        dist = float(np.dot(np.array([params["x"], params["z"]]) - w.face.p0, w.face.normal))
        cam_y = float(params.get("y", 2.5))
        if dist > 6.0 and w.height > cam_y + 4.0:
            delta_h = max(left_eave, right_eave) - center_eave
            step_persp = float(np.clip(delta_h * dist / (w.height - cam_y), 0.0, max_step))

    step = step_arch
    wing_depths, wing_confs = [], []
    ctr_depth, ctr_conf = None, 0.0
    if bay_depths:
        for (lo, hi), (d_val, conf) in bay_depths.items():
            mid = (lo + hi) / 2
            if mid < b + 2 or mid > c - 2:
                wing_depths.append(d_val)
                wing_confs.append(conf)
            elif b - 2 <= mid <= c + 2:
                ctr_depth, ctr_conf = d_val, conf

    if len(wing_depths) >= 2 and ctr_depth is not None:
        step_stereo = float(np.mean(wing_depths) - ctr_depth)
        wing_agree = abs(wing_depths[0] - wing_depths[-1]) <= 0.85
        if min(min(wing_confs), ctr_conf) >= 0.34 and wing_agree and step_stereo >= 2.2:
            step = float(np.clip(step_stereo, 2.2, max_step))
        else:
            step = float(np.clip(max(step_stereo, min(step_arch, max(step_persp, 0.85 * step_arch))), 2.5, max_step))
    elif wing_depths and ctr_depth is not None:
        step_stereo = float(max(wing_depths) - ctr_depth)
        step = float(np.clip(max(step_stereo, min(step_arch, max(step_persp, 0.85 * step_arch))), 2.5, max_step))
    elif step_persp > 0:
        step = float(np.clip(min(step_arch, max(step_persp, 0.80 * step_arch)), 2.2, max_step))

    sym_stacks = _symmetrize_stacks(stacks, width, edge, seed_pairs=pairs)
    return sym_roof, sym_stacks, edge, step


def mass_profile(w, roof, stacks, labels, bay_depths=None):
    width = w.w
    depths = np.zeros(width)

    # 1. Exact paired sloped wings (enforces strict bilateral wing & center symmetry).
    paired = paired_wings(w, roof, stacks, labels)
    if paired:
        roof, stacks, edge = paired
        max_step = _max_wing_step(w)
        step = min(max_step, edge * w.face.length / width * 0.64)
        # Refine step with high-confidence symmetric stereo when both wings and center agree.
        if bay_depths:
            w_ds = [(d, c) for (lo, hi), (d, c) in bay_depths.items() if (lo + hi) / 2 < edge or (lo + hi) / 2 > width - edge]
            c_ds = [(d, c) for (lo, hi), (d, c) in bay_depths.items() if edge <= (lo + hi) / 2 <= width - edge]
            if len(w_ds) >= 2 and c_ds and min(min(c for _, c in w_ds), min(c for _, c in c_ds)) >= 0.50:
                if abs(w_ds[0][0] - w_ds[-1][0]) <= 1.2:
                    step_stereo = float(np.mean([d for d, _ in w_ds]) - np.mean([d for d, _ in c_ds]))
                    if step_stereo >= 2.5:
                        step = float(np.clip(max(step_stereo, 0.78 * step), 2.5, max_step))
        depths[:] = step * 0.55
        depths[edge : width - edge] = -step * 0.45
        return roof, stacks, depths

    # 2. General bilaterally symmetric twin-wing blocks (flat or sloped roofs, any finish).
    sym = symmetric_wings(w, roof, stacks, labels, bay_depths=bay_depths)
    if sym:
        roof, stacks, edge, step = sym
        depths[:] = step * 0.55
        depths[edge : width - edge] = -step * 0.45
        return roof, stacks, depths

    # Compute camera-distance perspective scale once when pose is available.
    # roof_lines() attenuates apparent eave shifts by 0.55; undo that factor here.
    cam_scale = None
    view = getattr(w, "view", None)
    if view is not None and hasattr(view, "params") and view.params:
        params = view.params
        dist = float(np.dot(np.array([params["x"], params["z"]]) - w.face.p0, w.face.normal))
        cam_y = float(params.get("y", 2.5))
        if dist > 6.0 and w.height > cam_y + 4.0:
            cam_scale = dist / (w.height - cam_y)

    # 3. General asymmetric geometry-first depth from multi-view parallax.
    if bay_depths:
        measured = {
            (lo, hi): val
            for (lo, hi), val in bay_depths.items()
            if val is not None and np.isfinite(val[0])
        }
        if measured:
            m_roofs = np.array(
                [(left + right) / 2 for lo, hi, left, right in roof if (lo, hi) in measured],
                dtype=np.float64,
            )
            m_depths = np.array(
                [measured[(lo, hi)][0] for lo, hi, _, _ in roof if (lo, hi) in measured],
                dtype=np.float64,
            )
            max_roof = max((left + right) / 2 for _, _, left, right in roof)
            persp_gain = (cam_scale / 0.55) * 0.78 if cam_scale is not None else 1.35
            for lo, hi, left, right in roof:
                r_mid = (left + right) / 2
                if (lo, hi) in measured:
                    d_val, conf = measured[(lo, hi)]
                    # Do not let a low-NCC stereo estimate flatten a clearly recessed low-eave bay.
                    if conf < 0.36 and r_mid < max_roof - 1.2:
                        persp_d = float(np.clip(m_depths.max() + (r_mid - max_roof) * persp_gain, -4.5, 4.5))
                        d_val = min(d_val, persp_d)
                    depths[lo:hi] = d_val
                else:
                    if len(m_roofs) >= 2 and float(np.ptp(m_roofs)) >= 0.6:
                        slope = float(np.cov(m_roofs, m_depths, ddof=0)[0, 1] / max(np.var(m_roofs), 1e-4))
                        slope = float(np.clip(slope, 0.0, 2.8))
                        est = float(m_depths.mean() + slope * (r_mid - m_roofs.mean()))
                        lo_cap, hi_cap = float(m_depths.min()) - 1.4, float(m_depths.max()) + 1.0
                        depths[lo:hi] = np.clip(est, max(-4.5, lo_cap), min(4.5, hi_cap))
                    else:
                        ref_r = float(m_roofs.mean())
                        ref_d = float(m_depths.mean())
                        depths[lo:hi] = np.clip(ref_d + (r_mid - ref_r) * persp_gain, -4.5, 4.5)
            return roof, stacks, depths

    broad = w.face.length > 2 * w.height and np.mean(labels == 2) > 0.15
    if broad:
        stacks = [
            (a, b, k and not (b - a < 0.9 * w.pitch and labels[(a + b) // 2] == 2), p)
            for a, b, k, p in stacks
        ]

    mid_roof = float(np.median([(left + right) / 2 for _, _, left, right in roof])) if roof else w.height
    for lo, hi, left, right in roof:
        rise = (left + right) / 2 - w.height
        rel_rise = (left + right) / 2 - mid_roof
        if cam_scale is not None:
            depths[lo:hi] = np.clip((rel_rise / 0.55) * cam_scale * 0.78, -4.5, 4.5)
        else:
            depths[lo:hi] = np.clip(rise * 0.48, -1.1, 1.65)
        if broad:
            # Flat cladding between high projecting bays is the reference
            # plane. A low connector is set further back.
            has_balcony = any(k and lo <= (a + b) / 2 < hi for a, b, k, _ in stacks)
            if rise < -1.6:
                depths[lo:hi] = max(-4.0, rise * 1.4)
            elif has_balcony or abs(left - right) > 1.1:
                depths[lo:hi] = np.clip(rise * 1.8 - 2, 1.4, 4.7)
            else:
                depths[lo:hi] = -2.9 if np.mean(labels[lo:hi] == 2) > 0.5 else 0
        elif w.face.length < 1.6 * w.height and lo < width * 0.5 < hi and rise > 1:
            depths[lo:hi] = min(2.6, rise * 1.55)
    return roof, stacks, depths


def floating_panels(w, labels, stacks, roof):
    """Select broad dark bands over two or more windows on a plain wall."""
    projection = np.zeros(w.w)
    for a, b in np.flatnonzero(np.diff(np.r_[False, labels == 1, False])).reshape(-1, 2):
        if (b - a) * w.face.length / w.w < 5:
            continue
        local = [s for s in stacks if a <= (s[0] + s[1]) / 2 < b]
        if len(local) < 2 or any(s[2] for s in local):
            continue
        # Snap the cladding to a nearby eave joint, avoiding a strip
        # spanning two wings with different floor counts.
        for lo, hi, _, _ in roof:
            if (
                abs(a - lo) < w.pitch
                and abs(b - hi) < w.pitch
                and not any(k and lo < (x + z) / 2 < hi for x, z, k, _ in stacks)
            ):
                a, b = lo, hi
                break
        projection[a:b] = min(1.0, 0.12 * (b - a) * w.face.length / w.w)
        labels[a:b] = 1
    return projection
