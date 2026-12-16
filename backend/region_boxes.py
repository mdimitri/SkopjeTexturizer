"""Persistent named map regions stored in the project's work folder."""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from shapely.geometry import Polygon
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .config import BASE_DIR
from .models import RegionBoundsRequest

router = APIRouter(prefix="/api/regions", tags=["regions"])
REGION_WORK_DIR = BASE_DIR / "work" / "regions"
LARGE_REGION_AREA_M2 = 2_000_000


class SaveRegionBoxRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    bounds: RegionBoundsRequest
    overwrite: bool = False


def _validate_bounds(bounds: RegionBoundsRequest) -> Dict[str, Any]:
    values = (bounds.south, bounds.west, bounds.north, bounds.east)
    if not all(math.isfinite(value) for value in values):
        raise HTTPException(status_code=400, detail="Region bounds must be finite coordinates.")
    if not (-90 <= bounds.south < bounds.north <= 90 and -180 <= bounds.west < bounds.east <= 180):
        raise HTTPException(status_code=400, detail="Draw a valid area on the map.")

    center_lat = (bounds.south + bounds.north) * 0.5
    width_m = (bounds.east - bounds.west) * 111320.0 * max(0.1, abs(math.cos(math.radians(center_lat))))
    height_m = (bounds.north - bounds.south) * 111320.0
    if (width_m > 2000 or height_m > 2000) and not bounds.allow_large_area:
        raise HTTPException(status_code=400, detail="Select a smaller region (up to 2 km wide and tall).")
    result = dict(zip(("south", "west", "north", "east"), values))
    if bounds.allow_large_area:
        result["allow_large_area"] = True
    if bounds.polygon:
        points = bounds.polygon
        if not all(math.isfinite(x) for pt in points for x in pt):
            raise HTTPException(400, "Invalid map coordinates.")
        poly = Polygon(points)
        if not poly.is_valid or poly.area <= 0 or len(set(points)) != len(points):
            raise HTTPException(400, "Use distinct corners and avoid crossing edges.")
        if any(abs(a-b) > 1e-8 for a,b in zip(poly.bounds, values)):
            raise HTTPException(400, "Selection corners do not match the map bounds.")
        if bounds.shape == "rectangle" and len(points) != 4:
            raise HTTPException(400, "A rectangle needs four corners.")
        result.update(polygon=[list(pt) for pt in points], shape=bounds.shape or "polygon")
    elif bounds.shape == "polygon":
        raise HTTPException(400, "Draw at least three corners.")
    return result


def same_region(a, b):
    if any(round(a[k], 5) != round(b[k], 5) for k in ("south", "west", "north", "east")):
        return False
    if not a.get("polygon") or not b.get("polygon"):
        return not a.get("polygon") and not b.get("polygon")
    return Polygon(a["polygon"]).equals(Polygon(b["polygon"]))


def select_buildings(buildings, bounds):
    """Retain the complete building set, clipping only to a drawn polygon."""
    selected = buildings
    if bounds.get("polygon"):
        area = Polygon(bounds["polygon"])
        selected = [b for b in buildings if len(b.footprint_latlon) >= 3 and
                    area.intersection(Polygon(b.footprint_latlon).buffer(0)).area > 0]
    return selected

def _region_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
    if not slug:
        slug = f"region-{hashlib.sha1(name.encode('utf-8')).hexdigest()[:10]}"
    return slug[:72].rstrip("-") or "region"


def _region_path(region_id: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,71}", region_id):
        raise HTTPException(status_code=400, detail="Invalid saved region id.")
    root = REGION_WORK_DIR.resolve()
    path = root / f"{region_id}.json"
    if path.resolve().parent != root:
        raise HTTPException(status_code=400, detail="Saved region path is invalid.")
    return path


def _read_saved_regions() -> List[Dict[str, Any]]:
    root = REGION_WORK_DIR.resolve()
    if not root.exists():
        return []
    regions: List[Dict[str, Any]] = []
    for path in root.glob("*.json"):
        if path.resolve().parent != root or not path.is_file():
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            bounds = RegionBoundsRequest(**record["bounds"])
            regions.append({
                "id": path.stem,
                "name": str(record["name"]),
                "bounds": _validate_bounds(bounds),
                "saved_at": record.get("saved_at"),
            })
        except Exception:
            continue
    return sorted(regions, key=lambda item: (item["name"].casefold(), item["id"]))


@router.get("/saved")
async def list_saved_region_boxes() -> Dict[str, Any]:
    return {"regions": _read_saved_regions(), "folder": str(REGION_WORK_DIR)}


@router.post("/saved")
async def save_region_box(req: SaveRegionBoxRequest) -> Dict[str, Any]:
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Enter a name for this region box.")
    region_id = _region_id(name)
    path = _region_path(region_id)
    if path.exists() and not req.overwrite:
        raise HTTPException(status_code=409, detail="A saved region with this name already exists.")

    REGION_WORK_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "id": region_id,
        "name": name,
        "bounds": _validate_bounds(req.bounds),
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(record, indent=2), encoding="utf-8")
    temporary.replace(path)
    return {"region": record}


@router.delete("/saved/{region_id}")
async def delete_saved_region_box(region_id: str) -> Dict[str, Any]:
    path = _region_path(region_id)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Saved region not found.")
    path.unlink()
    return {"deleted": region_id}
