"""Roof assemblies in a façade-local horizontal frame. Dimensions in metres."""

import random

import numpy as np
from shapely.geometry import Polygon, box

from ..models import FacadeElementPlacement

# Program, enclosure, height, finish and edge profile. The finish options change the section too.
REFERENCES = {
    "novo_lisice_wrap": "https://marh.mk/stanbeni-kuli-novo-lisiche-skopje-fotogalerija/",
    "mrtv_offset_lantern": "https://marh.mk/zgrada-na-mrtv-1984/",
    "continental_end_frame": "https://marh.mk/hotel-kontinental-skopje-1972/",
    "dom_za_samci_spine": "https://marh.mk/dom-za-samci-skopje-fotogalerija/",
    "ubavici_stepped_attic": "https://marh.mk/stanbeno-deloven-kompleks-ubavici-skopje-fotogalerija/",
    "skopjanka_metal_attic": "https://marh.mk/stanbeno-deloven-kompleks-skopjanka-fotogalerija/",
}
CROWNS = {
    "novo_lisice_wrap": ("wrap", 0.84, 2.4, "slope"),
    "mrtv_offset_lantern": ("broadcast", 0.7, 5.1, "glass"),
    "continental_end_frame": ("frame", 0.45, 3.8, "cap"),
    "dom_za_samci_spine": ("spine", 0.18, 4.4, "mast"),
    "ubavici_stepped_attic": ("attic", 0.88, 3.2, "dormer"),
    "paired_lift_cores": ("twin", 0.31, 4.2, "cap"),
    "split_metal_attic": ("twin", 0.46, 3.2, "slope"),
    "offset_lift_overrun": ("offset", 0.29, 4.7, "coping"),
    "stepped_service_spine": ("stairs", 0.72, 4.2, "cap"),
    "louvred_plant_room": ("centre", 0.56, 3.5, "louvre"),
    "ribbed_concrete_lantern": ("centre", 0.66, 3.1, "rib"),
    "double_attic_mansard": ("mansard", 0.94, 4.8, "dormer"),
    "skopjanka_metal_attic": ("mansard", 0.99, 3.2, "dormer"),
    "recessed_glass_penthouse": ("centre", 0.68, 3.1, "glass"),
    "pergola_sun_deck": ("offset", 0.48, 2.8, "pergola"),
    "floating_canopy": ("centre", 0.72, 3.5, "canopy"),
    "sawtooth_monitor": ("sheds", 0.96, 2.2, "slope"),
    "alternating_pavilion": ("sheds", 0.83, 2.7, "cap"),
    "raked_metal_crown": ("centre", 0.90, 4.3, "slope"),
    "terraced_roof_garden": ("stairs", 0.88, 2.9, "green"),
    "twin_glazed_summits": ("twin", 0.36, 4.5, "glass"),
    "service_court": ("court", 0.72, 2.3, "louvre"),
    "radio_mast_core": ("offset", 0.35, 3.8, "mast"),
    "gabled_dormer_attic": ("gable", 0.98, 3.7, "dormer"),
    "roof_over_roof": ("gable", 0.92, 2.1, "cap"),
}
METALS = {
    "graphite": [69, 74, 79],
    "oxidised": [76, 115, 112],
    "blue": [61, 94, 126],
    "zinc": [146, 151, 154],
    "terracotta": [153, 79, 53],
    "limestone": [198, 189, 166],
}


def crown(building, name, scale, finish, seed):
    from .roofs import frame_of

    mode, ratio, h, style = CROWNS[name]
    h *= scale
    rng = random.Random(f"{seed}/{name}")
    metal = METALS[finish]
    light, glass, shade = [211, 209, 196], [71, 98, 110], [45, 50, 53]
    f, *_ = frame_of(building)
    along = (np.array(f.p1) - f.p0) / f.length
    pts = np.array(building.footprint_local) - f.p0
    area = Polygon(np.column_stack((pts @ along, -(pts @ f.normal)))).buffer(0)
    # Inscribe the equipment deck instead of capping open courts with a bounding box.
    x0, z0, x1, z1 = area.bounds
    if area.area < 0.999 * (x1 - x0) * (z1 - z0):
        best = 0
        for p in (
            area.representative_point(),
            area.centroid,
            *[area.exterior.interpolate(t, normalized=True) for t in (0.1, 0.4, 0.7)],
        ):
            for aspect in (0.45, 1, 2.2):
                lo, hi = 0, max(x1 - x0, z1 - z0)
                for _ in range(13):
                    r = (lo + hi) / 2
                    if area.buffer(0.001).covers(box(p.x - r, p.y - r / aspect, p.x + r, p.y + r / aspect)):
                        lo = r
                    else:
                        hi = r
                if lo * lo / aspect > best:
                    best = lo * lo / aspect
                    bounds = (p.x - lo, p.y - lo / aspect, p.x + lo, p.y + lo / aspect)
        if not best:
            return []
        x0, z0, x1, z1 = bounds
    w, d = x1 - x0, z1 - z0
    out = []

    def extrusion(points, start, end, color, tag, wall=f):
        if end - start < 0.001:
            return
        xs, ys = zip(*points)
        uv = [[x / wall.length, 1 + y / building.height] for x, y in points]
        out.append(
            FacadeElementPlacement(
                id=f"{building.id}-sky-{len(out)}",
                model_id=f"roof.{name}.{tag}",
                category="Roof",
                family="trim",
                facade_index=wall.index,
                u=(min(xs) + max(xs)) / (2 * wall.length),
                v=1 + (min(ys) + max(ys)) / (2 * building.height),
                outline_uv=uv,
                depth=end - start,
                surface_offset_m=-end,
                width=max(xs) - min(xs),
                height=max(ys) - min(ys),
                color_rgb=color,
                source="inferred",
            )
        )

    def slab(a, b, s, t, y, top, color, tag):
        extrusion([(a, y), (b, y), (b, top), (a, top)], s, t, color, tag)

    # Parapet follows every return, including the walls of notches.
    for face in building.facades:
        for y, top, thick, c in [(0, 0.64, 0.17, light), (0.64, 0.74, 0.24, metal)]:
            extrusion([(0, y), (face.length, y), (face.length, top), (0, top)], -0.03, thick, c, "coping", face)
    a = (x0 + x1 - w * ratio) / 2
    b = a + w * ratio
    s, t = z0 + d * 0.17, z1 - d * 0.17
    units = [(a, b, s, t, h)]
    if mode == "wrap":
        # Clad the existing upper panels. Splitting at the storey line leaves the openings intact.
        for face in building.facades:
            split = max(0.5, 1 - 2 / max(1, building.levels))
            pieces = []
            for part in face.pieces:
                if part.v0 < split < part.v1:
                    pieces.append(part.model_copy(update={"v1": split}))
                    part = part.model_copy(update={"v0": split})
                if part.v0 >= split:
                    part.color_rgb = metal
                pieces.append(part)
            face.pieces = pieces
            low = -building.height * (1 - split)
            extrusion(
                [(0, low), (face.length, low), (face.length, low + 0.17), (0, low + 0.17)],
                -0.13,
                0.03,
                shade,
                "skirt",
                face,
            )
            edge = face.length
            extrusion(
                [(0, 0.5), (edge, 0.5), (edge, h * 0.54), (edge * 0.42, h), (0, h * 0.68)],
                -0.09,
                0.21,
                metal,
                "wrap",
                face,
            )
    elif mode == "broadcast":
        units = [
            (a, b, s, t, h * 0.42),
            (a + 0.06 * w, b - 0.17 * w, s + 0.05 * d, t, h),
            (b - 0.13 * w, b + 0.05 * w, s, t - 0.11 * d, h * 0.73),
        ]
        slab(a + 0.02 * w, b - 0.13 * w, s - 0.6, t + 0.6, h + 0.15, h + 0.41, light, "floating_lid")
        for u in (0.33, 0.41, 0.69):
            x = x0 + u * w
            slab(x - 0.055, x + 0.055, (s + t) / 2, (s + t) / 2 + 0.11, 0, h + 1.6 + u * 2, shade, "antenna")
    elif mode == "frame":
        for face in building.facades:
            length = face.length
            for x in (0, length - 0.38):
                extrusion(
                    [(x, -building.height), (x + 0.38, -building.height), (x + 0.38, h * 0.46), (x, h * 0.46)],
                    -0.18,
                    0.02,
                    metal,
                    "end_post",
                    face,
                )
            extrusion(
                [(0, h * 0.32), (length, h * 0.32), (length, h * 0.46), (0, h * 0.46)],
                -0.18,
                0.02,
                metal,
                "frame",
                face,
            )
    elif mode == "spine":
        units = [(a, b, z0, z1, h)]
        for x in (a, b):
            slab(x - 0.09, x + 0.09, z0, z0 + 0.15, h, h + 2.3, metal, "parapet_post")
    elif mode == "attic":
        units = [(a, b, s, t, h * 0.55), (a + 0.14 * w, b - 0.14 * w, s, t, h)]
        for j in range(2):
            for x in (a + 0.12 * w + j * w * 0.14, b - 0.12 * w - j * w * 0.14):
                slab(x - 0.32, x + 0.32, s - 0.18, s + 0.1, 0.82, h * 0.49, glass, "attic_light")
    elif mode == "twin":
        margin = w * (1 - 2 * ratio) / 3
        units = [
            (x0 + margin, x0 + margin + w * ratio, s, t, h),
            (x1 - margin - w * ratio, x1 - margin, s, t, h * 0.88),
        ]
    elif mode == "offset":
        shift = rng.choice([-1, 1]) * w * 0.17
        units = [(a + shift, b + shift, s, t, h)]
    elif mode == "stairs":
        units = [
            (a, b, s, t, h * 0.4),
            (a + 0.1 * w, b - 0.07 * w, s + 0.06 * d, t - 0.06 * d, h * 0.72),
            (a + 0.24 * w, b - 0.16 * w, s + 0.13 * d, t - 0.13 * d, h),
        ]
    elif mode == "court":
        units = [
            (a, b, s, s + 0.12 * d, h),
            (a, b, t - 0.12 * d, t, h),
            (a, a + 0.12 * w, s + 0.12 * d, t - 0.12 * d, h),
        ]
    elif mode == "sheds":
        count = max(2, round(w / 6))
        units = [
            (a + i * (b - a) / count, a + (i + 1) * (b - a) / count, s, t, h * (1 - 0.18 * (i % 2)))
            for i in range(count)
        ]
    elif mode in ("mansard", "gable"):
        units = [(a, b, z0 + 0.02 * d, z1 - 0.02 * d, h)]
    for a, b, s, t, H in units:
        span = b - a
        mid = (a + b) / 2
        n = max(2, round(span / 1.65))
        if mode in ("mansard", "gable"):
            shoulder = 0.13 * span if mode == "mansard" else span * 0.49
            extrusion(
                [(a, 0), (b, 0), (b - shoulder, H * 0.86), (mid, H), (a + shoulder, H * 0.86)], s, t, metal, "attic"
            )
            if style == "dormer":
                for i in range(1, n):
                    x = a + i * span / n
                    if abs(x - mid) > 0.31 * span:
                        continue
                    for u, v in ((s - 0.18, s + 0.1), (t - 0.1, t + 0.18)):
                        slab(x - 0.55, x + 0.55, u, v, 0.74, H * 0.64, light, "dormer")
                        slab(x - 0.44, x + 0.44, u - 0.03, v + 0.03, 0.87, H * 0.57, glass, "attic_window")
                        slab(x - 0.63, x + 0.63, u - 0.08, v + 0.08, H * 0.64, H * 0.64 + 0.12, shade, "hood")
            continue
        if style == "slope":
            extrusion([(a, 0), (b, 0), (b, H), (a, H * 0.42)], s, t, metal, "rake")
            extrusion([(a, H * 0.42), (b, H), (b, H + 0.14), (a, H * 0.42 + 0.14)], s - 0.12, t + 0.12, light, "edge")
            continue
        if style not in ("pergola", "canopy"):
            slab(a, b, s, t, 0, H, glass if style == "glass" else metal, "enclosure")
        else:
            slab(a + 0.32 * span, b - 0.32 * span, s, t, 0, H, shade, "core")
        if style != "pergola":
            lip = 0.85 if style == "canopy" else 0.13
            slab(a - lip, b + lip, s - lip, t + lip, H, H + 0.17, light, "cap")
        if style in ("glass", "rib", "pergola", "canopy"):
            for i in range(n + 1):
                x = a + i * span / n
                for z in (s, t):
                    slab(x - 0.06, x + 0.06, z - 0.11, z + 0.11, 0, H, light, "stanchion")
                if style == "pergola":
                    slab(x - 0.07, x + 0.07, s - 0.4, t + 0.4, H, H + 0.2, metal, "rafter")
        if style == "louvre":
            for i in range(1, 9):
                slab(a - 0.06, b + 0.06, s - 0.07, t + 0.07, H * i / 10, H * i / 10 + 0.08, shade, "louvre")
        if style == "green":
            slab(a, b, s, t, H + 0.17, H + 0.45, [89, 111, 66], "planting")
        if style == "mast":
            slab(mid - 0.06, mid + 0.06, (s + t) / 2 - 0.06, (s + t) / 2 + 0.06, H, H + 6, shade, "mast")
            for y in (H + 4, H + 5, H + 5.7):
                slab(mid - 0.65, mid + 0.65, (s + t) / 2 - 0.04, (s + t) / 2 + 0.04, y, y + 0.07, metal, "aerial")
    return out
