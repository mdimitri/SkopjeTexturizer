"""Application configuration and default paths for SkopjeTexturizer."""
from __future__ import annotations

import os
import platform
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
CACHE_DIR = BASE_DIR / "cache"
MASKS_DIR = CACHE_DIR / "masks"
TEXTURES_DIR = CACHE_DIR / "textures"
OSM_CACHE_DIR = CACHE_DIR / "osm"
SESSIONS_DIR = BASE_DIR / "saved_sessions"
DEMO_DATA_DIR = BASE_DIR / "demo_data" / "skopje_sample"

for _d in (CACHE_DIR, MASKS_DIR, TEXTURES_DIR, OSM_CACHE_DIR, SESSIONS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def default_data_dir() -> str:
    env_val = os.environ.get("SKOPJE_DATA_DIR")
    if env_val:
        return env_val
    if platform.system().lower().startswith("win"):
        return r"D:\SkopjeTexturizer\points_skopje_height_10k"
    # On non-Windows machines (or dev containers), default to demo_data if present
    return str(DEMO_DATA_DIR)


DEFAULT_YOLO_MODEL = os.environ.get("SKOPJE_YOLO_MODEL", "yolo26s-sem.pt")
OVERPASS_ENDPOINTS = [
    "https://overpass.openstreetmap.fr/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
