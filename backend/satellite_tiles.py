"""Random access to the tiled satellite mosaic in ``satellite/tiles``.

Only the tiles that a request touches are decoded; recent ones stay in a small LRU cache.

Conventions
- Level 0 is native zoom-19 resolution; each level halves it.
- Pixel coordinates are continuous, (0, 0) is the top-left *corner* of the top-left pixel,
  x grows east, y grows south. A pixel centre is at +0.5.
- Lat/lon bounds are (south, west, north, east); mercator bounds are (min_x, min_y, max_x, max_y).
- EPSG:3857 metres are not ground metres: ground = mercator * cos(latitude).

    from backend.satellite_tiles import load_region, region_latlon_to_px
    image, tf = load_region(footprint_latlon, margin_m=15)      # [(lat, lon), ...]
    outline = [region_latlon_to_px(tf, lat, lon) for lat, lon in footprint_latlon]
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np

TILES_DIR = Path(__file__).resolve().parent.parent / "satellite" / "tiles"
EARTH_RADIUS_M = 6378137.0
HALF_WORLD_M = math.pi * EARTH_RADIUS_M
TILE_CACHE_SIZE = 128  # about 100 MB of decoded 512 px RGB tiles
MAX_REGION_PIXELS = 400_000_000

Bounds = Tuple[float, float, float, float]


@lru_cache(maxsize=1)
def load_index() -> Dict[str, Any]:
    """Parse ``index.json`` once. Treat the result as read-only."""
    return json.loads((TILES_DIR / "index.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _levels() -> Dict[int, Dict[str, Any]]:
    return {entry["level"]: entry for entry in load_index()["levels"]}


def _level(level: int) -> Dict[str, Any]:
    try:
        return _levels()[level]
    except KeyError:
        raise ValueError(f"Level {level} does not exist; choose from {sorted(_levels())}") from None


def latlon_to_meters(lat: float, lon: float) -> Tuple[float, float]:
    return math.radians(lon) * EARTH_RADIUS_M, math.asinh(math.tan(math.radians(lat))) * EARTH_RADIUS_M


def meters_to_latlon(mx: float, my: float) -> Tuple[float, float]:
    return math.degrees(math.atan(math.sinh(my / EARTH_RADIUS_M))), math.degrees(mx / EARTH_RADIUS_M)


def meters_to_px(mx: float, my: float, level: int = 0) -> Tuple[float, float]:
    """EPSG:3857 metres to mosaic pixels at ``level``."""
    a, _, c, _, e, f = _level(level)["px_to_meters"]
    return (mx - c) / a, (my - f) / e


def px_to_meters(x: float, y: float, level: int = 0) -> Tuple[float, float]:
    a, _, c, _, e, f = _level(level)["px_to_meters"]
    return a * x + c, e * y + f


def latlon_to_px(lat: float, lon: float, level: int = 0) -> Tuple[float, float]:
    """Lat/lon to mosaic pixels (x, y) at ``level``. May fall outside the mosaic."""
    return meters_to_px(*latlon_to_meters(lat, lon), level=level)


def px_to_latlon(x: float, y: float, level: int = 0) -> Tuple[float, float]:
    return meters_to_latlon(*px_to_meters(x, y, level))


def _tile_range(x0: float, y0: float, x1: float, y1: float, level: int) -> Tuple[range, range]:
    info, size = _level(level), load_index()["tile_size"]
    cols = range(max(0, math.floor(x0 / size)), min(info["cols"], math.ceil(x1 / size)))
    rows = range(max(0, math.floor(y0 / size)), min(info["rows"], math.ceil(y1 / size)))
    return rows, cols


def tiles_for_bbox(south: float, west: float, north: float, east: float, level: int = 0) -> List[Dict[str, Any]]:
    """Index entries of every tile that intersects a lat/lon box."""
    if south > north or west > east:
        raise ValueError("Expected south <= north and west <= east")
    x0, y0 = latlon_to_px(north, west, level)
    x1, y1 = latlon_to_px(south, east, level)
    # A zero-size box (a point) still lies in one tile.
    rows, cols = _tile_range(x0, y0, max(x1, math.nextafter(x0, math.inf)), max(y1, math.nextafter(y0, math.inf)), level)
    info, tiles = _level(level), load_index()["tiles"]
    return [tiles[info["first_tile"] + row * info["cols"] + col] for row in rows for col in cols]


@lru_cache(maxsize=TILE_CACHE_SIZE)
def load_tile(level: int, row: int, col: int) -> np.ndarray:
    """Decoded RGB tile. The array is shared with the cache, so it is marked read-only."""
    path = TILES_DIR / f"L{level}" / f"{row}_{col}.jpg"
    # fromfile + imdecode: cv2.imread cannot open non-ASCII Windows paths.
    image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise OSError(f"Cannot decode satellite tile {path}")
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    image.setflags(write=False)
    return image


def clear_cache() -> None:
    load_tile.cache_clear()
    _levels.cache_clear()
    load_index.cache_clear()


def _target_bounds_m(target: Any, crs: str) -> Bounds:
    """Mercator bounds of a bbox, a list of points or a shapely geometry."""
    latlon = crs.lower() in ("latlon", "epsg:4326")
    if not latlon and crs.lower() not in ("meters", "epsg:3857"):
        raise ValueError(f"Unknown crs {crs!r}; use 'latlon' or 'EPSG:3857'")
    if hasattr(target, "bounds"):  # shapely is always x, y = lon, lat
        x0, y0, x1, y1 = target.bounds
        if latlon:
            x0, y0 = latlon_to_meters(y0, x0)
            x1, y1 = latlon_to_meters(y1, x1)
    elif len(target) == 4 and all(np.isscalar(value) for value in target):
        x0, y0, x1, y1 = target
        if latlon:
            south, west, north, east = target
            x0, y0 = latlon_to_meters(south, west)
            x1, y1 = latlon_to_meters(north, east)
    else:
        points = [latlon_to_meters(*point) for point in target] if latlon else list(target)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    if not all(map(math.isfinite, (x0, y0, x1, y1))) or x0 > x1 or y0 > y1:
        raise ValueError(f"Invalid region bounds {(x0, y0, x1, y1)}")
    return x0, y0, x1, y1


def load_region_px(x0: int, y0: int, width: int, height: int, level: int = 0) -> np.ndarray:
    """RGB window in level pixels. Anything outside the mosaic is black."""
    if width <= 0 or height <= 0 or width * height > MAX_REGION_PIXELS:
        raise ValueError(f"Region of {width} x {height} px is empty or too large; use a coarser level")
    size = load_index()["tile_size"]
    out = np.zeros((height, width, 3), np.uint8)
    rows, cols = _tile_range(x0, y0, x0 + width, y0 + height, level)
    for row in rows:
        for col in cols:
            tile = load_tile(level, row, col)
            left, top = col * size, row * size
            xa, xb = max(x0, left), min(x0 + width, left + tile.shape[1])
            ya, yb = max(y0, top), min(y0 + height, top + tile.shape[0])
            if xa < xb and ya < yb:
                out[ya - y0:yb - y0, xa - x0:xb - x0] = tile[ya - top:yb - top, xa - left:xb - left]
    return out


def load_region(
    target: Any, margin_m: float = 0.0, level: int = 0, crs: str = "latlon"
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Read the imagery around ``target`` as (RGB uint8 image, transform dict).

    ``target`` is one of
    - a box: (south, west, north, east), or (min_x, min_y, max_x, max_y) with crs="EPSG:3857";
    - a list of points: [(lat, lon), ...], or [(x, y), ...] with crs="EPSG:3857";
    - a shapely geometry in (lon, lat) order, or in metres with crs="EPSG:3857".

    ``margin_m`` is in true ground metres. The window is snapped outwards to whole pixels. Parts
    beyond the mosaic are black (see ``valid_px``); a region fully outside raises ValueError.
    """
    info = _level(level)
    mx0, my0, mx1, my1 = _target_bounds_m(target, crs)
    cos_lat = math.cos(math.radians(meters_to_latlon(0.0, (my0 + my1) / 2)[0]))
    margin = margin_m / cos_lat
    fx0, fy0 = meters_to_px(mx0 - margin, my1 + margin, level)
    fx1, fy1 = meters_to_px(mx1 + margin, my0 - margin, level)
    x0, y0 = math.floor(fx0), math.floor(fy0)
    x1, y1 = max(math.ceil(fx1), x0 + 1), max(math.ceil(fy1), y0 + 1)
    if x1 <= 0 or y1 <= 0 or x0 >= info["width"] or y0 >= info["height"]:
        raise ValueError("Region lies outside the satellite mosaic")
    image = load_region_px(x0, y0, x1 - x0, y1 - y0, level)

    a, _, _, _, e, _ = info["px_to_meters"]
    west, north = px_to_meters(x0, y0, level)
    east, south = px_to_meters(x1, y1, level)
    lat_s, lon_w = meters_to_latlon(west, south)
    lat_n, lon_e = meters_to_latlon(east, north)
    return image, {
        "level": level,
        "offset_px": (x0, y0),
        "size_px": (x1 - x0, y1 - y0),
        "valid_px": (max(0, -x0), max(0, -y0), min(x1, info["width"]) - x0, min(y1, info["height"]) - y0),
        "ground_m_per_px": a * cos_lat,
        "mercator_m_per_px": a,
        # Affine rows [a, b, c, d, e, f]: X = a*x + b*y + c, Y = d*x + e*y + f
        "px_to_meters": [a, 0.0, west, 0.0, e, north],
        "meters_to_px": [1 / a, 0.0, -west / a, 0.0, 1 / e, -north / e],
        "bounds_meters": (west, south, east, north),
        "bounds_latlon": (lat_s, lon_w, lat_n, lon_e),
    }


def region_latlon_to_px(transform: Dict[str, Any], lat: float, lon: float) -> Tuple[float, float]:
    """Lat/lon to (x, y) in an image returned by ``load_region``."""
    mx, my = latlon_to_meters(lat, lon)
    a, _, c, _, e, f = transform["px_to_meters"]
    return (mx - c) / a, (my - f) / e


def region_px_to_latlon(transform: Dict[str, Any], x: float, y: float) -> Tuple[float, float]:
    a, _, c, _, e, f = transform["px_to_meters"]
    return meters_to_latlon(a * x + c, e * y + f)
