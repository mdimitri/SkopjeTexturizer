"""What the satellite mosaic says about buildings: how far the image leans, where the roof is, and its volumes.

    .venv\\Scripts\\python.exe -m backend.grammar.satellite          # measure the lean, write data/50_satellite.json

The picture was not taken straight down, so a roof appears moved from its footprint by (height x lean).
``lean`` is metres east and north per metre of height. It is measured, not assumed: the outlines of buildings
whose height is known are slid over the image until their edges fit best, many buildings together.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

try:
    from .. import satellite_tiles as tiles
except ImportError:  # no satellite image on this machine: every lookup then says that it found nothing
    tiles = None
from ..config import CACHE_DIR

CONFIG = Path(__file__).with_name("data") / "50_satellite.json"
STEP = 0.45       # metres between tried positions
REACH = 14.0      # metres a roof may appear away from its footprint
SMALLEST = 60.0   # square metres
EARTH_RADIUS_M = 6378137.0


@dataclass
class Window:
    """Part of the mosaic around a building, with a way from local metres (east, north) to its pixels."""

    image: np.ndarray
    x0: float
    y0: float
    origin: Tuple[float, float]   # lat, lon of local (0, 0)
    metres: float                 # ground metres per pixel

    def px(self, points: np.ndarray) -> np.ndarray:
        x, y = tiles.latlon_to_px(*self.origin)
        points = np.asarray(points, float)
        return np.stack([x - self.x0 + points[..., 0] / self.metres, y - self.y0 - points[..., 1] / self.metres], -1)


def outline(latlon: Sequence[Sequence[float]]) -> Tuple[Tuple[float, float], np.ndarray]:
    """Centre (lat, lon) and the footprint in metres east and north of it."""
    points = np.asarray(latlon, float)
    if len(points) > 1 and np.abs(points[0] - points[-1]).max() < 1e-7:
        points = points[:-1]
    lat, lon = points.mean(0)
    north = (points[:, 0] - lat) * math.radians(1) * EARTH_RADIUS_M
    east = (points[:, 1] - lon) * math.radians(1) * EARTH_RADIUS_M * math.cos(math.radians(lat))
    return (float(lat), float(lon)), np.stack([east, north], 1)


def window(origin: Tuple[float, float], radius: float) -> Optional[Window]:
    """Square cut of the mosaic, or None when it would leave the mosaic."""
    if tiles is None:
        return None
    x, y = tiles.latlon_to_px(*origin)
    info = tiles.load_index()["levels"][0]
    metres = info["px_to_meters"][0] * math.cos(math.radians(origin[0]))
    half = math.ceil(radius / metres)
    x0, y0 = math.floor(x) - half, math.floor(y) - half
    if x0 < 0 or y0 < 0 or x0 + 2 * half > info["width"] or y0 + 2 * half > info["height"]:
        return None
    return Window(tiles.load_region_px(x0, y0, 2 * half, 2 * half), x0, y0, origin, metres)


def edge_field(image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    lab = cv2.GaussianBlur(cv2.cvtColor(image, cv2.COLOR_RGB2LAB), (0, 0), 1.5).astype(np.float32)
    gx = np.stack([cv2.Sobel(lab[..., c], cv2.CV_32F, 1, 0) for c in range(3)], -1)
    gy = np.stack([cv2.Sobel(lab[..., c], cv2.CV_32F, 0, 1) for c in range(3)], -1)
    scale = np.sqrt((gx ** 2 + gy ** 2).sum(-1))
    level = cv2.GaussianBlur(scale, (0, 0), 25) + 4  # so one bright road doesn't outvote the roof
    return gx / level[..., None], gy / level[..., None]


def offsets() -> np.ndarray:
    n = int(REACH / STEP)
    return np.arange(-n, n + 1) * STEP


def outline_response(shape: np.ndarray, win: Window) -> np.ndarray:
    """How strongly image edges follow the outline for every shift: rows are north, columns are east."""
    gx, gy = edge_field(win.image)
    points, normals = [], []
    for a, b in zip(shape, np.roll(shape, -1, 0)):
        length = float(np.hypot(*(b - a)))
        if length < 2:
            continue
        n = max(2, int(length / 0.5))
        t = (np.arange(n) + 0.5) / n
        points.append(a + t[:, None] * (b - a))
        normals.append(np.repeat([[(b - a)[1] / length, (b - a)[0] / length]], n, 0))  # image y points south
    steps = offsets()
    if not points:
        return np.zeros((len(steps), len(steps)))
    at, normal = win.px(np.concatenate(points)), np.concatenate(normals)
    out = np.zeros((len(steps), len(steps)), np.float32)
    for i, north in enumerate(steps):
        xs = (at[:, 0][None] + steps[:, None] / win.metres).astype(np.float32)
        ys = np.repeat((at[:, 1] - north / win.metres)[None], len(steps), 0).astype(np.float32)
        ex, ey = (cv2.remap(g, xs, ys, cv2.INTER_LINEAR) for g in (gx, gy))
        ex, ey = (e.reshape(*xs.shape, 3) for e in (ex, ey))
        along = np.abs(ex * normal[:, 0][None, :, None] + ey * normal[:, 1][None, :, None]).sum(-1)
        out[i] = np.minimum(along, 2.5).mean(1)
    return (out - out.mean()) / (out.std() + 1e-6)


def at_lean(response: np.ndarray, height: float, east: np.ndarray, north: np.ndarray) -> np.ndarray:
    """Response at the shift that each lean gives a roof of this height; 0 where that is out of reach."""
    n = (len(response) - 1) / 2
    x = (np.asarray(east) * height / STEP + n).astype(np.float32)
    y = (np.asarray(north) * height / STEP + n).astype(np.float32)
    return cv2.remap(response, np.atleast_2d(x), np.atleast_2d(y), cv2.INTER_LINEAR, borderValue=0)


# --- measuring the lean --------------------------------------------------------------------------------

def known_heights() -> List[Dict[str, Any]]:
    """Cached OSM buildings with a stated number of levels, plus those whose height v1 matched to street photos."""
    found: Dict[str, Dict[str, Any]] = {}

    def add(name: str, latlon: Sequence[Sequence[float]], height: float) -> None:
        origin, shape = outline(latlon)
        if len(shape) >= 3 and cv2.contourArea(shape.astype(np.float32)) >= SMALLEST:
            found[name] = {"id": name, "origin": origin, "shape": shape, "height": height}

    extra = CACHE_DIR / "grammar" / "osm_levels.json"  # every building with levels in the mosaic, if downloaded
    for path in [*(CACHE_DIR / "osm").glob("osm_buildings_*.json"), *([extra] if extra.exists() else [])]:
        items = json.loads(path.read_text(encoding="utf-8")).get("elements", [])
        nodes = {n["id"]: (n["lat"], n["lon"]) for n in items if n.get("type") == "node"}
        for item in items:
            levels = item.get("tags", {}).get("building:levels", "").split(";")[0].replace(",", ".")
            if item.get("type") == "way" and levels.replace(".", "", 1).isdigit() and float(levels) >= 1:
                add(f"osm_{item['id']}", [nodes[n] for n in item["nodes"] if n in nodes], 3.0 * float(levels) + 0.6)
    for path in (CACHE_DIR / "grammar" / "v1").glob("*.json"):
        for b in json.loads(path.read_text(encoding="utf-8"))["buildings"]:
            if b.get("estimated_height") and b.get("height_confidence", 0) > 0:
                add(b["id"], b["footprint_latlon"], b["height"])
    return list(found.values())


LEANS = np.arange(-0.6, 0.601, 0.02)


def lean_votes(building: Dict[str, Any]) -> Optional[np.ndarray]:
    """Score for every (north, east) lean from one building."""
    win = window(building["origin"], float(np.abs(building["shape"]).max()) + REACH + 4)
    if win is None:
        return None
    east, north = np.meshgrid(LEANS, LEANS)
    return at_lean(outline_response(building["shape"], win), building["height"], east, north)


def best_lean(votes: Sequence[np.ndarray], weights: Sequence[float]) -> Tuple[float, float]:
    total = cv2.GaussianBlur(sum(v * w for v, w in zip(votes, weights)), (0, 0), 1.0)
    i, j = np.unravel_index(int(total.argmax()), total.shape)
    return float(LEANS[j]), float(LEANS[i])


WEST, EAST = 21.36, 21.49   # longitudes at which the lean is written down; straight lines in between and beyond


def lean_line(knots: Sequence[float], lon: Any) -> Tuple[Any, Any]:
    """(east, north) lean at a longitude from its values at WEST and EAST."""
    t = (np.asarray(lon) - WEST) / (EAST - WEST)
    return knots[0] + (knots[1] - knots[0]) * t, knots[2] + (knots[3] - knots[2]) * t


def fit_line(rows: Sequence[Dict[str, Any]], tries: int = 4000, seed: int = 0) -> Tuple[List[float], float]:
    """The straight-line lean that the most buildings agree with, weighted by height."""
    rng = np.random.default_rng(seed)
    lon = np.array([r["lon"] for r in rows])
    stack = np.stack([r["votes"] for r in rows])
    weight = np.array([r["height"] for r in rows])
    weight = weight / weight.sum()
    n = len(LEANS)

    def score(k: np.ndarray) -> float:
        east, north = lean_line(k, lon)
        x, y = (east - LEANS[0]) / 0.02, (north - LEANS[0]) / 0.02
        ok = (x >= 0) & (y >= 0) & (x < n - 1) & (y < n - 1)
        i, j = np.clip(y.round().astype(int), 0, n - 1), np.clip(x.round().astype(int), 0, n - 1)
        return float((stack[np.arange(len(rows)), i, j] * ok * weight).sum())

    best, at = -9.0, np.zeros(4)
    for k in range(tries):
        trial = rng.uniform(-0.45, 0.45, 4) if k < tries // 2 else at + rng.normal(0, 0.06 if k < 0.8 * tries else 0.02, 4)
        value = score(trial)
        if value > best:
            best, at = value, trial
    return [round(float(v), 4) for v in at], best


def measure(min_height: float = 12.0) -> Dict[str, Any]:
    """Fit the lean, and refit on resampled buildings to see how far it can be trusted."""
    rows = []
    for b in known_heights():
        votes = lean_votes(b) if b["height"] >= min_height else None
        if votes is not None:
            rows.append({"lon": b["origin"][1], "height": b["height"], "votes": cv2.GaussianBlur(votes, (0, 0), 1.0)})
    knots, agreement = fit_line(rows)
    rng = np.random.default_rng(1)
    again = np.array([fit_line([rows[k] for k in rng.integers(0, len(rows), len(rows))], 2500, n)[0] for n in range(40)])
    lons = np.round(np.arange(21.36, 21.491, 0.01), 3)
    table = []
    for lon in lons:
        east, north = lean_line(knots, lon)
        spread = np.hypot(*(np.array(lean_line(again.T, lon)) - [[east], [north]]))
        table.append({"lon": float(lon), "lean_east": round(float(east), 3), "lean_north": round(float(north), 3),
                      "degrees": round(math.degrees(math.atan(math.hypot(east, north))), 1),
                      "plus_minus": round(float(np.percentile(spread, 80)), 3),
                      "buildings": int(sum(abs(r["lon"] - lon) < 0.005 for r in rows))})
    # A plain "straight down" picture, on the same buildings.
    n = len(LEANS) // 2
    weight = np.array([r["height"] for r in rows])
    flat = float(np.average([r["votes"][n, n] for r in rows], weights=weight))
    return {"buildings": len(rows), "lean_line": {"west": WEST, "east": EAST, "values": knots},
            "agreement": round(agreement, 3), "agreement_if_straight_down": round(flat, 3), "table": table}


# --- shadows --------------------------------------------------------------------------------------------

def shade(image: np.ndarray) -> np.ndarray:
    """1 where the ground lies in shadow: dark, and bluer than the sunlit surroundings."""
    lab = cv2.cvtColor(cv2.GaussianBlur(image, (0, 0), 1.0), cv2.COLOR_RGB2LAB).astype(np.float32)
    light = lab[..., 0]
    limit = 0.5 * (np.percentile(light, 10) + np.percentile(light, 60))
    return ((light < limit) & (lab[..., 2] < 133)).astype(np.float32)


def swept(shape: np.ndarray, move: Sequence[float]) -> np.ndarray:
    """Outline of a footprint dragged along a vector."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    parts = [Polygon([a, b, b + move, a + move]).buffer(0) for a, b in zip(shape, np.roll(shape, -1, 0))]
    area = unary_union([Polygon(shape).buffer(0), *parts]).buffer(0.01)
    area = max(area.geoms, key=lambda g: g.area) if hasattr(area, "geoms") else area
    return np.asarray(area.exterior.coords)


def fill(win: Window, points: np.ndarray) -> np.ndarray:
    mask = np.zeros(win.image.shape[:2], np.uint8)
    cv2.fillPoly(mask, [np.round(win.px(points)).astype(np.int32)], 1)
    return mask > 0


def shadow_score(win: Window, dark: np.ndarray, shape: np.ndarray, height: float, sun: np.ndarray, lean: np.ndarray) -> float:
    """Shade where this sun and height would put it, minus shade just beyond."""
    body = fill(win, swept(shape, lean * height))
    inside = fill(win, swept(shape, sun * height)) & ~body
    beyond = fill(win, swept(shape, sun * (height + 5))) & ~fill(win, swept(shape, sun * (height + 0.8))) & ~body
    if inside.sum() < 30 or beyond.sum() < 10:
        return 0.0
    return float(dark[inside].mean() - dark[beyond].mean())


def find_sun(knots: Sequence[float], limit: int = 60) -> Dict[str, Any]:
    """Shadow vector (metres east and north per metre of height), from the taller buildings together."""
    rows = []
    for b in sorted(known_heights(), key=lambda b: -b["height"]):
        win = window(b["origin"], float(np.abs(b["shape"]).max()) + 2.2 * b["height"])
        if win is not None and b["height"] <= 60:
            rows.append((win, shade(win.image), b["shape"], b["height"], np.array(lean_line(knots, b["origin"][1]))))
        if len(rows) == limit:
            break

    def grid(angles: Sequence[float], lengths: Sequence[float]) -> Tuple[float, float, float, np.ndarray]:
        best = (-9.0, 0.0, 0.0, np.zeros(0))
        for angle in angles:
            for length in lengths:
                sun = length * np.array([math.sin(math.radians(angle)), math.cos(math.radians(angle))])
                each = np.array([shadow_score(w, d, s, h, sun, k) for w, d, s, h, k in rows])
                if each.mean() > best[0]:
                    best = (float(each.mean()), angle, length, each)
        return best

    _, angle, length, _ = grid(range(-100, 101, 10), (0.5, 0.8, 1.1, 1.4, 1.8))
    score, angle, length, each = grid(np.arange(angle - 8, angle + 9, 2), length * np.linspace(0.75, 1.25, 11))
    return {"shadow_direction_deg": round(float(angle), 1), "shadow_per_metre": round(float(length), 3),
            "sun_elevation_deg": round(math.degrees(math.atan(1 / length)), 1), "score": round(score, 3),
            "buildings": len(rows), "agree": int((each > 0.2).sum())}


def sun_vector() -> np.ndarray:
    sun = config()["sun"]
    angle = math.radians(sun["shadow_direction_deg"])
    return sun["shadow_per_metre"] * np.array([math.sin(angle), math.cos(angle)])


def lean_at(lon: float) -> np.ndarray:
    return np.array(lean_line(config()["lean_line"]["values"], lon), float)


def height_profile(latlon: Sequence[Sequence[float]], expected: float = 25.0, step: float = 1.0, highest: float = 60.0) -> Dict[str, Any]:
    """Height of the skyline along a building, read from how far its shadow reaches.

    Returns positions across the shadow direction, the height at each (NaN where the shadow falls on something
    that hides its tip), and the footprint edge point each reading starts from.
    """
    origin, shape = outline(latlon)
    sun, lean = sun_vector(), lean_at(origin[1])
    win = window(origin, float(np.abs(shape).max()) + highest * float(np.hypot(*sun)) + 4)
    if win is None:
        return {"across": [], "height": [], "start": []}
    dark = shade(win.image)
    along = sun / np.hypot(*sun)
    across = np.array([along[1], -along[0]])
    from shapely.geometry import LineString, Polygon
    body = Polygon(shape).buffer(0)
    spread = shape @ across
    positions = np.arange(spread.min() + step / 2, spread.max(), step)
    reach = np.arange(0.5, highest * np.hypot(*sun), 0.25)
    heights, starts = [], []
    for p in positions:
        line = body.intersection(LineString([across * p - along * 500, across * p + along * 500]))
        if line.is_empty:
            heights.append(math.nan)
            starts.append([math.nan, math.nan])
            continue
        x0, y0, x1, y1 = line.bounds
        ends = np.array([[x0, y0], [x1, y1], [x0, y1], [x1, y0]])
        start = ends[np.argmax(ends @ along)]
        at = win.px(start + reach[:, None] * along).astype(np.float32)
        run = cv2.remap(dark, at[:, 0][None], at[:, 1][None], cv2.INTER_LINEAR)[0] > 0.5
        # The leaning building covers the first stretch of its own shadow; small gaps are cars or lit trees.
        hidden = max(0.0, float(lean @ along)) * expected * 1.2 + 2
        gap, last, length = 0.0, 0.0, 0.0
        for distance, is_dark in zip(reach, run):
            if is_dark:
                last, gap = distance, 0.0
            elif distance > hidden:
                gap += 0.25
                if gap > 2.0:
                    break
            length = last
        heights.append(length / float(np.hypot(*sun)) if length > max(2.0, 0.6 * hidden) else math.nan)
        starts.append(start.tolist())
    return {"across": positions.tolist(), "height": heights, "start": starts}


def steps(latlon: Sequence[Sequence[float]], expected: float, levels: Optional[float] = None, least: float = 5.0, rise: float = 4.0) -> List[Dict[str, float]]:
    """Slabs of different height across a building, or [] when the shadow doesn't clearly show any.

    Each slab: ``from`` and ``to`` in metres across the shadow direction, and ``height``.
    """
    profile = height_profile(latlon, expected)
    at, high = np.array(profile["across"], float), np.array(profile["height"], float)
    good = np.isfinite(high)
    if len(at) < 3 * least or good.mean() < 0.6:
        return []
    high = np.interp(at, at[good], high[good])
    # Cars and trees shorten single readings, so follow the upper side of each neighbourhood.
    smooth = np.array([np.percentile(high[max(0, k - 2):k + 3], 60) for k in range(len(high))])
    n, size = len(at), int(round(least / (at[1] - at[0])))
    best, back = [0.0] + [math.inf] * n, [0] * (n + 1)
    for end in range(size, n + 1):
        for start in range(0, end - size + 1):
            if not math.isfinite(best[start]):
                continue
            part = smooth[start:end]
            price = float(np.minimum(np.abs(part - np.median(part)), 12).sum()) + 14.0
            if best[start] + price < best[end]:
                best[end], back[end] = best[start] + price, start
    cuts, end = [], n
    while end > 0:
        cuts.append((back[end], end))
        end = back[end]
    slabs: List[Dict[str, float]] = []
    half = (at[1] - at[0]) / 2
    for start, end in cuts[::-1]:
        part = smooth[start:end]
        slab = {"from": float(at[start] - half), "to": float(at[end - 1] + half), "height": float(np.median(part)), "spread": float(np.abs(part - np.median(part)).mean())}
        if slabs and abs(slabs[-1]["height"] - slab["height"]) < 2.5:
            slabs[-1]["to"] = slab["to"]
        else:
            slabs.append(slab)
    # At the two ends the ray starts beside the building rather than behind it and reads too low.
    while len(slabs) > 2 and slabs[0]["height"] < 7:
        slabs[1]["from"] = slabs.pop(0)["from"]
    while len(slabs) > 2 and slabs[-1]["height"] < 7:
        slabs[-2]["to"] = slabs.pop()["to"]
    # A short dip between two higher slabs is a lit car park or a tree, not a notch in the building.
    k = 1
    while k < len(slabs) - 1:
        if slabs[k]["height"] < min(slabs[k - 1]["height"], slabs[k + 1]["height"]) and slabs[k]["to"] - slabs[k]["from"] < 8:
            slabs[k - 1]["to"] = slabs.pop(k)["to"]
        else:
            k += 1
    heights = [s["height"] for s in slabs]
    top = int(np.argmax(heights))
    climbs = all(a < b for a, b in zip(heights[:top], heights[1:top + 1])) and all(a > b for a, b in zip(heights[top:], heights[top + 1:]))
    steady = float(np.mean([s["spread"] for s in slabs]))
    if (len(slabs) < 5 or not climbs or max(heights) - min(heights) < 2 * rise or steady > 2.5
            or max(heights[0], heights[-1]) > 0.6 * max(heights) or slabs[-1]["to"] - slabs[0]["from"] < 35
            or levels and max(heights) > 3 * levels + 6):
        return []  # only terraced blocks, low at both ends with one peak, are clear enough to trust
    return slabs


def shadow_height(latlon: Sequence[Sequence[float]]) -> Optional[float]:
    """One height for the building: the upper middle of its shadow profile, or None when too little is seen."""
    heights = np.array(height_profile(latlon)["height"], float)
    heights = heights[np.isfinite(heights)]
    return float(np.percentile(heights, 85)) if len(heights) >= 5 else None


# --- roofs ----------------------------------------------------------------------------------------------

def roof_image(latlon: Sequence[Sequence[float]], height: float, scale: float = 6.0) -> Optional[Tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Roof seen in the footprint's own frame with the lean taken out: (image, inside mask, outline in metres)."""
    origin, shape = outline(latlon)
    win = window(origin, float(np.abs(shape).max()) + abs(height) + 4)
    if win is None:
        return None
    low, high = shape.min(0) - 2, shape.max(0) + 2
    cols, rows = ((high - low) * scale).astype(int)
    east = low[0] + (np.arange(cols) + 0.5) / scale
    north = high[1] - (np.arange(rows) + 0.5) / scale
    grid = np.stack(np.meshgrid(east, north), -1) + lean_at(origin[1]) * height
    at = win.px(grid).astype(np.float32)
    image = cv2.remap(win.image, at[..., 0], at[..., 1], cv2.INTER_LINEAR)
    mask = np.zeros((rows, cols), np.uint8)
    cv2.fillPoly(mask, [np.round((shape - [low[0], high[1]]) * [scale, -scale]).astype(np.int32)], 1)
    return image, mask > 0, shape


def roof_colors(latlon: Sequence[Sequence[float]], height: float, count: int = 3) -> List[Dict[str, Any]]:
    """Main roof colours and the share of the roof each covers."""
    found = roof_image(latlon, height)
    if found is None:
        return []
    image, mask, _ = found
    pixels = image[cv2.erode(mask.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0].astype(np.float32)
    if len(pixels) < 50:
        return []
    count = min(count, len(pixels))
    cv2.setRNGSeed(0)
    _, labels, centers = cv2.kmeans(pixels, count, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 2, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(labels.ravel(), minlength=count) / len(labels)
    return [{"color": [int(round(v)) for v in centers[k]], "share": round(float(share[k]), 3)} for k in np.argsort(-share)]


@lru_cache(maxsize=1)
def config() -> Dict[str, Any]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def main() -> None:
    result = measure()
    print(result["buildings"], "buildings; agreement", result["agreement"], "against", result["agreement_if_straight_down"], "for straight down")
    for row in result["table"]:
        print(row)
    sun = find_sun(result["lean_line"]["values"])
    print(sun)
    # The lean matters once the roof of an ordinary five-storey block moves by more than 2.5 m.
    heavy = [row["lon"] for row in result["table"] if math.hypot(row["lean_east"], row["lean_north"]) * 15.6 > 2.5]
    CONFIG.write_text(json.dumps({
        "note": "Measured by backend.grammar.satellite from OSM footprints with known heights; rerun it to update.",
        "significant_lean_west_of": max(heavy) if heavy else None, **result, "sun": sun}, indent=1) + "\n", encoding="utf-8")
    config.cache_clear()


if __name__ == "__main__":
    main()
