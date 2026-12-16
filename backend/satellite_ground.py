"""Satellite ground cut for the 3D viewer, placed in the workspace's local metres."""
from __future__ import annotations

import os
import tempfile
from typing import Any, Dict, List, Optional, Tuple

import cv2
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from . import satellite_tiles as tiles
from .config import BASE_DIR
from .geometry import LocalProjection
from .state_store import workspace

GROUND_MARGIN_M = 500.0
MAX_TEXTURE_PX = 8192
MESH_ROWS = 16
CACHE_DIR = BASE_DIR / "cache" / "satellite_ground"

router = APIRouter(prefix="/api/ground", tags=["ground"])


def ground_extent(buildings: List[Any], region: Optional[Dict[str, Any]], proj: LocalProjection) -> Optional[Tuple[float, float, float, float]]:
    """Local (min_x, min_z, max_x, max_z) of every footprint and the work area, plus the margin."""
    points = [
        point for b in buildings
        for outline in (b.footprint_local, b.osm_footprint_local, b.fitted_footprint_local) for point in outline
    ]
    if region:
        points += [proj.to_local(region["south"], region["west"]), proj.to_local(region["north"], region["east"])]
    if not points:
        return None
    xs, zs = [p[0] for p in points], [p[1] for p in points]
    return (min(xs) - GROUND_MARGIN_M, min(zs) - GROUND_MARGIN_M, max(xs) + GROUND_MARGIN_M, max(zs) + GROUND_MARGIN_M)


def plan_ground(extent: Tuple[float, float, float, float], proj: LocalProjection, max_px: int = MAX_TEXTURE_PX) -> Optional[Dict[str, Any]]:
    """Finest pixel window that covers ``extent`` within ``max_px``, clipped to the mosaic."""
    min_x, min_z, max_x, max_z = extent
    south, west = proj.to_latlon(min_x, min_z)
    north, east = proj.to_latlon(max_x, max_z)
    for info in tiles.load_index()["levels"]:
        level = info["level"]
        left, top = tiles.latlon_to_px(north, west, level)
        right, bottom = tiles.latlon_to_px(south, east, level)
        # int() truncates towards zero, so floor/ceil by hand for windows that start off the mosaic.
        x0, y0 = int(left // 1), int(top // 1)
        x1, y1 = int(-(-right // 1)), int(-(-bottom // 1))
        full = (x0, y0, x1, y1)
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(info["width"], x1), min(info["height"], y1)
        if x0 >= x1 or y0 >= y1:
            return None
        if max(x1 - x0, y1 - y0) <= max_px:
            break
    else:
        return None
    width, height = x1 - x0, y1 - y0
    # Pixel rows are even in web mercator, not in local metres, so give the viewer several rows to follow.
    rows = [proj.to_local(*tiles.px_to_latlon(x0, y0 + height * i / MESH_ROWS, level))[1] for i in range(MESH_ROWS + 1)]
    return {
        "url": f"/api/ground/{level}/{x0}_{y0}_{width}x{height}.jpg",
        "level": level,
        "size_px": [width, height],
        "min_x": proj.to_local(*tiles.px_to_latlon(x0, y0, level))[0],
        "max_x": proj.to_local(*tiles.px_to_latlon(x1, y0, level))[0],
        "row_z": rows,  # north to south
        "clipped": (x0, y0, x1, y1) != full,
    }


@router.get("")
def api_ground(max_px: int = Query(default=MAX_TEXTURE_PX, ge=512)) -> Dict[str, Any]:
    proj = workspace.projection
    extent = ground_extent(list(workspace.buildings.values()), (workspace.meta or {}).get("region_bounds"), proj)
    if extent is None:
        return {"ground": None, "reason": None}
    try:
        ground = plan_ground(extent, proj, min(max_px, MAX_TEXTURE_PX))
    except FileNotFoundError:
        return {"ground": None, "reason": "Satellite tiles are not installed"}
    return {"ground": ground, "reason": None if ground else "This area is outside the satellite map"}


@router.get("/{level}/{x}_{y}_{width}x{height}.jpg")
def api_ground_image(level: int, x: int, y: int, width: int, height: int) -> FileResponse:
    try:
        info = next((entry for entry in tiles.load_index()["levels"] if entry["level"] == level), None)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Satellite tiles are not installed") from exc
    if (
        info is None or x < 0 or y < 0 or not 0 < width <= MAX_TEXTURE_PX or not 0 < height <= MAX_TEXTURE_PX
        or x + width > info["width"] or y + height > info["height"]
    ):
        raise HTTPException(status_code=404, detail="No such satellite window")
    path = CACHE_DIR / f"L{level}_{x}_{y}_{width}x{height}.jpg"
    if not path.exists():
        image = tiles.load_region_px(x, y, width, height, level)
        ok, data = cv2.imencode(".jpg", cv2.cvtColor(image, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
        if not ok:
            raise HTTPException(status_code=500, detail="Could not encode the satellite ground")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        # Write aside and swap in, so a second request never reads half a file.
        handle, partial = tempfile.mkstemp(dir=CACHE_DIR, suffix=".part")
        with os.fdopen(handle, "wb") as stream:
            stream.write(data.tobytes())
        os.replace(partial, path)
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})
