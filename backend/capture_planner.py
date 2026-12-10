"""Build SkopjeImagery-compatible Street View batch plans from OSM facades."""
from __future__ import annotations

import json
import math
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from .config import BASE_DIR
from .geometry import LocalProjection
from .models import BuildingPrism


MAX_CAPTURE_POINTS = 300


def build_capture_plan(
    buildings: List[BuildingPrism],
    projection: LocalProjection,
    views_per_building: int = 3,
) -> Dict:
    """Aim requested viewpoints at the longest outward-facing edges of each building."""
    points = []
    for building in buildings:
        facades = sorted(building.facades, key=lambda facade: facade.length, reverse=True)
        facades = [facade for facade in facades if facade.length >= 2.5][:views_per_building]
        cx, cz = building.centroid_local
        for facade in facades:
            mx = (facade.p0[0] + facade.p1[0]) * 0.5
            mz = (facade.p0[1] + facade.p1[1]) * 0.5
            nx, nz = facade.normal
            # Start just outside the facade; Google will snap this request to a nearby panorama.
            camera_x, camera_z = mx + nx * 9.0, mz + nz * 9.0
            target_x, target_z = cx, cz
            heading = (math.degrees(math.atan2(target_x - camera_x, target_z - camera_z)) + 360.0) % 360.0
            lat, lon = projection.to_latlon(camera_x, camera_z)
            target_lat, target_lon = projection.to_latlon(mx, mz)
            points.append({
                "idx": len(points),
                "lat": round(lat, 7),
                "lon": round(lon, 7),
                "heading": round(heading, 1),
                "pitch": 0,
                "fov": 75,
                "osm_building_id": building.id,
                "facade_mid": {"lat": round(target_lat, 7), "lon": round(target_lon, 7)},
                "facade_index": facade.index,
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
