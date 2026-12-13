"""Metadata and image checks shared by Street View capture and import."""

import math
import re
from urllib.parse import parse_qs, urlsplit
from pathlib import Path

from PIL import Image


_PANO_RE = re.compile(
    r"@(-?\d+\.\d+),(-?\d+\.\d+),(3a|\d+a)"
    r"(?:,([\d.]+)y)?(?:,(-?[\d.]+)h)?(?:,([\d.]+)t)?"
)


def parse_final_url(url):
    match = _PANO_RE.search(url)
    if not match:
        return None
    lat, lon, mode, fov, heading, tilt = match.groups()
    if mode != "3a" and "!1e1!" not in url:
        return None
    return {
        "pano_lat": float(lat),
        "pano_lng": float(lon),
        "pano_fov": float(fov) if fov else None,
        "pano_heading": float(heading) if heading else None,
        # Maps' final URL measures tilt from straight down (90 is level).
        "pano_pitch": round(float(tilt) - 90, 2) if tilt else None,
    }


def requested_view(url):
    """Recognize the app's Maps link when Chrome keeps it after rendering.

    These are requested coordinates and horizontal FOV, never a snapped pose.
    """
    try:
        parts = urlsplit(url or "")
        if parts.hostname not in ("www.google.com", "google.com") or parts.path.rstrip("/") != "/maps/@":
            return None
        query = parse_qs(parts.query)
        if query.get("api") != ["1"] or query.get("map_action") != ["pano"]:
            return None
        lat, lon = map(float, query["viewpoint"][0].split(","))
        heading, pitch, fov = (float(query[k][0]) for k in ("heading", "pitch", "fov"))
        if (-90 <= lat <= 90 and -180 <= lon <= 180 and math.isfinite(heading)
                and -90 <= pitch <= 90 and 0 < fov < 180):
            return lat, lon, heading, pitch, fov
    except (ValueError, KeyError):
        pass
    return None


def screenshot_horizontal_fov(url_fov: float, width: int, height: int) -> float:
    """Convert the Maps viewport angle to the screenshot's horizontal FOV."""
    return math.degrees(2 * math.atan(math.tan(math.radians(url_fov) / 2) * max(1, width / height)))


def inspect_capture_image(path: Path):
    """Return decoded dimensions and whether the screenshot is nearly black."""
    try:
        with Image.open(path) as image:
            histogram = image.convert("L").histogram()
            pixels = image.width * image.height
            dark_fraction = sum(histogram[:12]) / pixels
            mean_luminance = sum(level * count for level, count in enumerate(histogram)) / pixels
            return image.width, image.height, dark_fraction >= 0.98 and mean_luminance < 8
    except (OSError, ValueError):
        return None
