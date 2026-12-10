"""Procedural low-poly facade element inventory (200 deterministic model variants)."""
from __future__ import annotations

from typing import Any, Dict, List


def _box(x: float, y: float, z: float, w: float, h: float, d: float, slot: str) -> Dict[str, Any]:
    return {"kind": "box", "position": [x, y, z], "size": [w, h, d], "slot": slot}


def _cylinder(x: float, y: float, z: float, radius: float, height: float, slot: str) -> Dict[str, Any]:
    return {
        "kind": "cylinder", "position": [x, y, z], "radius": radius,
        "height": height, "radial_segments": 6, "slot": slot,
    }


def _variant(category: str, index: int) -> Dict[str, Any]:
    """Build one named, measurable mesh recipe from a small set of low-poly parts."""
    style = index % 8
    assets: Dict[str, Dict[str, Any]] = {
        "window": {"width": 0.9 + (index % 5) * 0.12, "height": 1.05 + (index % 4) * 0.16, "depth": 0.20},
        "balcony": {"width": 1.35 + (index % 5) * 0.18, "height": 1.15 + (index % 3) * 0.12, "depth": 0.82 + (index % 4) * 0.12},
        "door": {"width": 0.82 + (index % 4) * 0.08, "height": 2.0 + (index % 3) * 0.12, "depth": 0.22},
        "antenna": {"width": 0.52 + (index % 4) * 0.12, "height": 1.65 + (index % 5) * 0.22, "depth": 0.42},
        "gutter": {"width": 0.18 + (index % 3) * 0.025, "height": 2.5 + (index % 4) * 0.3, "depth": 0.18},
        "roofing": {"width": 1.4 + (index % 4) * 0.2, "height": 0.62 + (index % 3) * 0.1, "depth": 1.15 + (index % 4) * 0.16},
        "shutter": {"width": 0.88 + (index % 4) * 0.1, "height": 1.15 + (index % 3) * 0.15, "depth": 0.16},
        "awning": {"width": 1.2 + (index % 4) * 0.18, "height": 0.72 + (index % 3) * 0.1, "depth": 0.65 + (index % 4) * 0.12},
    }
    asset = assets[category]
    w, h, d = asset["width"], asset["height"], asset["depth"]
    p: List[Dict[str, Any]] = []

    if category == "window":
        t = 0.055 + (style % 3) * 0.012
        p.extend([
            _box(0, -h / 2 + t / 2, 0, w, t, d, "trim"),
            _box(0, h / 2 - t / 2, 0, w, t, d, "trim"),
            _box(-w / 2 + t / 2, 0, 0, t, h, d, "trim"),
            _box(w / 2 - t / 2, 0, 0, t, h, d, "trim"),
            _box(0, 0, -d * 0.22, w - 2 * t, h - 2 * t, d * 0.38, "glass"),
            _box(0, -h / 2 - 0.045, d * 0.1, w + 0.08, 0.08, d * 1.3, "body"),
        ])
        if style % 2 == 0:
            p.append(_box(0, 0, d * 0.28, 0.035, h - 2 * t, 0.025, "trim"))
        if style % 3 == 0:
            p.append(_box(0, 0, d * 0.30, w - 2 * t, 0.035, 0.025, "trim"))
    elif category == "balcony":
        rail = 0.055
        p.extend([
            _box(0, -h / 2 + 0.08, d * 0.30, w, 0.16, d, "body"),
            _box(0, h * 0.18, d * 0.72, w, rail, 0.08, "metal"),
            _box(-w / 2 + rail / 2, 0, d * 0.48, rail, h * 0.36, d * 0.55, "metal"),
            _box(w / 2 - rail / 2, 0, d * 0.48, rail, h * 0.36, d * 0.55, "metal"),
        ])
        posts = 3 + style % 5
        for i in range(posts):
            x = -w / 2 + (i + 1) * w / (posts + 1)
            p.append(_box(x, -h * 0.06, d * 0.72, rail * 0.65, h * 0.25, 0.055, "metal"))
    elif category == "door":
        t = 0.065
        p.extend([
            _box(-w / 2 + t / 2, 0, 0, t, h, d, "trim"),
            _box(w / 2 - t / 2, 0, 0, t, h, d, "trim"),
            _box(0, h / 2 - t / 2, 0, w, t, d, "trim"),
            _box(0, 0, -d * 0.2, w - 2 * t, h - t, d * 0.48, "body"),
            _cylinder(w * 0.28, -h * 0.03, d * 0.30, 0.035, 0.035, "metal"),
        ])
        if style % 3 != 0:
            p.append(_box(0, h * 0.16, d * 0.08, w * 0.48, 0.045, 0.035, "trim"))
    elif category == "antenna":
        p.extend([
            _cylinder(0, 0, 0, 0.045, h, "metal"),
            _box(0, h * (0.18 + 0.08 * (style % 4)), 0, w, 0.045, 0.045, "metal"),
            _box(0, h * (0.56 + 0.06 * (style % 3)), 0, w * 0.7, 0.035, 0.035, "metal"),
            _box(0, -h / 2 + 0.12, 0, w * 0.52, 0.20, d * 0.48, "body"),
        ])
    elif category == "gutter":
        p.append(_cylinder(-w * 0.2 if style % 2 == 0 else w * 0.2, 0, 0, w * 0.19, h, "metal"))
        for j in range(3):
            p.append(_box(0, -h * 0.34 + j * h * 0.34, d * 0.13, w * 0.68, 0.045, 0.06, "trim"))
    elif category == "roofing":
        p.extend([
            _box(0, -h * 0.20, 0, w, h * 0.35, d, "body"),
            _box(-w * 0.25, h * 0.06, 0, w * 0.58, h * 0.28, d * 0.46, "roof"),
            _box(w * 0.25, h * 0.06, 0, w * 0.58, h * 0.28, d * 0.46, "roof"),
            _box(0, h * 0.25, 0, 0.075, 0.07, d * 0.98, "trim"),
        ])
        for j in range(2 + style % 3):
            p.append(_box(0, -h * 0.02 + j * 0.055, d * 0.18, w * 0.98, 0.018, d * 0.72, "trim"))
    elif category == "shutter":
        p.extend([
            _box(-w * 0.32, 0, 0, w * 0.32, h, d, "body"),
            _box(w * 0.32, 0, 0, w * 0.32, h, d, "body"),
            _box(0, 0, -d * 0.2, w * 0.52, h * 0.86, d * 0.4, "glass"),
        ])
        for j in range(4 + style % 5):
            y = -h * 0.42 + j * h * 0.84 / max(1, 3 + style % 4)
            p.append(_box(0, y, d * 0.3, w * 0.68, 0.035, 0.04, "trim"))
    elif category == "awning":
        p.extend([
            _box(0, 0.04, d * 0.24, w, 0.11, d * 0.56, "body"),
            _box(0, -h * 0.28, d * 0.48, w, h * 0.42, d * 0.12, "trim"),
            _box(-w * 0.40, -h * 0.30, d * 0.15, 0.045, h * 0.48, 0.045, "metal"),
            _box(w * 0.40, -h * 0.30, d * 0.15, 0.045, h * 0.48, 0.045, "metal"),
        ])
        for j in range(3 + style % 4):
            x = -w * 0.44 + j * w * 0.88 / max(1, 2 + style % 3)
            p.append(_box(x, -h * 0.28, d * 0.55, w * 0.04, h * 0.42, 0.13, "body"))

    return {
        "id": f"{category}_{index + 1:03d}",
        "category": category,
        "label": f"{category.title()} {index + 1:02d}",
        "variant": index,
        "width": round(w, 3), "height": round(h, 3), "depth": round(d, 3),
        "mount": "roof" if category in {"antenna", "roofing"} else "facade",
        "parts": p,
    }


def get_element_catalog() -> List[Dict[str, Any]]:
    """Return the complete 200-model library in stable display order."""
    counts = {
        "window": 54, "balcony": 36, "door": 26, "antenna": 18,
        "gutter": 18, "roofing": 24, "shutter": 12, "awning": 12,
    }
    return [
        _variant(category, i)
        for category, count in counts.items()
        for i in range(count)
    ]


ELEMENT_CATALOG = get_element_catalog()
ELEMENT_BY_ID = {item["id"]: item for item in ELEMENT_CATALOG}
