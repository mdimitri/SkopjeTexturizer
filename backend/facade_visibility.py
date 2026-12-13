"""Screen-space OSM visibility for facade image sampling."""

from dataclasses import dataclass
import math

import cv2
import numpy as np

from .geometry import camera_basis, focal_length_px, project_building_to_camera


_SCALE = 4


@dataclass
class SceneVisibility:
    inverse_depth: np.ndarray
    owners: np.ndarray
    surfaces: dict


def wall_distance(facade, x, z):
    """Horizontal distance from the camera to the nearest point of the wall."""
    dx, dz = facade.p1[0] - facade.p0[0], facade.p1[1] - facade.p0[1]
    px, pz = x - facade.p0[0], z - facade.p0[1]
    u = min(1.0, max(0.0, (px * dx + pz * dz) / max(dx * dx + dz * dz, 1e-8)))
    return math.hypot(px - u * dx, pz - u * dz)


def scene_depth(camera, params, buildings, *, ownership=False):
    """Rasterize the nearest wall or roof at quarter image resolution."""
    width = max(1, round(params["width"] / _SCALE))
    height = max(1, round(params["height"] / _SCALE))
    scaled = dict(params, width=width, height=height)
    inverse = np.zeros((height, width), dtype=np.float32)
    owners = np.zeros((height, width), dtype=np.float32) if ownership else None
    surfaces = {}
    forward, right, up = camera_basis(params["yaw"], params["pitch"], params["roll"])
    focal = focal_length_px(width, params["fov"])
    origin = np.array([params["x"], params["y"], params["z"]])

    def rasterize(polygon, normal, point, surface):
        if len(polygon) < 3:
            return
        polygon = np.asarray(polygon)
        left, top = np.maximum(0, np.floor(polygon.min(axis=0))).astype(int)
        right_edge, bottom = np.minimum([width, height], np.ceil(polygon.max(axis=0)) + 1).astype(int)
        if left >= right_edge or top >= bottom:
            return
        plane = float((np.asarray(point) - origin) @ normal)
        if abs(plane) < 0.05:
            return
        x, y = np.meshgrid(np.arange(left, right_edge), np.arange(top, bottom))
        value = (forward @ normal + (right @ normal) * ((x - width / 2) / focal)
                 + (up @ normal) * ((height / 2 - y) / focal)) / plane
        inside = np.zeros(value.shape, dtype=np.uint8)
        coords = np.rint((polygon - [left, top]) * 16).clip(-2**28, 2**28).astype(np.int32)
        cv2.fillPoly(inside, [coords], 1, shift=4)
        target = inverse[top:bottom, left:right_edge]
        if owners is not None:
            label = surfaces.setdefault(surface, len(surfaces) + 1)
            owners[top:bottom, left:right_edge][(inside > 0) & (value > target + 1e-8)] = label
        np.maximum(target, np.where(inside, value, 0), out=target)

    for building in buildings:
        height_m = max(2.0, building.height)
        projection = project_building_to_camera(building, camera, override_params=scaled, override_height=height_m)
        facades = {face.index: face for face in building.facades}
        for projected in projection["facades"]:
            face = facades[projected["facade_index"]]
            rasterize(projected["polygon"], np.array([face.normal[0], 0, face.normal[1]]),
                      (face.p0[0], 0, face.p0[1]), (building.id, face.index))
        if building.footprint_local:
            x, z = building.footprint_local[0]
            rasterize(projection["roof_polygon"], np.array([0, 1, 0]), (x, height_m, z), (building.id, None))
    return SceneVisibility(inverse, owners, surfaces) if ownership else inverse


def surface_at_pixels(scene, surface, x, y, image_width, image_height):
    if not isinstance(scene, SceneVisibility) or surface is None:
        return np.ones(x.shape, dtype=bool)
    label = scene.surfaces.get(surface)
    if label is None:
        return np.zeros(x.shape, dtype=bool)
    height, width = scene.owners.shape
    owner = cv2.remap(scene.owners, x * (width / image_width), y * (height / image_height), cv2.INTER_NEAREST)
    return owner == label


def visible_at_depth(depth, x, y, depth_buffer, image_width, image_height, tolerance=0.65):
    if depth_buffer is None:
        return np.ones(depth.shape, dtype=bool)
    if isinstance(depth_buffer, SceneVisibility):
        depth_buffer = depth_buffer.inverse_depth
    height, width = depth_buffer.shape
    front = cv2.remap(depth_buffer, x * (width / image_width), y * (height / image_height), cv2.INTER_NEAREST)
    # Allow for quantization and modest uncertainty in OSM position and height.
    return front * (depth - np.maximum(tolerance, 0.025 * depth)) <= 1.0


def not_occluded_by_other_building(scene, building_id, depth, x, y, image_width, image_height, tolerance=0.65):
    """Allow non-zero facade depth offsets without self-occlusion from the flat OSM prism."""
    if not isinstance(scene, SceneVisibility) or building_id is None:
        return visible_at_depth(depth, x, y, scene, image_width, image_height, tolerance)
    height, width = scene.inverse_depth.shape
    sx, sy = x * (width / image_width), y * (height / image_height)
    front = cv2.remap(scene.inverse_depth, sx, sy, cv2.INTER_NEAREST)
    owner = cv2.remap(scene.owners, sx, sy, cv2.INTER_NEAREST)
    own_labels = {label for (bid, _), label in scene.surfaces.items() if bid == building_id}
    if not own_labels:
        return front * (depth - np.maximum(tolerance, 0.025 * depth)) <= 1.0
    is_other = (owner > 0) & ~np.isin(owner, list(own_labels))
    return ~is_other | (front * (depth - np.maximum(tolerance, 0.025 * depth)) <= 1.0)

