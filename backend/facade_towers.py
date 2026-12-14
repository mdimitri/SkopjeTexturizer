"""Paired residential tower bays, stepped wall profiles and opposite-face completion."""

import numpy as np

from .facade_relief import apply_relief_sections, outline_from_profiles
from .models import FacadeReliefSection
from .facade_depth import measure_profile


def _is_warm_brick_core(face, x1, x2):
    """True when the central strip [x1, x2] between paired terrace bays is warm red brick."""
    mid_pieces = [
        p for p in face.pieces
        if p.color_rgb and p.u1 > x1 + 0.01 and p.u0 < x2 - 0.01 and p.v1 > 0.25
    ]
    if not mid_pieces:
        return False
    cols = np.array([p.color_rgb for p in mid_pieces], dtype=np.float32)
    r, g, b = np.percentile(cols, 70, axis=0)
    wing_pieces = [
        p for p in face.pieces
        if p.color_rgb and (p.u1 <= x1 - 0.02 or p.u0 >= x2 + 0.02) and p.v1 > 0.25
    ]
    wing_warmth = 0.0
    if wing_pieces:
        wcols = np.array([p.color_rgb for p in wing_pieces], dtype=np.float32)
        wr, _, wb = np.median(wcols, axis=0)
        wing_warmth = float(wr - wb)
    return bool((r - g) >= 11.0 and (r - b) >= max(18.0, wing_warmth + 10.0))


def _tower_sections(face, elements):
    """Use paired stack boundaries for width. Distinguish recessed brick cores from extruded concrete stairwells."""
    bays = {}
    wide_wins = {}
    core = {}
    other_stacks = []
    for e in elements:
        if e.source != "fitted":
            continue
        if e.model_id == "stack-Balcony":
            bays.setdefault(e.u, []).append(e)
        elif e.model_id == "stack-Window":
            other_stacks.append(e)
            if e.width >= 2.8 and e.width / max(face.length, 1.0) >= 0.095:
                wide_wins.setdefault(e.u, []).append(e)
            if .032 < e.width / face.length < .195:
                core.setdefault(e.u, []).append(e)
    balcony_wide = [items[0] for _, items in sorted(bays.items()) if len(items) >= 3]
    if len(balcony_wide) == 2 and .65 <= balcony_wide[0].width / balcony_wide[1].width <= 1.55:
        wide = balcony_wide
    else:
        wide = list(balcony_wide)
        # Promote wide fitted window stacks (e.g. partially tree-clipped terrace bays)
        # only when balcony stacks alone didn't already yield a clean pair.
        for u, items in sorted(wide_wins.items()):
            if len(items) < 3:
                continue
            if all(abs(u - w.u) > 0.08 for w in wide):
                wide.append(items[0])
        wide.sort(key=lambda e: e.u)
        if len(wide) > 2:
            wide = [wide[0], wide[-1]]

    if len(wide) == 1 and other_stacks:
        # Single clearly visible wide terrace bay with the opposite half partially occluded:
        # mirror its geometry across u=0.5 only if the opposite half has fitted stack support.
        only = wide[0]
        opp_has_support = any((e.u - 0.5) * (only.u - 0.5) < -0.05 for e in other_stacks)
        if opp_has_support and only.width >= 3.0 and abs(only.u - 0.5) >= 0.12:
            mirrored = only.model_copy(update={"u": 1.0 - only.u})
            wide = sorted([only, mirrored], key=lambda e: e.u)

    if len(wide) != 2 or not .60 <= wide[0].width / wide[1].width <= 1.65:
        return []
    a, b = wide
    half_w = max(a.width, b.width) / (2 * face.length)
    left = a.width / (2 * face.length)
    right = b.width / (2 * face.length)
    ox0, ox1, ox2, ox3 = [round(u * 240) / 240 for u in (a.u - left, a.u + left, b.u - right, b.u + right)]
    x0, x1, x2, x3 = ox0, ox1, ox2, ox3
    brick_core = _is_warm_brick_core(face, ox1, ox2)
    # Symmetrize paired terrace widths around u=0.5 on symmetric brick-recess faces (even from oblique views),
    # or gently pull near-symmetric concrete-core faces toward their shared axis.
    axis = (a.u + b.u) / 2
    if brick_core and abs(axis - 0.5) < 0.24:
        axis = 0.5
    elif abs(axis - 0.5) < 0.12:
        axis = 0.5 * axis + 0.25
    sep = (b.u - a.u) / 2
    sx0, sx1, sx2, sx3 = [round(u * 240) / 240 for u in (axis - sep - half_w, axis - sep + half_w,
                                                      axis + sep - half_w, axis + sep + half_w)]
    max_snap = 0.26 if brick_core else 0.10
    if (0.015 < sx0 < sx1 < sx2 < sx3 < 0.985 and 0.0 < ox0 < ox1 < ox2 < ox3 < 1.0
            and abs(sx1 - ox1) < max_snap and abs(sx2 - ox2) < max_snap):
        x0, x1, x2, x3 = sx0, sx1, sx2, sx3
    if not .015 < x0 < x1 < x2 < x3 < .985 or not .05 < x2 - x1 < .36:
        return []
    # Keep pieces and element coordinates locked to the symmetrized bay boundaries.
    if (x0, x1, x2, x3) != (ox0, ox1, ox2, ox3) and 0.0 < ox0 < ox1 < ox2 < ox3 < 1.0:
        src_knots = [0.0, ox0, ox1, ox2, ox3, 1.0]
        dst_knots = [0.0, x0, x1, x2, x3, 1.0]

        def warp_sym(val):
            return float(np.interp(val, src_knots, dst_knots))

        face.pieces = [
            p.model_copy(update={"u0": warp_sym(p.u0), "u1": warp_sym(p.u1)})
            for p in face.pieces
            if warp_sym(p.u1) - warp_sym(p.u0) > 1e-5
        ]
        for idx_e, el in enumerate(elements):
            hw_e = el.width / (2.0 * face.length)
            nl, nr = warp_sym(max(0.0, el.u - hw_e)), warp_sym(min(1.0, el.u + hw_e))
            if nr > nl + 1e-5:
                elements[idx_e] = el.model_copy(update={
                    "u": 0.5 * (nl + nr),
                    "width": (nr - nl) * face.length,
                })
        # Refresh core positions after symmetry warp.
        core = {}
        for e in elements:
            if e.source == "fitted" and e.model_id == "stack-Window" and .032 < e.width / face.length < .195:
                core.setdefault(e.u, []).append(e)
    # Brutalist tower terraces project substantially (~2-3m) from their concrete side wings.
    depth = float(np.clip(.38 * max(a.width, b.width), 1.55, 2.75))
    profile = [(x0, x1, depth), (x2, x3, depth)]
    core_cols = [
        items[0] for u, items in sorted(core.items())
        if len(items) >= 3 and x1 + 0.008 <= u <= x2 - 0.008
    ]
    if not brick_core and core_cols:
        # Concrete middle section with window vertical(s) (e.g. Bato 39 back / Bato 41): extruded stairwell core!
        c_lo = min(c.u - c.width / (2 * face.length) for c in core_cols) - 0.012
        c_hi = max(c.u + c.width / (2 * face.length) for c in core_cols) + 0.012
        c_lo = max(x1 + 1 / 240, round(c_lo * 240) / 240)
        c_hi = min(x2 - 1 / 240, round(c_hi * 240) / 240)
        if c_hi > c_lo + 0.02:
            if c_lo > x1 + 0.01:
                profile.append((x1, c_lo, depth * .25))
            profile.append((c_lo, c_hi, depth * 1.28))
            if c_hi < x2 - 0.01:
                profile.append((c_hi, x2, depth * .25))
        else:
            profile.append((x1, x2, depth * 1.28))
    else:
        # Deep recessed central wall (e.g. red-brick core on Bato 39 east, Bato 43 south & east) behind paired terraces.
        profile.append((x1, x2, depth * .20))
    return [FacadeReliefSection(u0=l, u1=r, v0=0, v1=1, offset_m=d,
                                source_camera_ids=a.source_camera_ids)
            for l, r, d in profile]


def _supported_fraction(face, elements, height):
    # Exclude nested panes, rails, and all prior completions from support.
    area = sum(e.width*e.height for e in elements if e.facade_index == face.index
               and e.source == "fitted" and e.mount == "facade"
               and e.family in ("window", "projection", "door"))
    return min(face.coverage, area / (face.length * height))


def _register_profile(face, sections, details, view, height):
    """Contract and un-parallax the grid along the camera rays as its front moves toward the camera."""
    origin = np.asarray(face.p0)
    camera = np.array([view.params["x"], view.params["z"]]) - origin
    distance = camera @ face.normal
    if distance < 8:
        return sections, details
    u = camera @ (np.asarray(face.p1) - origin) / face.length**2
    v = view.params["y"] / height
    t = min(.075, (sections[0].offset_m + .12) / distance)
    left = min(s.u0 for s in sections)
    right = max(s.u1 for s in sections)
    # If _tower_sections already symmetrized a brick-core face around 0.5, preserve its horizontal symmetry
    # instead of re-skewing it toward an off-axis camera; still contract vertical perspective v cleanly.
    is_sym_brick = abs((left + right) - 1.0) < 0.015 and _is_warm_brick_core(
        face, sections[0].u1, sections[1].u0 if len(sections) > 1 else 0.6
    )
    if is_sym_brick:
        if not 0 <= v <= 1:
            return sections, details
        return (sections,
                [e.model_copy(update={"v": e.v + t * (v - e.v), "height": e.height * (1 - t)})
                 for e in details])
    start, end = left + t * (u - left), right + t * (u - right)
    if start <= .01 or end >= .99 or not 0 <= v <= 1:
        return sections, details

    def warp(value):
        return float(np.interp(value, [0, left, right, 1], [0, start, end, 1]))

    face.pieces = [p.model_copy(update={"u0": warp(p.u0), "u1": warp(p.u1)}) for p in face.pieces]
    return ([s.model_copy(update={"u0": warp(s.u0), "u1": warp(s.u1)}) for s in sections],
            [e.model_copy(update={"u": warp(e.u), "v": e.v + t * (v - e.v),
                                  "height": e.height * (1 - t), "width": e.width * (1 - t)})
             for e in details])


def _mirror(source, target, pattern, *, reverse=True):
    def bounds(p):
        return {"u0": 1-p.u1, "u1": 1-p.u0} if reverse else {"u0": p.u0, "u1": p.u1}

    details = []
    for item in pattern[0]:
        if item.family not in ("window", "projection", "trim", "door"):
            continue
        details.append(item.model_copy(deep=True, update={
            "id": f"{item.id}-mirror-{target.index}", "facade_index": target.index,
            "u": 1-item.u if reverse else item.u, "width": item.width * target.length/source.length,
            "source": "inferred", "fit_confidence": .22, "source_observation_id": None,
        }))
    target.floor_edges_v = list(source.floor_edges_v)
    target.relief_sections = [p.model_copy(update=bounds(p))
                              for p in source.relief_sections]
    target.pieces = [p.model_copy(update={**bounds(p), "coverage": 0.})
                     for p in source.pieces]
    target.main_color_rgb = source.main_color_rgb
    target.wing_offset_m = source.wing_offset_m
    target.depth_donor_face = source.index
    return details, 0, pattern[1]+pattern[2]


def _depth_profiles(building, stacks, views, samples):
    """Transfer only relative wing depth between matching opposite stacks."""
    profiles = {}
    evidence = {}
    for face in building.facades:
        if face.index not in stacks or face.relief_sections:
            continue
        sections = _tower_sections(face, stacks[face.index][0])
        if not sections:
            continue
        profiles[face.index] = sections
        if samples and face.index in views:
            fit = measure_profile(face, sections, samples.get(face.index, []),
                                  views[face.index], building.height)
            if fit:
                evidence[face.index] = fit
    for face in building.facades:
        if face.index not in profiles:
            continue
        sections = profiles[face.index]
        prior = sections[0].offset_m
        fit = evidence.get(face.index)
        if fit is None:
            for other in building.facades:
                donor = evidence.get(other.index)
                if (donor and donor["wing"] is not None and np.dot(face.normal, other.normal) < -.95
                        and .9 < face.length/other.length < 1.1
                        and .8 < prior/profiles[other.index][0].offset_m < 1.25):
                    face.depth_donor_face = other.index
                    # Keep this face's openings and stairwell, borrowing the step only.
                    fit = dict(donor, center=None, inliers=0)
                    break
        if fit is None:
            continue
        face.depth_inliers = fit["inliers"]
        front = prior
        if fit["wing"] is not None:
            step = fit["front"] - fit["wing"]
            # Keep the OSM corner as the outer bound for the wing plane.
            if len(building.facades) == 4 and len(profiles) >= 2:
                face.wing_offset_m = float(np.clip(fit["wing"], -min(5., .14 * face.length), 0.))
            front = face.wing_offset_m + step
        for section in sections[:2]:
            section.offset_m = front
            section.source_camera_ids = fit["cameras"]
        for extra_sec in sections[2:]:
            if fit["center"] is not None and len(sections) == 3 and extra_sec.offset_m < prior:
                extra_sec.offset_m = float(np.clip(front + fit["center"] - fit["front"], -6, 6))
                extra_sec.source_camera_ids = fit["cameras"]
            else:
                extra_sec.offset_m += front - prior
    return profiles


def _join_corners(faces):
    """Trim neighboring panels to their shared corner without mutating OSM axes."""
    if not any(f.wing_offset_m for f in faces):
        return True
    bounds = [[0., 1.] for f in faces]
    for i, face in enumerate(faces):
        previous = faces[i-1]
        a, b = np.array(previous.normal), np.array(face.normal)
        if abs(a @ b) > .12:
            return False
        # The two signed plane equations are relative to the original corner.
        shift = np.linalg.solve([a, b], [previous.wing_offset_m, face.wing_offset_m])
        for j, side, wall in ((i-1, 1, previous), (i, 0, face)):
            change = shift @ (np.array(wall.p1)-wall.p0) / wall.length**2
            bounds[j][side] += float(change)
    trimmed = []
    for face, (lo, hi) in zip(faces, bounds):
        if any(s.u0 < lo or s.u1 > hi for s in face.relief_sections):
            return False
        pieces = [p.model_copy(update={"u0": max(lo, p.u0), "u1": min(hi, p.u1)})
                  for p in face.pieces if p.u1 > lo and p.u0 < hi]
        if not pieces:
            return False
        for part in pieces:
            if part.u0 == lo or part.u1 == hi:
                part.offset_m = face.wing_offset_m
        trimmed.append(pieces)
    for face, pieces in zip(faces, trimmed):
        face.pieces = pieces
        face.joined_corners = True
    return True


def finish_tower_faces(building, stacks, views=None, samples=None):
    """Build the roof and wall returns from the same profile. Never chain mirrors."""
    faces = building.facades
    donors = []
    original = {}
    registered = {}
    profiles = _depth_profiles(building, stacks, views or {}, samples)
    untrimmed = {f.index: f.pieces for f in faces}
    for face in faces:
        sections = profiles.get(face.index)
        if not sections:
            continue
        details = stacks[face.index][0]
        original[face.index] = (face.pieces, face.floor_edges_v, face.main_color_rgb)
        if views and face.index in views:
            sections, details = _register_profile(face, sections, details, views[face.index], building.height)
            registered[face.index] = (details, *stacks[face.index][1:])
        donors.append(face)
        face.relief_sections = sections
        face.pieces = apply_relief_sections(
            [p.model_copy(update={"offset_m": face.wing_offset_m}) for p in face.pieces], sections)
    if not donors:
        return
    mirrored = {}
    for face in faces:
        if face.index in stacks or face.relief_sections or face.length < 1:
            continue
        support = _supported_fraction(face, building.facade_elements, building.height)
        if support >= .10:
            continue
        eligible = [d for d in donors if np.dot(d.normal, face.normal) < -.95
                    and .8 <= d.length/face.length <= 1.25
                    and _supported_fraction(d, stacks[d.index][0], building.height) > max(.10, support)]
        if eligible:
            source = max(eligible, key=lambda d: stacks[d.index][1])
            original[face.index] = (face.pieces, face.floor_edges_v, face.main_color_rgb)
            mirrored[face.index] = _mirror(source, face, registered.get(source.index, stacks[source.index]))

    joined = _join_corners(faces)
    profiles = [sorted((p.u0, p.u1, p.offset_m) for p in face.pieces if p.v1 == 1) for face in faces]
    roof = outline_from_profiles(faces, profiles) if joined else []
    if not roof:
        for face in faces:
            face.pieces = untrimmed[face.index]
            face.wing_offset_m = 0.
            face.joined_corners = False
            face.depth_inliers = 0
            face.depth_donor_face = None
            if face.index in original:
                face.pieces, face.floor_edges_v, face.main_color_rgb = original[face.index]
                face.relief_sections = []
        if samples:
            finish_tower_faces(building, stacks, views)
        return
    building.fitted_footprint_local = roof
    stacks.update(registered)
    stacks.update(mirrored)
    for face in faces:
        if face.index not in original:
            continue
        for item in stacks[face.index][0]:
            item.surface_offset_m = next((s.offset_m for s in face.relief_sections
                                          if s.u0 <= item.u <= s.u1), face.wing_offset_m)
