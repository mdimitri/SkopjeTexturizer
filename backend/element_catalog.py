"""Curated 200-type facade taxonomy with 20 low-poly model variants per type."""
from __future__ import annotations

import re
from typing import Any, Dict, List


# The terms are grouped by architectural function. Each named type is an asset
# category; its 20 model variants change proportions and detailing.
CATEGORY_GROUPS = [
    ("Windows and glazing", "window", [
        "Double-hung sash window", "Single-hung sash window", "Casement window", "Awning window", "Hopper window",
        "Sliding window", "Tilt-turn window", "Pivot window", "Fixed picture window", "Ribbon window",
        "Clerestory window", "Corner window", "Bay window", "Bow window", "Oriel window", "Dormer window",
        "Transom window", "Fanlight", "Sidelight", "Louvered window", "Jalousie window", "Steel-sash window",
        "Leaded-glass window", "Stained-glass window", "Rose window", "Oculus window", "Round-arch window",
        "Pointed-arch window", "Palladian window", "Venetian window", "Glass-block window", "Storm window",
        "Insect-screen window", "Window grille", "Window security guard",
    ]),
    ("Doors and entrances", "door", [
        "Panel entry door", "Flush entry door", "Glazed entry door", "French-door pair", "Sliding patio door",
        "Folding bi-fold door", "Pivot entry door", "Dutch split door", "Revolving door", "Storefront door",
        "Carriage-house door", "Sectional garage door", "Louvered door", "Arched doorway surround",
        "Rectangular doorway surround", "Portico entrance", "Columned portico", "Entrance porch", "Covered stoop",
        "Recessed entrance portal", "Pedimented entrance", "Architrave entry surround", "Door hood",
        "Entrance canopy", "Fanlight-and-sidelight entrance",
    ]),
    ("Balconies and outdoor rooms", "projection", [
        "Juliet balcony", "Cantilever balcony", "Supported balcony", "Wrought-iron balcony",
        "Stone-balustrade balcony", "Glass-balustrade balcony", "Concrete-slab balcony", "Wraparound balcony",
        "Corner balcony", "Recessed balcony", "Loggia", "Veranda", "Wraparound veranda", "Screened veranda",
        "Front porch", "Side porch", "Exterior gallery", "Facade terrace", "Roof-terrace guardrail", "Pergola",
        "Colonnade", "Arcade", "Oriel gallery", "Exterior fire escape", "Straight exterior stair",
        "Switchback exterior stair", "Spiral exterior stair", "Exterior landing", "Balcony canopy", "Sunroom enclosure",
    ]),
    ("Tendas, awnings and screens", "shade", [
        "Tenda fixed textile awning", "Retractable fabric awning", "Fixed canvas awning", "Striped storefront awning",
        "Retractable metal awning", "Steel canopy", "Glass canopy", "Polycarbonate canopy", "Tensile shade canopy",
        "Entrance marquise", "Barrel-vaulted canopy", "Louvered brise-soleil", "Vertical solar fins",
        "Horizontal sunshade", "Egg-crate sunscreen", "Exterior roller shutter", "Folding shutter",
        "Hinged louver shutter", "Sliding privacy screen", "Decorative lattice screen",
    ]),
    ("Roof edge and rainwater", "roofline", [
        "Eaves gutter", "Box gutter", "Downspout", "Rain chain", "Conductor head", "Scupper", "Roof drip flashing",
        "Parapet coping", "Metal coping cap", "Fascia board", "Soffit panel", "Bargeboard", "Verge trim",
        "Eaves overhang", "Exposed rafter tails", "Dentil cornice", "Modillion cornice", "Bracketed cornice",
        "Roof tile field panel", "Standing-seam roof edge", "Ridge cap", "Roof finial", "Dormer front", "Gable vent",
        "Roof cresting",
    ]),
    ("Facade relief and ornament", "trim", [
        "Architrave molding", "Lintel", "Window sill", "Belt course", "String course", "Water table", "Plinth",
        "Pilaster", "Engaged column", "Semicircular column", "Column capital", "Column base", "Pier", "Quoin",
        "Rusticated corner", "Corner board", "Bracket", "Console bracket", "Corbel", "Corbel table", "Keystone",
        "Voussoir arch surround", "Archivolt", "Pediment", "Broken pediment", "Window hood molding", "Dripstone",
        "Arch hood", "Decorative parapet balustrade", "Baluster", "Balustrade panel", "Cast-stone panel",
        "Terracotta relief panel", "Brick soldier course", "Brick diaper panel",
    ]),
    ("Exterior fixtures and services", "fixture", [
        "Antenna mast", "Television aerial", "Satellite dish", "Lightning rod", "Security camera", "Wall lantern",
        "Exterior sconce", "Floodlight", "Ventilation grille", "Louvered air vent", "HVAC condenser unit",
        "Exhaust vent hood", "Dryer vent cap", "Utility meter box", "Electrical service cabinet", "Cable conduit",
        "Fire alarm bell", "Intercom panel", "Doorbell button", "Mail slot", "Wall-mounted mailbox",
        "Street-number plaque", "Building-name plaque", "Projecting blade sign", "Fascia-mounted signboard",
        "Signage bracket", "Flower box", "Window planter bracket", "Trellis panel", "Espalier support frame",
    ]),
]


def _slug(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")


def _mount(label: str, family: str) -> str:
    roof_terms = (
        "Antenna", "aerial", "Satellite dish", "Lightning rod", "Roof finial", "Roof cresting",
        "Ridge cap", "Dormer front", "Roof tile", "Standing-seam", "Gable vent",
    )
    return "roof" if family == "roofline" and any(t in label for t in roof_terms) or any(t in label for t in roof_terms[:4]) else "facade"


def _base_dimensions(family: str) -> tuple[float, float, float]:
    return {
        "window": (1.15, 1.35, 0.18),
        "door": (1.05, 2.2, 0.24),
        "projection": (1.55, 1.25, 1.0),
        "shade": (1.45, 0.9, 0.72),
        "roofline": (2.1, 0.42, 0.42),
        "trim": (1.5, 0.5, 0.20),
        "fixture": (0.50, 0.55, 0.36),
    }[family]


def _model(category: Dict[str, Any], variant: int) -> Dict[str, Any]:
    base_w, base_h, base_d = _base_dimensions(category["family"])
    # The 20 models in each category vary width, height, depth and detail seed.
    width = base_w * (0.78 + (variant - 1) * 0.029)
    height = base_h * (0.80 + ((variant * 7) % 20) * 0.024)
    depth = base_d * (0.78 + ((variant * 11) % 20) * 0.026)
    return {
        "id": f"{category['id']}__v{variant:02d}",
        "category_id": category["id"],
        "category": category["label"],
        "group": category["group"],
        "family": category["family"],
        "variant": variant,
        "label": f"{category['label']} — Variant {variant:02d}",
        "width": round(width, 3),
        "height": round(height, 3),
        "depth": round(depth, 3),
        "mount": category["mount"],
    }


ELEMENT_CATEGORIES: List[Dict[str, Any]] = []
for group_label, family, labels in CATEGORY_GROUPS:
    for label in labels:
        ELEMENT_CATEGORIES.append({
            "id": _slug(label), "label": label, "group": group_label,
            "family": family, "mount": _mount(label, family), "variant_count": 20,
        })

ELEMENT_CATALOG: List[Dict[str, Any]] = [
    _model(category, variant)
    for category in ELEMENT_CATEGORIES
    for variant in range(1, 21)
]
ELEMENT_BY_ID = {item["id"]: item for item in ELEMENT_CATALOG}
CATEGORY_BY_ID = {item["id"]: item for item in ELEMENT_CATEGORIES}


def get_element_categories() -> List[Dict[str, Any]]:
    return ELEMENT_CATEGORIES


def get_element_variants(category_id: str) -> List[Dict[str, Any]]:
    return [item for item in ELEMENT_CATALOG if item["category_id"] == category_id]


def get_element_catalog() -> List[Dict[str, Any]]:
    return ELEMENT_CATALOG
