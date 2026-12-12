"""Paired residential tower bays, stepped wall profiles and opposite-face completion."""

import numpy as np

from .facade_relief import apply_relief_sections, outline_from_profiles
from .models import FacadeReliefSection
from .facade_depth import measure_profile


def _tower_sections(face, elements):
    """Use paired stack boundaries for width. Depth is a bounded architectural prior."""
    bays = {}
    core = {}
    for e in elements:
        if e.source != "fitted":
            continue
        if e.model_id == "stack-Balcony":
            bays.setdefault(e.u, []).append(e)
        if e.model_id == "stack-Window" and .065 < e.width/face.length < .145:
            core.setdefault(e.u, []).append(e)
    wide = [items[0] for _, items in sorted(bays.items()) if len(items) >= 3]
    if len(wide) != 2 or not .72 <= wide[0].width/wide[1].width <= 1.4:
        return []
    a, b = wide
    left, right = a.width/(2*face.length), b.width/(2*face.length)
    # Snap to the same grid as the material cuts to avoid zero-width panels.
    x0, x1, x2, x3 = [round(u*240)/240 for u in (a.u-left, a.u+left, b.u-right, b.u+right)]
    if not .015 < x0 < x1 < x2 < x3 < .985 or not .06 < x2-x1 < .32:
        return []
    depth = float(np.clip(.15*min(a.width, b.width), .55, 1.15))
    profile = [(x0, x1, depth), (x2, x3, depth)]
    center = next((items[0] for u, items in core.items()
                   if len(items) >= 3 and abs(u-(x1+x2)/2) < .035), None)
    if center:
        radius = min(center.width/face.length/2 + 1/240, .35*(x2-x1))
        profile.append((center.u-radius, center.u+radius, depth*1.22))
    else:
        # Keep a shallow, recessed central wall behind the paired balconies.
        profile.append((x1, x2, depth*.28))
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
    """Contract the grid along the camera rays as its front moves toward the camera."""
    origin = np.asarray(face.p0)
    camera = np.array([view.params["x"], view.params["z"]]) - origin
    distance = camera @ face.normal
    if distance < 8:
        return sections, details
    u = camera @ (np.asarray(face.p1)-origin) / face.length**2
    v = view.params["y"]/height
    # Use one plane for the grid to keep floor lines continuous across returns.
    t = min(.075, (sections[0].offset_m+.12)/distance)
    left = min(s.u0 for s in sections)
    right = max(s.u1 for s in sections)
    start, end = left+t*(u-left), right+t*(u-right)
    if start <= .01 or end >= .99 or not 0 <= v <= 1:
        return sections, details

    def warp(value):
        return float(np.interp(value, [0, left, right, 1], [0, start, end, 1]))

    face.pieces = [p.model_copy(update={"u0": warp(p.u0), "u1": warp(p.u1)}) for p in face.pieces]
    return ([s.model_copy(update={"u0": warp(s.u0), "u1": warp(s.u1)}) for s in sections],
            [e.model_copy(update={"u": warp(e.u), "v": e.v+t*(v-e.v),
                                  "height": e.height*(1-t), "width": e.width*(1-t)})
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
            step = fit["front"]-fit["wing"]
            # Keep the OSM corner as the outer bound for the wing plane.
            if len(building.facades) == 4 and len(profiles) >= 2:
                face.wing_offset_m = float(np.clip(fit["wing"], -min(5., .14*face.length), 0.))
            front = face.wing_offset_m + step
        for section in sections[:2]:
            section.offset_m = front
            section.source_camera_ids = fit["cameras"]
        if fit["center"] is not None:
            sections[2].offset_m = float(np.clip(front + fit["center"]-fit["front"], -6, 6))
            sections[2].source_camera_ids = fit["cameras"]
        else:
            sections[2].offset_m += front-prior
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
