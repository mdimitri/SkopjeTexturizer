"""Asynchronous OpenStreetMap (Overpass API) building footprint downloader with caching."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Awaitable, Callable, Dict, List, Optional, Tuple

import httpx

from .config import OSM_CACHE_DIR, OVERPASS_ENDPOINTS
from .geometry import EARTH_RADIUS_M, LocalProjection, build_facades, ensure_ccw
from .models import BuildingPrism, CameraCapture
from .region_boxes import LARGE_REGION_AREA_M2, select_buildings


class OsmBuildingResults(list):
    def __init__(self, buildings, source_count: int, completed_tiles: int, tile_count: int, failed_tiles: int):
        super().__init__(buildings)
        self.source_count = source_count
        self.completed_tiles = completed_tiles
        self.tile_count = tile_count
        self.failed_tiles = failed_tiles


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


def _tile_region_bounds(bounds: Tuple[float, float, float, float], tile_m: float = 1800.0,
                        overlap_m: float = 15.0) -> List[Tuple[float, float, float, float]]:
    """Return deterministic, overlapping metric tiles in south/west/north/east order."""
    south, west, north, east = bounds
    center_lat = (south + north) * 0.5
    lon_scale = 111320.0 * max(0.1, abs(math.cos(math.radians(center_lat))))

    def segments(start, end, step, overlap):
        edges = [start]
        while edges[-1] < end:
            edges.append(min(end, edges[-1] + step))
        return [(max(start, a - (overlap if i else 0)), min(end, b + (overlap if i + 1 < len(edges) - 1 else 0)))
                for i, (a, b) in enumerate(zip(edges, edges[1:]))]

    lat_tiles = segments(south, north, tile_m / 111320.0, overlap_m / 111320.0)
    lon_tiles = segments(west, east, tile_m / lon_scale, overlap_m / lon_scale)
    return [(a, c, b, d) for a, b in lat_tiles for c, d in lon_tiles]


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
    incremental_cb: Optional[Callable[[List[BuildingPrism]], Awaitable[None]]] = None,
    region_selection_bounds: Optional[Dict] = None,
    force_refresh: bool = False,
) -> List[BuildingPrism]:
    """Fetch from independent Overpass servers, retrying smaller tiles on failure."""
    import asyncio
    import xml.etree.ElementTree as ET

    async def download(tile: Tuple[float, float, float, float], split: bool) -> Dict:
        south, west, north, east = tile
        key = f"{south:.5f},{west:.5f},{north:.5f},{east:.5f}"
        cache_file = OSM_CACHE_DIR / f"osm_buildings_{hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]}.json"
        if cache_file.exists() and not force_refresh:
            try:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if isinstance(cached.get("elements"), list) and not cached.get("remark"):
                    if progress_cb:
                        progress_cb(35, 100, "Loaded OSM buildings from local cache")
                    return cached
            except (OSError, ValueError, AttributeError):
                pass
        query = f'''[out:json][timeout:35];
          (way["building"]({south:.6f},{west:.6f},{north:.6f},{east:.6f});
           relation["building"]({south:.6f},{west:.6f},{north:.6f},{east:.6f}););
          out body; >; out skel qt;'''
        errors = []
        async with httpx.AsyncClient(timeout=httpx.Timeout(40.0, connect=8.0), follow_redirects=True) as client:
            for attempt in range(2):
                try:
                    if progress_cb:
                        progress_cb(22, 100, "Trying the main OpenStreetMap map service...")
                    response = await client.get(
                        "https://api.openstreetmap.org/api/0.6/map",
                        params={"bbox": f"{west:.6f},{south:.6f},{east:.6f},{north:.6f}"},
                        headers={"User-Agent": "SkopjeTexturizer/1.0"},
                    )
                    response.raise_for_status()
                    root = ET.fromstring(response.content)
                    elements = []
                    for element in root:
                        if element.tag == "node":
                            elements.append({"type": "node", "id": int(element.attrib["id"]), "lat": float(element.attrib["lat"]), "lon": float(element.attrib["lon"])})
                        elif element.tag == "way":
                            tags = {tag.attrib["k"]: tag.attrib["v"] for tag in element.findall("tag")}
                            if "building" in tags:
                                elements.append({"type": "way", "id": int(element.attrib["id"]), "nodes": [int(node.attrib["ref"]) for node in element.findall("nd")], "tags": tags})
                    data = {"elements": elements}
                    cache_file.parent.mkdir(parents=True, exist_ok=True)
                    cache_file.write_text(json.dumps(data), encoding="utf-8")
                    return data
                except (httpx.HTTPError, ValueError, KeyError, OSError, ET.ParseError) as exc:
                    errors.append(f"api.openstreetmap.org: {type(exc).__name__}: {exc}")
                    if attempt == 0:
                        await asyncio.sleep(0.35)
            for endpoint in OVERPASS_ENDPOINTS:
                host = httpx.URL(endpoint).host
                for attempt in range(2):
                    if progress_cb:
                        progress_cb(15, 100, f"Downloading buildings from {host}...")
                    try:
                        response = await client.post(endpoint, data={"data": query}, headers={"User-Agent": "SkopjeTexturizer/1.0"})
                        response.raise_for_status()
                        data = response.json()
                        if not isinstance(data, dict) or not isinstance(data.get("elements"), list) or data.get("remark"):
                            raise ValueError(f"Incomplete Overpass response: {data.get('remark', 'missing elements') if isinstance(data, dict) else 'invalid JSON'}")
                        cache_file.parent.mkdir(parents=True, exist_ok=True)
                        cache_file.write_text(json.dumps(data), encoding="utf-8")
                        return data
                    except (httpx.HTTPError, ValueError, OSError) as exc:
                        errors.append(f"{host}: {type(exc).__name__}: {exc}")
                        if attempt == 0:
                            await asyncio.sleep(0.35)
                        elif progress_cb:
                            progress_cb(20, 100, f"{host} failed; trying another server...")
        if split:
            if progress_cb:
                progress_cb(25, 100, "Servers timed out; retrying the area as four smaller tiles...")
            mid_lat, mid_lon = (south + north) / 2, (west + east) / 2
            tiles = [(south, west, mid_lat, mid_lon), (south, mid_lon, mid_lat, east),
                     (mid_lat, west, north, mid_lon), (mid_lat, mid_lon, north, east)]
            combined = {}
            failed = 0
            succeeded = 0
            for index, sub_bounds in enumerate(tiles):
                if progress_cb:
                    progress_cb(25 + index * 12, 100, f"Downloading OSM tile {index + 1} of 4...")
                try:
                    part = await download(sub_bounds, False)
                except Exception:
                    failed += 1
                    continue
                succeeded += 1
                for element in part["elements"]:
                    combined[(element.get("type"), element.get("id"))] = element
                await asyncio.sleep(0)
            if not succeeded:
                raise RuntimeError("All four retry tiles failed. " + "; ".join(errors))
            return {"elements": list(combined.values()), "partial_failures": failed}
        raise RuntimeError("OSM download failed on all servers. " + "; ".join(errors))

    south, west, north, east = bounds
    center_lat = (south + north) * 0.5
    width_m = (east - west) * 111320.0 * max(0.1, abs(math.cos(math.radians(center_lat))))
    height_m = (north - south) * 111320.0
    tile_m = 1800.0
    use_tiles = width_m > tile_m or height_m > tile_m or width_m * height_m > LARGE_REGION_AREA_M2
    region_bounds = region_selection_bounds or dict(south=south, west=west, north=north, east=east)

    if use_tiles:
        tiles = _tile_region_bounds(bounds, tile_m)
    else:
        tiles = [bounds]

    semaphore = asyncio.Semaphore(3)
    tile_failures = 0
    completed_tiles = 0
    source_count = 0
    delivered: Dict[str, BuildingPrism] = {}

    async def fetch_tile(index: int, tile: Tuple[float, float, float, float]):
        nonlocal tile_failures, completed_tiles, source_count
        async with semaphore:
            try:
                data = await download(tile, True)
            except Exception as exc:
                tile_failures += 1
                if progress_cb:
                    progress_cb(12 + int(68 * completed_tiles / len(tiles)), 100,
                                f"Tile {index + 1}/{len(tiles)} failed after retries; keeping other tile results.")
                return
        parsed = parse_overpass_buildings(data, proj)
        source_count += len(parsed)
        tile_failures += int(data.get("partial_failures", 0))
        completed_tiles += 1
        batch = select_buildings(parsed, region_bounds)
        for building in batch:
            delivered.setdefault(building.id, building)
        if incremental_cb and batch:
            await incremental_cb(batch)
        finished = sum(1 for _ in delivered)
        if progress_cb:
            progress_cb(12 + int(68 * completed_tiles / len(tiles)), 100,
                        f"Loaded OSM tile {completed_tiles}/{len(tiles)} ({finished:,} sampled buildings available)...")

    if progress_cb:
        progress_cb(8, 100, f"Downloading OSM as {len(tiles)} repeatable tiles (up to 3 at a time)..." if use_tiles else "Downloading OSM building footprints...")
    results = await asyncio.gather(*(fetch_tile(i, tile) for i, tile in enumerate(tiles)), return_exceptions=True)
    tile_failures += sum(isinstance(result, Exception) for result in results)
    if not delivered and tile_failures:
        raise RuntimeError(f"All {len(tiles)} OSM tiles failed after retries.")
    buildings = OsmBuildingResults(list(delivered.values()), source_count, completed_tiles, len(tiles), tile_failures)
    if progress_cb:
        progress_cb(100, 100, f"Loaded {len(buildings)} OSM buildings from {completed_tiles}/{len(tiles)} tiles" +
                    (f"; {tile_failures} tile(s) unavailable, using partial results." if tile_failures else "."))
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
