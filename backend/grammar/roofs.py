"""Roof shapes as slices that the viewer can already draw.

A roof node carries its shape, pitch and overhang. ``render`` cuts it into upright slices parallel to the longest
wall, so any profile (hip, dome, sawtooth, shell) follows from one height function over the building's bounding box.
"""
from __future__ import annotations

import math
from typing import Any, Callable, List, Sequence, Tuple

import numpy as np

from ..models import BuildingPrism, FacadeElementPlacement
from .designs import source
from .node import Node, Provenance

Height = Callable[[np.ndarray, np.ndarray], np.ndarray]


def roof(name: str, **changes: Any) -> Node:
    """A roof of the library, for example roof("roof.hip", rise=0.5)."""
    spec = {**source()["roofs"][name], **changes}
    return Node(name, "roof", size=[1.0, 1.0], paint=spec["color"], params={k: v for k, v in spec.items() if k != "color"},
                provenance=Provenance("generated"))


def surface(p: dict, w: float, d: float) -> Tuple[Height, str]:
    """Height above the eaves at (u, v) metres, and "u" or "v" if it only changes along that axis.

    The short axis carries the slope; ``rise`` is a pitch for sloped roofs and metres for stepped ones.
    """
    shape, rise, half = p["shape"], p["rise"], min(w, d) / 2
    along_u = w >= d                                  # the ridge runs along u
    axis = "v" if along_u else "u"

    def short(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        return np.clip(v / d if along_u else u / w, 0, 1)

    def edge(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        return np.clip(np.minimum(np.minimum(u, w - u), np.minimum(v, d - v)), 0, None)

    def radius(u: np.ndarray, v: np.ndarray, cu: float = 0.5, cv: float = 0.5, r: float = 1.0) -> np.ndarray:
        return np.hypot(u - cu * w, v - cv * d) / (half * r)

    def dome(u: np.ndarray, v: np.ndarray, cu: float = 0.5, cv: float = 0.5, r: float = 1.0) -> np.ndarray:
        return half * r * np.sqrt(np.clip(1 - radius(u, v, cu, cv, r) ** 2, 0, None))

    ridge = p.get("ridge", 0.5)
    table = {
        "gable": (lambda u, v: 2 * half * rise * np.minimum(short(u, v) / ridge, (1 - short(u, v)) / (1 - ridge)), axis),
        "mono": (lambda u, v: 2 * half * rise * short(u, v), axis),
        "butterfly": (lambda u, v: 0.3 + 2 * half * rise * np.abs(2 * short(u, v) - 1), axis),
        "vault": (lambda u, v: 2 * half * rise * np.sqrt(np.clip(1 - (2 * short(u, v) - 1) ** 2, 0, None)), axis),
        "gambrel": (lambda u, v: np.minimum(1.6 * 2 * half * np.minimum(short(u, v), 1 - short(u, v)),
                                            0.8 * half * 0.5 + rise * 2 * half * np.minimum(short(u, v), 1 - short(u, v))), axis),
        "hip": (lambda u, v: 2 * rise * edge(u, v), ""),
        "halfhip": (lambda u, v: np.minimum(2 * half * rise * 2 * np.minimum(short(u, v), 1 - short(u, v)),
                                            half * rise + 2 * rise * edge(u, v)), ""),
        "mansard": (lambda u, v: np.minimum(3.0 * edge(u, v), 2.6 + rise * 0.4 * edge(u, v)), ""),
        "saw": (lambda u, v: 0.2 + rise * ((u / p.get("step", 6)) % 1.0), "u"),
        "fold": (lambda u, v: 0.2 + rise * np.abs(2 * ((u / p.get("step", 3)) % 1.0) - 1), "u"),
        "steps": (lambda u, v: 0.3 + rise * (np.floor(u / p.get("step", 6)) % 2), "u"),
        "dome": (dome, ""),
        "domes": (lambda u, v: np.maximum.reduce([dome(u, v, 0.5, 0.5, 0.6)] + [
            dome(u, v, a, b, 0.35) for a in (0.2, 0.8) for b in (0.2, 0.8)]), ""),
        "drumdome": (lambda u, v: np.where(radius(u, v) < 0.8, 2.5 + dome(u, v, r=0.8), 0.0), ""),
        "cone": (lambda u, v: half * rise * np.clip(1 - radius(u, v), 0, None), ""),
        "cross": (lambda u, v: 2 * rise * np.maximum(np.minimum(v, d - v), np.minimum(u, w - u)).clip(0, half), ""),
        "lantern": (lambda u, v: np.where(np.abs(2 * short(u, v) - 1) < 0.25, rise, 0.0), axis),
        "shell": (lambda u, v: 0.3 + rise * half * (1 + (2 * u / w - 1) ** 2 - (2 * v / d - 1) ** 2), ""),
        "terraces": (lambda u, v: rise * np.minimum(2, np.floor(edge(u, v) / 3.0)), ""),
    }
    return table[shape]


def frame_of(building: BuildingPrism) -> Tuple[Any, Any, float, float, float, float]:
    """Longest wall, the wall most square to it, and the footprint's extent: along u and inwards v."""
    main = max(building.facades, key=lambda f: f.length)
    along = (np.array(main.p1) - main.p0) / main.length
    points = np.array(building.footprint_local, float) - main.p0
    u, v = points @ along, -(points @ np.array(main.normal))
    side = max(building.facades, key=lambda f: (round(abs(float((np.array(f.p1) - f.p0) @ along) / f.length) < 0.02), f.length))
    return main, side, float(u.min()), float(u.max()), float(v.min()), float(v.max())


def render(node: Node, building: BuildingPrism, palette: dict) -> List[FacadeElementPlacement]:
    """Placements above the building's height."""
    p = node.params
    main, side, u0, u1, v0, v1 = frame_of(building)
    over = p["overhang"]
    u0, u1, v0, v1 = u0 - over, u1 + over, v0 - over, v1 + over
    w, d, top = u1 - u0, v1 - v0, building.height
    color = node.paint
    while isinstance(color, str):
        color = palette[color]
    out: List[FacadeElementPlacement] = []

    def add(points: Sequence, facade: Any, near: float, far: float, tint: float = 1.0) -> None:
        """An upright polygon (along the wall, height) pushed from ``far`` to ``near`` metres in front of a wall."""
        uv = [[float(x / facade.length), float((top + y) / building.height)] for x, y in points]
        xs, ys = [q[0] for q in uv], [q[1] for q in uv]
        if max(ys) - min(ys) < 1e-4 or near - far < 1e-3:
            return
        out.append(FacadeElementPlacement(
            id=f"{building.id}-roof-{len(out)}", model_id=node.type, category="Roof", family="trim", facade_index=facade.index,
            u=(min(xs) + max(xs)) / 2, v=(min(ys) + max(ys)) / 2, width=(max(xs) - min(xs)) * facade.length,
            height=(max(ys) - min(ys)) * building.height, depth=near - far, surface_offset_m=far, outline_uv=uv,
            color_rgb=[min(255, round(c * tint)) for c in color], source="inferred"))

    def slab(a0: float, a1: float, b0: float, b1: float, y0: float, y1: float) -> None:
        add([(a0, y0), (a1, y0), (a1, y1), (a0, y1)], main, -b0, -b1)

    shape, rise = p["shape"], p["rise"]
    # A bounding rectangle would bridge every deep wing recess. Split at every
    # footprint vertex, then sample the roof only over actual occupied intervals.
    if len(building.facades)>4 and shape not in ("rail","parapet","flare","pergola"):
        from shapely.geometry import LineString,Polygon
        along=(np.array(main.p1)-main.p0)/main.length
        points=np.array(building.footprint_local)-main.p0
        body=Polygon(np.column_stack((points@along,-(points@main.normal)))).buffer(over,join_style=2)
        if body.geom_type=="Polygon" and body.area<w*d*.999:
            breaks=sorted({*np.linspace(v0,v1,25),*(v for _,v in body.exterior.coords if v0<v<v1)})
            height=None if shape=="slab" else surface(p,w,d)[0]
            for low,high in zip(breaks,breaks[1:]):
                if high-low<.001:
                    continue
                mid=(low+high)*.5
                cut=body.intersection(LineString([(u0,mid),(u1,mid)]))
                for line in getattr(cut,"geoms",[cut]):
                    if line.length<.002:
                        continue
                    a,_,b,_=line.bounds
                    if height is None:
                        slab(a,b,low,high,0,rise)
                    else:
                        x=np.linspace(a,b,25)
                        y=height(x-u0,np.full_like(x,mid-v0))
                        if y.max()>.02:
                            add([(a,-.02),*zip(x,y),(b,-.02)],main,-low,-high)
            return out
    if shape == "slab":
        slab(u0, u1, v0, v1, 0.0, rise)
    elif shape in ("parapet", "rail"):
        thick = 0.06 if shape == "rail" else 0.25
        points = np.array(building.footprint_local, float)
        for f in building.facades:
            low = rise - 0.06 if shape == "rail" else 0.0
            add([(0, low), (f.length, low), (f.length, rise), (0, rise)], f, over + 0.02, over - thick)
            if shape == "rail":
                for k in range(max(2, round(f.length / 1.2)) + 1):
                    x = f.length * k / max(2, round(f.length / 1.2))
                    add([(x - 0.02, 0), (x + 0.02, 0), (x + 0.02, rise), (x - 0.02, rise)], f, 0.0, -0.04)
    elif shape == "flare":
        for k in range(6):  # a fascia that leans outwards
            for f in building.facades:
                a = over * (k + 1) / 6
                add([(-a, rise * k / 6), (f.length + a, rise * k / 6), (f.length + a, rise * (k + 1) / 6), (-a, rise * (k + 1) / 6)], f, a, -0.3)
    elif shape == "pergola":
        for k in range(max(2, round(w / 0.8)) + 1):
            a = u0 + w * k / max(2, round(w / 0.8))
            slab(a - 0.05, a + 0.05, v0, v1, rise - 0.15, rise)
        for a in (u0, (u0 + u1) / 2, u1):
            for b in (v0, v1):
                slab(a - 0.08, a + 0.08, b - 0.08, b + 0.08, 0.0, rise - 0.15)
    else:
        height, axis = surface(p, w, d)
        if axis == "v":  # constant along the main wall: one exact profile, seen from the side wall
            along = (np.array(side.p1) - side.p0) / side.length
            inward = -np.array(main.normal)
            sign = 1.0 if along @ inward > 0 else -1.0
            origin = np.array(side.p0, float) - main.p0
            start_v, start_u = float(origin @ inward), float(origin @ ((np.array(main.p1) - main.p0) / main.length))
            outward = 1.0 if np.array(side.normal) @ (np.array(main.p1) - main.p0) > 0 else -1.0
            b = np.unique(np.concatenate([np.linspace(0, d, 25), [d * p.get("ridge", 0.5)]]))
            h = height(np.full_like(b, w / 2), b)
            line = [(sign * (v0 + x - start_v), y) for x, y in zip(b, h)]
            near, far = sorted((outward * (u0 - start_u), outward * (u1 - start_u)), reverse=True)
            if (np.diff(h[(b > 0) & (b < d)]) != 0).any() or h.max() > 0:
                add([(line[0][0], -0.02), *line, (line[-1][0], -0.02)], side, near, far)
        else:
            slices = 1 if axis == "u" else min(28, max(8, round(d / 0.6)))
            a = np.linspace(0, w, 25) if axis != "u" else np.unique(np.concatenate(
                [np.linspace(0, w, 25), *[np.arange(0, w, p.get("step", 6) / 2) + e for e in (0, -1e-3)]]).clip(0, w))
            for k in range(slices):
                b = d * (k + 0.5) / slices
                h = height(a, np.full_like(a, b))
                if h.max() > 0.02:
                    add([(u0 + a[0], -0.02), *[(u0 + x, y) for x, y in zip(a, h)], (u0 + a[-1], -0.02)], main,
                        -(v0 + d * k / slices), -(v0 + d * (k + 1) / slices), 1.0 - 0.06 * (k % 2))
    return out
