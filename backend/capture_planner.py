"""Build SkopjeImagery-compatible Street View batch plans from OSM facades."""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .config import BASE_DIR
from .geometry import LocalProjection
from .models import BuildingPrism


MAX_CAPTURE_POINTS = 300
CAMERA_HEIGHT_M = 2.5


def frame_facade(distance_m: float, width_m: float, height_m: float) -> Dict[str, float]:
    """Frame the facade with a 10% margin in a 16:9 Street View image."""
    distance_m = max(1.0, distance_m)
    bottom = math.atan2(-CAMERA_HEIGHT_M, distance_m)
    top = math.atan2(max(2.0, height_m) - CAMERA_HEIGHT_M, distance_m)
    pitch = math.degrees((top + bottom) / 2.0)
    vertical_half = (top - bottom) / 2.0 * 1.10
    width_half = math.atan2(width_m * 0.55, distance_m)
    # Google's `fov` URL parameter is the VERTICAL field of view of the 16:9 frame.
    vertical_fov = 2.0 * vertical_half
    width_vfov = 2.0 * math.atan(math.tan(width_half) * 9.0 / 16.0)
    required = math.degrees(max(vertical_fov, width_vfov))
    return {"pitch": round(max(-45.0, min(70.0, pitch)), 1),
            "fov": round(max(30.0, min(100.0, required)), 1),
            "required_fov": round(required, 1)}


def _is_party_wall(facade, building: BuildingPrism, neighbours: List[BuildingPrism], tol: float = 0.6) -> bool:
    """True when most of the facade lies along another building's footprint edge."""
    samples = [(facade.p0[0] + (facade.p1[0] - facade.p0[0]) * t, facade.p0[1] + (facade.p1[1] - facade.p0[1]) * t)
               for t in (0.2, 0.35, 0.5, 0.65, 0.8)]
    shared = 0
    for sx, sz in samples:
        for other in neighbours:
            if other.id == building.id:
                continue
            fp = other.footprint_local
            hit = False
            for i in range(len(fp)):
                ax, az = fp[i]; bx, bz = fp[(i + 1) % len(fp)]
                dx, dz = bx - ax, bz - az
                L2 = dx * dx + dz * dz
                t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((sx - ax) * dx + (sz - az) * dz) / L2))
                if math.hypot(sx - (ax + t * dx), sz - (az + t * dz)) <= tol:
                    hit = True
                    break
            if hit:
                shared += 1
                break
    return shared >= 3


def build_capture_plan(
    buildings: List[BuildingPrism],
    projection: LocalProjection,
    views_per_building: int = 3,
    all_buildings: Optional[List[BuildingPrism]] = None,
) -> Dict:
    """Aim requested viewpoints at the longest outward-facing edges of each building.

    Facades shared with a neighbouring footprint (party walls) are skipped because
    they cannot be seen from the street.
    """
    points = []
    neighbours = all_buildings if all_buildings is not None else buildings
    for building in buildings:
        facades = sorted(building.facades, key=lambda facade: facade.length, reverse=True)
        facades = [
            facade for facade in facades
            if facade.length >= 2.5 and not _is_party_wall(facade, building, neighbours)
        ][:views_per_building]
        for facade in facades:
            mx = (facade.p0[0] + facade.p1[0]) * 0.5
            mz = (facade.p0[1] + facade.p1[1]) * 0.5
            nx, nz = facade.normal
            height = max(2.0, building.height)
            # Keep enough distance for both width and height, within a practical street search radius.
            distance = max(10.0, min(60.0, max(height * 0.8, facade.length * 0.7)))
            camera_x, camera_z = mx + nx * distance, mz + nz * distance
            heading = (math.degrees(math.atan2(mx - camera_x, mz - camera_z)) + 360.0) % 360.0
            framing = frame_facade(distance, facade.length, height)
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
                "facade_width_m": facade.length,
                "building_height_m": height,
                "requested_distance_m": round(distance, 1),
                "framing_may_crop": framing["required_fov"] > 100.0,
            })
            if len(points) > MAX_CAPTURE_POINTS:
                raise ValueError(
                    f"This region produces more than {MAX_CAPTURE_POINTS} viewpoint requests. "
                    "Select a smaller region or reduce the buildings before planning captures."
                )
    if not points:
        raise ValueError("No suitable OSM facades were found for capture planning.")
    return {
        "area": "Skopje selected region",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "views_per_building": views_per_building,
        "points": points,
    }


def save_capture_plan(plan: Dict) -> Path:
    folder = BASE_DIR / "cache" / "capture_plans"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = folder / f"skopje_region_{stamp}.json"
    path.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return path
