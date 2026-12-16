"""Visible architectural motifs. Each reference number is a 1-based row of the external MARH sample."""

import math

from ..models import FacadeElementPlacement

# A motif is deliberately independent of the building type. Choose its wall in the explorer.
MOTIFS = {
    "slotted_stair_screen": (337, "Vertical concrete slots flanking the balcony stack"),
    "perforated_entry": (338, "Circular perforations over a recessed entrance and paired gate piers"),
    "scalloped_balcony": (363, "Rounded concrete cheeks and striped retractable blinds"),
    "staggered_troughs": (921, "Staggered short parapets with deep shadowed undersides"),
    "canted_pilotis": (243, "Branching supports below a projecting white upper box"),
    "double_skin_grid": (405, "Deep vertical blades and thin continuous horizontal rails"),
    "finned_curtain_return": (939, "Projecting folded curtain-wall bays with opaque end cheeks"),
    "attic_light_stack": (965, "Paired cylindrical lanterns with projecting round windows"),
    "concrete_portholes": (489, "Recessed circular glazing with heavy annular surrounds"),
    "corner_bands": (409, "Radiused end bay with horizontal spandrels"),
    "flying_frame": (225, "Oversailing caps on two wings separated by a narrow vertical gap"),
    "deep_brick_loggias": (249, "Brick piers separating deep grey-framed loggias"),
    "rusticated_portal": (923, "Raised central stone doorway with staircase and basement grilles"),
    "boxed_window_reveals": (202, "Alternating flush and projecting reveals in a panel grid"),
    "roller_blind_mosaic": (302, "Independent shutter drop and head boxes on neighbouring openings"),
    "arched_veranda": (160, "Paired arches over a raised entrance terrace"),
    "retail_strip": (414, "Separate lease widths, fascia boxes, canvas shades and thin sign blades"),
    "garage_court": (938, "Different-width metal garage doors under a continuous coping"),
    "jointed_precast": (38, "Slightly recessed panel joints and staggered concrete hoods"),
    "balcony_retrofits": (220, "Shared vertical frame with opaque infill, glazing and open bays"),
}


SOURCES = {
    "slotted_stair_screen": "https://marh.mk/joel-martin-fotogalerija/",
    "perforated_entry": "https://marh.mk/egejski-zgradi/",
    "scalloped_balcony": "https://marh.mk/stanbena-zgrada-centar-skopje-fotogalerija/",
    "staggered_troughs": "https://marh.mk/stanben-objekt-6-na-ul-makedonija-fotogalerija/",
    "canted_pilotis": "https://marh.mk/stanbeno-deloven-objekt-na-ul-oslo-biro-brut/",
    "double_skin_grid": "https://marh.mk/%d0%b0%d1%80%d1%85%d0%b8%d1%82%d0%b5%d0%ba%d1%82-%d0%b4%d1%80%d0%b0%d0%b3%d0%b0%d0%bd-%d1%82%d0%be%d0%bc%d0%be%d0%b2%d1%81%d0%ba%d0%b8-1911-2009/",
    "finned_curtain_return": "https://marh.mk/tehnomet%d0%b0l-vardar-skopje-fotogalerija/",
    "attic_light_stack": "https://marh.mk/brutalskop_nina_rudikj/",
    "concrete_portholes": "https://marh.mk/brutalskop_nina_rudikj/",
    "corner_bands": "https://marh.mk/stanbeno-deloven-objekt-sms-chair-skopje-fotogalerija/",
    "flying_frame": "https://marh.mk/stanben-objekt-5-na-ul-makedonija-fotogalerija/",
    "deep_brick_loggias": "https://marh.mk/stanben_objekt_kozara_atika/",
    "rusticated_portal": "https://marh.mk/predlozi-do-idnite-gradonacalnici-1-zashtita-i-konzervacija-na-starogradskata-arhitektura/",
    "boxed_window_reveals": "https://marh.mk/administrativna-zgrada-za-opshtina-aerodrom-mxmls/",
    "roller_blind_mosaic": "https://marh.mk/stanben-objekt-na-ul-makedonija-vo-skopje-1/",
    "arched_veranda": "https://marh.mk/palata-shkaperda-1932/",
    "retail_strip": "https://marh.mk/stanbeno-administrativen-objekt-automakedonija-fotogalerija/",
    "garage_court": "https://marh.mk/egejski-zgradi/",
    "jointed_precast": "https://marh.mk/univerzitet-sv-kiril-i-metodij-skopje-fotogalerija/",
    "balcony_retrofits": "https://marh.mk/voena-kula-avtokomanda-skopje-fotogalerija/",
}


def apply(block, motif, index, density, relief, seed):
    import random

    rng = random.Random(seed)
    face = next((f for f in block.facades if f.index == index), None) or max(block.facades, key=lambda f: f.length)
    w, H = face.length, block.height
    n = max(1, round(w * density / 3.6))
    count = max(1, round(block.levels or H / 3))
    step = H / count
    concrete, ink, glass, brick, ivory = [187, 181, 164], [62, 68, 70], [74, 99, 110], [158, 96, 66], [224, 219, 203]
    colours = [[130, 57, 51], [65, 101, 96], [190, 155, 90], ivory, [85, 100, 124]]
    parts = []

    def poly(pts, depth, thick, c, kind):
        us, vs = zip(*pts)
        if min(max(us) - min(us), max(vs) - min(vs)) < 0.003:
            return
        parts.append(
            FacadeElementPlacement(
                id=f"{block.id}-study-{len(parts)}",
                category="Trim",
                family="trim",
                model_id=f"study.{motif}.{kind}",
                facade_index=face.index,
                u=(min(us) + max(us)) / (2 * w),
                v=(min(vs) + max(vs)) / (2 * H),
                width=max(us) - min(us),
                height=max(vs) - min(vs),
                depth=thick * relief,
                surface_offset_m=depth * relief,
                outline_uv=[[x / w, y / H] for x, y in pts],
                color_rgb=c,
                source="inferred",
            )
        )

    def box(x, y, a, b, z, t, c, kind="panel"):
        poly([(x, y), (x + a, y), (x + a, y + b), (x, y + b)], z, t, c, kind)

    def circle(x, y, r, z, c):
        poly(
            [(x + r * math.cos(i * math.pi / 12), y + r * math.sin(i * math.pi / 12)) for i in range(24)],
            z,
            0.05,
            c,
            "roundel",
        )

    def rail(x, y, a, z):
        box(x, y + 0.92, a, 0.05, z, 0.05, ink, "rail")
        for i in range(9):
            box(x + i * a / 8, y, 0.032, 0.92, z, 0.03, ink, "picket")

    if motif == "roller_blind_mosaic":
        for element in block.facade_elements:
            if (
                element.facade_index != face.index
                or element.family != "window"
                or min(element.width, element.height) < 0.52
            ):
                continue
            x, y = element.u * w - element.width / 2, element.v * H + element.height / 2
            z = (element.surface_offset_m or 0) + element.depth + 0.06
            box(x, y, element.width, 0.13, z, 0.135, ivory, "head_box")
            drop = rng.choice([0.08, 0.24, 0.46, 0.74, 0.98]) * element.height
            box(x, y - drop, element.width, drop, z, 0.045, rng.choice([concrete, ivory]), "blind")
            box(x, y - drop, element.width, 0.045, z + 0.045, 0.03, ink, "bottom_rail")
    elif motif == "attic_light_stack":
        for x in (w * 0.29, w * 0.71):
            r = min(1.7, w * 0.15)
            for k in range(18):
                z = 2 * r * (k + 0.5) / 18
                half = math.sqrt(r * r - (z - r) ** 2)
                box(x - half, H, 2 * half, 3.8, -z - r * 0.45, 2 * r / 18, concrete, "drum")
                box(x - half, H + 3.8, 2 * half, 0.14, -z - r * 0.45, 2 * r / 18, ink, "rim")
            circle(x, H + 2.25, r * 0.51, -0.45 * r, ink)
            circle(x, H + 2.25, r * 0.37, -0.45 * r + 0.055, glass)
    elif motif in ("perforated_entry", "slotted_stair_screen", "concrete_portholes"):
        a = min(w * 0.35, 4.0)
        x = (w - a) / 2
        box(x, 0, a, H, 0.02, 0.15, concrete)
        box(x + 0.16, 0, a - 0.32, min(step * 0.83, 2.4), 0.18, 0.06, ink, "entry")
        if motif == "perforated_entry":
            for j in (x, x + a - 0.35):
                box(j, 0, 0.35, 1.9, 1.5, 0.4, concrete, "gate_post")
        for floor in range(1, count):
            y = floor * step
            if motif == "slotted_stair_screen":
                for i in range(7):
                    box(x + (i + 0.24) * a / 7, y + 0.22, a * 0.06, step - 0.44, 0.18, 0.04, ink, "slot")
            else:
                many = 4 if motif == "perforated_entry" else 1
                for i in range(many):
                    for j in range(many):
                        u, v = x + (i + 0.5) * a / many, y + (j + 0.5) * step / many
                        r = 0.34 * min(a, step) / many
                        circle(u, v, r, 0.19, ink)
                        if many == 1:
                            circle(u, v, r * 0.77, 0.26, glass)
    elif motif == "canted_pilotis":
        for i in range(n):
            x = (i + 0.5) * w / n
            for sign in (-1, 1):
                reach = min(0.85, w / n * 0.36) * sign
                poly(
                    [
                        (x - 0.12, 0),
                        (x + 0.12, 0),
                        (x + 0.12, step * 0.57),
                        (x + reach + 0.12, step),
                        (x + reach - 0.12, step),
                        (x - 0.12, step * 0.6),
                    ],
                    0.7,
                    0.34,
                    ink,
                    "fork",
                )
        box(0, step - 0.17, w, 0.21, 0, 1.5, ivory, "soffit")
    elif motif == "flying_frame":
        for x in (0, w * 0.55):
            box(x, H - 0.28, 0.45 * w, 0.3, 0.01, 1.8, ivory, "cap")
            box(x, H - 1.11, 0.45 * w, 0.86, 1.65, 0.17, concrete, "fascia")
            for z in (x, x + 0.45 * w - 0.12):
                box(z, 0, 0.12, H - 0.2, 0.04, 0.32, ivory, "pier")
    elif motif == "rusticated_portal":
        a = min(3, w * 0.55)
        for k in range(4):
            box((w - a) / 2, k * 0.15, a, 0.15, 0, 1.4 - k * 0.3, concrete, "step")
        box(w * 0.5 - a * 0.35, 0.6, 0.7 * a, 2.1, 0.04, 0.12, ink, "door")
        for i in range(7):
            for x in ((w - a) / 2, w * 0.5 + a * 0.35):
                box(x, 0.6 + i * 0.31, 0.15 * a, 0.29, 0.12, 0.27, concrete, "voussoir")
        poly([(w * 0.5 - a * 0.56, 2.77), (w * 0.5 + a * 0.56, 2.77), (w * 0.5, 3.14)], 0.1, 0.35, ivory, "hood")
    elif motif == "jointed_precast":
        for i in range(1, n):
            box(i * w / n, 0, 0.027, H, 0.04, 0.03, ink, "joint")
        for i in range(1, count):
            box(0, step * i, w, 0.025, 0.04, 0.03, ink, "joint")
            x = (i % 2) * w * 0.36
            box(x, step * i - 0.19, 0.49 * w, 0.2, 0.08, 0.91, concrete, "hood")
    else:
        a = w / n
        for floor in range(count):
            y = step * floor
            for i in range(n):
                x = i * a
                if motif in ("garage_court", "retail_strip", "arched_veranda"):
                    if floor:
                        continue
                    box(
                        x,
                        0,
                        a - 0.06,
                        step * 0.78,
                        0.05,
                        0.08,
                        rng.choice(colours) if motif == "garage_court" else glass,
                    )
                    box(x, step * 0.78, a, 0.16, 0.03, 0.38, concrete, "cap")
                    if motif == "garage_court":
                        for j in range(1, 9):
                            box(x + a * j / 9, 0, 0.03, step * 0.77, 0.14, 0.025, ink, "seam")
                    elif motif == "retail_strip":
                        box(x, step * 0.71, a - 0.06, 0.5, 0.15, 0.22, rng.choice(colours), "fascia")
                        box(x, step * 0.63, a * 0.92, 0.11, 0.21, 0.97, ivory, "awning")
                        box(x, step * 0.62, 0.09, 0.75, 0.39, 0.87, ink, "blade")
                    else:
                        r = min(a * 0.46, step * 0.41)
                        for j in range(12):

                            def polar(k, radius, x=x):
                                return (
                                    x + a / 2 + radius * math.cos(k * math.pi / 12),
                                    step * 0.54 + radius * math.sin(k * math.pi / 12),
                                )

                            poly(
                                [polar(j, r), polar(j + 1, r), polar(j + 1, r * 0.81), polar(j, r * 0.81)],
                                0.32,
                                0.37,
                                ivory,
                                "arch",
                            )
                        for u in (x + a / 2 - r, x + a / 2 + r - 0.16):
                            box(u, 0, 0.16, 0.54 * step, 0.32, 0.37, ivory, "post")
                elif motif in ("double_skin_grid", "boxed_window_reveals", "finned_curtain_return"):
                    depth = 0.32 if motif == "boxed_window_reveals" else 0.76
                    if motif == "boxed_window_reveals" and (floor + i) % 2:
                        continue
                    if motif == "finned_curtain_return":
                        box(x, y, a, step, 0.11, 0.16, glass)
                        for j in range(6):
                            box(x + j * a / 6, y, a / 6, step, 0.27, j * 0.11 + 0.08, glass, "fold")
                        box(x + a - 0.25, y, 0.25, step, 0.18, 0.96, ivory, "cheek")
                    for u in (x, x + a - 0.09):
                        box(u, y, 0.09, step, 0.07, depth, concrete, "blade")
                    for v in (y, y + step - 0.1):
                        box(x, v, a, 0.1, 0.07, depth, concrete, "course")
                elif floor or count == 1:
                    if motif == "staggered_troughs" and (i + floor) % 2:
                        continue
                    box(x, y, a, 0.15, 0.02, 1.21, ivory, "slab")
                    if motif in ("corner_bands", "scalloped_balcony"):
                        for j in range(12):
                            dx = (j + 0.5) / 12
                            curve = math.sqrt(max(0, 1 - (2 * dx - 1) ** 2))
                            box(x + a * j / 12, y, a / 12 + 0.002, 0.88, 0.72 + 0.47 * curve, 0.14, concrete, "bow")
                        if motif == "scalloped_balcony" and rng.random() < 0.58:
                            for j in range(14):
                                box(
                                    x + a * j / 14,
                                    y + step - 0.42,
                                    a / 14,
                                    0.13,
                                    0.42,
                                    0.98,
                                    ivory if j % 2 else ink,
                                    "stripe",
                                )
                    elif motif == "balcony_retrofits":
                        rail(x, y + 0.15, a, 1.12)
                        box(x, y, 0.115, step, 0.12, 1.14, concrete, "cheek")
                        if rng.random() < 0.65:
                            box(x + 0.1, y + 0.14, a - 0.1, 0.85, 1.15, 0.09, rng.choice(colours), "infill")
                            box(x + 0.1, y + 1, a - 0.1, step - 1, 1.14, 0.06, glass, "enclosure")
                            for j in range(1, 4):
                                box(x + a * j / 4, y + 1, 0.05, step - 1, 1.2, 0.06, ivory, "mullion")
                    else:
                        box(x, y + 0.1, a, 0.83, 1.1, 0.15, concrete, "trough")
                        if motif == "deep_brick_loggias":
                            box(x, y, 0.27, step, 0, 1.3, brick, "pier")
                            box(x, y + a * 0.03, a, 0.09, 1.23, 0.06, ink, "edge")
    block.facade_elements.extend(parts)
    return len(parts)
