"""Fit facade colors and low-poly elements from YOLO-isolated building pixels."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

from .element_catalog import ELEMENT_CATALOG
from .geometry import effective_camera_params, project_points
from .models import BuildingPrism, CameraCapture, FacadeElementPlacement
from .segmentation import has_yolo_building_mask, load_cached_mask


def _color_consensus(colors: Sequence[np.ndarray]) -> Tuple[List[int], float, int]:
    """One camera contributes one color vote; nearby Lab colors share a vote cluster."""
    if not colors:
        return [190, 185, 176], 0.0, 0
    rgb = np.clip(np.asarray(colors, dtype=np.float32), 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(rgb.reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    distances = np.linalg.norm(lab[:, None, :] - lab[None, :, :], axis=2)
    support = np.sum(distances <= 24.0, axis=1)
    seed = int(np.argmax(support))
    winning = distances[seed] <= 24.0
    voted = np.median(rgb[winning], axis=0).round().astype(int).tolist()
    confidence = float(np.sum(winning) / max(1, len(rgb))) * min(1.0, len(rgb) / 3.0)
    return voted, round(confidence, 3), int(np.sum(winning))


def _closest_model(family: str, width: float, height: float) -> Dict:
    models = [a for a in ELEMENT_CATALOG if a["family"] == family]
    aspect = width / max(0.1, height)
    return min(
        models,
        key=lambda a: abs(math.log(max(0.1, (a["width"] / a["height"])) / max(0.1, aspect)))
        + 0.12 * abs(a["width"] - width)
        + 0.12 * abs(a["height"] - height),
    )


def _detect_openings(
    building: BuildingPrism,
    facade_index: int,
    color_views: List[np.ndarray],
    valid_views: List[np.ndarray],
    camera_ids: List[str],
    grid_width: int,
    grid_height: int,
) -> List[FacadeElementPlacement]:
    """Find dark rectangular facade details only where a YOLO building mask observes them."""
    if not valid_views:
        return []
    stacked = np.stack(color_views).astype(np.float32)
    valids = np.stack(valid_views).astype(bool)
    observed = valids.any(axis=0)
    samples = np.where(valids[:, observed, None], stacked[:, observed], np.nan)
    facade_rgb = np.zeros((grid_height, grid_width, 3), dtype=np.uint8)
    facade_rgb[observed] = np.nanmedian(samples, axis=0).astype(np.uint8)
    gray = cv2.cvtColor(facade_rgb, cv2.COLOR_RGB2GRAY)
    sigma = max(3.0, min(grid_width, grid_height) / 25.0)
    local_tone = cv2.GaussianBlur(gray, (0, 0), sigmaX=sigma, sigmaY=sigma)
    candidate = ((local_tone.astype(np.int16) - gray.astype(np.int16) > 24) & observed).astype(np.uint8)
    close_w = max(3, int(round(grid_width / 48)) | 1)
    close_h = max(3, int(round(grid_height / 48)) | 1)
    candidate = cv2.morphologyEx(candidate, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (close_w, close_h)))
    candidate = cv2.morphologyEx(candidate, cv2.MORPH_OPEN, np.ones((3, 3), dtype=np.uint8))
    count, _labels, stats, _centroids = cv2.connectedComponentsWithStats(candidate, connectivity=8)

    facade = building.facades[facade_index]
    results: List[FacadeElementPlacement] = []
    for label in range(1, count):
        x, y, bw, bh, area = [int(v) for v in stats[label]]
        if area < 18 or bw < 5 or bh < 7:
            continue
        element_width = bw / grid_width * facade.length
        element_height = bh / grid_height * max(3.0, building.height)
        u_center = (x + bw * 0.5) / grid_width
        v_center = 1.0 - (y + bh * 0.5) / grid_height
        aspect = element_width / max(0.1, element_height)
        door_like = v_center < 0.28 and 0.28 <= aspect <= 0.78 and 1.25 <= element_height <= 3.1
        category = "door" if door_like else "window"
        family = category
        if category == "window" and not (0.38 <= element_width <= 2.8 and 0.42 <= element_height <= 2.8 and 0.32 <= aspect <= 2.25):
            continue
        if category == "door" and not (0.5 <= element_width <= 1.65):
            continue

        region = np.zeros((grid_height, grid_width), dtype=bool)
        region[y : y + bh, x : x + bw] = True
        camera_colors: List[np.ndarray] = []
        source_ids: List[str] = []
        for cam_id, view_rgb, view_valid in zip(camera_ids, color_views, valid_views):
            selected = region & view_valid
            if int(np.sum(selected)) < 8:
                continue
            camera_colors.append(np.median(view_rgb[selected], axis=0))
            source_ids.append(cam_id)
        if not camera_colors:
            continue
        color, color_confidence, votes = _color_consensus(camera_colors)
        asset = _closest_model(family, element_width, element_height)
        contrast = float(np.mean((local_tone[y : y + bh, x : x + bw].astype(np.int16) - gray[y : y + bh, x : x + bw].astype(np.int16)).clip(0, 255)))
        confidence = min(1.0, 0.45 * color_confidence + 0.35 * min(1.0, contrast / 64.0) + 0.20 * min(1.0, len(source_ids) / 3.0))
        results.append(FacadeElementPlacement(
            id=f"{building.id}-fac{facade_index}-fit{len(results)}",
            model_id=asset["id"],
            category=asset["category"],
            family=asset["family"],
            variant=asset["variant"],
            shape_code=asset["shape_code"],
            facade_index=facade_index,
            mount="facade",
            u=round(float(u_center), 4),
            v=round(float(v_center), 4),
            width=round(float(element_width), 3),
            height=round(float(element_height), 3),
            depth=round(float(asset["depth"]), 3),
            color_rgb=color,
            fit_confidence=round(confidence, 3),
            vote_count=votes,
            source_camera_ids=source_ids,
            source="fitted",
        ))
    return results


def fit_building_appearance(
    building: BuildingPrism,
    cameras_by_id: Dict[str, CameraCapture],
    grid_width: int = 192,
    grid_height: int = 160,
) -> BuildingPrism:
    """Estimate facade base colors and discrete elements by majority vote across YOLO views."""
    bh = max(3.0, float(building.height))
    fitted_elements: List[FacadeElementPlacement] = [e for e in building.facade_elements if e.source == "manual"]
    confidences: List[float] = []

    views = []
    for cam_id in building.observing_camera_ids:
        cam = cameras_by_id.get(cam_id)
        if cam is None or not has_yolo_building_mask(cam):
            continue
        mask = load_cached_mask(cam.id)
        if mask is None:
            continue
        image_bgr = cv2.imread(cam.image_path, cv2.IMREAD_COLOR)
        if image_bgr is None or image_bgr.shape[:2] != mask.shape:
            continue
        image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        ih, iw = image_rgb.shape[:2]
        params = effective_camera_params(cam)
        params.update(width=float(iw), height=float(ih))
        views.append((cam.id, image_rgb, mask, params))

    us = np.linspace(0.0, 1.0, grid_width, dtype=np.float64)
    vs = np.linspace(1.0, 0.0, grid_height, dtype=np.float64)
    uu, vv = np.meshgrid(us, vs)
    for facade in building.facades:
        wx = facade.p0[0] + uu * (facade.p1[0] - facade.p0[0])
        wy = vv * bh
        wz = facade.p0[1] + uu * (facade.p1[1] - facade.p0[1])
        points = np.stack([wx, wy, wz], axis=-1).reshape(-1, 3)
        rgb_views: List[np.ndarray] = []
        valid_views: List[np.ndarray] = []
        camera_ids: List[str] = []
        facade_color_votes: List[np.ndarray] = []

        midpoint_x = (facade.p0[0] + facade.p1[0]) * 0.5
        midpoint_z = (facade.p0[1] + facade.p1[1]) * 0.5
        for cam_id, image_rgb, mask, params in views:
            to_cam_x = params["x"] - midpoint_x
            to_cam_z = params["z"] - midpoint_z
            distance = math.hypot(to_cam_x, to_cam_z)
            if distance < 0.5:
                continue
            incidence = (to_cam_x * facade.normal[0] + to_cam_z * facade.normal[1]) / distance
            if incidence <= 0.12:
                continue
            uv, depth = project_points(points, params)
            ih, iw = image_rgb.shape[:2]
            px = uv[:, 0]
            py = uv[:, 1]
            in_bounds = (depth > 0.5) & (px >= 1.0) & (px < iw - 2.0) & (py >= 1.0) & (py < ih - 2.0)
            if not np.any(in_bounds):
                continue
            map_x = px.astype(np.float32).reshape(grid_height, grid_width)
            map_y = py.astype(np.float32).reshape(grid_height, grid_width)
            sample_rgb = cv2.remap(image_rgb, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            sample_mask = cv2.remap(mask, map_x, map_y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT)
            valid = in_bounds.reshape(grid_height, grid_width) & (sample_mask > 127)
            if int(np.sum(valid)) < 24:
                continue
            rgb_views.append(sample_rgb)
            valid_views.append(valid)
            camera_ids.append(cam_id)
            facade_color_votes.append(np.median(sample_rgb[valid], axis=0))

        if not camera_ids:
            facade.main_color_rgb = None
            facade.color_vote_confidence = 0.0
            facade.coverage = 0.0
            facade.source_camera_ids = []
            continue

        color, confidence, _votes = _color_consensus(facade_color_votes)
        facade.main_color_rgb = color
        facade.color_vote_confidence = confidence
        facade.coverage = round(float(np.mean(np.sum(np.stack(valid_views), axis=0) > 0)), 4)
        facade.source_camera_ids = camera_ids
        confidences.append(confidence)
        fitted_elements.extend(_detect_openings(
            building, facade.index, rgb_views, valid_views, camera_ids, grid_width, grid_height
        ))

    building.facade_elements = fitted_elements
    building.element_fit_score = round(float(np.mean([e.fit_confidence for e in fitted_elements if e.source == "fitted"])) if any(e.source == "fitted" for e in fitted_elements) else 0.0, 3)
    building.tags["facade_color_confidence"] = round(float(np.mean(confidences)), 3) if confidences else 0.0
    return building
