"""Metadata and image checks shared by Street View capture and import."""

import io
import json
import math
import re
from urllib.parse import parse_qs, unquote, urlsplit
from pathlib import Path

from PIL import Image


MIN_CAPTURE_HFOV = 90.0
MAX_CAPTURE_HFOV = 129.0

# Known user-generated content (Photo Sphere / Street View Studio) pano_id prefixes and thumbnail hosts.
_UGC_PANO_PREFIXES = ("CAoS", "CIHM", "CIAB", "AF1Qip")
_UGC_THUMB_HOSTS = ("googleusercontent.com",)


_PANO_RE = re.compile(
    r"@(-?\d+\.\d+),(-?\d+\.\d+),(3a|\d+a)"
    r"(?:,([\d.]+)y)?(?:,(-?[\d.]+)h)?(?:,([\d.]+)t)?"
)


def non_google_street_view_reason(url: str) -> str | None:
    """Return a rejection reason if `url` is not an official Google Street View panorama, else None.

    Verified against live Google Maps Street View URLs:
    - Official Google Street View uses `!2e0!`, a <=24-char pano ID (typically 22 chars) without
      UGC prefixes, and official tile hosts (`streetviewpixels-pa.googleapis.com`, `geo*.ggpht.com`).
    - User-submitted Photo Spheres use `!2e10!`, 28+ char IDs (`CIAB...`, `CAoS...`, `CIHM...`,
      `AF1Qip...`), and `lh*.googleusercontent.com` thumbnail URLs.
    """
    pose = resolved_capture_pose(url)
    if pose is None:
        return "unresolved panorama URL"
    path = urlsplit(url or "").path
    pano_id = pose["pano_id"]
    pano_type = re.search(r"!2e(\d+)!", path)
    if not pano_type:
        return "missing Street View source flag (!2e0!)"
    if pano_type.group(1) != "0":
        return f"user-submitted or non-Google panorama (!2e{pano_type.group(1)}!)"
    if pano_id.startswith(_UGC_PANO_PREFIXES) or len(pano_id) > 24:
        return f"user-submitted panorama ID ({pano_id[:12]}...)"
    thumb = re.search(r"!6s([^!]+)", path)
    if thumb:
        thumb_host = (urlsplit(unquote(thumb.group(1))).hostname or "").lower()
        if any(thumb_host == h or thumb_host.endswith("." + h) for h in _UGC_THUMB_HOSTS):
            return f"user-submitted imagery host ({thumb_host})"
    return None


def is_google_street_view_url(url: str) -> bool:
    """True strictly for verified official Google Street View panoramas."""
    return non_google_street_view_reason(url) is None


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
        "pano_pitch": float(tilt) - 90 if tilt else None,
    }


def resolved_capture_pose(url):
    """Only accept a complete panorama path, never request parameters or 0a."""
    try:
        parts = urlsplit(url or "")
        if parts.hostname not in ("www.google.com", "google.com", "maps.google.com"):
            return None
        match = _PANO_RE.match(parts.path, len("/maps/"))
        if not parts.path.startswith("/maps/") or not match or int(match[3][:-1]) == 0:
            return None
        # Some Maps builds encode elevation (e.g. 244a) instead of 3a.
        identity = re.search(r"!1s([^!/]+)!", parts.path)
        if "!1e1!" not in parts.path or not identity:
            return None
        pose = parse_final_url(parts.path)
        pose["pano_id"] = identity[1]
        if (-90 <= pose["pano_lat"] <= 90 and -180 <= pose["pano_lng"] <= 180
                and 0 < pose["pano_fov"] < 180 and -90 <= pose["pano_pitch"] <= 90
                and math.isfinite(pose["pano_heading"])):
            return pose
    except (ValueError, TypeError):
        pass
    return None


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


def maps_viewport_angle(horizontal_fov, width, height):
    """Inverse of the observed Maps desktop y angle for a target horizontal span."""
    return math.degrees(2 * math.atan(math.tan(math.radians(horizontal_fov) / 2) / max(1, width / height)))


def embed_pose(data, pose):
    """Keep the resolved pose with the pixels even if CSV publication is interrupted."""
    with Image.open(io.BytesIO(data)) as image:
        w, h = image.size
        description = json.dumps(dict(pose, width=w, height=h,
                                      horizontal_fov=screenshot_horizontal_fov(pose["pano_fov"], w, h)))
        exif = Image.Exif()
        exif[270] = "SkopjeTexturizer " + description
        if image.format == "JPEG":
            # Insert APP1 without another lossy encode.
            payload = exif.tobytes()
            return data[:2] + bytes([255, 225]) + (len(payload) + 2).to_bytes(2, "big") + payload + data[2:]
        output = io.BytesIO()
        image.save(output, "PNG", exif=exif)
        return output.getvalue()


def matches_image_pose(path, pose):
    """Older screenshots only have a CSV. New ones must agree with it."""
    try:
        with Image.open(path) as image:
            description = image.getexif().get(270, "")
            if not str(description).startswith("SkopjeTexturizer "):
                return True
            saved = json.loads(description.split(" ", 1)[1])
            return (image.size == (saved["width"], saved["height"])
                    and all(saved[k] == v for k, v in pose.items()))
    except (OSError, KeyError, ValueError, TypeError):
        return False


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
