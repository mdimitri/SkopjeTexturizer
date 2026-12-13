"""Separate building-scale returns from local balcony and cladding relief."""

import numpy as np


def terrace_returns(w, stacks, depths):
    """Find the inward balcony on a projecting wing flanking a deep step."""
    returns = {}
    scale = w.w / w.face.length
    for edge in np.flatnonzero(abs(np.diff(depths)) > 5) + 1:
        sign = 1 if depths[edge - 1] > depths[edge] else -1
        front = depths[edge - 1 if sign == 1 else edge]
        if front < 3:
            continue
        # A gap between the last visible rail and the break includes
        # foreshortened side-wall pixels on an oblique camera.
        candidates = []
        for a, b, balcony, _ in stacks:
            gap = (edge - b if sign == 1 else a - edge) / scale
            if balcony and 0 <= gap <= 4 and abs(depths[(a + b) // 2] - front) < 0.7:
                candidates.append((gap, a, b))
        if not candidates:
            continue
        _, a, b = min(candidates)
        if min(edge, w.w - edge) < 2 * scale:
            continue
        returns[a] = (int(edge), sign, front)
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
            and kind == balcony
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
    limit = min((x for x, _, _, _ in pairs if x > edge), default=width // 2)
    for s in stacks:
        if edge < s[0] and s[1] < limit and not any(abs(x - s[0]) < 0.045 * width for x, _, _, _ in pairs):
            pairs.append(s)
    if any(k and x > edge for x, _, k, _ in pairs):
        labels[edge : width - edge] = 2
    mirrored = [(width - v, width - u, k, p) for u, v, k, p in pairs]
    return roof, sorted(pairs + mirrored), edge


def mass_profile(w, roof, stacks, labels, bay_depths=None):
    width = w.w
    depths = np.zeros(width)

    # Geometry-first: when multi-view parallax measured bay depths directly, use them
    # instead of paint-color or symmetry heuristics.
    if bay_depths:
        measured = {
            (lo, hi): val[0]
            for (lo, hi), val in bay_depths.items()
            if val is not None and np.isfinite(val[0])
        }
        if measured:
            m_roofs = np.array(
                [(left + right) / 2 for lo, hi, left, right in roof if (lo, hi) in measured],
                dtype=np.float64,
            )
            m_depths = np.array(
                [measured[(lo, hi)] for lo, hi, _, _ in roof if (lo, hi) in measured],
                dtype=np.float64,
            )
            for lo, hi, left, right in roof:
                if (lo, hi) in measured:
                    depths[lo:hi] = measured[(lo, hi)]
                else:
                    r_mid = (left + right) / 2
                    if len(m_roofs) >= 2 and float(np.ptp(m_roofs)) >= 0.6:
                        slope = float(np.cov(m_roofs, m_depths, ddof=0)[0, 1] / max(np.var(m_roofs), 1e-4))
                        slope = float(np.clip(slope, 0.0, 2.2))
                        est = float(m_depths.mean() + slope * (r_mid - m_roofs.mean()))
                        lo_cap, hi_cap = float(m_depths.min()) - 0.8, float(m_depths.max()) + 0.8
                        depths[lo:hi] = np.clip(est, max(-4.0, lo_cap), min(4.0, hi_cap))
                    else:
                        ref_r = float(m_roofs.mean())
                        ref_d = float(m_depths.mean())
                        depths[lo:hi] = np.clip(ref_d + (r_mid - ref_r) * 0.75, -3.5, 3.5)
            return roof, stacks, depths

    paired = paired_wings(w, roof, stacks, labels)
    if paired:
        roof, stacks, edge = paired
        # Split the inferred step around the footprint line, keeping the
        # connector inside the prism and the two wings equally far out.
        step = min(8.0, edge * w.face.length / width * 0.64)
        depths[:] = step * 0.55
        depths[edge : width - edge] = -step * 0.45
        return roof, stacks, depths

    broad = w.face.length > 2 * w.height and np.mean(labels == 2) > 0.15
    if broad:
        stacks = [
            (a, b, k and not (b - a < 0.9 * w.pitch and labels[(a + b) // 2] == 2), p)
            for a, b, k, p in stacks
        ]

    # Single-view perspective depth scale when camera pose is available.
    cam_scale = None
    view = getattr(w, "view", None)
    if view is not None and hasattr(view, "params") and view.params:
        params = view.params
        dist = float(np.dot(np.array([params["x"], params["z"]]) - w.face.p0, w.face.normal))
        cam_y = float(params.get("y", 2.5))
        if dist > 6.0 and w.height > cam_y + 4.0:
            cam_scale = dist / (w.height - cam_y)

    mid_roof = float(np.median([(left + right) / 2 for _, _, left, right in roof])) if roof else w.height
    for lo, hi, left, right in roof:
        rise = (left + right) / 2 - w.height
        rel_rise = (left + right) / 2 - mid_roof
        if cam_scale is not None:
            depths[lo:hi] = np.clip(rel_rise * cam_scale * 0.72, -2.8, 2.8)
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
