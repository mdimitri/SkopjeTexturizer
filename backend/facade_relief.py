"""Fit bounded wall recesses and projections with independent-view evidence."""

import math

import cv2
import numpy as np
from shapely.geometry import Polygon


OFFSETS = (0.0, -0.5, 0.5, -1.0, 1.0)


def fit_relief(facade, views, colors, weights):
    """Choose one plane per bay using cross-view high-pass consistency."""
    _, count, rows, cols, _ = colors.shape
    edges = np.rint(np.linspace(0, cols, max(1, min(10, round(facade.length / 5))) + 1)).astype(int)
    choices = np.zeros(len(edges) - 1, dtype=int)
    if count < 2:
        return edges, choices
    common = weights.min(axis=0)
    mx = (facade.p0[0] + facade.p1[0]) / 2
    mz = (facade.p0[1] + facade.p1[1]) / 2
    bearings = [math.atan2(v.params["x"] - mx, v.params["z"] - mz) for v in views]
    signal = np.empty(colors.shape[:-1], dtype=np.float32)
    for angle, images in enumerate(colors):
        for i, image in enumerate(images):
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY).astype(np.float32)
            signal[angle, i] = gray - cv2.GaussianBlur(gray, (0, 0), 2)

    for bay, (start, end) in enumerate(zip(edges, edges[1:])):
        losses = np.zeros(len(OFFSETS))
        total = 0.0
        agreements = np.zeros(len(OFFSETS), dtype=int)
        for i in range(count):
            for j in range(i + 1, count):
                if math.cos(bearings[i] - bearings[j]) > math.cos(math.radians(7)):
                    continue
                trust = np.minimum(common[i, :, start:end], common[j, :, start:end])
                if np.count_nonzero(trust) < max(40, 0.10 * trust.size):
                    continue
                first, second = signal[:, i, :, start:end], signal[:, j, :, start:end]
                size = trust.sum()
                energy = ((first[0]**2 + second[0]**2) * trust).sum() / (2 * size)
                if energy < 22:
                    continue
                quality = np.sum(np.minimum((first - second)**2, 55**2) * trust, axis=(1, 2)) / size
                losses += size * quality
                total += size
                agreements += quality < quality[0] * 0.82
        if total:
            losses /= total
            scores = losses + np.array([0, 8, 8, 18, 18])
            best = int(scores.argmin())
            if agreements[best] and scores[best] < 0.94 * losses[0]:
                choices[bay] = best
    return edges, choices


def choose_planes(colors, weights, edges, choices):
    images, support = colors[0].copy(), weights[0].copy()
    for start, end, choice in zip(edges, edges[1:], choices):
        if choice:
            images[:, :, start:end] = colors[choice, :, :, start:end]
            support[:, :, start:end] = weights[choice, :, :, start:end]
    return images, support


def render_from_camera(model, facade, height, view, edges, choices):
    """Project the fitted planes onto the fixed OSM wall rays used by the metric."""
    if not any(choices):
        return model
    rows, cols = model.shape[:2]
    u, v = np.meshgrid((np.arange(cols) + 0.5) / cols, 1 - (np.arange(rows) + 0.5) / rows)
    dx, dz = facade.p1[0] - facade.p0[0], facade.p1[1] - facade.p0[1]
    cx, cz = view.params["x"] - facade.p0[0], view.params["z"] - facade.p0[1]
    distance = cx * facade.normal[0] + cz * facade.normal[1]
    camera_u = (cx * dx + cz * dz) / (dx * dx + dz * dz)
    camera_v = view.params["y"] / height
    rendered = model.copy()
    # Backmost panels are painted first where an extrusion crosses a bay boundary.
    for bay in np.argsort([OFFSETS[i] for i in choices]):
        offset = OFFSETS[choices[bay]]
        if offset == 0 or distance <= offset + 0.1:
            continue
        factor = offset / distance
        x = ((u + (camera_u - u) * factor) * cols - 0.5).astype(np.float32)
        y = ((1 - v - (camera_v - v) * factor) * rows - 0.5).astype(np.float32)
        visible = (x >= edges[bay] - 0.5) & (x < edges[bay + 1] - 0.5) & (y >= 0) & (y <= rows - 1)
        sampled = cv2.remap(model, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        rendered[visible] = sampled[visible]
    return rendered


def fitted_outline(facades, layouts):
    profiles = [
        [(left / edges[-1], right / edges[-1], OFFSETS[choice])
         for left, right, choice in zip(edges, edges[1:], choices)]
        for edges, choices in layouts
    ]
    return outline_from_profiles(facades, profiles)


def outline_from_profiles(facades, profiles):
    if not any(offset for profile in profiles for _, _, offset in profile):
        return []
    outline = []
    for facade, profile in zip(facades, profiles):
        dx, dz = facade.p1[0] - facade.p0[0], facade.p1[1] - facade.p0[1]
        for left, right, offset in profile:
            for u in (left, right):
                point = [round(facade.p0[0] + u * dx + offset * facade.normal[0], 4),
                         round(facade.p0[1] + u * dz + offset * facade.normal[1], 4)]
                if not outline or point != outline[-1]:
                    outline.append(point)
    if len(outline) > 1 and outline[0] == outline[-1]:
        outline.pop()
    polygon = Polygon(outline) if len(outline) >= 3 else None
    return outline if polygon and polygon.is_valid and polygon.area > 1 else []


def apply_relief_sections(pieces, sections):
    """Split the panel grid along both axes so returns meet every adjacent panel."""
    if not sections:
        return pieces
    us = sorted({value for panel in [*pieces, *sections] for value in (panel.u0, panel.u1)})
    vs = sorted({value for panel in [*pieces, *sections] for value in (panel.v0, panel.v1)})
    result = []
    for bottom, top in zip(vs, vs[1:]):
        v = (bottom + top) / 2
        for left, right in zip(us, us[1:]):
            u = (left + right) / 2
            piece = next((p for p in pieces if p.u0 <= u < p.u1 and p.v0 <= v < p.v1), None)
            if piece is None:
                continue
            section = next((s for s in reversed(sections) if s.u0 <= u < s.u1 and s.v0 <= v < s.v1), None)
            result.append(piece.model_copy(update={
                "u0": left, "u1": right, "v0": bottom, "v1": top,
                "offset_m": section.offset_m if section else piece.offset_m,
            }))
    return result
