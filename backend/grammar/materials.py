"""Untextured surface intent for downstream DCC tools. RGB stays on instances."""

# A role is more useful than trying to infer a product from the preview tint.
ROLE = {
    "window": "glazing_and_frame",
    "door": "door_leaf",
    "projection": "cast_concrete",
    "clerestory": "glazing",
    "standing_seam": "folded_metal",
    "rib": "precast_concrete",
    "attic": "sheet_cladding",
    "coping": "cap_flashing",
    "sill": "precast_concrete",
    "drip": "folded_metal",
    "spandrel": "precast_concrete",
    "reveal": "mineral_render",
    "joint": "sealant",
    "wrap": "sheet_cladding",
    "skirt": "sheet_cladding",
}
DEFAULTS = {
    "roof": "roof_cover",
    "wall": "mineral_render",
    "soffit": "cast_concrete",
    "road": "asphalt",
    "walk": "concrete_paver",
    "grass": "ground_cover",
    "tree": "vegetation",
    "trim": "architectural_trim",
    "surroundings": "site_fixture",
}


def intent(blocks):
    assignments = {}
    for b in blocks:
        for item in b.facade_elements:
            if item.model_id in assignments:
                continue
            label = item.model_id.rsplit(".", 1)[-1]
            role = (
                ROLE.get(label)
                or ROLE.get(item.family)
                or DEFAULTS.get(item.category.lower(), item.family)
            )
            assignments[item.model_id] = role
    return {"defaults": DEFAULTS, "by_model_id": assignments}
