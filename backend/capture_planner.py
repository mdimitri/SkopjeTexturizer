"""Build SkopjeImagery-compatible Street View batch plans from OSM facades."""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from .capture_metadata import MAX_CAPTURE_HFOV, MIN_CAPTURE_HFOV
from .config import BASE_DIR
from .geometry import LocalProjection
from .models import BuildingPrism, FacadeInfo


MAX_CAPTURE_POINTS = 600
MAX_FACADE_SPAN_M = 30.0
MULTIFACETED_MIN_FACE_M = 15.0
MIN_REQUIRED_SIDES = 4
CAPTURE_LAYOUT_VERSION = 4
CAMERA_HEIGHT_M = 2.5
MIN_CAPTURE_PITCH = 10.0
MAX_CAPTURE_PITCH = 70.0
FAR_CAPTURE_HFOV = 105.0
FOV_WIDE_SCALE = 1.30
FOV_TAPER_NEAR_M = 4.0
FOV_TAPER_FAR_M = 200.0


def camera_clearance_area(buildings: List[BuildingPrism]):
    polygons = [Polygon(b.footprint_local) for b in buildings if len(b.footprint_local) >= 3]
    return unary_union([p.buffer(1.05) for p in polygons if p.is_valid and not p.is_empty])


def frame_facade(distance_m: float, width_m: float, height_m: float) -> Dict[str, float]:
    """Frame the facade with extra surrounding context (+30% wider) in a 16:9 Street View image."""
    distance_m = max(1.0, distance_m)
    bottom = math.atan2(-CAMERA_HEIGHT_M, distance_m)
    top = math.atan2(max(2.0, height_m) - CAMERA_HEIGHT_M, distance_m)
    pitch = max(MIN_CAPTURE_PITCH, min(MAX_CAPTURE_PITCH, math.degrees((top + bottom) / 2.0)))
    pitch_rad = math.radians(pitch)
    vertical_half = max(top - pitch_rad, pitch_rad - bottom) * 1.10
    vertical_hfov = 2.0 * math.atan(math.tan(min(vertical_half, 1.45)) * 16.0 / 9.0)
    width_hfov = 2.0 * math.atan2(width_m * 0.55, distance_m)
    required_rad = max(vertical_hfov, width_hfov)
    required = math.degrees(required_rad)
    widened_required = math.degrees(2.0 * math.atan(math.tan(min(required_rad * 0.5, 1.45)) * FOV_WIDE_SCALE))
    clamped_distance = max(FOV_TAPER_NEAR_M, min(FOV_TAPER_FAR_M, distance_m))
    taper = math.log(clamped_distance / FOV_TAPER_NEAR_M) / math.log(FOV_TAPER_FAR_M / FOV_TAPER_NEAR_M)
    distance_floor = MAX_CAPTURE_HFOV - (MAX_CAPTURE_HFOV - FAR_CAPTURE_HFOV) * taper
    target = max(widened_required, distance_floor)
    return {"pitch": round(pitch, 1),
            "fov": round(max(MIN_CAPTURE_HFOV, min(MAX_CAPTURE_HFOV, target)), 1),
            "required_fov": round(required, 1)}


def _is_multifaceted(facades: List[FacadeInfo]) -> bool:
    """Count corners so extra vertices on a straight wall don't create new sides."""
    corner_threshold = math.cos(math.radians(5))
    corners = sum(
        previous.normal[0] * current.normal[0] + previous.normal[1] * current.normal[1] < corner_threshold
        for previous, current in zip(facades[-1:] + facades[:-1], facades)
    )
    return corners > 4


def _distinct_side_facades(facades: List[FacadeInfo]) -> List[FacadeInfo]:
    """Group consecutive collinear wall segments into one side and pick the longest usable face per side."""
    if not facades:
        return []
    corner_threshold = math.cos(math.radians(5))
    groups: List[List[FacadeInfo]] = []
    for face in facades:
        if groups:
            prev = groups[-1][-1]
            if prev.normal[0] * face.normal[0] + prev.normal[1] * face.normal[1] >= corner_threshold:
                groups[-1].append(face)
                continue
        groups.append([face])
    # Wrap-around check if last and first segments lie on the same straight wall.
    if len(groups) > 1:
        last_f, first_f = groups[-1][-1], groups[0][0]
        if last_f.normal[0] * first_f.normal[0] + last_f.normal[1] * first_f.normal[1] >= corner_threshold:
            groups[0] = groups[-1] + groups[0]
            groups.pop()
    sides: List[FacadeInfo] = []
    for group in groups:
        usable = [f for f in group if f.length >= 2.5]
        if usable:
            sides.append(max(usable, key=lambda f: f.length))
    sides.sort(key=lambda f: f.length, reverse=True)
    return sides


def build_capture_plan(
    buildings: List[BuildingPrism],
    projection: LocalProjection,
    views_per_building: int = 4,
) -> Dict:
    """Cover at least one view per side (up to 4) FIRST, then extra spans on longer facades, then extra angles."""
    points = []
    excluded_area = camera_clearance_area(buildings)
    skipped_facades = 0
    viewpoint_fractions = (
        0.0, -0.40, 0.40, -0.7, 0.7, -1.0, 1.0, -1.3, 1.3,
        -1.6, 1.6, -2.0, 2.0, -2.4, 2.4, -2.8, 2.8,
    )

    def _try_add(building: BuildingPrism, facade: FacadeInfo, segment: int, segments: int, viewpoint: int) -> bool:
        nonlocal skipped_facades
        fraction = viewpoint_fractions[viewpoint]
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
            return False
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
            "framing_may_crop": framing["required_fov"] > MAX_CAPTURE_HFOV,
        })
        if len(points) > MAX_CAPTURE_POINTS:
            raise ValueError(f"This region exceeds {MAX_CAPTURE_POINTS} viewpoint requests. Reduce the region or captures per building.")
        return True

    for building in buildings:
        multifaceted = _is_multifaceted(building.facades)
        side_facades = _distinct_side_facades(building.facades)
        if not side_facades:
            continue
        all_facades = sorted(
            (face for face in building.facades if face.length >= 2.5),
            key=lambda face: face.length,
            reverse=True,
        )
        primary_sides = side_facades[:MIN_REQUIRED_SIDES]
        extra_sides = [
            f for f in side_facades[MIN_REQUIRED_SIDES:]
            if multifaceted and f.length > MULTIFACETED_MIN_FACE_M
        ]
        parts_by_face = {f.index: math.ceil(f.length / MAX_FACADE_SPAN_M) for f in all_facades}
        count = 0
        placed = set()

        # Phase 1 (highest priority): at least 1 camera view on each side up to 4 FIRST.
        for facade in primary_sides:
            parts = parts_by_face[facade.index]
            if _try_add(building, facade, 0, parts, 0):
                count += 1
                placed.add((facade.index, 0, 0))

        # Phase 2: additional required sides on multi-faceted buildings (> 15m) and extra spans on longer facades (> 30m).
        for facade in extra_sides:
            parts = parts_by_face[facade.index]
            if (facade.index, 0, 0) not in placed and _try_add(building, facade, 0, parts, 0):
                count += 1
                placed.add((facade.index, 0, 0))
        for facade in all_facades:
            parts = parts_by_face[facade.index]
            if parts <= 1:
                continue
            for seg in range(parts):
                if (facade.index, seg, 0) in placed:
                    continue
                if _try_add(building, facade, seg, parts, 0):
                    count += 1
                    placed.add((facade.index, seg, 0))

        # Phase 3: optional additional views up to views_per_building (remaining short faces first, then angled viewpoints).
        if count < views_per_building:
            for facade in all_facades:
                if count >= views_per_building:
                    break
                parts = parts_by_face[facade.index]
                if (facade.index, 0, 0) not in placed and _try_add(building, facade, 0, parts, 0):
                    count += 1
                    placed.add((facade.index, 0, 0))
        spans = [
            (face, seg, parts_by_face[face.index])
            for face in side_facades
            for seg in range(parts_by_face[face.index])
        ]
        for viewpoint in range(1, len(viewpoint_fractions)):
            if count >= views_per_building:
                break
            for facade, segment, segments in spans:
                if count >= views_per_building:
                    break
                if _try_add(building, facade, segment, segments, viewpoint):
                    count += 1
                    placed.add((facade.index, segment, viewpoint))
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
