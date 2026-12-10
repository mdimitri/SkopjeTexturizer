"""Asynchronous OpenStreetMap (Overpass API) building footprint downloader with caching."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import httpx

from .config import OSM_CACHE_DIR, OVERPASS_ENDPOINTS
from .geometry import EARTH_RADIUS_M, LocalProjection, build_facades, ensure_ccw
from .models import BuildingPrism, CameraCapture


def _parse_height_tag(tags: Dict[str, str]) -> Tuple[float, Optional[float]]:
    """Extract building height (meters) and levels from OSM tags."""
    levels: Optional[float] = None
    raw_levels = tags.get("building:levels")
    if raw_levels:
        m = re.search(r"[\d.]+", str(raw_levels))
        if m:
            try:
                levels = float(m.group(0))
            except ValueError:
                pass

    raw_height = tags.get("height") or tags.get("building:height")
    if raw_height:
        m = re.search(r"[\d.]+", str(raw_height))
        if m:
            try:
                h = float(m.group(0))
                if "ft" in str(raw_height).lower():
                    h *= 0.3048
                if 2.0 <= h <= 300.0:
                    return h, levels
            except ValueError:
                pass

    if levels is not None and levels > 0:
        return round(levels * 3.3 + 1.0, 2), levels

    return 12.0, levels


def compute_cameras_bbox(
    cameras: List[CameraCapture],
    padding_m: float = 80.0,
) -> Tuple[float, float, float, float]:
    """Return (south, west, north, east) lat/lon bbox around all cameras with metric padding."""
    lats = [c.lat for c in cameras]
    lons = [c.lon for c in cameras]
    mean_lat = sum(lats) / len(lats)
    dlat = math.degrees(padding_m / EARTH_RADIUS_M)
    dlon = math.degrees(padding_m / (EARTH_RADIUS_M * max(0.1, math.cos(math.radians(mean_lat)))))
    return (min(lats) - dlat, min(lons) - dlon, max(lats) + dlat, max(lons) + dlon)


async def fetch_osm_buildings(
    cameras: List[CameraCapture],
    proj: LocalProjection,
    padding_m: float = 80.0,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
) -> List[BuildingPrism]:
    """
    Download OSM building footprints within the padded bounding box of captured cameras.
    Uses local JSON cache to avoid repeated Overpass requests.
    """
    if not cameras:
        return []

    bounds = compute_cameras_bbox(cameras, padding_m=padding_m)
    return await fetch_osm_buildings_in_bounds(bounds, proj, progress_cb=progress_cb)


async def fetch_osm_buildings_in_bounds(
    bounds: Tuple[float, float, float, float],
    proj: LocalProjection,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
) -> List[BuildingPrism]:
    """Download OSM building footprints within explicit (south, west, north, east) bounds."""
    south, west, north, east = bounds
    bbox_key = f"{south:.5f},{west:.5f},{north:.5f},{east:.5f}"
    cache_hash = hashlib.sha256(bbox_key.encode("utf-8")).hexdigest()[:16]
    cache_file = OSM_CACHE_DIR / f"osm_buildings_{cache_hash}.json"

    data: Optional[Dict] = None
    if cache_file.exists():
        if progress_cb:
            progress_cb(50, 100, "Loaded OSM buildings from local cache")
        data = json.loads(cache_file.read_text(encoding="utf-8"))
    else:
        query = f"""
        [out:json][timeout:35];
        (
          way["building"]({south:.6f},{west:.6f},{north:.6f},{east:.6f});
          relation["building"]({south:.6f},{west:.6f},{north:.6f},{east:.6f});
        );
        out body;
        >;
        out skel qt;
        """
        last_err: Optional[Exception] = None
        async with httpx.AsyncClient(timeout=40.0) as client:
            for idx, endpoint in enumerate(OVERPASS_ENDPOINTS):
                if progress_cb:
                    progress_cb(
                        10 + idx * 20,
                        100,
                        f"Querying Overpass API ({endpoint.split('/')[2]})...",
                    )
                try:
                    resp = await client.post(
                        endpoint,
                        data={"data": query},
                        headers={"User-Agent": "SkopjeTexturizer/1.0"},
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    cache_file.write_text(json.dumps(data), encoding="utf-8")
                    break
                except Exception as exc:
                    last_err = exc
                    continue

        if data is None:
            raise RuntimeError(f"Failed to download OSM buildings from Overpass API: {last_err}")

    if progress_cb:
        progress_cb(80, 100, "Parsing OSM building polygons...")

    buildings = parse_overpass_buildings(data, proj)

    if progress_cb:
        progress_cb(100, 100, f"Loaded {len(buildings)} OSM buildings")

    return buildings


def parse_overpass_buildings(data: Dict, proj: LocalProjection) -> List[BuildingPrism]:
    """Convert Overpass JSON response into BuildingPrism models in local ENU coordinates."""
    nodes: Dict[int, Tuple[float, float]] = {}
    for el in data.get("elements", []):
        if el.get("type") == "node":
            nodes[el["id"]] = (float(el["lat"]), float(el["lon"]))

    buildings: List[BuildingPrism] = []
    for el in data.get("elements", []):
        if el.get("type") != "way":
            continue
        tags = el.get("tags") or {}
        if "building" not in tags:
            continue
        nd_ids = el.get("nodes") or []
        if len(nd_ids) < 4:
            continue

        latlon_pts: List[List[float]] = []
        local_pts: List[List[float]] = []
        for nid in nd_ids:
            if nid not in nodes:
                continue
            lat, lon = nodes[nid]
            latlon_pts.append([lat, lon])
            x, z = proj.to_local(lat, lon)
            local_pts.append([round(x, 3), round(z, 3)])

        fp_local = ensure_ccw(local_pts)
        if len(fp_local) < 3:
            continue

        # Re-align latlon to match CCW local order
        fp_latlon = [list(proj.to_latlon(p[0], p[1])) for p in fp_local]
        cx = sum(p[0] for p in fp_local) / len(fp_local)
        cz = sum(p[1] for p in fp_local) / len(fp_local)
        osm_h, levels = _parse_height_tag(tags)
        facades = build_facades(fp_local)
        if not facades:
            continue

        street = tags.get("addr:street", "")
        housenum = tags.get("addr:housenumber", "")
        address = f"{street} {housenum}".strip() or None
        osm_id = f"way/{el['id']}"

        buildings.append(
            BuildingPrism(
                id=f"osm_{el['id']}",
                osm_id=osm_id,
                name=tags.get("name") or address or f"Building {el['id']}",
                address=address,
                footprint_latlon=fp_latlon,
                footprint_local=fp_local,
                centroid_local=[round(cx, 3), round(cz, 3)],
                osm_height=osm_h,
                height=osm_h,
                levels=levels,
                roof_shape=tags.get("roof:shape", "flat"),
                facades=facades,
                tags=tags,
            )
        )

    return buildings
