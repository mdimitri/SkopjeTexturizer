"""Build SkopjeImagery-compatible Street View batch plans from OSM facades."""
from __future__ import annotations

import json
import hashlib
import math
import secrets
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Tuple
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from .capture_metadata import MAX_CAPTURE_HFOV, MIN_CAPTURE_HFOV
from .config import BASE_DIR
from .geometry import LocalProjection, TaskCancelled
from .models import BuildingPrism, FacadeInfo


MAX_FACADE_SPAN_M = 30.0
MULTIFACETED_MIN_FACE_M = 15.0
MIN_REQUIRED_SIDES = 4
CAPTURE_LAYOUT_VERSION = 7
NEIGHBOUR_GAP_M = 0.7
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


def camera_too_close(buildings: List[BuildingPrism], x: float, z: float) -> bool:
    """Same rule as camera_clearance_area for one point, without merging every footprint."""
    point = Point(x, z)
    for building in buildings:
        footprint = building.footprint_local
        if len(footprint) < 3:
            continue
        if not (min(p[0] for p in footprint) - 2 <= x <= max(p[0] for p in footprint) + 2
                and min(p[1] for p in footprint) - 2 <= z <= max(p[1] for p in footprint) + 2):
            continue
        polygon = Polygon(footprint)
        if polygon.is_valid and not polygon.is_empty and polygon.buffer(1.05).covers(point):
            return True
    return False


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


def _area_multiplier(building: BuildingPrism) -> float:
    footprint = building.footprint_local
    area_m2 = Polygon(footprint).area if len(footprint) >= 3 else 0.0
    return min(4.0, max(1.0, math.sqrt(area_m2 / 250.0)))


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


class NeighbourWalls:
    """Find the parts of a building's walls that no other building stands against."""

    def __init__(self, buildings: List[BuildingPrism]) -> None:
        self.owners, self.polygons = [], []
        for building in buildings:
            if len(building.footprint_local) >= 3:
                self.owners.append(building.id)
                self.polygons.append(Polygon(building.footprint_local).buffer(0))
        self.tree = STRtree(self.polygons)

    def open_parts(self, building_id: str, p0, p1, normal) -> List[Tuple[float, float]]:
        """Uncovered stretches of the wall p0-p1, as (start, end) metres from p0."""
        offset = [normal[0] * NEIGHBOUR_GAP_M, normal[1] * NEIGHBOUR_GAP_M]
        start = Point(p0[0] + offset[0], p0[1] + offset[1])
        line = LineString([start, (p1[0] + offset[0], p1[1] + offset[1])])
        near = [self.polygons[i] for i in self.tree.query(line, predicate="intersects") if self.owners[i] != building_id]
        free = line.difference(unary_union(near)) if near else line
        parts = []
        for part in getattr(free, "geoms", [free]):
            if not part.is_empty:
                ends = sorted(start.distance(Point(c)) for c in (part.coords[0], part.coords[-1]))
                parts.append((ends[0], ends[1]))
        return parts


def wall_sections(building: BuildingPrism, neighbours: NeighbourWalls) -> List[Dict]:
    """Uncovered wall sections of at most MAX_FACADE_SPAN_M, longest first.

    OSM often splits one straight wall into several edges, so those are joined before measuring.
    """
    same_wall = math.cos(math.radians(5))
    walls: List[List[FacadeInfo]] = []

    def continues(wall: List[FacadeInfo], face: FacadeInfo) -> bool:
        # Compare with the first edge, so a round building does not become one long wall.
        return (wall[0].normal[0] * face.normal[0] + wall[0].normal[1] * face.normal[1] >= same_wall
                and math.dist(wall[-1].p1, face.p0) < 0.05)

    for face in building.facades:
        if walls and continues(walls[-1], face):
            walls[-1].append(face)
        else:
            walls.append([face])
    if len(walls) > 1 and continues(walls[-1], walls[0][0]):
        walls[0] = walls.pop() + walls[0]

    def split(use_neighbours: bool) -> List[Dict]:
        sections = []
        for wall in walls:
            p0, p1 = wall[0].p0, wall[-1].p1
            length = math.dist(p0, p1)
            if length < 0.5:
                continue
            along = ((p1[0] - p0[0]) / length, (p1[1] - p0[1]) / length)
            normal = (along[1], -along[0])
            if normal[0] * wall[0].normal[0] + normal[1] * wall[0].normal[1] < 0:
                normal = (-normal[0], -normal[1])
            parts = neighbours.open_parts(building.id, p0, p1, normal) if use_neighbours else [(0.0, length)]
            pieces = []
            for start, end in parts:
                count = max(1, math.ceil((end - start) / MAX_FACADE_SPAN_M - 1e-6))
                width = (end - start) / count
                pieces += [(start + i * width, width) for i in range(count)]
            for index, (start, width) in enumerate(pieces):
                middle = start + width / 2
                target = (p0[0] + along[0] * middle, p0[1] + along[1] * middle)
                face = min(wall, key=lambda f: LineString([f.p0, f.p1]).distance(Point(target)))
                sections.append({"facade": face, "target": target, "normal": normal, "width": width,
                                 "index": index, "count": len(pieces)})
        return sorted(sections, key=lambda s: -s["width"])

    sections = split(True)
    usable = [s for s in sections if s["width"] >= 2.5]
    # Tiny or fully enclosed buildings still get their longest wall rather than nothing.
    return usable or sections or split(False)


def build_capture_plan(
    buildings: List[BuildingPrism],
    projection: LocalProjection,
    views_per_building: int = 4,
    building_sample_probability: float = 1.0,
    density_by_footprint_area: bool = False,
    sampling_seed: int | None = None,
    progress: Callable[[int, int], None] | None = None,
    cancelled: Callable[[], bool] | None = None,
    cover_all_sides: bool = False,
) -> Dict:
    """Give every sampled building views_per_building cameras, each on its longest wall section without one.

    Once every section has a camera, further views look at the same sections from other angles.
    With cover_all_sides the number is a minimum: one view per side (up to 4) comes first, then one per
    30 m of longer walls, then extra angles.
    """
    if not 0.01 <= building_sample_probability <= 1.0:
        raise ValueError("Building sample probability must be between 0.01 and 1.0.")
    sampling_seed = secrets.randbits(64) if sampling_seed is None else int(sampling_seed)
    points = []
    excluded_area = camera_clearance_area(buildings)
    neighbours = None if cover_all_sides else NeighbourWalls(buildings)
    skipped_facades = 0
    sampled_buildings = []
    for building in buildings:
        digest = hashlib.sha256(f"{sampling_seed}:{building.id}".encode("utf-8")).digest()
        draw = int.from_bytes(digest[:8], "big") / 2**64
        if draw < building_sample_probability:
            sampled_buildings.append(building)
    if buildings and not sampled_buildings:
        raise ValueError("No buildings passed probabilistic sampling. Increase the building sampling probability.")
    viewpoint_fractions = (
        0.0, -0.40, 0.40, -0.7, 0.7, -1.0, 1.0, -1.3, 1.3,
        -1.6, 1.6, -2.0, 2.0, -2.4, 2.4, -2.8, 2.8,
    )

    def _try_add(building: BuildingPrism, facade: FacadeInfo, segment: int, segments: int, viewpoint: int,
                 section: Dict | None = None) -> bool:
        nonlocal skipped_facades
        fraction = viewpoint_fractions[viewpoint]
        center = (segment + 0.5) / segments
        mx = facade.p0[0] + center * (facade.p1[0] - facade.p0[0])
        mz = facade.p0[1] + center * (facade.p1[1] - facade.p0[1])
        nx, nz = facade.normal
        if section:
            (mx, mz), (nx, nz) = section["target"], section["normal"]
        height = max(2.0, building.height)
        width = section["width"] if section else facade.length / segments
        preferred = max(10.0, min(60.0, max(height * 0.8, width * 0.7)))
        along = fraction * max(preferred, 12.0)
        offset_x, offset_z = -nz * along, nx * along
        candidates = sorted(range(2, 101), key=lambda value: abs(value - preferred))

        def saved_position(d: float) -> Tuple[float, float]:
            # Check the rounded position that is saved, or a camera on the limit is switched off when loaded.
            lat, lon = projection.to_latlon(mx + nx * d + offset_x, mz + nz * d + offset_z)
            return projection.to_local(round(lat, 7), round(lon, 7))

        distance = next((d for d in candidates if not excluded_area.covers(Point(saved_position(d)))), None)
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
        return True

    for done, building in enumerate(sampled_buildings):
        if cancelled and done % 20 == 0 and cancelled():
            raise TaskCancelled()
        if progress:
            progress(done, len(sampled_buildings))
        if neighbours:
            target_count = views_per_building
            if density_by_footprint_area:
                target_count = min(40, math.ceil(views_per_building * _area_multiplier(building)))
            sections = wall_sections(building, neighbours)
            count = 0
            for viewpoint in range(len(viewpoint_fractions)):
                for section in sections:
                    if count >= target_count:
                        break
                    count += _try_add(building, section["facade"], section["index"], section["count"], viewpoint, section)
            continue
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
        target_count = views_per_building
        if density_by_footprint_area:
            area_multiplier = _area_multiplier(building)
            density_base = max(views_per_building, len(primary_sides))
            target_count = min(40, math.ceil(density_base * area_multiplier))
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

        # Phase 3: fill the per-building target after required sides and long facade spans.
        if count < target_count:
            for facade in all_facades:
                if count >= target_count:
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
            if count >= target_count:
                break
            for facade, segment, segments in spans:
                if count >= target_count:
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
        "building_sample_probability": building_sample_probability,
        "density_by_footprint_area": density_by_footprint_area,
        "cover_all_sides": cover_all_sides,
        "sampling_seed": sampling_seed,
        "buildings_considered": len(buildings),
        "buildings_sampled": len(sampled_buildings),
        "layout_version": CAPTURE_LAYOUT_VERSION,
        "skipped_facades": skipped_facades,
        "points": points,
    }


def new_plan_path() -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return BASE_DIR / "cache" / "capture_plans" / f"skopje_region_{stamp}.json"


def write_capture_plan(path: Path, plan: Dict) -> None:
    """Replace the plan in one step. No indentation: it makes large plans many times slower to write."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(plan), encoding="utf-8")
    temporary.replace(path)


def save_capture_plan(plan: Dict) -> Path:
    path = new_plan_path()
    write_capture_plan(path, plan)
    return path
