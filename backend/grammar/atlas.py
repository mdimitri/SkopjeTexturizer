"""Parametric extensions. These are design priors, never measurements of specific parcels."""

from copy import deepcopy

# family | construction reference | footprint and floors | repeated bays | street | roof
BRIEFS = """
relief_panel_cottage 92 11 8 1 2 window_wing,window.twin residential_entrance_windows symmetric_gable
timber_barrack 92 16 7 1 2 window.single:timber,window.twin:timber raised_entrance_with_steps asymmetric_gable
roof_over_prefab 92 13 9 1 2 window_wing,glass_block_strip residential_entrance_windows sloped_retrofit_roof_on_flat_block
enclosed_veranda 94 18 9 1 3 enclosed_balcony_strip,window_wing recessed_ground half_hip
garage_annex_house 93 12 11 2 3 window.twin,cantilever_balcony_strip garage_doors_row hip
external_stair_duplex 94 17 10 2 4 exterior_stair_strip,window_wing,corner_terrace_strip raised_entrance_with_steps asymmetric_gable
hillside_split_level 95 14 12 2 4 planter_terrace_strip,window_wing ramp_stair_entrance monopitch
brick_frame_extension 96 12 9 2 4 brick_strip_with_slab_lines,window.twin:brick garage_doors_row symmetric_gable
workshop_under_house 93 13 12 2 4 cantilever_balcony_strip,window.single roller_shutter_shops hip
yard_gatehouse 47 10 8 2 3 window.single,oriel_doksat_strip through_passage_gateway ottoman_wide_eave_tile_hip
porch_farmhouse 47 14 9 2 3 window.single:timber,gallery_access_deck_strip colonnade half_hip
masonry_tower_house 46 8 8 2 4 stone_clad_strip,window.single blind_service_wall pyramid
timber_shutter_lane 45 18 7 1 2 shop.ottoman_timber_shop ottoman_stone_shop_base_with_timber_shutters ottoman_wide_eave_tile_hip
merchant_upper_room 46 12 9 2 3 oriel_doksat_strip,window.single storefront_with_awnings hip
caravanserai_gallery 47 32 19 2 3 gallery_access_deck_strip,stone_clad_strip arcade_of_arches ottoman_wide_eave_tile_hip
modest_interwar_villa 50 13 10 2 3 window.twin,plaster_strip basement_light_well_windows hip
raised_plinth_house 48 16 11 2 3 window.single,pilaster,window.twin rusticated_stone_base gambrel
corner_apothecary 49 19 12 3 5 corner_window_strip,window.twin storefront_row flat_parapet_coping
courtyard_infill 54 15 16 4 7 bay_window_stack_strip,window_wing through_passage_gateway terraced_setback_roof
party_wall_flats 82 12 15 5 8 recessed_terrace_loggia_strip,window.twin ramp_stair_entrance flat_terrace_with_railing
brick_mansard_lamella 43 40 14 6 10 window.twin:brick,recessed_terrace_loggia_strip storefront_with_fascia_sign_band mansard
plaza_attic_tower 41 21 18 8 11 corner_terrace_strip,window_wing,stair_core_strip storefront_row sloped_metal_crown_roof
wall_tower_b_study 28 22 17 13 17 solid_outer_strip,window_wing,recessed_terrace_loggia_strip lobby_with_canopy_portal flat_metal_fascia
wall_tower_m_study 29 24 16 13 17 window_wing,divider_fin,corner_terrace_strip double_height_entrance_hall flat_parapet_coping
paired_core_highrise 44 26 19 14 22 extruded_core,window.twin,staggered_balcony_strip double_height_entrance_hall sloped_metal_crown_roof
steel_balcony_extension 24 39 13 4 8 enclosed_balcony_strip,cantilever_balcony_strip,window_wing basement_light_well_windows sloped_retrofit_roof_on_flat_block
long_access_gallery 23 48 13 4 7 gallery_access_deck_strip,exterior_stair_strip recessed_ground flat_terrace_with_railing
terraced_planter_house 18 36 15 5 9 planter_terrace_strip,planter_terrace_strip,deep_fin raised_entrance_with_steps green_roof
open_retail_gallery 64 42 21 2 4 gallery_access_deck_strip,storefront_strip arcade_of_arches glazed_atrium_roof
market_arcade 77 30 18 1 3 shop.with_fabric_awning,shop.storefront_bay storefront_with_awnings barrel_vault
neighbourhood_parade 64 32 10 1 2 shop.with_metal_canopy,shop.storefront_with_sign_fascia cafe_terrace_frontage flat_metal_fascia
service_bay_row 73 31 12 1 2 shop.roller_shutter_shop,metal_clad_strip garage_doors_row monopitch
monitor_workshop 72 35 26 1 3 ribbon_window_strip,metal_clad_strip loading_docks lantern_skylight_ridge
weaving_hall 72 52 32 1 2 glass_block_strip,brick_strip_with_slab_lines loading_docks sawtooth
logistics_depot 72 48 26 1 2 metal_clad_strip,ventilation_louvre_strip loading_docks shed_series_per_bay
factory_office_head 61 28 14 2 5 ribbon_window_strip,deep_fin glazed_showroom flat_with_thin_overhang_slab
clinic_wing 69 37 15 3 7 window_wing,glass_block_strip,window_wing ramp_stair_entrance flat_parapet_coping
teaching_pavilion 68 39 14 2 4 ribbon_window_strip,brick_strip_with_slab_lines lobby_with_canopy_portal butterfly_inward_v
river_colonnade 81 42 17 4 6 window.twin,engaged_column colonnade hip
glazed_sky_tower 88 27 23 24 40 curtain_wall_strip,continuous_balcony_band_strip double_height_entrance_hall flat_metal_fascia
"""
# Five structural readings for each brief. Partial wings are intersected with the parent plan.
READINGS = {
    "axial": ("bar", "stair_core_strip", "corner_pier", None),
    "corner": ("kink", "corner_window_strip", "solid_outer_strip", None),
    "split": (
        "bar",
        "recessed_core",
        "divider_fin",
        [[0, 0.42, 0, 0.9], [0.42, 1, 0.1, 1]],
    ),
    "returned": (
        "bar",
        "window_wing",
        "deep_fin",
        [[0, 1, 0, 0.61], [0, 0.39, 0.61, 1]],
    ),
    "flanked": (
        "bar",
        "glass_block_strip",
        "inner_pier",
        [[0, 0.26, 0, 1], [0.26, 0.74, 0.15, 0.85], [0.74, 1, 0, 1]],
    ),
}
FINISHES = {
    "reveal": (1.11, -0.14, "stone"),
    "projecting": (0.91, 0.21, "brick"),
    "screened": (1.22, 0.08, "metal"),
}


# Section-specific ribs are anchored in bay coordinates, independent of tint.
SECTIONS = {
    "ribbed": (0.96, 0.15, "stone", [(0.06, 0.1, 0.06, 2.8), (0.88, 0.1, 0.06, 2.8)]),
    "trellis": (
        1.09,
        0.11,
        "metal",
        [(0.04 + i * 0.15, 2.32, 0.035, 0.61) for i in range(7)],
    ),
    "canted": (
        1.15,
        0.28,
        "brick",
        [(0.05, 0.14, 0.12, 2.7), (0.17, 0.14, 0.76, 0.14)],
    ),
    "lintel": (0.92, -0.13, "stone", [(0.03, 2.47, 0.94, 0.18)]),
    "hood": (
        1.04,
        -0.22,
        "metal",
        [(0.08, 2.4, 0.84, 0.12), (0.08, 1.9, 0.055, 0.5), (0.865, 1.9, 0.055, 0.5)],
    ),
    "paired": (1.18, 0.16, "brick", [(0.45, 0, 0.035, 3), (0.515, 0, 0.035, 3)]),
    "fluted": (0.88, 0.12, "stone", [(0.02 + i * 0.05, 0, 0.027, 3) for i in range(4)]),
    "transom": (
        1.23,
        -0.05,
        "metal",
        [(0.04, 2.24, 0.92, 0.05), (0.04, 2.58, 0.92, 0.05)],
    ),
    "coffer": (
        1.12,
        -0.25,
        "stone",
        [(0, 2.8, 1, 0.2), (0.05, 0, 0.08, 2.8), (0.87, 0, 0.08, 2.8)],
    ),
    "plinth": (0.94, 0.1, "brick", [(0, 0.02, 1, 0.45)]),
    "spandrel": (1.02, 0.06, "metal", [(0, 0.21, 1, 0.27), (0, 0.55, 1, 0.045)]),
    "basket": (
        1.14,
        0.2,
        "metal",
        [(0.08 + i * 0.07, 0.05, 0.024, 0.72) for i in range(13)],
    ),
    "jamb": (0.89, -0.11, "stone", [(0.78, 0, 0.17, 3)]),
    "visor": (1.06, 0.31, "metal", [(0.05, 2.7, 0.9, 0.13), (0.07, 2.55, 0.86, 0.06)]),
    "banded": (1.16, 0.04, "brick", [(0, 0.1, 1, 0.1), (0, 2.8, 1, 0.12)]),
    "pilaster": (0.97, 0.19, "brick", [(0.05, 0, 0.1, 3), (0.01, 2.54, 0.18, 0.27)]),
}
FINISHES.update({k: v[:3] for k, v in SECTIONS.items()})


def decorate(pattern, style):
    return " ".join(
        word.replace(word.split(":")[0], word.split(":")[0] + "_" + style, 1)
        for word in pattern.split()
    )


def extensions(base, selection=None):
    names = {row["number"]: name for name, row in base.items()}
    result = {}
    for index, line in enumerate(BRIEFS.strip().splitlines()):
        family, ref, w, d, low, high, bays, ground, roof = line.split()
        if selection and family != selection[0]:
            continue
        group = int(ref)
        rear = (
            "window.single stair_core_strip window.twin"
            if group not in (72, 73, 77, 64)
            else "blind_wall_strip ventilation_louvre_strip"
        )
        for i, (reading, (plan, core, edge, boxes)) in enumerate(READINGS.items()):
            if selection and reading != selection[1]:
                continue
            name = family + "_" + reading
            motif = bays.replace(",", " ")
            if i in (1, 2, 3):
                motif = decorate(motif, list(FINISHES)[i - 1])
                ground_name = ground + "_" + list(FINISHES)[i - 1]
            else:
                ground_name = ground
            pattern = f"{edge} ({motif})* {core} ({motif})* {edge}"
            if i == 4:
                pattern = f"{core} ({motif} {edge})* {core}"
            side = (
                "blind_wall_strip"
                if family == "party_wall_flats"
                else f"({edge} window.single)*"
            )
            result[name] = {
                "id": name,
                "title": name.replace("_", " "),
                "number": 97 + index * len(READINGS) + i,
                "like": names[group],
                "size": [int(w), int(d)],
                "levels": [int(low), int(high)],
                "plan": plan,
                "roof": roof,
                "front": {"pattern": pattern, "ground": ground_name, "crown": "none"},
                "back": {
                    "pattern": f"({rear})*",
                    "ground": "blind_service_wall"
                    if group in (72, 73, 77)
                    else "residential_entrance_windows",
                },
                "side": {"pattern": side, "ground": "blind_service_wall"},
                "volumes": [
                    {"box": b, "levels": "*1" if j == 0 else "*.72"}
                    for j, b in enumerate(boxes)
                ]
                if boxes
                else None,
            }
    return result


def enrich(data):
    """Compile real dimensional variants at each scale. References point to the matching child finish."""
    original = {
        group: list(data[group].items())
        for group in ("cells", "strips", "rows", "roofs")
    }
    for style, (scale, offset, material) in FINISHES.items():

        def key(name, style=style):
            return name + "_" + style

        for group in ("cells", "strips", "rows", "roofs"):
            for name, raw in original[group]:
                spec = deepcopy(raw)
                if group == "cells":
                    spec["width"] *= scale
                    spec["depth"] = spec.get("depth", 0) + offset
                    for part in spec["parts"]:
                        part[1] *= scale
                        part[3] *= scale
                    # A sill course, expressed slab nose or perforated sun screen.
                    for x, y, w, h in {
                        "reveal": [(0, 0.66, 1, 0.095)],
                        "projecting": [(0, 0.04, 1, 0.18)],
                        "screened": [(0.1, 2.52, 0.8, 0.075), (0.1, 2.7, 0.8, 0.075)],
                    }.get(style, SECTIONS[style][3] if style in SECTIONS else []):
                        spec["parts"].append(
                            [
                                "generic_element",
                                x * spec["width"],
                                y,
                                w * spec["width"],
                                h,
                                0.015,
                                0.19,
                                material,
                            ]
                        )
                elif group == "strips":
                    spec["cell"] = "/".join(key(c) for c in spec["cell"].split("/"))
                    if "width" in spec:
                        spec["width"] *= scale
                elif group == "rows":
                    if "cells" in spec:
                        spec["cells"] = [key(c) for c in spec["cells"]]
                        spec["height"] += abs(offset)
                    if "cell" in spec:
                        spec["cell"] = key(spec["cell"])
                    if name.startswith("row.body."):
                        spec["walls"] = ["wall", material, "wall2"]
                        spec["cycle"] = {
                            "projecting": 2,
                            "screened": 3,
                            "reveal": 4,
                        }.get(style, 2 + list(FINISHES).index(style) % 6)
                    spec.setdefault("bands", []).append(
                        {
                            "t": "generic_element",
                            "y": -0.16,
                            "h": 0.14,
                            "o": 0.02,
                            "d": 0.28 * scale,
                            "c": material,
                        }
                    )
                else:
                    spec["rise"] *= scale**2
                    spec["overhang"] += abs(offset)
                    spec["color"] = material
                data[group][key(name)] = spec
    return data


def register(lib):
    from .craft import DETAILS, FINISH

    # Matched component sections are real inherited parts with manufacturing dimensions.
    for name, value in list(lib.types.items()):
        if value.get("level") not in (
            "element",
            "volume",
            "surroundings",
        ) or name.startswith("generic"):
            continue
        for style, (scale, offset, material) in FINISHES.items():
            label = name + "_" + style
            lib.types[label] = {
                "inherits": name,
                "title": value.get("title", name.split(".")[-1]) + " · " + style,
                "thickness": value.get("thickness", 0.05) * scale,
                "depth": value.get("depth", 0) + offset,
            }
            lib.edges[label, "replaces", name] = {
                "a": label,
                "kind": "replaces",
                "b": name,
                "weight": 0.4,
            }
    lib.types["generic_district"] = {"level": "district"}
    lib.types["generic_neighbourhood"] = {"level": "neighbourhood"}
    for specs in DETAILS.values():
        for key, *_ in specs:
            lib.types["detail." + key] = {
                "level": "detail",
                "title": key.replace("_", " "),
            }
            for finish in list(FINISH)[1:]:
                lib.types["detail." + key + "_" + finish] = {
                    "inherits": "detail." + key,
                    "title": key.replace("_", " ") + " " + finish,
                }
    from .compose import recipes
    from .families import representatives, family_of
    from .designs import source

    known = {p["id"] for p in lib.lists["presets"]}
    for name in representatives():
        item = recipes()[name]
        family = family_of(name)
        if item["number"] >= 97 and name not in known:
            lib.lists["presets"].append(
                {
                    "id": name,
                    "title": family.title if family else item["title"],
                    "number": item["number"],
                    "group": family.group if family else item.get("group", "design studies"),
                }
            )
    for group in ("cells", "strips", "rows", "roofs"):
        for name in source()[group]:
            if name in lib.types or name.startswith("@"):
                continue
            parent = name.rsplit("_", 1)[0]
            if parent in lib.types:
                lib.types[name] = {
                    "inherits": parent,
                    "title": name.split(".")[-1].replace("_", " "),
                }
                lib.edges[name, "replaces", parent] = {
                    "a": name,
                    "kind": "replaces",
                    "b": parent,
                    "weight": 0.5,
                }
    for slot, options in list(lib.choices.items()):
        for style in FINISHES:
            variants = [
                dict(o, type=o["type"] + "_" + style)
                for o in options
                if o["type"] + "_" + style in lib.types
            ]
            if variants:
                lib.choices[slot + "_" + style] = variants

    from .assemblies import register as kits

    kits(lib)
