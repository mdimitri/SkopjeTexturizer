"""Conservative outdoor unit candidates from high resolution rectified wall crops."""

import cv2
import numpy as np

from .models import FacadeElementPlacement


def fans(rgb, valid, length):
    """Match a dark disk and a light casing. Reject lines, shadow edges and foliage."""
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    pixels = gray.shape[1]/length
    proposals = []
    for r in sorted({round(pixels*t) for t in (.19, .21, .225, .255)}):
        if r < 5:
            continue
        y, x = np.mgrid[-2*r:2*r+1, -2*r:2*r+1]/r
        radius = np.hypot(x, y)
        core = radius < .72
        ring = (radius >= 1.04) & (radius < 1.37)
        center = cv2.filter2D(gray, -1, core.astype(np.float32)/core.sum())
        rim = cv2.filter2D(gray, -1, ring.astype(np.float32)/ring.sum())
        delta = rim-center
        interior = cv2.erode(valid.astype(np.uint8), np.ones((2*r, 2*r), np.uint8))
        ok = (interior > 0) & (rim > 95) & (delta > 38)
        ok &= delta >= cv2.dilate(delta, np.ones((r+1, r+1), np.uint8))
        sectors = [ring & (np.cos(np.arctan2(y, x)-np.pi*k/4) > .92) for k in range(8)]
        target = np.clip((1.22-radius)*2.1, 0, 1)
        area = (abs(x) < 1.58) & (abs(y) < 1.32)
        for j, i in zip(*np.where(ok)):
            if i < 2*r or j < 2*r or i+2*r >= gray.shape[1] or j+2*r >= gray.shape[0]:
                continue
            region = np.s_[j-2*r:j+2*r+1, i-2*r:i+2*r+1]
            patch = gray[region]
            color = rgb[region][ring].mean(axis=0)
            contrast = delta[j, i]
            if np.ptp(color) > 32 or patch[core].std() > .35*contrast or patch[ring].std() > .45*contrast:
                continue
            if min(patch[s].mean() for s in sectors) < center[j, i]+5:
                continue
            if patch[(abs(y)<.6) & (abs(x)>1.35)].mean() < rim[j, i] - 18:
                continue
            corr = np.corrcoef(target[area], -patch[area])[0, 1]
            if corr >= .74 and contrast*corr >= 45:
                proposals.append((float(contrast*corr), int(i), int(j), r, color, center[j, i]))
    selected = []
    for candidate in sorted(proposals, key=lambda p: -p[0]):
        _, x, y, radius, _, _ = candidate
        if all(np.hypot(x-a, y-b) > 3*radius for _, a, b, _, _, _ in selected):
            selected.append(candidate)
    return selected


def add_equipment(building, face, view, rgb, weight):
    rows, cols = weight.shape
    scale = face.length/cols
    origin = np.asarray(face.p0)
    camera = np.array([view.params["x"], view.params["z"]]) - origin
    distance = camera @ face.normal
    if distance <= 2:
        return
    camera_u = camera @ (np.asarray(face.p1)-origin)/face.length**2
    for i, (_, x, y, r, color, dark) in enumerate(fans(rgb, weight > 0, face.length)):
        u, v = (x+.5)/cols, 1-(y+.5)/rows
        if v*building.height < 2.6:
            continue
        base = max((part.offset_m for part in face.pieces
                    if part.u0 <= u <= part.u1 and part.v0 <= v <= part.v1), default=0.)
        # Clear projecting parapets. Reintersect the fan center on the unit's front plane.
        front = base+.76
        u += (camera_u-u)*front/distance
        v += (view.params["y"]/building.height-v)*front/distance
        radius = r*scale*(1-front/distance)
        if min(u, 1-u)*face.length < 2.5*radius or min(v, 1-v)*building.height < 1.5*radius:
            continue
        unit = FacadeElementPlacement(
            id=f"{building.id}-fac{face.index}-ac{i}", model_id="outdoor-unit",
            family="fixture", category="Air-conditioning unit candidate", facade_index=face.index,
            u=u+.42*radius/face.length, v=v, width=3.65*radius, height=2.65*radius,
            depth=.29, surface_offset_m=base+.45, rectangular=True,
            color_rgb=np.rint(color).astype(int).tolist(), source_camera_ids=[view.id],
            source="fitted", fit_confidence=.5)
        circle = [[u+radius*np.cos(t)/face.length, v+radius*np.sin(t)/building.height]
                  for t in np.linspace(0, 2*np.pi, 16, endpoint=False)]
        grille = unit.model_copy(update={
            "id": unit.id+"-fan", "model_id": "fan-grille", "category": "Fan grille",
            "u": u, "width": 2*radius, "height": 2*radius, "outline_uv": circle,
            "rectangular": False, "depth": .012, "surface_offset_m": base+.74,
            "color_rgb": [int(dark)]*3})
        building.facade_elements.extend([unit, grille])
