"""Flat drawings of fitted walls, for checks and review sheets."""
from __future__ import annotations

from typing import Any, Tuple

import cv2
import numpy as np

from ..models import BuildingPrism

KINDS = {"wall": 0, "window": 1, "door": 2, "balcony": 3, "trim": 4}


def draw_wall(building: BuildingPrism, facade: Any, scale: float = 20.0) -> Tuple[np.ndarray, np.ndarray]:
    """RGB elevation and a label per pixel (see ``KINDS``), seen straight on from outside."""
    width, height = facade.length, building.height
    cols, rows = max(2, round(width * scale)), max(2, round(height * scale))
    image = np.full((rows, cols, 3), facade.main_color_rgb or [190, 185, 176], np.uint8)
    labels = np.zeros((rows, cols), np.uint8)
    planes = np.zeros((rows, cols), np.float32)

    def box(u0: float, u1: float, v0: float, v1: float) -> Tuple[slice, slice]:
        return (slice(max(0, round((1 - v1) * rows)), max(0, round((1 - v0) * rows))),
                slice(max(0, round(u0 * cols)), max(0, round(u1 * cols))))

    for p in facade.pieces:
        area = box(p.u0, p.u1, p.v0, p.v1)
        image[area], planes[area] = p.color_rgb, p.offset_m
    parts = [e for e in building.facade_elements if e.facade_index == facade.index and e.mount == "facade"]

    def front(e: Any) -> float:
        row, col = min(rows - 1, max(0, int((1 - e.v) * rows))), min(cols - 1, max(0, int(e.u * cols)))
        return (planes[row, col] if e.surface_offset_m is None else e.surface_offset_m) + e.depth

    for e in sorted(parts, key=front):  # nearest to the viewer last
        area = box(e.u - e.width / 2 / width, e.u + e.width / 2 / width, e.v - e.height / 2 / height, e.v + e.height / 2 / height)
        if e.outline_uv:
            points = np.array([[u * cols, (1 - v) * rows] for u, v in e.outline_uv]).round().astype(np.int32)
            cv2.fillPoly(image, [points], [int(c) for c in e.color_rgb])
            continue
        image[area] = e.color_rgb
        labels[area] = {"window": 1, "door": 2, "projection": 3}.get(e.family, 4)
    return image, labels
