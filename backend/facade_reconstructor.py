"""Fit solid-color floors and rectangular architectural details from masked views."""

from __future__ import annotations

from dataclasses import dataclass
import math

import cv2
import numpy as np

from .geometry import effective_camera_params, project_points
from .facade_visibility import (
    SceneVisibility, not_occluded_by_other_building, scene_depth, surface_at_pixels, visible_at_depth, wall_distance,
)
from .facade_registration import harmonize_samples, tune_camera_weights
from .facade_reference import (
    align_reference_sections, fit_reference_elements, fit_wall_panel_colors, load_reference,
    repeat_reference_openings, sample_reference_wall,
)
from .facade_relief import OFFSETS, apply_relief_sections, choose_planes, fit_relief, fitted_outline, outline_from_profiles, render_from_camera
from .models import FacadeElementPlacement, FacadeFitQuality, FacadePiece
from .facade_appearance import _closest_model
from .facade_completion import complete_facades, complete_wall, eligible_for_completion
from .facade_metrics import masked_ssim
from .facade_layout import align_details, align_observations, detect_levels
from .facade_stacks import fit_stacks
from .facade_towers import finish_tower_faces
from .facade_layouts import fit_layout, extend_layouts
from .facade_periodic import fit_repetition
from .facade_symmetric import fit_unclassified
from .facade_mass import EXTRA, SCALE, fit_wings
from .facade_end import fit_end, join_stepped_ends, reconcile_wing_corner
from .facade_compact import fit_compact
from .facade_tower_types import fit_tower_types
from .facade_blocks import fit_specialized_blocks
from . import facade_estate
from .facade_finishes import match_edges
from .facade_frontage import frontage
from .facade_equipment import add_equipment
from .facade_roof import reconstruct_roof_details
from .segmentation import load_verified_mask


@dataclass
class _View:
    id: str
    params: dict
    rgb: np.ndarray
    support: np.ndarray
    depth: np.ndarray | SceneVisibility | None = None
    location: tuple[float, float] | None = None
    max_distance: float = 100.0
    building_id: str | None = None


def _load_views(building, cameras, scene, depth_cache, max_distance):
    views = []
    for camera_id in building.observing_camera_ids:
        cam = cameras.get(camera_id)
        if cam is None:
            continue
        params = effective_camera_params(cam)
        if not any(wall_distance(facade, params["x"], params["z"]) <= max_distance for facade in building.facades):
            continue
        mask = load_verified_mask(cam)
        image = cv2.imread(cam.image_path, cv2.IMREAD_COLOR) if mask is not None else None
        if image is None or mask.shape != image.shape[:2]:
            continue
        height, width = mask.shape
        params.update(width=width, height=height)
        support = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 3)
        if scene is not None and camera_id not in depth_cache:
            depth_cache[camera_id] = scene_depth(cam, params, scene, ownership=True)
        views.append(_View(camera_id, params, cv2.cvtColor(image, cv2.COLOR_BGR2RGB), support,
                           depth_cache.get(camera_id), (cam.x, cam.z), max_distance, building.id))
    return views


def _front_views(facade, views):
    mx = (facade.p0[0] + facade.p1[0]) / 2
    mz = (facade.p0[1] + facade.p1[1]) / 2
    selected = []
    for view in views:
        dx, dz = view.params["x"] - mx, view.params["z"] - mz
        distance = math.hypot(dx, dz)
        incidence = (dx * facade.normal[0] + dz * facade.normal[1]) / max(distance, 0.5)
        if incidence > 0.16 and wall_distance(facade, view.params["x"], view.params["z"]) <= view.max_distance:
            selected.append((view, incidence))
    return selected


def _wall_points(facade, height, shape, offset=0.0):
    rows, cols = shape
    u, v = np.meshgrid((np.arange(cols) + 0.5) / cols, 1 - (np.arange(rows) + 0.5) / rows)
    x = facade.p0[0] + u * (facade.p1[0] - facade.p0[0]) + offset * facade.normal[0]
    z = facade.p0[1] + u * (facade.p1[1] - facade.p0[1]) + offset * facade.normal[1]
    return np.stack((x, v * height, z), axis=-1)


def _sample(points, view, incidence, tolerance=0.65, facade_index=None):
    shape = points.shape[:2]
    uv, depth = project_points(points.reshape(-1, 3), view.params)
    x, y = uv.T.astype(np.float32).reshape(2, *shape)
    depth = depth.reshape(shape)
    inside = ((depth > 0.5) & (x >= 1) & (y >= 1)
              & (x < view.params["width"] - 2) & (y < view.params["height"] - 2))
    inside &= np.hypot(points[..., 0] - view.params["x"], points[..., 2] - view.params["z"]) <= view.max_distance
    support = cv2.remap(view.support, x, y, cv2.INTER_LINEAR)
    rgb = cv2.remap(view.rgb, x, y, cv2.INTER_LINEAR)
    observed = inside & (support >= 1.5) & visible_at_depth(
        depth, x, y, view.depth, view.params["width"], view.params["height"], tolerance,
    )
    face = (view.building_id, facade_index) if view.building_id is not None else None
    observed &= surface_at_pixels(view.depth, face, x, y, view.params["width"], view.params["height"])
    # The Jacobian counts actual source-image pixels covered by each projected texel.
    x_row, x_col = np.gradient(x)
    y_row, y_col = np.gradient(y)
    pixel_area = np.abs(x_col * y_row - x_row * y_col)
    pixel_area = np.clip(pixel_area, 0, 0.02 * view.params["width"] * view.params["height"])
    pixel_area = np.where(inside & np.isfinite(pixel_area), pixel_area, 0)
    projected_area = float(pixel_area.sum())
    pixel_area = np.where(observed, pixel_area, 0)
    visible_area = min(float(pixel_area.sum()), view.params["width"] * view.params["height"])
    min_visible = 24 if visible_area >= 0.15 * max(projected_area, 1.0) else 64
    if visible_area < max(min_visible, 0.025 * projected_area):
        return rgb, np.zeros(shape, dtype=np.float32)
    # When upsampling a distant facade (few source pixels per rectified texel), use bicubic
    # interpolation so window/balcony edges stay sharper than bilinear tent filtering.
    obs_areas = pixel_area[observed]
    if obs_areas.size and float(np.median(obs_areas)) < 0.45:
        rgb = np.clip(cv2.remap(view.rgb, x, y, cv2.INTER_CUBIC), 0, 255).astype(np.uint8)
    # Larger projected detail and more total visible pixels strengthen this camera's evidence.
    weight = np.sqrt(pixel_area) * np.minimum(1, support / 10) * incidence**2 / np.maximum(2, depth)
    weight *= math.sqrt(visible_area)
    return rgb, np.nan_to_num(weight, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)

@dataclass
class _Detail:
    x: int | float  # integer raster samples until the final layout pass
    y: int | float
    width: int
    height: int
    rgb: np.ndarray
    support: float


@dataclass
class _Floor:
    top: int
    bottom: int
    rgb: np.ndarray
    coverage: float
    details: list[_Detail]


def _color(rgb, weight, fallback):
    total = weight.sum()
    if total < 1e-6:
        return np.asarray(fallback, dtype=np.float32)
    return (rgb * weight[..., None]).sum(axis=(0, 1)) / total


def _consensus(colors, weights):
    weights = weights / max(float(weights.max()), 1e-8)
    total = weights.sum(axis=0)
    mean = np.einsum("vhwi,vhw->hwi", colors, weights) / np.maximum(total[..., None], 1e-8)
    active = weights > 0
    multiple = active.sum(axis=0) >= 3
    if multiple.any():
        patch = colors[:, multiple]
        reliability = weights[:, multiple]
        order = np.argsort(patch, axis=0)
        ordered = np.take_along_axis(patch, order, axis=0)
        ordered_weights = np.take_along_axis(reliability[..., None], order, axis=0)
        midpoint = reliability.sum(axis=0)[None, :, None] * 0.5
        indices = (ordered_weights.cumsum(axis=0) >= midpoint).argmax(axis=0, keepdims=True)
        median = np.take_along_axis(ordered, indices, axis=0)[0].astype(np.float32)
        error = np.linalg.norm(patch - median, axis=-1)
        robust = reliability * np.minimum(1, 45 / np.maximum(error, 1))
        mean[multiple] = (patch * robust[..., None]).sum(axis=0) / robust.sum(axis=0)[:, None]
    comparable = active & (weights >= 0.12 * weights.max(axis=0, keepdims=True))
    return mean, np.minimum(total, 1.0), comparable.sum(axis=0)


def _floor_bounds(rgb, weight, floors):
    """Fit floor breaks near the expected levels using the observed RGB squared error."""
    rows = len(rgb)
    sums = np.vstack((np.zeros((1, 3)), np.cumsum((rgb * weight[..., None]).sum(axis=1), axis=0)))
    counts = np.r_[0, np.cumsum(weight.sum(axis=1))]
    nominal = rows / floors
    tolerance = max(1, int(nominal * 0.28))
    states = {0: (0.0, [0])}
    for floor in range(1, floors + 1):
        center = round(floor * nominal)
        ends = [rows] if floor == floors else range(center - tolerance, center + tolerance + 1)
        next_states = {}
        for end in ends:
            options = []
            for start, (cost, path) in states.items():
                # Two nearby paint transitions can otherwise create a half
                # storey. Allow a taller shop/lobby at the base of the wall.
                span = end - start
                if span < math.floor(.80 * nominal) or span > math.ceil(
                        (1.35 if floor == floors else 1.22) * nominal):
                    continue
                pixels = counts[end] - counts[start]
                rgb_sum = sums[end] - sums[start]
                gain = np.dot(rgb_sum, rgb_sum) / max(pixels, 1e-6)
                drift = rgb.shape[1] * (6 * (end - center)**2 + 12 * (span - nominal)**2)
                options.append((cost - gain + drift, [*path, end]))
            if options:
                next_states[end] = min(options)
        states = next_states
    return states[rows][1]


def _sums(integral, width, height):
    return integral[height:, width:] - integral[:-height, width:] - integral[height:, :-width] + integral[:-height, :-width]


def _contrast_scale(rgb: np.ndarray, mask: np.ndarray) -> float:
    """Adapt contrast thresholds smoothly for distant hazy views without loosening blank walls."""
    if int(np.count_nonzero(mask)) < 24:
        return 1.0
    lum = rgb[mask].mean(axis=-1)
    lo, hi = np.percentile(lum, [8, 92])
    span = float(hi - lo)
    if span < 28.0 or span >= 85.0:
        return 1.0
    return float(np.clip(span / 85.0, 0.65, 1.0))


def _details(rgb, weight, support, wall_color, wall_width, floor_height):
    """Greedily fit non-overlapping rectangles across small & large scales by RGB error reduction."""
    rows, cols = weight.shape
    widths = sorted({round(cols * meters / max(wall_width, 0.25)) for meters in (0.45, 0.7, 1.05, 1.45, 2.0, 2.7, 3.6, 4.8, 6.4)})
    heights = sorted({round(rows * meters / floor_height) for meters in (0.45, 0.75, 1.1, 1.45, 1.85, 2.35, 2.85)})
    obs_mask = weight > 0.18
    c_scale = _contrast_scale(rgb, obs_mask)
    multi_thr = (17.0 * c_scale) ** 2
    single_thr = (29.0 * c_scale) ** 2
    observed = cv2.integral(obs_mask.astype(np.float32))
    evidence = cv2.integral(support.astype(np.float32))
    weights = cv2.integral(weight)
    delta = cv2.integral((rgb - wall_color) * weight[..., None])
    occupied = np.zeros_like(weight, dtype=np.uint8)
    candidates = []
    for height in heights:
        if not 2 <= height <= rows * 0.92:
            continue
        for width in widths:
            if not 2 <= width <= cols * 0.88:
                continue
            area = width * height
            if area < 6:
                continue
            w = _sums(weights, width, height)
            count = _sums(observed, width, height)
            views = _sums(evidence, width, height) / np.maximum(count, 1)
            change = _sums(delta, width, height) / np.maximum(w[..., None], 1e-6)
            strength = np.mean(change**2, axis=-1)
            # Scale complexity penalty fairly for both small openings and large bays/loggias.
            penalty = min(1800.0, 520.0 + 38.0 * area) * (c_scale ** 2)
            gain = w * (strength - np.where(views >= 1.5, multi_thr, single_thr)) - penalty
            gain[(count < 0.60 * area) | (w < 0.37 * area)] = -np.inf
            candidates.append((width, height, gain, change, count))

    accepted = []
    for _ in range(max(1, min(32, int(wall_width / 0.8)))):
        filled = cv2.integral(occupied)
        best = 0.0
        choice = None
        for width, height, gain, change, count in candidates:
            available = np.where(_sums(filled, width, height) == 0, gain, -np.inf)
            y, x = np.unravel_index(available.argmax(), available.shape)
            if available[y, x] > best:
                best = available[y, x]
                choice = _Detail(x, y, width, height, np.clip(wall_color + change[y, x], 0, 255), count[y, x] / (width * height))
        if choice is None:
            break
        accepted.append(choice)
        occupied[max(0, choice.y - 1):choice.y + choice.height + 1,
                 max(0, choice.x - 1):choice.x + choice.width + 1] = 1
    return accepted


def _fit_floors(rgb, weight, support, levels, width, height, fallback):
    floors = []
    bounds = _floor_bounds(rgb, weight, levels)
    for top, bottom in zip(bounds, bounds[1:]):
        area = slice(top, bottom)
        local_weight = weight[area]
        color = _color(rgb[area], local_weight, fallback)
        coverage = float((local_weight > 0.18).mean())
        detail = _details(rgb[area], local_weight, support[area], color, width, height * (bottom - top) / len(rgb))
        floors.append(_Floor(top, bottom, color, coverage, detail))

    # Refine the base color with the detail rectangles excluded. This prevents
    # large dark openings from pulling the wall paint toward their color.
    for floor in floors:
        area = slice(floor.top, floor.bottom)
        w = weight[area].copy()
        for rect in floor.details:
            w[rect.y:rect.y + rect.height, rect.x:rect.x + rect.width] = 0
        if w.sum() >= 0.12 * weight[area].sum():
            floor.rgb = _color(rgb[area], w, floor.rgb)
    return floors


def _paint(floors, source_shape, output_shape):
    rows, cols = source_shape
    height, width = output_shape
    rendered = np.zeros((height, width, 3), dtype=np.uint8)
    for floor in floors:
        y0, y1 = round(floor.top * height / rows), round(floor.bottom * height / rows)
        rendered[y0:y1] = floor.rgb.round()
        for rect in floor.details:
            left, right = round(rect.x * width / cols), round((rect.x + rect.width) * width / cols)
            top = round((floor.top + rect.y) * height / rows)
            bottom = round((floor.top + rect.y + rect.height) * height / rows)
            rendered[top:bottom, left:right] = rect.rgb.round()
    return rendered


def _contrast_support(colors, weights, region, context, single_view):
    """Keep contrast that can be predicted from another training camera."""
    if len(colors) == 1:
        return single_view
    num, den, pixels = 0.0, 0.0, 0
    region_area = int(region.sum())
    minimum = max(4, min(15, int(region_area * 0.50))) if region_area < 60 else max(15, int(region_area * 0.24))
    for index, (first, first_weights) in enumerate(zip(colors, weights)):
        for second, second_weights in zip(colors[index + 1:], weights[index + 1:]):
            shared = np.minimum(first_weights, second_weights)
            area = shared * region
            backdrop = shared * context
            common = int(np.count_nonzero(area))
            if common < minimum or np.count_nonzero(backdrop) < 20:
                continue
            first_color, second_color = (_color(rgb, area, [0, 0, 0]) for rgb in (first, second))
            first_base, second_base = (_color(rgb, backdrop, [0, 0, 0]) for rgb in (first, second))
            first_change, second_change = first_color - first_base, second_color - second_base
            first_gain = np.dot(first_change, second_color - first_base)
            second_gain = np.dot(second_change, first_color - second_base)
            reliability = float(area.sum())
            num += reliability * float(min(first_gain, second_gain))
            den += reliability * float((np.dot(first_change, first_change) + np.dot(second_change, second_change)) / 2)
            pixels += reliability
    if pixels == 0:
        return 0.0
    return float(np.clip(num / max(1, den + 110 * pixels), 0, 1))


def _regularize(floors, baseline, colors, weights):
    domain = np.ones(weights.shape[1:], dtype=bool)
    if len(floors) == 1:
        floor_strength = np.ones(1)
    else:
        floor_strength = []
        for floor in floors:
            region = np.zeros_like(domain)
            region[floor.top:floor.bottom] = True
            floor_strength.append(_contrast_support(colors, weights, region, ~region, 0.06))
    for floor, strength in zip(floors, floor_strength):
        unregularized = floor.rgb
        floor.rgb = baseline + strength * (unregularized - baseline)
        floor_colors = colors[:, floor.top:floor.bottom]
        floor_weights = weights[:, floor.top:floor.bottom]
        context = np.ones(floor_weights.shape[1:], dtype=bool)
        for rect in floor.details:
            context[rect.y:rect.y + rect.height, rect.x:rect.x + rect.width] = False
        floor_c_scale = _contrast_scale(
            np.mean(floor_colors, axis=0), np.any(floor_weights > 0, axis=0),
        )
        min_contrast = max(12.0, 18.0 * floor_c_scale)
        verified = []
        for rect in floor.details:
            region = np.zeros_like(context)
            region[rect.y:rect.y + rect.height, rect.x:rect.x + rect.width] = True
            detail_strength = _contrast_support(floor_colors, floor_weights, region, context, 0.16)
            contrast = (rect.rgb - unregularized) * detail_strength
            if np.linalg.norm(contrast) >= min_contrast:
                rect.rgb = np.clip(floor.rgb + contrast, 0, 255)
                verified.append(rect)
        floor.details = verified


def _fused_sample(samples):
    """Build a harmonized union composite across multiple partial views (e.g. gaps between trees)."""
    if len(samples) < 2:
        return None
    best_cov = max(float((s[3] > 0).mean()) for s in samples)
    union_cov = float(np.any([s[3] > 0 for s in samples], axis=0).mean())
    min_gain = 0.08 if best_cov >= 0.40 else 0.04
    if best_cov >= 0.78 or union_cov < best_cov + min_gain:
        return None
    rgbs = np.stack([s[2] for s in samples])
    ws = np.stack([s[3] for s in samples])
    rgbs, ws = harmonize_samples(rgbs, ws)
    total = ws.sum(axis=0)
    fused_rgb = np.zeros_like(samples[0][2], dtype=np.uint8)
    valid = total > 0
    if not np.any(valid):
        return None
    avg = np.einsum("vhwi,vhw->hwi", rgbs.astype(np.float32), ws) / np.maximum(total[..., None], 1e-6)
    fused_rgb[valid] = np.clip(np.rint(avg[valid]), 0, 255).astype(np.uint8)
    total_score = sum(s[0] for s in samples)
    return (total_score, samples[0][1], fused_rgb, total.astype(np.float32))


def _wall_samples(facade, views, height, shape, *, independent=True):
    points = _wall_points(facade, height, shape)
    candidates = []
    for view, angle in _front_views(facade, views):
        rgb, weight = _sample(points, view, angle, facade_index=facade.index)
        if np.count_nonzero(weight) >= 24:
            candidates.append((float(weight.sum()), view, rgb, weight))
    candidates.sort(key=lambda item: (-item[0], item[1].id))
    # Different crops from one panorama compete for skyline coverage, but
    # must never count as independent observations in color fusion.
    if not independent:
        return candidates
    selected = []
    for candidate in candidates:
        view = candidate[1]
        location = view.location or (view.params["x"], view.params["z"])
        if any(math.dist(location, other[1].location or (other[1].params["x"], other[1].params["z"])) < 1.0
               for other in selected):
            continue
        selected.append(candidate)
        if len(selected) == 8:
            break
    return selected


def _extended_walls(face, views, height):
    """Keep normal wall visibility, extending only the skyline search above the prism."""
    shape = round(height * SCALE), round(face.length * SCALE)
    points = _wall_points(face, height * EXTRA, (round(shape[0] * EXTRA), shape[1]))
    for score, view, _, weight in _wall_samples(face, views, height, shape, independent=False)[:12]:
        if (weight > 0).mean() < .065:
            continue
        uv, depth = project_points(points.reshape(-1, 3), view.params)
        x, y = uv.T.astype(np.float32).reshape(2, *points.shape[:2])
        depth_2d = depth.reshape(x.shape)
        image = cv2.remap(view.rgb, x, y, cv2.INTER_LINEAR)
        mask = (cv2.remap(view.support, x, y, cv2.INTER_LINEAR) > 1) & (depth_2d > .5)
        mask &= not_occluded_by_other_building(
            view.depth, view.building_id, depth_2d, x, y, view.params["width"], view.params["height"],
        )
        mask[-shape[0]:] &= weight > 0
        yield score, view, image, mask


def _fit_arrays(samples, levels, width, height, fallback):
    rgb, weights = [np.stack([item[i] for item in samples]) for i in (2, 3)]
    return _fit_pixels(rgb, weights, levels, width, height, fallback)[:3]


def _fit_pixels(rgb, weights, levels, width, height, fallback, cuts=(), infer_levels=False):
    color, weight, support = _consensus(rgb, weights)
    if infer_levels:
        levels = detect_levels(color, weight, height, levels)
    baseline = _color(color, weight, fallback)
    floors = _fit_floors(color, weight, support, levels, width, height, baseline)
    _regularize(floors, baseline, rgb, weights)
    align_details(floors, weight.shape, width, height, cuts)
    return floors, baseline, weight, color


def _evaluate(samples, levels, width, height, shape):
    """Fit on independent camera locations and score both models on identical pixels."""
    if len(samples) < 2:
        return np.zeros(3)
    total = np.zeros(3)
    # Bound the cost while rotating across independent viewpoints.
    for held in range(min(3, len(samples))):
        training = samples[:held] + samples[held + 1:]
        reference, held_weight = samples[held][2:]
        coverage = np.any([item[3] > 0 for item in training], axis=0)
        valid = coverage & (held_weight > 0)
        if valid.sum() < 24:
            continue
        floors, baseline, _ = _fit_arrays(training, levels, width, height, [205, 200, 192])
        fitted = _paint(floors, shape, shape)
        target = reference[valid].astype(np.float32)
        total += [np.sum((baseline - target)**2), np.sum((fitted[valid] - target)**2), valid.sum()]
    return total


def _sample_planes(facade, views, height, shape):
    samples = _wall_samples(facade, views, height, shape)
    if not samples:
        return []
    active = {view.id: incidence for view, incidence in _front_views(facade, views)}
    colors = [np.stack([item[2] for item in samples])]
    weights = [np.stack([item[3] for item in samples])]
    if len(samples) >= 2:
        for offset in OFFSETS[1:]:
            points = _wall_points(facade, height, shape, offset)
            sampled = [_sample(points, view, active[view.id], tolerance=1.35, facade_index=facade.index)
                       for _, view, _, _ in samples]
            rgb, weight = zip(*sampled)
            colors.append(np.stack(rgb))
            weights.append(np.stack(weight))
    return [item[1] for item in samples], np.stack(colors), np.stack(weights)


def _layout(facade, views, colors, weights, deform):
    if deform and len(colors) == len(OFFSETS):
        return fit_relief(facade, views, colors, weights)
    return [0, colors.shape[3]], [0]


def _paint_inferred(texture, placements, facade, height, photo_support=None):
    """Approximate the front projection of inferred openings for image scoring."""
    rendered = texture.copy()
    rows, cols = texture.shape[:2]
    for element in placements:
        if element.outline_uv:
            outline = np.asarray(element.outline_uv)
            pixels = np.rint(np.column_stack((outline[:, 0] * cols, (1 - outline[:, 1]) * rows))).astype(np.int32)
            x, y, w, h = cv2.boundingRect(pixels)
            if 0 <= x and 0 <= y and x + w <= cols and y + h <= rows:
                region = np.s_[y:y+h, x:x+w]
                mask = np.zeros((h, w), dtype=np.uint8)
                cv2.fillPoly(mask, [pixels - [x, y]], 1)
                selected = mask.astype(bool)
                if photo_support is not None:
                    selected &= ~photo_support[region]
                rendered[region][selected] = element.color_rgb
                continue
        x0 = max(0, round((element.u - element.width / facade.length / 2) * cols))
        x1 = min(cols, round((element.u + element.width / facade.length / 2) * cols))
        y0 = max(0, round((1 - element.v - element.height / height / 2) * rows))
        y1 = min(rows, round((1 - element.v + element.height / height / 2) * rows))
        if x1 > x0 and y1 > y0:
            patch = rendered[y0:y1, x0:x1]
            if photo_support is None:
                patch[:] = element.color_rgb
            else:
                patch[~photo_support[y0:y1, x0:x1]] = element.color_rgb
    return rendered


def _completion_candidates(building, facade, floors, mask, consensus, fitted, shape):
    placements = [
        _placement(building, facade, floor, rect, shape)
        for floor in floors if floor.coverage >= 0.08 for rect in floor.details
    ]
    examples = [item for item in placements if item.family in ("window", "projection")]
    if not eligible_for_completion(building, examples):
        return fitted
    fold_face = facade.model_copy(update={"floor_edges_v": [], "pieces": [
        FacadePiece(u0=0, u1=1, v0=1 - floor.bottom / shape[0], v1=1 - floor.top / shape[0],
                    color_rgb=floor.rgb.round().astype(int).tolist())
        for floor in floors
    ]})
    repeated, _ = complete_wall(building, fold_face, mask, consensus, placements, examples, appearance=fitted)
    return _paint_inferred(fitted, repeated, facade, building.height)


def _evaluate_wall(building, facade, evidence, levels, height, shape, deform):
    """Compare completions both on shared wall pixels and newly revealed wall areas."""
    views, colors, weights = evidence
    totals = np.zeros(4)
    structures = np.zeros(3)
    unseen = np.zeros(3)
    for held in range(min(3, len(views))):
        train = np.arange(len(views)) != held
        if not train.any():
            continue
        held_visible = weights[0, held] > 0
        valid = held_visible & np.any(weights[0, train] > 0, axis=0)
        if held_visible.sum() < 24:
            continue
        source_rgb, source_weights = colors[:, train], weights[:, train]
        _, baseline, _, _ = _fit_pixels(
            source_rgb[0], source_weights[0], levels, facade.length, height, [205, 200, 192],
        )
        edges, choices = _layout(facade, [view for i, view in enumerate(views) if i != held],
                                 source_rgb, source_weights, deform)
        rgb, weight = choose_planes(source_rgb, source_weights, edges, choices)
        rgb, weight = harmonize_samples(rgb, weight)
        weight = tune_camera_weights(rgb, weight)
        adapted, _, _, consensus = _fit_pixels(rgb, weight, levels, facade.length, height, baseline,
                                              edges[1:-1], not building.levels)
        fitted = _paint(adapted, shape, shape)
        train_visible = np.any(weight > 0, axis=0)
        expanded = _completion_candidates(building, facade, adapted, train_visible, consensus, fitted, shape)
        fitted = render_from_camera(fitted, facade, height, views[held], edges, choices)
        expanded = render_from_camera(expanded, facade, height, views[held], edges, choices)
        if valid.sum() >= 24:
            reference = colors[0, held][valid].astype(np.float32)
            scores = [np.sum((reference - baseline)**2)]
            scores.extend(np.sum((reference - image[valid])**2) for image in (fitted, expanded))
            totals += [*scores, valid.sum()]
            ssim, count = masked_ssim(colors[0, held], [fitted, expanded], valid)
            structures += [*ssim, count]
        train_visible_from_holdout = render_from_camera(
            train_visible.astype(np.float32), facade, height, views[held], edges, choices,
        )
        revealed = held_visible & ~valid & (train_visible_from_holdout < 0.01)
        ssim, count = masked_ssim(colors[0, held], [fitted, expanded], revealed)
        unseen += [*ssim, count]
    return totals, structures, unseen


def _source_disagreement(rgb, weights):
    """Aggregate the RGB error between distinct source photos at common pixels."""
    valid = weights > 0
    count = valid.sum(axis=0)
    masked = rgb.astype(np.float32) * valid[..., None]
    rgb_sum = masked.sum(axis=0)
    squared_sum = (masked**2).sum(axis=0)
    errors = count[..., None] * squared_sum - rgb_sum**2
    return float(np.maximum(errors, 0).sum()), int((count * (count - 1) // 2).sum())


def _placement(building, facade, floor, rect, shape):
    rows, cols = shape
    width = rect.width * facade.length / cols
    wall_height = max(2.0, building.height)
    height = rect.height * wall_height / rows
    ground = floor.bottom == rows and floor.top + rect.y + rect.height >= rows - 0.45 * rows / wall_height
    if ground and height >= 1.55 and width <= 1.65:
        kind, family, depth = "Door", "door", 0.045
    elif floor.bottom != rows and width >= 2.0 and width / height >= 1.6:
        kind, family, depth = "Balcony candidate", "projection", 0.22
    elif width <= 2.8 and height <= 2.0:
        kind, family, depth = "Window candidate", "window", 0.035
    else:
        kind, family, depth = "Facade detail", "fixture", 0.035
    asset = _closest_model(family, width, height)
    return FacadeElementPlacement(
        id=f"{building.id}-fac{facade.index}-r{floor.top}-{rect.x}-{rect.y}",
        model_id=asset["id"], category=kind, family=family, variant=asset["variant"], shape_code=asset["shape_code"],
        facade_index=facade.index, u=(rect.x + rect.width / 2) / cols,
        v=1 - (floor.top + rect.y + rect.height / 2) / rows, width=width, height=height,
        depth=depth, color_rgb=rect.rgb.round().astype(int).tolist(),
        fit_confidence=round(float(rect.support), 3), source="fitted", rectangular=True,
    )


def _colored_pieces(floors, edges, choices, shape, length, tones, visible):
    rows, cols = shape
    result = []
    for floor in floors:
        for left, right, choice in zip(edges, edges[1:], choices):
            parts = max(1, round(length * (right - left) / (3.4 * cols))) if tones is not None else 1
            cuts = np.rint(np.linspace(left, right, parts + 1)).astype(int)
            for start, end in zip(cuts, cuts[1:]):
                color = floor.rgb
                area = np.s_[floor.top:floor.bottom, start:end]
                support = visible[area]
                if tones is not None and support.any() and support.mean() >= 0.32:
                    sampled = np.median(tones[area][support], axis=0)
                    color = 0.38 * floor.rgb + 0.62 * sampled
                result.append(FacadePiece(
                    u0=start / cols, u1=end / cols, v0=1 - floor.bottom / rows,
                    v1=1 - floor.top / rows, offset_m=OFFSETS[choice],
                    color_rgb=color.round().astype(int).tolist(),
                    coverage=round(float(support.mean()), 4),
                ))
    return result


def _estate_plan(building, cameras, scene, cache, distance):
    if not scene or not facade_estate.eligible(building):
        return
    # The normal ownership buffer stops at the OSM roof. Probe taller
    # prisms separately, keeping all neighboring occluders in the scene.
    trial = [b.model_copy(update={"height": facade_estate.SEARCH_HEIGHT})
             if facade_estate.eligible(b) else b for b in scene]
    def analyze(b):
        key = ("estate", b.id, distance)
        if key not in cache:
            views = _load_views(b, cameras, trial, {}, distance)
            scale = facade_estate.SCALE
            height = facade_estate.SEARCH_HEIGHT
            cache[key] = facade_estate.survey(
                item for f in b.facades if f.length >= 8
                for item in _wall_samples(f, views, height, (height*scale, round(f.length*scale)))[:5]
            )
        return cache[key]
    return facade_estate.neighborhood(building, scene, analyze)


def reconstruct_building_facades(
    building, cameras_by_id, scene=None, depth_cache=None, max_distance=100.0, fitter_version="v1",
):
    """Rebuild the fitted model from camera evidence, keeping manually placed elements."""
    if fitter_version == "v2":
        from .facade_fitter_v2 import reconstruct_building_facades_v2
        return reconstruct_building_facades_v2(
            building, cameras_by_id, scene=scene, depth_cache=depth_cache, max_distance=max_distance,
        )
    result = building.model_copy(deep=True)
    result.v2_shell = []
    result.fitted_axes = {}
    cache = depth_cache if depth_cache is not None else {}
    estate = _estate_plan(result, cameras_by_id, scene, cache, max_distance)
    if estate:
        result.height = result.estimated_height = estate.height
        scene = [result if b.id == result.id else b for b in scene]
    views = _load_views(result, cameras_by_id, scene, {} if estate else cache, max_distance)
    reference = load_reference(result.id, cameras_by_id, views)
    height = max(2.0, float(result.height))
    levels = max(1, min(32, round(result.levels or height / 3.2)))
    totals = np.zeros(4)
    structures = np.zeros(3)
    unseen = np.zeros(3)
    photo_error = 0.0
    photo_pairs = 0
    result.facade_elements = [item for item in result.facade_elements if item.source == "manual"]
    result.facade_fit_quality = None
    result.facade_completion = None
    result.atlas_url = None
    observations = []
    layouts = []
    for facade in result.facades:
        aspect = max(0.25, min(4.0, facade.length / height))
        shape = max(96, levels * 8), max(48, min(240, round(140 * aspect)))
        evidence = _sample_planes(facade, views, height, shape)
        observations.append((facade, shape, aspect))
        layouts.append(_layout(facade, *evidence, deform=True) if evidence else ([0, shape[1]], [0]))
    result.fitted_footprint_local = fitted_outline(result.facades, layouts)
    deform = bool(result.fitted_footprint_local)
    if not deform:
        layouts = [([0, item[1][1]], [0]) for item in observations]

    wall_colors = []
    fitted_floors = []
    visibility = {}
    facade_colors = {}
    facade_appearance = {}
    for (facade, shape, _), (edges, choices) in zip(observations, layouts):
        evidence = _sample_planes(facade, views, height, shape)
        contributors = []
        if evidence:
            cameras, colors, weights = evidence
            rgb, weights = choose_planes(colors, weights, edges, choices)
            rgb, weights = harmonize_samples(rgb, weights)
            weights = tune_camera_weights(rgb, weights)
            visibility[facade.index] = np.any(weights > 0, axis=0)
            contributors = [cam.id for cam, support in zip(cameras, weights) if np.any(support > 0)]
            pitch = reference.story_pitch.get(facade.index) if reference else None
            wall_levels = levels
            if not result.levels and pitch and 2.2 <= pitch <= 4.5:
                wall_levels = max(1, min(32, round(height / pitch)))
            cuts = [x for i, x in enumerate(edges[1:-1]) if choices[i] != choices[i+1]]
            floors, baseline, weight, consensus = _fit_pixels(
                rgb, weights, wall_levels, facade.length, height, [205, 200, 192],
                cuts, not result.levels and not pitch)
            facade_colors[facade.index] = consensus
            wall_colors.append(baseline)
            errors, structure, revealed = _evaluate_wall(result, facade, evidence, levels, height, shape, deform)
            totals += errors
            structures += structure
            unseen += revealed
            error, pairs = _source_disagreement(colors[0], evidence[2][0])
            photo_error += error
            photo_pairs += pairs
            facade_appearance[facade.index] = _paint(floors, shape, shape)
        else:
            floors, baseline, weight = [], None, np.zeros(shape)
            visibility[facade.index] = np.zeros(shape, dtype=bool)
        facade.main_color_rgb = baseline.round().astype(int).tolist() if baseline is not None else None
        facade.coverage = round(float((weight > 0.18).mean()), 4)
        facade.source_camera_ids = contributors
        facade.color_vote_confidence = 0.0
        facade.texture_url = None
        facade.completion_texture_url = None
        facade.evidence_texture_url = None
        facade.return_texture_url = None
        facade.return_texture_grid = []
        facade.reference_fill = {}
        facade.wing_offset_m = 0.
        facade.depth_inliers = 0
        facade.depth_donor_face = None
        facade.joined_corners = False
        facade.roof_spans = []
        facade.cross_roof = []
        facade.cross_roof_camera = None
        facade.cross_roof_corner = None
        facade.relief_sections = align_reference_sections(facade, height, reference) if reference else []
        fitted_floors.append(floors)

    fallback = np.mean(wall_colors, axis=0) if wall_colors else np.array([205, 200, 192])
    for (facade, shape, _), floors, (edges, choices) in zip(observations, fitted_floors, layouts):
        if not floors:
            bounds = [round(i * shape[0] / levels) for i in range(levels + 1)]
            floors = [_Floor(top, bottom, fallback, 0.0, []) for top, bottom in zip(bounds, bounds[1:])]
        for floor in floors:
            if floor.coverage < 0.08:
                nearby = [f for f in floors if f.coverage >= 0.08]
                floor.rgb = min(nearby, key=lambda f: abs(f.top - floor.top)).rgb if nearby else fallback
                floor.details = []
            for rect in floor.details:
                element = _placement(result, facade, floor, rect, shape)
                cuts = [rect.x, *[x for i, x in enumerate(edges[1:-1], start=1)
                                 if rect.x < x < rect.x + rect.width and choices[i - 1] != choices[i]],
                        rect.x + rect.width]
                for part, (left, right) in enumerate(zip(cuts, cuts[1:])):
                    if len(cuts) == 2:
                        result.facade_elements.append(element)
                    else:
                        result.facade_elements.append(element.model_copy(update={
                            "id": f"{element.id}-{part}", "u": (left + right) / (2 * shape[1]),
                            "width": (right - left) * facade.length / shape[1],
                        }))
        facade.floor_edges_v = [1 - f.bottom / shape[0] for f in reversed(floors)] + [1.]
        facade.pieces = _colored_pieces(
            floors, edges, choices, shape, facade.length, facade_colors.get(facade.index),
            visibility[facade.index],
        )
        facade.pieces = apply_relief_sections(facade.pieces, facade.relief_sections)

    if reference:
        profiles = [[(p.u0, p.u1, p.offset_m) for p in facade.pieces if p.v1 == 1] for facade in result.facades]
        roof = outline_from_profiles(result.facades, profiles)
        if roof:
            result.fitted_footprint_local = roof
        surveyed = fit_reference_elements(result, reference)
        if surveyed:
            for face in result.facades:
                align_observations(surveyed, face, height)
            surveyed_faces = {}
            for detail in surveyed:
                surveyed_faces.setdefault(detail.facade_index, []).append(detail)
            lengths = {facade.index: facade.length for facade in result.facades}
            result.facade_elements = [
                item for item in result.facade_elements if item.source != "fitted" or not any(
                    abs(item.u - detail.u) * lengths[item.facade_index] < detail.width / 2
                    and abs(item.v - detail.v) * height < detail.height / 2
                    for detail in surveyed_faces.get(item.facade_index, ())
                )
            ] + surveyed
    stacks = {}
    residential_layouts = []
    equipment_views = {}
    if not reference and not estate and levels >= 2:
        residential_layouts = fit_specialized_blocks(
            result, levels, height,
            lambda f, shape: _wall_samples(f, views, height, shape),
            _fused_sample, stacks, scene,
        )
        if residential_layouts:
            equipment_views.update({
                w.face.index: w.view for w, _ in residential_layouts
                if hasattr(w.view, "params") and w.mask.any()
            })
    if not residential_layouts and levels >= 8 and result.tags.get("building") in {None, "yes"} and not reference:
        candidates = {
            f.index: _wall_samples(f, views, height, (min(800, max(160, round(480*height/f.length))), 480))
            for f in result.facades if f.coverage >= .18 and 6 <= f.length <= 1.5*height
        }
        residential_layouts = fit_unclassified(result, levels, candidates, stacks)
        if not residential_layouts:
            residential_layouts = fit_tower_types(
                result, levels, height,
                lambda f, shape: _wall_samples(f, views, height, shape),
                _fused_sample, stacks, scene,
            )
        equipment_views.update({
            w.face.index: w.view for w, _ in residential_layouts
            if hasattr(w.view, "params") and w.mask.any()
        })
    if not residential_layouts and levels >= 4 and result.tags.get("building") in {"apartments", "residential", "hotel", "dormitory"}:
        if estate and not reference:
            residential_layouts = facade_estate.fit_estate(
                result, estate, lambda f, shape: _wall_samples(f, views, height, shape), stacks,
            )
            equipment_views.update({w.face.index: w.view for w, _ in residential_layouts if w.mask.any()})
        elif not reference and levels >= 6:
            residential_layouts = fit_tower_types(
                result, levels, height,
                lambda f, shape: _wall_samples(f, views, height, shape),
                _fused_sample, stacks, scene,
            )
            if residential_layouts:
                equipment_views.update({
                    w.face.index: w.view for w, _ in residential_layouts
                    if hasattr(w.view, "params") and w.mask.any()
                })
            elif (len(result.facades) == 4
                    and all(12 <= f.length <= 1.35 * height for f in result.facades)
                    and max(f.length for f in result.facades) < 1.3 * min(f.length for f in result.facades)):
                residential_layouts = fit_compact(
                    result, levels,
                    lambda f: _wall_samples(f, views, height, (min(800, round(480 * height / f.length)), 480)),
                    stacks,
                )
                equipment_views.update({w.face.index: w.view for w, _ in residential_layouts})
        max_f_len = max((f.length for f in result.facades), default=0.0)
        min_f_len = min((f.length for f in result.facades if f.length >= 6.0), default=max_f_len)
        is_compact_tower = (len(result.facades) == 4 and levels >= 8 and max_f_len <= 1.38 * max(min_f_len, 1.0))
        for face in result.facades:
            if face.index in stacks:
                continue
            if (reference and face.index in reference.face_labels) or face.coverage < .18 or face.length < 6:
                continue
            if (not reference and not is_compact_tower and levels >= 4 and height >= 12.0
                    and face.coverage >= .22 and max(24, height * .88) <= face.length <= 160):
                wings = fit_wings(result, face, levels, _extended_walls(face, views, height), stacks)
                if wings:
                    wall = wings[0]
                    points = _wall_points(face, height*EXTRA, (wall.h,wall.w))
                    match_edges(wall, _front_views(face, views), points[:round(.5*wall.h)])
                    residential_layouts.append(wings)
                    equipment_views[face.index] = wings[0].view
                    continue
            shape = (min(640, max(96, round(240*height/face.length))), 240)
            samples = _wall_samples(face, views, height, shape)
            fused = _fused_sample(samples)
            stack_samples = [fused, *samples] if fused is not None else samples
            pattern = fit_stacks(result, face, stack_samples, visibility[face.index])
            if pattern:
                stacks[face.index] = pattern
                sources = [e.source_camera_ids[0] for e in pattern[0] if e.source == "fitted"]
                equipment_views[face.index] = max((item[1] for item in samples), key=lambda v: sources.count(v.id))
            elif samples:
                equipment_views[face.index] = samples[0][1]
            if reference:
                continue
            layout = None
            if levels < 8 or pattern:
                shape = (max(160, min(650, round(480*height/face.length))), 480)
                layout = fit_layout(result, face, levels, _wall_samples(face, views, height, shape), stacks)
            columns = {e.u for e in pattern[0] if e.model_id == "stack-Window"} if pattern else set()
            if not layout and levels >= 6 and len(columns) < 3:
                shape = (min(800, max(160, round(480*height/face.length))), 480)
                rep_samples = _wall_samples(face, views, height, shape)
                rep_fused = _fused_sample(rep_samples)
                if rep_fused is not None:
                    rep_samples = [rep_fused, *rep_samples]
                layout = fit_repetition(result, face, levels, rep_samples, stacks)
            if not layout and face.length > 1.65*height and len(samples) >= 2:
                shape = (max(2, round(600*height/face.length)), 600)
                layout = frontage(result, face, levels, _wall_samples(face, views, height, shape), stacks)
            if layout:
                residential_layouts.append(layout)
                equipment_views[face.index] = layout[0].view
    if stacks:
        depth_samples = {
            f.index: _wall_samples(f, views, height, (min(720, max(96, round(360*height/f.length))), 360))
            for f in result.facades if f.index in stacks
        }
        finish_tower_faces(result, stacks, equipment_views, depth_samples)
        if residential_layouts:
            extend_layouts(result, residential_layouts, stacks)
            # Connect independently-fitted opposite wing roofs (e.g. Asnom 14/118) so the roof
            # bridges continuously across the middle and fit_end can model the short gable ends.
            for front, _ in residential_layouts:
                if not front.face.roof_spans or front.face.depth_donor_face is not None:
                    continue
                if any(f.depth_donor_face == front.face.index and f.roof_spans for f in result.facades):
                    continue
                for rear in result.facades:
                    if (rear.index != front.face.index and rear.roof_spans and rear.depth_donor_face is None
                            and np.dot(front.face.normal, rear.normal) < -0.95
                            and 0.80 <= rear.length / max(front.face.length, 1.0) <= 1.25):
                        rear.depth_donor_face = front.face.index
                        break
            for front, _ in residential_layouts:
                rear = next((f for f in result.facades if f.roof_spans and f.depth_donor_face == front.face.index), None)
                if rear is None:
                    continue
                sides = [(f, _extended_walls(f, views, height)) for f in result.facades
                         if f.coverage >= .18 and 8 <= f.length <= front.face.length*.7
                         and abs(np.dot(f.normal,front.face.normal)) < .1 and not f.roof_spans]
                end = fit_end(result, front, rear, sides, stacks)
                if end:
                    equipment_views[end.face.index] = end.view
        replaced = {
            idx for idx, (items, _, _) in stacks.items()
            if items and (
                items[0].model_id.startswith("grid-")
                or "-grid-" in items[0].id
                or (items[0].model_id.startswith("stack-") and len(items) >= 12)
            )
        }
        result.facade_elements = [e for e in result.facade_elements if e.facade_index not in replaced
                                  or e.source == "manual" or e.mount != "facade"]
        profiles = [sorted((p.u0, p.u1, p.offset_m) for p in f.pieces if p.v1 == 1)
                    for f in result.facades]
        roof = outline_from_profiles(result.facades, profiles)
        if roof:
            result.fitted_footprint_local = roof
    complete_facades(result, visibility, facade_colors, facade_appearance, stacks=stacks)
    # Fixtures can overlap an opening. Detect them after structural replacement
    # and keep them out of the donor set for hidden and mirrored walls.
    for face in result.facades:
        view = equipment_views.get(face.index)
        if view is None or (face.roof_spans and face.depth_donor_face is not None):
            continue
        shape = (min(1800, round(960*height/face.length)), 960)
        if shape[0] < 2:
            continue
        samples = _wall_samples(face, [view], height, shape)
        if samples:
            _, _, image, weights = samples[0]
            add_equipment(result, face, view, image, weights)
    if reference:
        for facade, shape, _ in observations:
            sampled = sample_reference_wall(facade, height, reference, _wall_points, (shape[0]*2, shape[1]*2))
            if sampled is None:
                continue
            samples, evidence, wall_mask = sampled
            pitch_m = reference.story_pitch.get(facade.index)
            facade.reference_fill = fit_wall_panel_colors(facade, samples, wall_mask, result.facade_elements, height, pitch_m)
            repeats = repeat_reference_openings(result.facade_elements, facade, height, evidence, pitch_m)
            rows, cols = evidence.shape
            directly_observed = {
                item.id for item in result.facade_elements if item.source == "inferred"
                and item.facade_index == facade.index
                and evidence[min(rows-1, max(0, int((1-item.v)*rows))), min(cols-1, max(0, int(item.u*cols)))] > 0
            }
            displaced = {
                item.id for item in result.facade_elements if item.source == "inferred"
                and item.facade_index == facade.index and any(
                    abs(item.u-repeat.u) * facade.length < repeat.width * .65
                    and abs(item.v-repeat.v) * height < repeat.height * .65 for repeat in repeats
                )
            }
            suppressed = displaced | directly_observed
            result.facade_elements = [item for item in result.facade_elements if item.id not in suppressed] + repeats
    join_stepped_ends(result)
    reconcile_wing_corner(result)
    reconstruct_roof_details(result, cameras_by_id)
    baseline, fitted, completed, count = totals
    if count > 0:
        def score(error):
            return round(10 * math.log10(255**2 / max(1e-5, error / (3 * count))), 2)
        result.facade_fit_quality = FacadeFitQuality(
            baseline_psnr=score(baseline), psnr=score(completed), samples=int(count), baseline="flat_color",
            previous_psnr=score(fitted),
            source_disagreement_rmse=round(math.sqrt(photo_error / (3 * photo_pairs)), 2) if photo_pairs else None,
            previous_completion_ssim=round(float(structures[0] / structures[-1]), 6) if structures[-1] else None,
            completion_ssim=round(float(structures[1] / structures[-1]), 6) if structures[-1] else None,
            ssim_windows=int(structures[-1]),
            previous_unseen_ssim=round(float(unseen[0] / unseen[-1]), 6) if unseen[-1] else None,
            unseen_ssim=round(float(unseen[1] / unseen[-1]), 6) if unseen[-1] else None,
            unseen_ssim_windows=int(unseen[-1]),
        )
    result.element_fit_score = 0.0
    result.tags.pop("facade_color_confidence", None)
    if wall_colors:
        result.status = "reconstructed"
    elif result.status == "reconstructed":
        result.status = "calibrated" if result.estimated_height else "pending"
    return result
