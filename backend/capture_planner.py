"""Build SkopjeImagery-compatible Street View batch plans from OSM facades."""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from .config import BASE_DIR
from .geometry import LocalProjection
from .models import BuildingPrism, FacadeInfo


MAX_CAPTURE_POINTS = 300
MAX_FACADE_SPAN_M = 30.0
MULTIFACETED_MIN_FACE_M = 15.0
CAPTURE_LAYOUT_VERSION = 3
CAMERA_HEIGHT_M = 2.5


def camera_clearance_area(buildings: List[BuildingPrism]):
    polygons = [Polygon(b.footprint_local) for b in buildings if len(b.footprint_local) >= 3]
    return unary_union([p.buffer(1.05) for p in polygons if p.is_valid and not p.is_empty])


# Keep surrounding facade context when Maps snaps to a more distant street.
MIN_AUTO_HFOV = 70.0


def frame_facade(distance_m: float, width_m: float, height_m: float) -> Dict[str, float]:
    """Frame the facade with a 10% margin in a 16:9 Street View image."""
    distance_m = max(1.0, distance_m)
    bottom = math.atan2(-CAMERA_HEIGHT_M, distance_m)
    top = math.atan2(max(2.0, height_m) - CAMERA_HEIGHT_M, distance_m)
    pitch = math.degrees((top + bottom) / 2.0)
    vertical_half = (top - bottom) / 2.0 * 1.10
    vertical_hfov = 2.0 * math.atan(math.tan(min(vertical_half, 1.45)) * 16.0 / 9.0)
    width_hfov = 2.0 * math.atan2(width_m * 0.55, distance_m)
    required = math.degrees(max(vertical_hfov, width_hfov))
    return {"pitch": round(max(-45.0, min(70.0, pitch)), 1),
            "fov": round(max(MIN_AUTO_HFOV, min(120.0, required)), 1),
            "required_fov": round(required, 1)}


def _is_multifaceted(facades: List[FacadeInfo]) -> bool:
    """Count corners so extra vertices on a straight wall don't create new sides."""
    corner_threshold = math.cos(math.radians(5))
    corners = sum(
        previous.normal[0] * current.normal[0] + previous.normal[1] * current.normal[1] < corner_threshold
        for previous, current in zip(facades[-1:] + facades[:-1], facades)
    )
    return corners > 4


def build_capture_plan(
    buildings: List[BuildingPrism],
    projection: LocalProjection,
    views_per_building: int = 3,
) -> Dict:
    """Cover required faces and spans before adding optional viewpoints."""
    points = []
    excluded_area = camera_clearance_area(buildings)
    skipped_facades = 0
    for building in buildings:
        multifaceted = _is_multifaceted(building.facades)
        facades = sorted(
            (face for face in building.facades if face.length >= 2.5),
            key=lambda face: face.length,
            reverse=True,
        )
        spans = []
        for face in facades:
            parts = math.ceil(face.length / MAX_FACADE_SPAN_M)
            spans.extend((face, span, parts) for span in range(parts))
        count = 0
        for viewpoint, fraction in enumerate((0.0, -0.40, 0.40, -0.7, 0.7, -1.0, 1.0,
                                              -1.3, 1.3, -1.6, 1.6, 2.0)):
            for facade, segment, segments in spans:
                required = viewpoint == 0 and (
                    segments > 1 or (multifaceted and facade.length > MULTIFACETED_MIN_FACE_M)
                )
                if count >= views_per_building and not required:
                    continue
                center = (segment + 0.5) / segments
                mx = facade.p0[0] + center * (facade.p1[0] - facade.p0[0])
                mz = facade.p0[1] + center * (facade.p1[1] - facade.p0[1])
                nx, nz = facade.normal
                height = max(2.0, building.height)
                width = facade.length / segments
                preferred = max(10.0, min(60.0, max(height * 0.8, width * 0.7)))
                along = fraction * max(preferred, 12.0)
                offset_x, offset_z = -nz * along, nx * along
                candidates = sorted(range(2, 101), key=lambda value: abs(value - preferred))
                distance = next((d for d in candidates if not excluded_area.covers(
                    Point(mx + nx * d + offset_x, mz + nz * d + offset_z)
                )), None)
                if distance is None:
                    if viewpoint == 0:
                        skipped_facades += 1
                    continue
                camera_x, camera_z = mx + nx * distance + offset_x, mz + nz * distance + offset_z
                heading = (math.degrees(math.atan2(mx - camera_x, mz - camera_z)) + 360.0) % 360.0
                actual_distance = math.hypot(distance, along)
                framing = frame_facade(actual_distance, width, height)
                lat, lon = projection.to_latlon(camera_x, camera_z)
                target_lat, target_lon = projection.to_latlon(mx, mz)
                points.append({
                    "idx": len(points),
                    "lat": round(lat, 7),
                    "lon": round(lon, 7),
                    "heading": round(heading, 1),
                    "pitch": framing["pitch"],
                    "fov": framing["fov"],
                    "osm_building_id": building.id,
                    "facade_mid": {"lat": round(target_lat, 7), "lon": round(target_lon, 7)},
                    "facade_index": facade.index,
                    "facade_span_index": segment,
                    "facade_span_count": segments,
                    "viewpoint": viewpoint,
                    "facade_width_m": width,
                    "building_height_m": height,
                    "requested_distance_m": round(actual_distance, 1),
                    "framing_may_crop": framing["required_fov"] > 120.0,
                })
                count += 1
                if len(points) > MAX_CAPTURE_POINTS:
                    raise ValueError(f"This region exceeds {MAX_CAPTURE_POINTS} viewpoint requests. Reduce the region or captures per building.")
            if count >= views_per_building:
                break
    if not points:
        raise ValueError("No suitable OSM facades were found for capture planning.")
    return {
        "area": "Skopje selected region",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "views_per_building": views_per_building,
        "layout_version": CAPTURE_LAYOUT_VERSION,
        "skipped_facades": skipped_facades,
        "points": points,
    }


def save_capture_plan(plan: Dict) -> Path:
    folder = BASE_DIR / "cache" / "capture_plans"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    path = folder / f"skopje_region_{stamp}.json"
    path.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return path
