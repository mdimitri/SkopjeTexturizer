"""Borrow measured facade patterns from compatible nearby buildings after fitting."""
import math
from collections import defaultdict

PREFIX = "neighbor:"


def floors(b):
    return max(1, round(b.levels or b.height / 3.2))


def use(b):
    kind = b.tags.get("building")
    if kind in ("apartments", "residential"):
        return "residential"
    return kind if kind not in ("yes", "no", "construction", "ruins") else None


def similarity(b, donor):
    distance = math.dist(b.centroid_local, donor.centroid_local)
    if distance > 150 or not use(b) or use(b) != use(donor):
        return
    if floors(b) > floors(donor) or floors(b) < 2:
        return
    def shape(block):
        length = max(f.length for f in block.facades)
        area = abs(sum(f.p0[0]*f.p1[1] - f.p1[0]*f.p0[1] for f in block.facades)) / 2
        perimeter = sum(f.length for f in block.facades)
        return length, area / length, area / perimeter**2
    ratios = [a / max(.01, d) for a, d in zip(shape(b), shape(donor))]
    if not (.48 <= ratios[0] <= 1.4 and .6 <= ratios[1] <= 1.5 and .60 <= ratios[2] <= 1.55):
        return
    return distance / 150 + sum(abs(math.log(r)) for r in ratios)


def _column_clusters(items, length):
    """Group facade elements into horizontal columns sorted by u."""
    tol = min(0.035, 1.2 / max(length, 4.0))
    cols = []
    for e in sorted(items, key=lambda item: item.u):
        if not cols or abs(e.u - cols[-1]["u"]) > tol:
            cols.append({"u": e.u, "items": [e]})
        else:
            cols[-1]["items"].append(e)
            cols[-1]["u"] = sum(x.u for x in cols[-1]["items"]) / len(cols[-1]["items"])
    return cols


def _donor_completeness(items, length):
    """Measure horizontal span and largest empty gap of a donor's openings."""
    openings = [e for e in items if e.mount == "facade" and e.family in ("window", "projection")]
    cols = _column_clusters(openings, length)
    if len(cols) < 2:
        return 0.0, 1.0
    us = [c["u"] for c in cols]
    spread = us[-1] - us[0]
    gaps = [b - a for a, b in zip([0.0, *us], [*us, 1.0])]
    return spread, max(gaps)


def _bay_offset_at(face, u):
    for s in reversed(face.relief_sections):
        if s.u0 - 1e-6 <= u <= s.u1 + 1e-6:
            return s.offset_m
    return 0.0


def _regularize_context_face(b, face, additions, origin):
    """Ensure fully context-approximated faces are bilaterally coherent and free of blank bay holes."""
    openings = [e for e in additions if e.family in ("window", "projection")]
    cols = _column_clusters(openings, face.length)
    if len(cols) < 2:
        return additions

    all_cols = _column_clusters(additions, face.length)
    extra = []
    next_id = len(additions)

    def clone_column(template_items, target_u, *, mirror=False, target_offset=None):
        nonlocal next_id
        src_u = sum(x.u for x in template_items) / len(template_items)
        src_off = next((x.surface_offset_m for x in template_items if x.surface_offset_m is not None), 0.0)
        for item in template_items:
            if mirror:
                new_u = 1.0 - item.u
                new_outline = [[1.0 - x, y] for x, y in item.outline_uv]
            else:
                du = item.u - src_u
                new_u = target_u + du
                new_outline = [[x - src_u + target_u, y] for x, y in item.outline_uv]
            if not (0.01 <= new_u <= 0.99):
                continue
            off = item.surface_offset_m
            if target_offset is not None and off is not None:
                off = target_offset + (off - src_off)
            elif target_offset is not None:
                off = target_offset
            extra.append(
                item.model_copy(
                    update=dict(
                        id=f"{b.id}-neighbor-{face.index}-{next_id}",
                        source="inferred",
                        source_observation_id=origin,
                        source_camera_ids=[],
                        u=new_u,
                        outline_uv=new_outline,
                        surface_offset_m=off,
                    )
                )
            )
            next_id += 1

    # 1. Bilateral symmetry repair when the borrowed massing or outer columns are symmetric.
    open_us = [c["u"] for c in cols]
    mirrored_pairs = sum(
        1 for u in open_us if u < 0.46 and any(abs(u + other - 1.0) < 0.065 for other in open_us)
    )
    relief_sym = False
    if len(face.relief_sections) >= 2:
        left_s = min(face.relief_sections, key=lambda s: s.u0)
        right_s = max(face.relief_sections, key=lambda s: s.u1)
        relief_sym = abs(left_s.u1 + right_s.u0 - 1.0) < 0.09 and abs(left_s.offset_m - right_s.offset_m) < 1.0

    if mirrored_pairs >= 2 or (mirrored_pairs >= 1 and relief_sym):
        tol = min(0.055, max(0.03, 1.5 / max(face.length, 4.0)))
        for col in all_cols:
            if not any(e.family in ("window", "projection") for e in col["items"]):
                continue
            u_c = col["u"]
            if abs(u_c - 0.5) < 0.04:
                continue
            mirror_u = 1.0 - u_c
            if not any(abs(other["u"] - mirror_u) < tol for other in all_cols):
                clone_column(col["items"], mirror_u, mirror=True, target_offset=_bay_offset_at(face, mirror_u))

    combined = additions + extra

    # 2. Fill awkward empty central bay holes on context-approximated multi-bay facades.
    # Determine bay intervals from distinct depth sections (or full face if flat).
    bays = []
    if face.relief_sections:
        ordered = sorted(face.relief_sections, key=lambda s: s.u0)
        cur_u0, cur_u1, cur_off = ordered[0].u0, ordered[0].u1, ordered[0].offset_m
        for s in ordered[1:]:
            if abs(s.offset_m - cur_off) < 0.6 and s.u0 <= cur_u1 + 0.01:
                cur_u1 = max(cur_u1, s.u1)
            else:
                bays.append((cur_u0, cur_u1, cur_off))
                cur_u0, cur_u1, cur_off = s.u0, s.u1, s.offset_m
        bays.append((cur_u0, cur_u1, cur_off))
    if not bays:
        bays = [(0.0, 1.0, 0.0)]

    all_open_cols = _column_clusters([e for e in combined if e.family in ("window", "projection")], face.length)
    win_cols = [
        c for c in _column_clusters(combined, face.length)
        if any(e.family == "window" for e in c["items"]) and not any(e.family == "projection" for e in c["items"])
    ]
    if not win_cols:
        # If the donor only had balcony wings and an empty center, extract a clean window
        # column template from the glazing elements inside the balcony stacks.
        for c in all_open_cols:
            wins = [
                e.model_copy(update=dict(width=min(e.width, 1.8), depth=0.05))
                for e in c["items"]
                if e.family == "window"
            ]
            if wins:
                win_cols.append({"u": c["u"], "items": wins})
                break
    if not win_cols:
        return combined

    # Estimate natural residential window column pitch in metres.
    all_gaps_m = [
        (b_c["u"] - a_c["u"]) * face.length
        for a_c, b_c in zip(all_open_cols, all_open_cols[1:])
        if 1.6 <= (b_c["u"] - a_c["u"]) * face.length <= 5.5
    ]
    col_pitch_m = float(sum(all_gaps_m) / len(all_gaps_m)) if all_gaps_m else 3.2
    col_pitch_m = max(2.2, min(4.2, col_pitch_m))

    extra = []
    for bay_u0, bay_u1, bay_off in bays:
        bay_m = (bay_u1 - bay_u0) * face.length
        is_interior_bay = bay_u0 > 0.05 and bay_u1 < 0.95
        if bay_m < 2.2 * col_pitch_m or (not is_interior_bay and bay_m < 14.0):
            continue
        bay_cols = [c for c in all_open_cols if bay_u0 - 0.005 <= c["u"] <= bay_u1 + 0.005]
        bay_wins = [c for c in win_cols if bay_u0 - 0.005 <= c["u"] <= bay_u1 + 0.005]
        template = bay_wins[0]["items"] if bay_wins else win_cols[0]["items"]

        if not bay_cols:
            # Completely empty interior bay flanked by populated bays (e.g., recessed center):
            # populate symmetrically across the bay at the facade's natural column pitch.
            if bay_u0 > 0.05 and bay_u1 < 0.95:
                n_fill = max(2, min(8, round(bay_m / col_pitch_m)))
                margin = 0.5 / n_fill
                for k in range(n_fill):
                    u_pos = bay_u0 + (bay_u1 - bay_u0) * (margin + k / n_fill)
                    clone_column(template, u_pos, target_offset=bay_off)
            continue

        # Check interior gaps between consecutive columns inside this bay.
        bay_us = [c["u"] for c in bay_cols]
        bay_gaps = [(bay_us[i], bay_us[i + 1]) for i in range(len(bay_us) - 1)]
        for u_left, u_right in bay_gaps:
            gap_m = (u_right - u_left) * face.length
            if gap_m >= 1.85 * col_pitch_m:
                n_fill = max(1, min(6, round(gap_m / col_pitch_m) - 1))
                for k in range(1, n_fill + 1):
                    u_pos = u_left + (u_right - u_left) * (k / (n_fill + 1))
                    clone_column(template, u_pos, target_offset=bay_off)

    return combined + extra


def _align_transferred_rows(additions, groups, n, face_length, wall_height):
    """Snap transferred openings on each story to a shared floor elevation, moving attached trim with them."""
    if not additions or n < 1:
        return additions

    # Estimate one consistent intra-floor center fraction across all transferred window openings.
    fracs = []
    for parent_idx, _ in groups:
        e = additions[parent_idx]
        if e.family == "window":
            row = min(n - 1, max(0, math.floor(e.v * n)))
            frac = e.v * n - row
            if 0.18 <= frac <= 0.82:
                fracs.append(frac)
    fracs.sort()
    target_frac = fracs[len(fracs) // 2] if fracs else 0.5

    # Group openings by target story and check for same-column collisions after story shrinking.
    kept_indices = set()
    used_by_row = defaultdict(list)
    updated = list(additions)

    for parent_idx, child_indices in groups:
        e = updated[parent_idx]
        row = min(n - 1, max(0, math.floor(e.v * n)))
        # Deduplicate two openings that collapsed onto the same column & target floor.
        if any(abs(e.u - u_prev) * face_length < max(0.55, 0.45 * (e.width + w_prev)) for u_prev, w_prev in used_by_row[row]):
            continue
        used_by_row[row].append((e.u, e.width))

        # Align windows/projections onto the shared floor line (keep ground doors anchored to grade).
        dv = 0.0
        if e.family != "door":
            margin = min(0.45 / n, e.height / (2.0 * max(wall_height, 1.0)) + 0.01)
            desired_v = (row + target_frac) / n
            desired_v = max(row / n + margin, min((row + 1) / n - margin, desired_v))
            desired_v = max(margin, min(1.0 - margin, desired_v))
            dv = desired_v - e.v

        for idx in (parent_idx, *child_indices):
            item = updated[idx]
            new_v = item.v + dv
            if not (0.0 <= new_v <= 1.0):
                continue
            if dv:
                new_outline = [[x, y + dv] for x, y in item.outline_uv]
                updated[idx] = item.model_copy(update=dict(v=new_v, outline_uv=new_outline))
            kept_indices.add(idx)

    # Preserve standalone structural trims (not attached to any opening).
    grouped_all = {idx for p, children in groups for idx in (p, *children)}
    for idx in range(len(updated)):
        if idx not in grouped_all:
            kept_indices.add(idx)

    return [updated[i] for i in range(len(updated)) if i in kept_indices]


def transfer(b, face, donor, source, elements, existing, reverse):
    # Keep the ground and crown, collapsing surplus intermediate stories atomically.
    n, m = floors(b), floors(donor)
    cut = (n + 1) // 2
    drop_lo, drop_hi = cut, cut + (m - n)

    def vertical(v):
        row = v * m
        return (min(row, cut) + max(0, row - drop_hi)) / n

    def horizontal(u):
        return 1 - u if reverse else u

    sx = face.length / source.length
    sy = b.height * m / (donor.height * n)
    scale = min(1.0, sx, b.height / donor.height)
    origin = f"{PREFIX}{donor.id}:{source.index}"
    empty = not face.coverage and not existing and not face.relief_sections and not face.roof_spans
    has_roof = bool(source.roof_spans) and empty

    def patches(items, relief=False):
        result = []
        for p in items:
            lo, hi = vertical(p.v0), vertical(p.v1)
            if hi - lo < 1e-6:
                continue
            u0, u1 = sorted((horizontal(p.u0), horizontal(p.u1)))
            fields = dict(u0=u0, u1=u1, v0=lo, v1=hi, offset_m=p.offset_m * scale)
            fields.update({"source_camera_ids": []} if relief else {"coverage": 0.0})
            result.append(p.model_copy(update=fields))
        return result

    candidates = [
        e for e in elements
        if e.mount == "facade" and e.source != "manual" and e.family != "fixture"
    ]
    openings_src = [e for e in candidates if e.family in ("window", "projection", "door")]
    trims_src = [e for e in candidates if e.family not in ("window", "projection", "door")]

    # Bind each trim sub-element (glass pane, mullion, sill, rail, slab) to its parent opening
    # so stories collapse cleanly without half-sliced windows or orphan rails.
    children_of = defaultdict(list)
    standalone_trims = []
    donor_floor_h = donor.height / max(1, m)
    for t in trims_src:
        if t.height > 1.6 * donor_floor_h:
            standalone_trims.append(t)
            continue
        best_p = None
        best_d = math.inf
        for idx, p in enumerate(openings_src):
            du = abs(t.u - p.u) * source.length
            dv = abs(t.v - p.v) * donor.height
            if du <= max(p.width * 0.65, 0.6) and dv <= max(p.height * 0.85, 0.55 * donor_floor_h):
                d = du + dv
                if d < best_d:
                    best_d = d
                    best_p = idx
        if best_p is not None:
            children_of[best_p].append(t)
        else:
            standalone_trims.append(t)

    additions = []
    groups = []

    def emit(e, u, v):
        width, height = e.width * sx, e.height * sy
        if not empty and any(
            p.coverage > 0.15 and p.u0 <= u <= p.u1 and p.v0 <= v <= p.v1 for p in face.pieces
        ):
            return None
        if not (0.0 <= u <= 1.0 and 0.0 <= v <= 1.0):
            return None
        if any(
            abs(u - x.u) * face.length < (width + x.width) / 2
            and abs(v - x.v) * b.height < (height + x.height) / 2
            for x in existing
        ):
            return None
        idx_out = len(additions)
        fields = dict(
            id=f"{b.id}-neighbor-{face.index}-{idx_out}",
            source="inferred",
            source_observation_id=origin,
            source_camera_ids=[],
            vote_count=0,
            fit_confidence=min(0.35, e.fit_confidence),
            facade_index=face.index,
            width=width,
            height=height,
            depth=e.depth * scale,
            u=u,
            v=v,
            outline_uv=[[horizontal(x), vertical(y)] for x, y in e.outline_uv],
            surface_offset_m=(e.surface_offset_m or 0) * scale if empty else None,
        )
        additions.append(e.model_copy(update=fields))
        return idx_out

    for idx, p in enumerate(openings_src):
        # Drop donor gable openings above top floor when target has no matching roof profile.
        if p.v >= 1.0 and not has_roof:
            continue
        row = p.v * m
        if drop_lo <= row < drop_hi:
            continue
        pu, pv = horizontal(p.u), vertical(p.v)
        p_out = emit(p, pu, pv)
        if p_out is None:
            continue
        child_outs = []
        for t in children_of[idx]:
            tu = horizontal(t.u)
            tv = pv + (t.v - p.v) * (m / n)
            t_out = emit(t, tu, tv)
            if t_out is not None:
                child_outs.append(t_out)
        groups.append((p_out, child_outs))

    for t in standalone_trims:
        if drop_lo <= t.v * m < drop_hi:
            continue
        emit(t, horizontal(t.u), vertical(t.v))

    if not any(e.family == "window" for e in additions):
        return False
    if empty:
        additions = _align_transferred_rows(additions, groups, n, face.length, b.height)
        face.main_color_rgb = source.main_color_rgb
        face.pieces = patches(source.pieces)
        face.relief_sections = patches(source.relief_sections, True)
        face.floor_edges_v = [i / n for i in range(n + 1)]
        additions = _regularize_context_face(b, face, additions, origin)
    b.facade_elements.extend(additions)
    if b.facade_completion:
        b.facade_completion.inferred_elements += len(additions)
    return True


def roof_pair(b, front, rear, donor, source):
    """Adapt both eaves from one source, keeping a continuous roof deck."""
    if not source.roof_spans or b.tags.get("roof:shape") or any(
        f.roof_spans or f.cross_roof for f in b.facades
    ):
        return
    scale = min(1., front.length/source.length, b.height/donor.height)
    def elevation(y):
        return b.height + (y-donor.height)*scale
    front.roof_spans = [s.model_copy(update=dict(
        left_m=elevation(s.left_m), right_m=elevation(s.right_m),
        offset_m=s.offset_m*scale, canopy_m=s.canopy_m*scale,
        overhang_m=s.overhang_m*scale, soffit_m=max(0., elevation(s.soffit_m)) if s.soffit_m else 0.,
        source_camera_id="")) for s in source.roof_spans]
    rear.roof_spans = [s.model_copy(update=dict(u0=1-s.u1, u1=1-s.u0,
                        left_m=s.right_m, right_m=s.left_m)) for s in reversed(front.roof_spans)]
    rear.depth_donor_face = front.index
    front.cross_roof = [[x,y*scale] for x,y in source.cross_roof]


def complete_neighbors(buildings, targets):
    """Freeze donors first so borrowed details never propagate down a street."""
    def cell(b):
        return tuple(math.floor(x / 150) for x in b.centroid_local)

    donors = defaultdict(list)
    local = defaultdict(list)
    for b in buildings:
        for e in b.facade_elements:
            if e.mount == "facade":
                local[b.id, e.facade_index].append(e)
        for f in b.facades:
            items = local[b.id, f.index]
            if (f.coverage >= .18 and f.length >= 5 and
                sum(e.family == "window" and e.source == "fitted" for e in items) >= 3
                and not any((e.source_observation_id or "").startswith(PREFIX) for e in items)):
                spread, max_gap = _donor_completeness(items, f.length)
                donors[cell(b)].append((b, f, items, spread, max_gap))

    changed = []
    for b in buildings:
        if b.id not in targets or not b.facades or b.fitted_axes:
            continue
        x, y = cell(b)
        nearby = [item for i in range(x-1, x+2) for j in range(y-1, y+2)
                  for item in donors.get((i, j), ())]
        choices = {}
        longest = max(f.length for f in b.facades)
        for face in b.facades:
            existing = local[b.id, face.index]
            fitted_openings = sum(e.family in ("window", "projection") and e.source == "fitted" for e in existing)
            if (face.length < 5 or face.coverage >= .30 or (face.coverage >= .15 and fitted_openings >= 2)
                or face.reference_fill or any(e.source == "inferred" for e in existing)):
                continue
            best = math.inf
            for donor, f, items, spread, max_gap in nearby:
                if donor.id == b.id or not .66 <= face.length/f.length <= 1.35:
                    continue
                if (face.length >= .72*longest) != (f.length >= .72*max(x.length for x in donor.facades)):
                    continue
                cost = similarity(b, donor)
                if cost is None:
                    continue
                dot = sum(x*y for x,y in zip(face.normal, f.normal))
                cost += (
                    2*abs(math.log(face.length/f.length))
                    + .3*(1-abs(dot))
                    - .4*f.coverage
                    - .45*spread
                    + .65*max(0., max_gap - .24)
                )
                if cost < best:
                    best = cost
                    # Choose opposite winding even for a block rotated 90 degrees.
                    cross = face.normal[0]*f.normal[1] - face.normal[1]*f.normal[0]
                    choices[face.index] = (donor, f, items, (dot if abs(dot) > .1 else cross) < 0)
        filled = []
        for face in b.facades:
            if face.index not in choices:
                continue
            donor, f, items, reverse = choices[face.index]
            if transfer(b, face, donor, f, items, local[b.id, face.index], reverse):
                filled.append(face)
        if filled:
            changed.append(b)
            b.status = "reconstructed"
            for front in filled:
                donor, source, _, reverse = choices[front.index]
                if reverse or front.coverage or local[b.id, front.index]:
                    continue
                for rear in filled:
                    if (not rear.coverage and not local[b.id, rear.index] and choices[rear.index][1] is source and
                        sum(x*y for x,y in zip(front.normal, rear.normal)) < -.98 and
                        .9 < front.length/rear.length < 1.1):
                        roof_pair(b, front, rear, donor, source)
            if any(abs(p.offset_m) > 0.05 for f in b.facades for p in f.pieces):
                from .facade_relief import outline_from_profiles
                profiles = [
                    sorted((p.u0, p.u1, p.offset_m) for p in f.pieces if p.v1 == 1)
                    for f in b.facades
                ]
                outline = outline_from_profiles(b.facades, profiles)
                if outline:
                    b.fitted_footprint_local = outline
    return changed
