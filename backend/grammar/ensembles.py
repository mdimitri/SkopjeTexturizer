"""Residential ensembles. Plan, circulation bay and skyline are independent axes."""

from .atlas import decorate

# Plan, nominal width/depth, floors, period reference.
PLANS = {
    "riverside": ("curve", 52, 14, 9, 30),
    "pinwheel": ("cross", 26, 24, 14, 26),
    "beacon": ("octagon", 22, 20, 16, 41),
    "hinge": ("kink", 46, 15, 8, 31),
    "mill": ("sawtooth", 34, 14, 7, 34),
    "tripod": ("y", 39, 15, 12, 26),
    "quadrant": ("rounded", 26, 18, 6, 19),
    "gallery": ("bar", 55, 13, 6, 23),
    "drum": ("round", 27, 24, 12, 29),
    "garden_fork": ("fork", 38, 28, 5, 18),
    "switchback": ("dogleg", 44, 21, 7, 31),
    "cloister": ("horseshoe", 48, 31, 6, 23),
    "prow": ("prow", 28, 16, 13, 29),
    "citadel": ("bastion", 32, 26, 10, 26),
    "cascade": ("steps", 36, 22, 6, 18),
}


def special_plan(plan):
    return {
        "fork": [
            (-1, -1),
            (-0.58, -1),
            (-0.58, 0.33),
            (-0.22, 0.33),
            (-0.22, -0.52),
            (0.22, -0.52),
            (0.22, 0.33),
            (0.58, 0.33),
            (0.58, -1),
            (1, -1),
            (1, 1),
            (-1, 1),
        ],
        "dogleg": [
            (-1, -1),
            (0.2, -1),
            (0.2, -0.25),
            (1, -0.25),
            (1, 1),
            (-0.17, 1),
            (-0.17, 0.23),
            (-1, 0.23),
        ],
        "horseshoe": [
            (-1, -1),
            (-0.49, -1),
            (-0.49, 0.31),
            (0.49, 0.31),
            (0.49, -1),
            (1, -1),
            (1, 1),
            (-1, 1),
        ],
        "prow": [
            (-1, -0.54),
            (-0.16, -1),
            (0.67, -0.74),
            (1, 0.05),
            (0.71, 1),
            (-1, 1),
        ],
        "bastion": [
            (-1, -1),
            (-0.37, -1),
            (-0.37, -0.68),
            (0.37, -0.68),
            (0.37, -1),
            (1, -1),
            (1, 0.3),
            (0.55, 0.3),
            (0.55, 1),
            (-0.55, 1),
            (-0.55, 0.3),
            (-1, 0.3),
        ],
        "steps": [
            (-1, -1),
            (-0.25, -1),
            (-0.25, -0.6),
            (0.48, -0.6),
            (0.48, -0.22),
            (1, -0.22),
            (1, 1),
            (0.26, 1),
            (0.26, 0.65),
            (-0.44, 0.65),
            (-0.44, 0.22),
            (-1, 0.22),
        ],
    }.get(plan)


BAYS = {
    "winter_garden": "enclosed_balcony_strip planter_terrace_strip",
    "sun_brake": "deep_fin window.quad divider_fin",
    "woven_rail": "staggered_balcony_strip cantilever_balcony_strip",
    "lightwell": "glass_block_strip stair_core_strip window.twin",
    "porch": "recessed_terrace_loggia_strip inner_pier window_wing",
    "lantern": "bay_window_stack_strip window.twin",
    "ribbon": "ribbon_window_strip deep_fin",
    "frame": "inner_pier window.quad corner_terrace_strip",
    "ochre": "brick_strip_with_slab_lines recessed_terrace_loggia_strip",
    "street_in_air": "gallery_access_deck_strip window.twin",
    "oriel": "window.single bay_window_stack_strip planter_terrace_strip",
    "buttress": "solid_outer_strip window_wing deep_fin glass_block_strip",
    "studio": "tall_narrow_window_strip ribbon_window_strip window.single",
    "bookend": "corner_window_strip cantilever_balcony_strip glass_block_strip",
    "veranda": "planter_terrace_strip recessed_terrace_loggia_strip",
}
# Distinct skyline, threshold, core and structural section.
SECTIONS = {
    "parapet": (
        "flat_parapet_coping",
        "residential_entrance_windows",
        "stair_core_strip",
        "",
    ),
    "flight": ("butterfly_inward_v", "colonnade", "extruded_core", "ribbed"),
    "shed": (
        "shed_series_per_bay",
        "storefront_with_awnings",
        "recessed_core",
        "trellis",
    ),
    "bridge": (
        "flat_terrace_with_railing",
        "through_passage_gateway",
        "gallery_access_deck_strip",
        "canted",
    ),
    "vault": ("barrel_vault", "arcade_of_arches", "glass_block_strip", "lintel"),
    "crest": (
        "sloped_metal_crown_roof",
        "lobby_with_canopy_portal",
        "metal_clad_strip",
        "hood",
    ),
    "terrace": (
        "terraced_setback_roof",
        "raised_entrance_with_steps",
        "planter_terrace_strip",
        "paired",
    ),
    "fan": ("folded_plate_concrete", "recessed_ground", "deep_fin", "fluted"),
    "light": (
        "lantern_skylight_ridge",
        "glazed_showroom",
        "curtain_wall_strip",
        "transom",
    ),
}


def ensembles(base, selection=None):
    result = {}
    ids = {v["number"]: k for k, v in base.items()}
    for i, (axis, (plan, w, d, h, ref)) in enumerate(PLANS.items()):
        if selection and axis != selection[0]:
            continue
        for j, (bay, bays) in enumerate(BAYS.items()):
            if selection and bay != selection[1]:
                continue
            for k, (section, (roof, ground, core, finish)) in enumerate(
                SECTIONS.items()
            ):
                if selection and section != selection[2]:
                    continue
                housing = k == 0
                # Early modernist cores use channel glazing within masonry piers.
                if core == "curtain_wall_strip" and ref in (30, 31, 19, 23):
                    core = "glass_block_strip inner_pier glass_block_strip"
                name = f"{axis}_{bay}_{section}"
                motif = decorate(bays, finish) if finish else bays
                left = list(BAYS.values())[(i + j + k + 2) % len(BAYS)]
                right = list(BAYS.values())[(2 * i + j + 3 * k + 6) % len(BAYS)]
                rhythm = [
                    f"({motif})* {core} ({left})*",
                    f"{core} ({motif})* {core}",
                    f"({motif} {core})*",
                ][j % 3]
                floors = max(3, h + (j % 5) - 2 + (k % 4))
                result[name] = {
                    "number": 317 + (i * len(BAYS) + j) * len(SECTIONS) + k,
                    "title": name.replace("_", " ").title(),
                    "group": "post_earthquake_and_late_socialist_housing"
                    if housing
                    else "design studies",
                    "like": ids[ref],
                    "volumes": None,
                    "plan": plan,
                    "levels": [floors - 1, floors + 1],
                    "size": [w + 2 * (j % 4), d + (k % 3)],
                    "roof": roof
                    if not housing
                    else list(SECTIONS.values())[(i + j) % len(SECTIONS)][0],
                    "front": {"pattern": rhythm, "ground": ground, "crown": "none"},
                    "side": {
                        "pattern": f"({right})*",
                        "ground": "residential_entrance_windows",
                    },
                    "back": {
                        "pattern": f"({left})* stair_core_strip ({right})*",
                        "ground": "recessed_ground",
                    },
                }
    return result
