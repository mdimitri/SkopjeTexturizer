"""OSM roads around the work area, for reference in the 3D viewer only.

Nothing in the capture, fitting or export pipeline reads these.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import tempfile
from typing import Any, Dict, List, Tuple

import httpx
from fastapi import APIRouter, HTTPException
from shapely.geometry import LineString, box

from .config import OSM_CACHE_DIR, OVERPASS_ENDPOINTS
from .geometry import LocalProjection
from .satellite_ground import ground_extent
from .state_store import workspace

ROAD_CLASSES = {
    # OSM tags most of Skopje's boulevards as tertiary, so that counts as a main road here.
    "major": {
        "motorway", "trunk", "primary", "secondary", "tertiary",
        "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link",
    },
    "street": {"unclassified", "residential", "living_street", "road"},
    "service": {"service", "track", "busway"},
    "path": {"footway", "path", "pedestrian", "cycleway", "steps", "bridleway", "corridor"},
}
DOWNLOAD_PADDING_M = 150.0
CLASS_BY_HIGHWAY = {highway: name for name, highways in ROAD_CLASSES.items() for highway in highways}

router = APIRouter(prefix="/api/roads", tags=["roads"])
_download_lock = asyncio.Lock()


async def fetch_roads(bounds: Tuple[float, float, float, float]) -> List[Dict[str, Any]]:
    """Raw highway ways in (south, west, north, east), from disk when already downloaded."""
    bbox = ",".join(f"{value:.5f}" for value in bounds)
    path = OSM_CACHE_DIR / f"osm_roads_{hashlib.sha256(bbox.encode()).hexdigest()[:16]}.json"
    async with _download_lock:  # Page refreshes during a download wait for it instead of repeating it
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))["elements"]
            except (OSError, ValueError, KeyError):
                pass
        query = f'[out:json][timeout:35];way["highway"]({bbox});out tags geom;'
        errors = []
        async with httpx.AsyncClient(timeout=httpx.Timeout(40.0, connect=8.0), follow_redirects=True) as client:
            for endpoint in OVERPASS_ENDPOINTS:
                try:
                    response = await client.post(endpoint, data={"data": query})
                    response.raise_for_status()
                    data = response.json()
                    if not isinstance(data, dict) or not isinstance(data.get("elements"), list) or data.get("remark"):
                        raise ValueError("incomplete response")
                except (httpx.HTTPError, ValueError) as exc:
                    errors.append(f"{httpx.URL(endpoint).host}: {type(exc).__name__}")
                    continue
                path.parent.mkdir(parents=True, exist_ok=True)
                handle, partial = tempfile.mkstemp(dir=path.parent, suffix=".part")
                with os.fdopen(handle, "w", encoding="utf-8") as stream:
                    json.dump({"elements": data["elements"]}, stream)
                os.replace(partial, path)
                return data["elements"]
    raise RuntimeError("OSM roads are unavailable right now (" + "; ".join(errors) + ")")


def parse_roads(elements: List[Dict[str, Any]], proj: LocalProjection, extent: Tuple[float, float, float, float]) -> List[Dict[str, Any]]:
    """Centrelines in local metres, cut to ``extent`` (min_x, min_z, max_x, max_z)."""
    window = box(*extent)
    roads = []
    for way in elements:
        tags = way.get("tags", {})
        road_class = CLASS_BY_HIGHWAY.get(tags.get("highway"))
        points = [proj.to_local(p["lat"], p["lon"]) for p in way.get("geometry") or [] if p]
        # area=yes outlines a plaza; its edge is not a centreline.
        if road_class is None or len(points) < 2 or tags.get("area") == "yes":
            continue
        clipped = LineString(points).intersection(window)
        lines = [g for g in getattr(clipped, "geoms", [clipped]) if g.geom_type == "LineString" and g.length > 0.1]
        if lines:
            roads.append({
                "osm_id": f"way/{way['id']}",
                "name": tags.get("name"),
                "highway": tags["highway"],
                "class": road_class,
                "tunnel": tags.get("tunnel", "no") != "no",
                "lines": [[[round(x, 2), round(z, 2)] for x, z in line.coords] for line in lines],
            })
    return roads


@router.get("")
async def api_roads() -> Dict[str, Any]:
    proj = workspace.projection
    buildings = list(workspace.buildings.values())
    region = (workspace.meta or {}).get("region_bounds")
    extent = ground_extent(buildings, region, proj)
    if extent is None:
        return {"roads": []}
    # Key the download to the work area, which is known before the buildings arrive, so one load
    # means one download. The padding covers buildings that stick out of the area.
    min_x, min_z, max_x, max_z = ground_extent([], region, proj) or extent
    south, west = proj.to_latlon(min_x - DOWNLOAD_PADDING_M, min_z - DOWNLOAD_PADDING_M)
    north, east = proj.to_latlon(max_x + DOWNLOAD_PADDING_M, max_z + DOWNLOAD_PADDING_M)
    try:
        elements = await fetch_roads((south, west, north, east))
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"roads": parse_roads(elements, proj, extent)}
