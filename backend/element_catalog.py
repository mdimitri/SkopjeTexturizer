"""Geometry-first regional facade element catalog with ten variants per type."""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, List

from .element_taxonomy import CATEGORY_GROUPS

VARIANTS_PER_CATEGORY = 10
EXPECTED_CATEGORY_COUNT = 800


def _slug(label: str) -> str:
    ascii_label = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", ascii_label.lower()).strip("_")


def _mount(label: str, family: str) -> str:
    roof_terms = ("roof", "chimney", "dormer", "ridge", "rooftop", "antenna", "satellite", "skylight", "weather vane")
    return "roof" if any(term in label.lower() for term in roof_terms) else "facade"


def _base_dimensions(family: str, label: str) -> tuple[float, float, float]:
    width, height, depth = {
        "window": (1.15, 1.35, 0.18),
        "door": (1.05, 2.2, 0.24),
        "projection": (1.55, 1.25, 1.0),
        "shade": (1.45, 0.9, 0.72),
        "roofline": (2.1, 0.42, 0.42),
        "trim": (1.5, 0.5, 0.20),
        "fixture": (0.50, 0.55, 0.36),
        "panel": (2.1, 1.3, 0.16),
        "relief": (1.35, 1.25, 0.55),
        "mass": (1.55, 1.3, 0.90),
    }[family]
    key = label.lower()
    if any(term in key for term in ("tall", "vertical", "tower", "column", "pier", "chimney", "slit")):
        width *= 0.68
        height *= 1.55
    if any(term in key for term in ("horizontal", "ribbon", "band", "course", "continuous", "long", "wide", "run")):
        width *= 1.55
        height *= 0.68
    if "narrow" in key:
        width *= 0.72
        height *= 1.12
    if "square" in key or any(term in key for term in ("round", "circular", "rosette")):
        side = (width + height) * 0.5
        width = height = side
    if any(term in key for term in ("deep", "projecting", "cantilever", "extrusion", "shell", "oversized", "overhang")):
        depth *= 1.35
    if any(term in key for term in ("shallow", "slender", "thin", "flush")):
        depth *= 0.72
    return width, height, depth


def _shape_code(category_id: str) -> int:
    return sum((index + 1) * ord(char) for index, char in enumerate(category_id)) % 997


def _model(category: Dict[str, Any], variant: int) -> Dict[str, Any]:
    base_w, base_h, base_d = _base_dimensions(category["family"], category["label"])
    seed = category["shape_code"]
    width = base_w * (0.76 + (variant - 1) * 0.046 + ((seed % 7) - 3) * 0.008)
    height = base_h * (0.76 + ((variant * 7 + seed) % 13) * 0.026)
    depth = base_d * (0.68 + ((variant * 5 + seed) % 13) * 0.045)
    return {
        "id": f"{category['id']}__v{variant:02d}",
        "category_id": category["id"],
        "category": category["label"],
        "group": category["group"],
        "family": category["family"],
        "variant": variant,
        "shape_code": seed,
        "label": f"{category['label']} — Variant {variant:02d}",
        "width": round(width, 3),
        "height": round(height, 3),
        "depth": round(depth, 3),
        "mount": category["mount"],
    }


ELEMENT_CATEGORIES: List[Dict[str, Any]] = []
for group_label, family, labels in CATEGORY_GROUPS:
    if len(labels) != 25:
        raise ValueError(f"Taxonomy group {group_label!r} must have 25 categories, got {len(labels)}")
    for label in labels:
        category_id = _slug(label)
        ELEMENT_CATEGORIES.append({
            "id": category_id,
            "label": label,
            "group": group_label,
            "family": family,
            "mount": _mount(label, family),
            "variant_count": VARIANTS_PER_CATEGORY,
            "shape_code": _shape_code(category_id),
        })

if len(ELEMENT_CATEGORIES) != EXPECTED_CATEGORY_COUNT:
    raise ValueError(f"Expected {EXPECTED_CATEGORY_COUNT} element categories, got {len(ELEMENT_CATEGORIES)}")
CATEGORY_BY_ID = {category["id"]: category for category in ELEMENT_CATEGORIES}
if len(CATEGORY_BY_ID) != EXPECTED_CATEGORY_COUNT:
    raise ValueError("Element category IDs must be unique")

ELEMENT_CATALOG: List[Dict[str, Any]] = [
    _model(category, variant)
    for category in ELEMENT_CATEGORIES
    for variant in range(1, VARIANTS_PER_CATEGORY + 1)
]
MODEL_BY_ID = {model["id"]: model for model in ELEMENT_CATALOG}
ELEMENT_BY_ID = MODEL_BY_ID


def get_element_categories() -> List[Dict[str, Any]]:
    return ELEMENT_CATEGORIES


def get_element_variants(category_id: str) -> List[Dict[str, Any]]:
    return [model for model in ELEMENT_CATALOG if model["category_id"] == category_id]


def get_element_catalog() -> List[Dict[str, Any]]:
    return ELEMENT_CATALOG
