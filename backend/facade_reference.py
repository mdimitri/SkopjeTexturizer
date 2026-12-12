"""Fit surveyed facade details from a verified capture and image-space outlines."""

from dataclasses import dataclass, field
from hashlib import sha256
import json
import logging
from pathlib import Path

import cv2
import numpy as np
from shapely.geometry import Polygon, box

from .config import BASE_DIR
from .geometry import camera_basis, focal_length_px, project_points
from .models import FacadeElementPlacement, FacadeReliefSection


_REFERENCES = BASE_DIR / "assets" / "facade_references"
_TYPES = {
    "window": ("Window", "window", 0.045),
    "shutter": ("Roller shutter", "fixture", 0.085),
    "balcony": ("Balcony", "projection", 0.65),
    "ac": ("Air-conditioning unit", "fixture", 0.30),
    "band": ("Painted concrete floor band", "trim", 0.018),
    "storefront": ("Storefront glazing", "fixture", 0.035),
    "awning": ("Storefront canopy", "projection", 0.38),
}


@dataclass
class FacadeReference:
    view: object
    labels: list
    mask: np.ndarray
    ownership: np.ndarray
    face_labels: dict
    donors: list = field(default_factory=list)
    sections: dict = field(default_factory=dict)
    story_pitch: dict = field(default_factory=dict)


@dataclass
class _Donor:
    view: object
    region: np.ndarray
    homography: np.ndarray


def load_reference(building_id, cameras, views):
    path = _REFERENCES / f"{building_id}.json"
    if not path.is_file():
        return None
    try:
        survey = json.loads(path.read_text(encoding="utf-8"))
        camera = cameras.get(survey["camera_id"])
        view = next((view for view in views if view.id == survey["camera_id"]), None)
        if view is None or view.depth is None or view.depth.owners is None or camera is None:
            return None
        if sha256(Path(camera.image_path).read_bytes()).hexdigest() != survey["sha256"]:
            return None
        h, w = view.support.shape
        if [w, h] != survey["image_size"]:
            return None
        mask = (view.support >= 1.5).astype(np.uint8)
        for polygon in survey.get("occluders", ()):
            cv2.fillPoly(mask, [np.asarray(polygon, dtype=np.int32)], 0)
        owners = cv2.resize(view.depth.owners.astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST)
        face_labels = {idx: label for (bid, idx), label in view.depth.surfaces.items() if bid == building_id}
        donors = []
        for patch in survey.get("donor_patches", ()):
            other = next((candidate for candidate in views if candidate.id == patch["camera_id"]), None)
            if other is None or sha256(Path(cameras[other.id].image_path).read_bytes()).hexdigest() != patch["sha256"]:
                continue
            src = np.asarray(patch["reference"], dtype=np.float32)
            dst = np.asarray(patch["donor"], dtype=np.float32)
            transform = cv2.getPerspectiveTransform(src, dst)
            region = np.zeros((h, w), dtype=np.uint8)
            cv2.fillConvexPoly(region, np.rint(src).astype(np.int32), 1)
            donors.append(_Donor(other, region, transform))
        sections = {}
        for spec in survey.get("relief_sections", ()):
            section = FacadeReliefSection.model_validate(spec)
            if section.u1 > section.u0 and section.v1 > section.v0:
                sections.setdefault(spec["facade_index"], []).append((section, spec.get("image_anchors", {})))
        pitch = {int(face): float(meters) for face, meters in survey.get("story_pitch_m", {}).items()}
        return FacadeReference(view, survey["elements"], mask, owners, face_labels, donors, sections, pitch)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        logging.getLogger(__name__).warning("Could not read facade reference %s: %s", path, exc)
        return None


def _intersect_wall(pixels, facade, height, params, offset):
    """Unproject original capture pixels to normalized coordinates on a parallel wall."""
    origin = np.array([params["x"], params["y"], params["z"]])
    normal = np.array([facade.normal[0], 0, facade.normal[1]])
    start = np.array([facade.p0[0], 0, facade.p0[1]])
    tangent = (np.array([facade.p1[0], 0, facade.p1[1]]) - start) / facade.length
    forward, right, up = camera_basis(params["yaw"], params["pitch"], params["roll"])
    focal = focal_length_px(params["width"], params["fov"])
    x, y = (np.asarray(pixels, dtype=np.float64) - np.array([params["width"], params["height"]]) * .5).T
    ray = forward + x[:, None] / focal * right - y[:, None] / focal * up
    facing = ray @ normal
    if np.any(np.abs(facing) < 1e-6):
        return None
    distance = ((start - origin) @ normal + offset) / facing
    if np.any(distance <= 0.3):
        return None
    hit = origin + distance[:, None] * ray - start
    return np.column_stack((hit @ tangent / facade.length, hit[:, 1] / height))


def _polygons(geometry):
    if geometry.is_empty:
        return []
    if geometry.geom_type == "Polygon":
        return [geometry]
    return [polygon for item in getattr(geometry, "geoms", ()) for polygon in _polygons(item)]


def align_reference_sections(facade, height, reference):
    """Keep the measured depth and anchor section breaks to reviewed image edges."""
    aligned = []
    for section, anchors in reference.sections.get(facade.index, ()):
        limits = {}
        for key, coordinates in anchors.items():
            points = _intersect_wall(coordinates, facade, height, reference.view.params, section.offset_m)
            if points is None:
                continue
            start = getattr(section, key)
            value = np.median(points[:, 0 if key.startswith("u") else 1])
            limit = .06 if key.startswith("u") else .035
            limits[key] = round(float(np.clip(value, max(0, start-limit), min(1, start+limit))), 5)
        fitted = section.model_copy(update=limits)
        if fitted.u0 < fitted.u1 and fitted.v0 < fitted.v1:
            aligned.append(fitted)
    return aligned


def fit_reference_elements(building, reference):
    """Fit each reviewed outline and keep its identity across facade boundaries."""
    view = reference.view
    facades = {face.index: face for face in building.facades}
    placements = []
    for label in reference.labels:
        category, family, depth = _TYPES[label["kind"]]
        polygon = np.asarray(label["points"], dtype=np.int32)
        x, y, w, h = cv2.boundingRect(polygon)
        if x < 0 or y < 0 or x + w > view.rgb.shape[1] or y + h > view.rgb.shape[0]:
            continue
        area = np.s_[y:y+h, x:x+w]
        filled = np.zeros((h, w), dtype=np.uint8)
        cv2.fillPoly(filled, [polygon - [x, y]], 1)
        occupied = filled.astype(bool)
        owners = reference.ownership[area]
        candidates = [
            (facades[idx], (owners == value) & occupied)
            for idx, value in reference.face_labels.items()
            if idx in facades
        ]
        candidates = [(face, pixels) for face, pixels in candidates if pixels.sum() >= max(4, occupied.sum() * .025)]
        for facade, pixels in candidates:
            if len(candidates) == 1:
                outlines = [polygon]
            else:
                # The ownership raster clips labels at corners where two planes overlap.
                contours, _ = cv2.findContours(pixels.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                outlines = [
                    cv2.approxPolyDP(contour, .35, True).reshape(-1, 2) + [x, y]
                    for contour in contours if cv2.contourArea(contour) >= 5
                ]
            color_support = pixels & reference.mask[area].astype(bool)
            rgb = view.rgb[area][color_support if color_support.any() else pixels]
            trim_color = None
            if label["kind"] in ("window", "storefront"):
                core = cv2.erode(filled, np.ones((5, 5), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0) > 0
                rim = color_support & ~core
                if (color_support & core).sum() >= 12 and rim.sum() >= 12:
                    rgb = view.rgb[area][color_support & core]
                    edge = view.rgb[area][rim]
                    lightness = edge @ np.array([.2126, .7152, .0722])
                    trim_color = np.rint(np.median(edge[lightness >= np.percentile(lightness, 63)], axis=0)).astype(int).tolist()
            if label["kind"] == "band":
                luminance = rgb @ np.array([.2126, .7152, .0722])
                rgb = rgb[luminance >= np.percentile(luminance, 68)]
            color = np.median(rgb, axis=0).round().astype(int).tolist()
            for outline in outlines:
                if len(outline) < 3:
                    continue
                base_uv = _intersect_wall(outline, facade, building.height, view.params, 0)
                if base_uv is None:
                    continue
                (umin, vmin), (umax, vmax) = base_uv.min(axis=0), base_uv.max(axis=0)
                u, v = base_uv.mean(axis=0)
                section = next((s for s in reversed(facade.relief_sections)
                                if s.u0 <= u <= s.u1 and s.v0 <= v <= s.v1), None)
                surface = section.offset_m if section else max((
                    part.offset_m for part in facade.pieces
                    if part.u1 >= umin and part.u0 <= umax and part.v1 >= vmin and part.v0 <= vmax
                ), default=0.0)
                offset = surface + label.get("mount_depth_m", 0)
                front_uv = _intersect_wall(outline, facade, building.height, view.params, offset + depth + 0.008)
                if front_uv is None:
                    continue
                # Mounted equipment can extend past a corner even though its bracket is on the wall.
                margin = .45 if label["kind"] == "ac" else .10
                overhang = min(margin / facade.length, .05)
                geometry = Polygon(front_uv).buffer(0).intersection(box(-overhang, 0, 1 + overhang, 1))
                for poly in _polygons(geometry):
                    if poly.area * facade.length * building.height < .002:
                        continue
                    u0, v0, u1, v1 = poly.bounds
                    u = (u0 + u1) / 2
                    xz = np.asarray(facade.p0) + u * (np.asarray(facade.p1) - facade.p0)
                    if np.linalg.norm(xz - [view.params["x"], view.params["z"]]) > view.max_distance:
                        continue
                    placements.append(FacadeElementPlacement(
                        id=f"{building.id}-ref-{label['id']}-{facade.index}-{len(placements)}",
                        model_id=f"survey-{label['kind']}", category=category, family=family,
                        u=u, v=(v0 + v1) / 2, facade_index=facade.index,
                        width=(u1 - u0) * facade.length, height=(v1 - v0) * building.height,
                        depth=depth, surface_offset_m=offset, color_rgb=color, fit_confidence=1.0,
                        source_camera_ids=[view.id], source_observation_id=label["id"], trim_color_rgb=trim_color,
                        outline_uv=[list(point) for point in list(poly.exterior.coords)[:-1]],
                    ))
    return placements


def sample_reference_wall(facade, height, reference, wall_points, shape):
    """Collect masked color measurements for estimating solid wall materials."""
    owner = reference.face_labels.get(facade.index)
    if owner is None:
        return None
    rows, cols = shape
    points = wall_points(facade, height, (rows, cols))
    for piece in facade.pieces:
        if piece.offset_m:
            x0, x1 = round(piece.u0 * cols), round(piece.u1 * cols)
            y0, y1 = round((1 - piece.v1) * rows), round((1 - piece.v0) * rows)
            points[y0:y1, x0:x1, ::2] += np.asarray(facade.normal) * piece.offset_m
    view = reference.view
    pixels, depth = project_points(points.reshape(-1, 3), view.params)
    x, y = pixels.T.astype(np.float32).reshape(2, rows, cols)
    owned = cv2.remap(reference.ownership, x, y, cv2.INTER_NEAREST) == owner
    owned &= depth.reshape(rows, cols) > .3
    owned &= np.hypot(points[..., 0] - view.params["x"], points[..., 2] - view.params["z"]) <= view.max_distance
    valid = (cv2.remap(reference.mask, x, y, cv2.INTER_NEAREST) > 0) & owned
    evidence = valid.astype(np.uint8)
    colors = cv2.remap(view.rgb, x, y, cv2.INTER_LINEAR).astype(np.float32)
    for donor in reference.donors:
        inside = (cv2.remap(donor.region, x, y, cv2.INTER_NEAREST) > 0) & owned
        if not (inside & (evidence == 0)).any():
            continue
        other_xy = cv2.perspectiveTransform(np.dstack((x, y)).reshape(1, -1, 2), donor.homography)
        dx, dy = other_xy.reshape(rows, cols, 2).transpose(2, 0, 1).copy()
        clear = inside & (cv2.remap(donor.view.support, dx, dy, cv2.INTER_LINEAR) >= 3)
        clear &= np.hypot(points[..., 0] - donor.view.params["x"], points[..., 2] - donor.view.params["z"]) <= donor.view.max_distance
        pixels = cv2.remap(donor.view.rgb, dx, dy, cv2.INTER_LINEAR).astype(np.float32)
        overlap = clear & valid
        if overlap.sum() >= 48:
            shift = np.clip(np.median(colors[overlap] - pixels[overlap], axis=0), -32, 32)
            pixels += shift
        added = clear & (evidence == 0)
        colors[added] = np.clip(pixels[added], 0, 255)
        evidence[added] = 2
    if not evidence.any():
        return None
    elements = np.zeros(view.rgb.shape[:2], dtype=np.uint8)
    for label in reference.labels:
        cv2.fillPoly(elements, [np.asarray(label["points"], dtype=np.int32)], 1)
    elements = cv2.dilate(elements, np.ones((5, 5), dtype=np.uint8))
    wall_mask = (evidence > 0) & (cv2.remap(elements, x, y, cv2.INTER_NEAREST) == 0)
    return colors, evidence, wall_mask


def reviewed_symmetry_axes(elements, face, story_pitch):
    """Find reflection axes supported by paired windows on two distinct storeys."""
    windows = sorted((e for e in elements if e.facade_index == face and e.source_observation_id
                      and e.category == "Window"), key=lambda e: e.u)
    centers = []
    for i, left in enumerate(windows):
        for right in windows[i+1:]:
            if not (.07 <= right.u-left.u <= .44 and abs(left.v-right.v) <= story_pitch * .35):
                continue
            if not (.73 <= left.width/right.width <= 1.37 and .73 <= left.height/right.height <= 1.37):
                continue
            centers.append(((left.u+right.u)/2, (left.v+right.v)/2))
    confirmed = []
    for x, _ in centers:
        nearby = [(u, v) for u, v in centers if abs(u-x) <= .028]
        if max(v for _, v in nearby)-min(v for _, v in nearby) < story_pitch * .78:
            continue
        axis = float(np.median([u for u, _ in nearby]))
        if all(abs(axis-a) > .05 for a in confirmed):
            confirmed.append(axis)
    return confirmed


def fit_wall_panel_colors(facade, colors, wall_mask, elements, height, pitch_m):
    """Fit one solid material color per panel and continue it across occlusions."""
    rows, cols = wall_mask.shape
    pitch = pitch_m / height if pitch_m else .14
    panels = facade.pieces
    centers = np.asarray([[(p.u0+p.u1)/2, (p.v0+p.v1)/2] for p in panels])
    offsets = np.asarray([p.offset_m for p in panels])
    measured = {}
    for i, p in enumerate(panels):
        area = np.s_[round((1-p.v1)*rows):round((1-p.v0)*rows), round(p.u0*cols):round(p.u1*cols)]
        valid = wall_mask[area]
        if valid.sum() < max(10, valid.size*.20):
            continue
        rgb = colors[area][valid]
        median = np.median(rgb, axis=0)
        measured[i] = median
        p.color_rgb = np.rint(median).astype(int).tolist()
        p.coverage = round(float(valid.mean()), 4)
    inferred = 0
    if measured:
        donors = np.asarray(list(measured))
        donor_colors = np.stack(list(measured.values()))
        positions = centers[donors]
        axes = reviewed_symmetry_axes(elements, facade.index, pitch)
        for i, p in enumerate(panels):
            if i in measured:
                continue
            u, v = centers[i]
            lateral = np.abs(positions[:, 0] - u)
            for axis in axes:
                mirrored = 2*axis - u
                if 0 <= mirrored <= 1 and abs(u-axis) < .24:
                    lateral = np.minimum(lateral, np.abs(positions[:, 0]-mirrored)+.04)
            height_delta = np.abs(positions[:, 1]-v)
            same_zone = (positions[:, 1] < pitch*1.12) == (v < pitch*1.12)
            same_plane = np.isclose(offsets[donors], offsets[i], atol=.05)
            plausible = (lateral < .45) & (height_delta < pitch*3.1)
            distance = 5*lateral + height_delta + (~same_zone)*1.3 + (~same_plane)*.8
            if not plausible.any():
                continue
            close = np.argsort(np.where(plausible, distance, np.inf))[:3]
            close = close[plausible[close]]
            weights = 1 / (.14 + distance[close])**2
            color = np.average(donor_colors[close], axis=0, weights=weights)
            result = .86 * color + .14 * np.asarray(p.color_rgb)
            p.color_rgb = np.rint(result).astype(int).tolist()
            p.coverage = 0
            inferred += 1
    return {"observed_panels": len(measured), "inferred_panels": inferred,
            "fallback_panels": len(panels)-len(measured)-inferred}


def _column_pitch(seed, seeds, length, height, nominal):
    """Prefer a measured cadence only with at least two agreeing storey gaps."""
    column = [e.v for e in seeds if e.category == seed.category
              and e.surface_offset_m == seed.surface_offset_m
              and abs(e.u-seed.u)*length <= min(.22, seed.width*.25)
              and .7 <= e.width/seed.width <= 1.4]
    gaps = np.diff(sorted(column))
    gaps = gaps[(gaps >= .78*nominal) & (gaps <= 1.22*nominal)]
    if len(gaps) >= 2:
        median = float(np.median(gaps))
        if (abs(gaps-median)*height <= .16).sum() > len(gaps)/2:
            return median
    return nominal


def repeat_reference_openings(elements, facade, height, evidence, pitch_m):
    """Continue confirmed columns with whole openings where every image is occluded."""
    if not pitch_m:
        return []
    pitch = pitch_m / height
    floor_min = 1.15 * pitch
    if not .04 <= pitch <= .35:
        return []
    types = {"Window", "Balcony", "Painted concrete floor band"}
    seeds = [e for e in elements if e.facade_index == facade.index and e.source_observation_id
             and e.category in types and e.v >= floor_min]
    rows, cols = evidence.shape
    additions = []
    for seed in sorted(seeds, key=lambda e: -e.v):
        pitch = _column_pitch(seed, seeds, facade.length, height, pitch_m / height)
        half_u = seed.width / (2 * facade.length)
        half_v = seed.height / (2 * height)
        peers = [
            e for e in seeds
            if e.category == seed.category and e.source_observation_id != seed.source_observation_id
            and e.surface_offset_m == seed.surface_offset_m
            and abs(e.u - seed.u) < max(.017, half_u * .65)
            and .55 <= e.width / seed.width <= 1.6
            and .65 * pitch <= abs(e.v - seed.v) <= 1.35 * pitch
        ]
        if not peers:
            continue
        for step in (1, -1, 2, -2, 3, -3, 4, -4):
            v = seed.v + step * pitch
            if v - half_v < floor_min or v + half_v >= 1:
                continue
            if any(e.category == seed.category and abs(e.u - seed.u) <= half_u
                   and abs(e.v - v) < .42 * pitch for e in [*seeds, *additions]):
                continue
            x0, x1 = max(0, round((seed.u-half_u)*cols)), min(cols, round((seed.u+half_u)*cols))
            y0, y1 = max(0, round((1-v-half_v)*rows)), min(rows, round((1-v+half_v)*rows))
            sample = evidence[y0:y1, x0:x1]
            if sample.size < 8 or ((sample == 1) | (sample == 2)).mean() > .27:
                continue
            piece = next((p for p in facade.pieces if p.u0 <= seed.u <= p.u1 and p.v0 <= v <= p.v1), None)
            original = next((p for p in facade.pieces if p.u0 <= seed.u <= p.u1 and p.v0 <= seed.v <= p.v1), None)
            if not piece or not original or abs(piece.offset_m - original.offset_m) > .05:
                continue
            peer = peers[abs(step) % len(peers)]
            change = 4 if step % 2 else -4
            donor_color = .67*np.asarray(seed.color_rgb) + .33*np.asarray(peer.color_rgb) + change
            additions.append(seed.model_copy(update={
                "id": f"{seed.id}-repeat-{step}",
                "source": "inferred", "source_observation_id": None, "v": v, "fit_confidence": .34,
                "outline_uv": [[u, y + step * pitch] for u, y in seed.outline_uv],
                "color_rgb": np.rint(donor_color).clip(0, 255).astype(int).tolist(),
            }))
    return additions
