"""Evidence-gated multi-wing, zigzag-brick, green-wing, arched-pavilion, and terraced-mall fitters."""

from __future__ import annotations

from types import SimpleNamespace
import math

import cv2
import numpy as np

from .facade_layouts import FRAME, GLASS, Wall, color
from .facade_relief import apply_relief_sections
from .facade_tower_types import (
    _build_storefront_ground,
    _is_cell_closed,
    _place_glazed_terrace,
    _rspan,
)
from .models import FacadeElementPlacement, FacadeReliefSection


def _best_face_sample(face, height: float, wall_samples_fn, fused_fn):
    h_px = min(640, max(128, round(380 * height / max(face.length, 6.0))))
    raw = wall_samples_fn(face, (h_px, 380))
    if not raw:
        return None
    fused = fused_fn(raw)
    if fused is not None and (fused[3] > 0).mean() >= (raw[0][3] > 0).mean() + 0.03:
        return fused
    return raw[0]


def _make_wall(building, face, levels: int, sample) -> Wall:
    if sample is None:
        h_px = max(128, round(320 * building.height / max(face.length, 6.0)))
        sample = (
            0.0,
            SimpleNamespace(id="inferred"),
            np.zeros((h_px, 320, 3), dtype=np.uint8),
            np.zeros((h_px, 320), dtype=np.float32),
        )
    return Wall(building, face, levels, sample)


# ---------------------------------------------------------------------------
# 1. Low-Rise Terraced Commercial Mall (e.g. Tri Biseri, 0053_osm)
# ---------------------------------------------------------------------------

def _fit_terraced_mall(building, levels: int, height: float, face_samples: dict, stacks: dict) -> list:
    use = building.tags.get("building")
    if levels > 4 or height > 14.5 or len(building.facades) < 6 or use not in {None, "yes", "commercial", "retail"}:
        return []
    # Require strong horizontal terraced ribbon-glazing evidence on high-coverage faces
    horiz_votes = 0
    wall_cols = []
    for f in building.facades:
        smp = face_samples.get(f.index)
        if not smp or (smp[3] > 0).mean() < 0.45:
            continue
        rgb = smp[2].astype(np.float32)
        m = smp[3] > 0
        gray = rgb.mean(axis=2)
        dy = float(np.abs(gray[3:, :] - gray[:-3, :])[m[3:, :] & m[:-3, :]].mean()) if m[3:, :].any() else 0.0
        dx = float(np.abs(gray[:, 3:] - gray[:, :-3])[m[:, 3:] & m[:, :-3]].mean()) if m[:, 3:].any() else 0.0
        dark_band = float((gray[m] < 105).mean())
        pale = m & (np.ptp(rgb, axis=2) < 28) & (gray > 140)
        if dy > dx * 1.05 and dark_band >= 0.28:
            horiz_votes += 1
        if pale.sum() >= 60:
            wall_cols.append(np.percentile(rgb[pale], 75, axis=0))
    if horiz_votes < 2:
        return []

    concrete = np.clip(np.median(wall_cols, axis=0) if wall_cols else np.array([202.0, 200.0, 192.0]), 175.0, 226.0)
    dark_steel = np.array([62.0, 68.0, 74.0])
    mall_levels = max(2, min(3, round(height / 3.8)))
    layouts = []
    for f in building.facades:
        w = _make_wall(building, f, mall_levels, face_samples.get(f.index))
        W = float(w.w)
        p = w.pitch
        # Open terraced stepped setback: upper gallery slightly recessed behind open terrace slab
        w.surface(concrete, np.arange(1, mall_levels) * p, [(0.0, W, concrete, 0.0)])
        top_v0 = 1.0 - (1.0 / mall_levels)
        setback = [FacadeReliefSection(u0=0.0, u1=1.0, v0=top_v0, v1=1.0, offset_m=-0.85, source_camera_ids=[w.view.id])]
        w.face.relief_sections = setback
        w.face.pieces = apply_relief_sections(w.face.pieces, setback)

        n_bays = max(2, int(round(f.length / 2.8)))
        bay_w = (W * 0.94) / n_bays
        margin = W * 0.03
        for k in range(mall_levels):
            cy = (k + 0.50) * p
            y_slab = (k + 0.94) * p
            # Projecting continuous terrace floor slab & dark gallery railing
            w.box(W * 0.5, y_slab, W * 0.99, 0.11 * p, concrete * 0.92, 1.05 if k < mall_levels - 1 else 0.45)
            if k < mall_levels - 1:
                w.box(W * 0.5, cy + 0.28 * p, W * 0.98, 0.24 * p, dark_steel, 0.10, "Balcony", observed=True)
                w.details[-1].surface_offset_m = 0.88 + (-0.85 if k == 0 else 0.0)
                w.box(W * 0.5, cy + 0.14 * p, W * 0.98, 0.045 * p, concrete * 0.85, 0.12)
                w.details[-1].surface_offset_m = 0.88 + (-0.85 if k == 0 else 0.0)
            # Continuous ribbon storefront glazing along each terraced level
            for bi in range(n_bays):
                bx = margin + (bi + 0.5) * bay_w
                w.opening(
                    bx,
                    cy - (0.06 * p if k < mall_levels - 1 else 0.0),
                    bay_w * 0.90,
                    (0.68 if k < mall_levels - 1 else 0.78) * p,
                    "Door" if (k == mall_levels - 1 and bi == n_bays // 2) else "Window",
                    panes=2,
                )
        # Roof fascia overhang
        w.box(W * 0.5, 0.06 * p, W * 0.99, 0.12 * p, dark_steel, 0.95)
        stacks[f.index] = w.result()
        layouts.append((w, None))
    return layouts


# ---------------------------------------------------------------------------
# 2. Low-Rise Arched Pavilion (e.g. Sandanski 9A, 0078_osm & 0098_osm)
# ---------------------------------------------------------------------------

def _fit_arched_pavilion(building, levels: int, height: float, face_samples: dict, stacks: dict) -> list:
    if levels > 4 or height > 14.5 or len(building.facades) < 6:
        return []
    white_faces = 0
    arcade_faces = set()
    wall_cols = []
    for f in building.facades:
        smp = face_samples.get(f.index)
        if not smp or (smp[3] > 0).mean() < 0.35:
            continue
        rgb = smp[2].astype(np.float32)
        m = smp[3] > 0
        h, w_px = m.shape
        lum = rgb.mean(axis=2)
        ptp = np.ptp(rgb, axis=2)
        white_m = m & (ptp < 26) & (lum > 152)
        brick_m = m & (rgb[:, :, 0] - rgb[:, :, 1] > 18) & (rgb[:, :, 0] - rgb[:, :, 2] > 26)
        if float(white_m.sum()) / max(int(m.sum()), 1) >= 0.30 and float(brick_m.sum()) / max(int(m.sum()), 1) < 0.08:
            white_faces += 1
            wall_cols.append(np.percentile(rgb[white_m], 82, axis=0))
            # Check ground-half alternating bright pillars & dark arcade bays (0078_osm)
            lo_m = m[h // 2 :, :]
            if lo_m.mean() >= 0.30:
                col_lum = np.where(lo_m.sum(0) > 6, (lum[h // 2 :, :] * lo_m).sum(0) / np.maximum(1, lo_m.sum(0)), 170.0)
                dark_cols = (col_lum < 125.0).astype(np.uint8)
                runs = np.flatnonzero(np.diff(np.r_[0, dark_cols, 0])).reshape(-1, 2)
                bays = [r for r in runs if r[1] - r[0] >= max(10, int(0.05 * w_px))]
                if len(bays) >= 2:
                    arcade_faces.add(f.index)
    if white_faces < 2 or not arcade_faces:
        return []

    plaster = np.clip(np.median(wall_cols, axis=0) if wall_cols else np.array([216.0, 214.0, 206.0]), 192.0, 236.0)
    pav_levels = max(2, min(3, round(height / 3.8)))
    layouts = []
    for f in building.facades:
        smp = face_samples.get(f.index)
        w = _make_wall(building, f, pav_levels, smp)
        W = float(w.w)
        p = w.pitch
        w.surface(plaster, np.arange(1, pav_levels) * p, [(0.0, W, plaster, 0.0)])
        w.face.relief_sections = [
            FacadeReliefSection(u0=0.0, u1=1.0, v0=0.0, v1=1.0, offset_m=0.0, source_camera_ids=[w.view.id])
        ]
        # Top cornice trim
        w.box(W * 0.5, 0.05 * p, W, 0.09 * p, plaster * 0.90, 0.22)

        # Keep observed plain side walls (e.g. 0098_osm) cleanly plain with only sparse windows!
        is_plain_observed = (
            f.index not in arcade_faces
            and smp is not None
            and (smp[3] > 0).mean() >= 0.40
            and f.length >= 12.0
        )
        if is_plain_observed:
            n_w = max(2, min(4, int(round(f.length / 5.5))))
            for wi in range(n_w):
                ux = 0.16 + 0.68 * (wi / max(1, n_w - 1)) if n_w > 1 else 0.5
                w.opening(ux * W, 0.52 * p, 0.08 * W, 0.46 * p, "Window", panes=1)
        else:
            # Arched ground colonnade openings with projecting white pillars + upper arched windows (0078_osm)
            n_arches = max(2, min(6, int(round(f.length / 4.2))))
            span = (W * 0.92) / n_arches
            margin = W * 0.04
            for ai in range(n_arches):
                cx = margin + (ai + 0.5) * span
                # Ground-floor arched arcade bay using real arched catalog element + flanking pillars
                gf_cy = (pav_levels - 0.50) * p
                w.details.append(
                    FacadeElementPlacement(
                        id=f"{building.id}-grid-{f.index}-arch-gf-{ai}",
                        facade_index=f.index,
                        u=cx / W,
                        v=1.0 - gf_cy / w.h,
                        width=span * 0.78 * f.length / W,
                        height=0.82 * p * building.height / w.h,
                        surface_offset_m=0.0,
                        depth=0.22,
                        category="Door",
                        family="door",
                        model_id="arched_bazaar_shop_opening__v10",
                        rectangular=False,
                        color_rgb=[58, 66, 72],
                        source_camera_ids=[w.view.id],
                        source="fitted" if f.index in arcade_faces else "inferred",
                        fit_confidence=0.72 if f.index in arcade_faces else 0.30,
                    )
                )
                # Projecting arcade colonnade pillar
                w.box(margin + ai * span, gf_cy, span * 0.16, 0.92 * p, plaster * 1.03, 0.38)
                # Upper-floor arched window aligned above each ground arch
                for k in range(pav_levels - 1):
                    cy = (k + 0.52) * p
                    w.details.append(
                        FacadeElementPlacement(
                            id=f"{building.id}-grid-{f.index}-arch-up-{k}-{ai}",
                            facade_index=f.index,
                            u=cx / W,
                            v=1.0 - cy / w.h,
                            width=span * 0.62 * f.length / W,
                            height=0.58 * p * building.height / w.h,
                            surface_offset_m=0.0,
                            depth=0.14,
                            category="Window",
                            family="window",
                            model_id="round_arch_window__v09",
                            rectangular=False,
                            color_rgb=[62, 74, 84],
                            source_camera_ids=[w.view.id],
                            source="fitted" if f.index in arcade_faces else "inferred",
                            fit_confidence=0.72 if f.index in arcade_faces else 0.30,
                        )
                    )
            w.box(margin + n_arches * span, (pav_levels - 0.50) * p, span * 0.16, 0.92 * p, plaster * 1.03, 0.38)
            # Continuous horizontal string course between ground arcade & upper arched floor
            w.box(W * 0.5, (pav_levels - 1.0) * p, W * 0.98, 0.10 * p, plaster * 0.94, 0.30)

        stacks[f.index] = w.result()
        layouts.append((w, None))
    return layouts


# ---------------------------------------------------------------------------
# 3. Stepped Two-Block + Lower Central Link Residential Block (Jane Sandanski 9, 0086 & 0083)
# ---------------------------------------------------------------------------

def _fit_stepped_two_block(building, levels: int, height: float, face_samples: dict, stacks: dict) -> list:
    if not (3 <= levels <= 5 and 10.5 <= height <= 17.0 and len(building.facades) == 4):
        return []
    long_faces = [f for f in building.facades if f.length >= 45.0]
    short_faces = [f for f in building.facades if f.length < 22.0]
    if len(long_faces) != 2 or len(short_faces) != 2:
        return []
    # Check for white concrete walls + red-brick under-window spandrel bands on long face
    brick_spandrel_ok = False
    white_cols = []
    brick_cols = []
    for f in long_faces:
        smp = face_samples.get(f.index)
        if not smp or (smp[3] > 0).mean() < 0.35:
            continue
        rgb = smp[2].astype(np.float32)
        m = smp[3] > 0
        r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
        white = m & (np.ptp(rgb, axis=2) < 28) & (rgb.mean(axis=2) > 152)
        brick = m & (r - g > 16) & (r - b > 24) & (r > 90)
        if float(white.sum()) / max(int(m.sum()), 1) >= 0.25 and float(brick.sum()) / max(int(m.sum()), 1) >= 0.045:
            brick_spandrel_ok = True
            white_cols.append(np.percentile(rgb[white], 82, axis=0))
            brick_cols.append(np.percentile(rgb[brick], 68, axis=0))
    if not brick_spandrel_ok:
        return []

    concrete = np.clip(np.median(white_cols, axis=0), 192.0, 234.0)
    brick = np.clip(np.median(brick_cols, axis=0), 82.0, 210.0)
    roof_tile = np.array([156.0, 96.0, 74.0])
    n_floors = 4
    layouts = []
    roof_master = None
    roof_rear = None

    for f in building.facades:
        w = _make_wall(building, f, n_floors, face_samples.get(f.index))
        W = float(w.w)
        p = w.pitch
        if f in long_faces:
            # Two large symmetric 4-storey white blocks left [0.00..0.42] and right [0.58..0.88]
            # connected by a lower 3-storey recessed central link [0.42..0.58] with 2 terrace verticals,
            # plus a lower stepped triangular-roof end wing [0.88..1.00] (0083_osm)!
            strips_norm = [
                (0.000, 0.420, concrete, 0.45),
                (0.420, 0.580, concrete * 0.92, -0.75),
                (0.580, 0.880, concrete, 0.45),
                (0.880, 1.000, concrete * 0.96, 0.15),
            ]
            w.surface(concrete, np.arange(1, n_floors) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm])

            # Two main blocks: symmetric terraces and window verticals with brick spandrel undersides
            for blk_u0, blk_u1 in ((0.00, 0.42), (0.58, 0.88)):
                bw = blk_u1 - blk_u0
                # Pattern across each block: [terrace | win+brick | concrete | win+brick | terrace | win+brick]
                bays = [
                    (0.11, "terrace"),
                    (0.27, "win_brick"),
                    (0.45, "terrace"),
                    (0.63, "win_brick"),
                    (0.80, "terrace"),
                    (0.92, "win_brick"),
                ]
                for k in range(n_floors - 1):
                    cy = (k + 0.50) * p
                    for rel_u, bkind in bays:
                        ux = blk_u0 + rel_u * bw
                        if bkind == "terrace":
                            _place_glazed_terrace(
                                w, ux * W, cy, 0.13 * bw * W, p, concrete * 0.94, np.array(FRAME, dtype=np.float32),
                                closed=(k == 2), panes=2,
                            )
                        else:
                            w.opening(ux * W, cy - 0.10 * p, 0.11 * bw * W, 0.48 * p, "Window", panes=2)
                            # Signature red-brick spandrel panel directly underneath each window!
                            w.box(ux * W, cy + 0.28 * p, 0.12 * bw * W, 0.26 * p, brick, 0.06)

            # Lower central recessed link [0.42..0.58]: 2 upper residential floors (3 storeys total) + 2 terrace verticals
            for k in range(1, n_floors - 1):
                cy = (k + 0.50) * p
                for ux in (0.462, 0.538):
                    _place_glazed_terrace(
                        w, ux * W, cy, 0.064 * W, p, concrete * 0.92, np.array(FRAME, dtype=np.float32),
                        closed=False, panes=2,
                    )

            # Lower stepped right end [0.88..1.00] (0083_osm): lower floor count + terrace vertical
            for k in range(1, n_floors - 1):
                cy = (k + 0.50) * p
                _place_glazed_terrace(
                    w, 0.94 * W, cy, 0.08 * W, p, concrete * 0.94, np.array(FRAME, dtype=np.float32),
                    closed=False, panes=2,
                )

            _build_storefront_ground(w, (n_floors - 1) * p, concrete, concrete * 0.88, central_canopy=False)

            # Pitched roof spans over left block, lower central link, right block, and triangular gable right end (0083_osm)
            h_base = float(height)
            c_col = color(concrete)
            r_col = color(roof_tile)
            w.face.roof_spans = [
                _rspan(w, u0=0.000, u1=0.210, left_m=h_base + 0.45, right_m=h_base + 1.45, offset_m=0.45, canopy_m=0.80, color_rgb=c_col, fascia_rgb=r_col),
                _rspan(w, u0=0.210, u1=0.420, left_m=h_base + 1.45, right_m=h_base + 0.65, offset_m=0.45, canopy_m=0.80, color_rgb=c_col, fascia_rgb=r_col),
                _rspan(w, u0=0.420, u1=0.580, left_m=h_base - 1.60, right_m=h_base - 1.60, offset_m=-0.75, canopy_m=-0.40, color_rgb=c_col, fascia_rgb=r_col),
                _rspan(w, u0=0.580, u1=0.730, left_m=h_base + 0.65, right_m=h_base + 1.45, offset_m=0.45, canopy_m=0.80, color_rgb=c_col, fascia_rgb=r_col),
                _rspan(w, u0=0.730, u1=0.880, left_m=h_base + 1.45, right_m=h_base + 0.55, offset_m=0.45, canopy_m=0.80, color_rgb=c_col, fascia_rgb=r_col),
                _rspan(w, u0=0.880, u1=0.940, left_m=h_base - 1.40, right_m=h_base - 0.10, offset_m=0.15, canopy_m=0.45, color_rgb=c_col, fascia_rgb=r_col),
                _rspan(w, u0=0.940, u1=1.000, left_m=h_base - 0.10, right_m=h_base - 1.40, offset_m=0.15, canopy_m=0.45, color_rgb=c_col, fascia_rgb=r_col),
            ]
            w.face.cross_roof = [[0.0, 0.0], [0.5, 1.15], [1.0, 0.0]]
            if roof_master is None:
                roof_master = w.face
            else:
                roof_rear = w.face
        else:
            # Short end wall: symmetric white concrete with central brick-underside window pair
            w.surface(concrete, np.arange(1, n_floors) * p, [(0.0, W, concrete, 0.0)])
            w.face.relief_sections = [
                FacadeReliefSection(u0=0.0, u1=1.0, v0=0.0, v1=1.0, offset_m=0.0, source_camera_ids=[w.view.id])
            ]
            for k in range(n_floors - 1):
                cy = (k + 0.50) * p
                for ux in (0.34, 0.66):
                    w.opening(ux * W, cy - 0.10 * p, 0.18 * W, 0.48 * p, "Window", panes=2)
                    w.box(ux * W, cy + 0.28 * p, 0.19 * W, 0.26 * p, brick, 0.06)
            _build_storefront_ground(w, (n_floors - 1) * p, concrete, concrete * 0.88, central_canopy=False)

        stacks[f.index] = w.result()
        layouts.append((w, None))

    if roof_master is not None and roof_rear is not None:
        roof_rear.depth_donor_face = roof_master.index
    return layouts


# ---------------------------------------------------------------------------
# 4. Zigzag Red-Brick Apartment Block (e.g. Sandanski 5, 0000_osm & 0010_osm)
# ---------------------------------------------------------------------------

def _fit_zigzag_brick_block(building, levels: int, height: float, face_samples: dict, stacks: dict) -> list:
    if not (5 <= levels <= 9 and 16.0 <= height <= 28.5 and len(building.facades) >= 8):
        return []
    brick_votes = 0
    brick_cols = []
    conc_cols = []
    for f in building.facades:
        smp = face_samples.get(f.index)
        if not smp or (smp[3] > 0).mean() < 0.16:
            continue
        rgb = smp[2].astype(np.float32)
        m = smp[3] > 0
        r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
        br = m & (r - g > 18) & (r - b > 28) & (r > 88)
        co = m & (np.ptp(rgb, axis=2) < 28) & (rgb.mean(axis=2) > 138)
        if float(br.sum()) / max(int(m.sum()), 1) >= 0.18:
            brick_votes += 1
            brick_cols.append(np.percentile(rgb[br], 66, axis=0))
        if co.sum() >= 60:
            conc_cols.append(np.percentile(rgb[co], 78, axis=0))
    if brick_votes < 2:
        return []

    brick = np.clip(np.median(brick_cols, axis=0), 85.0, 212.0)
    concrete = np.clip(np.median(conc_cols, axis=0) if conc_cols else np.array([202.0, 198.0, 190.0]), 178.0, 226.0)
    layouts = []
    for f in building.facades:
        w = _make_wall(building, f, levels, face_samples.get(f.index))
        W = float(w.w)
        p = w.pitch
        # Zigzag red-brick facade broken up by vertical concrete separator strips & corner concrete terraces
        if f.length >= 13.0:
            n_mods = max(2, min(4, int(round(f.length / 7.5))))
            strips = []
            # Edge concrete terraces at both ends of long wings
            edge_u = min(0.16, 2.6 / f.length)
            strips.append((0.0, edge_u * W, concrete * 0.94, 0.55))
            inner_span = 1.0 - 2.0 * edge_u
            sep_u = 0.024
            mod_u = inner_span / n_mods
            for mi in range(n_mods):
                m0 = edge_u + mi * mod_u
                m1 = edge_u + (mi + 1) * mod_u
                if mi > 0:
                    strips.append(((m0 - sep_u * 0.5) * W, (m0 + sep_u * 0.5) * W, concrete, 0.25))
                b0 = m0 + (sep_u * 0.5 if mi > 0 else 0.0)
                b1 = m1 - (sep_u * 0.5 if mi < n_mods - 1 else 0.0)
                strips.append((b0 * W, b1 * W, brick, 0.0))
            strips.append(((1.0 - edge_u) * W, W, concrete * 0.94, 0.55))
            w.surface(brick, np.arange(1, levels) * p, strips)

            for k in range(levels - 1):
                cy = (k + 0.50) * p
                # Concrete corner/edge terraces
                for ux in (edge_u * 0.5, 1.0 - edge_u * 0.5):
                    _place_glazed_terrace(
                        w, ux * W, cy, edge_u * 0.92 * W, p, concrete * 0.92, np.array(FRAME, dtype=np.float32),
                        closed=(k % 3 == 0), panes=2,
                    )
                # Regular window verticals inside each brick section
                for mi in range(n_mods):
                    m0 = edge_u + mi * mod_u + (sep_u * 0.5 if mi > 0 else 0.0)
                    m1 = edge_u + (mi + 1) * mod_u - (sep_u * 0.5 if mi < n_mods - 1 else 0.0)
                    mw = m1 - m0
                    for rel_x in (0.30, 0.70):
                        w.opening((m0 + rel_x * mw) * W, cy, 0.24 * mw * W, 0.54 * p, "Window", panes=2)
                    # Horizontal concrete floor lintel band
                    w.box(0.5 * (m0 + m1) * W, (k + 0.95) * p, mw * W, 0.075 * p, concrete * 0.92, 0.10)
        else:
            # Narrow zigzag return face: brick wall + vertical concrete separator + single/paired window vertical
            w.surface(brick, np.arange(1, levels) * p, [(0.0, W, brick, 0.0)])
            w.face.relief_sections = [
                FacadeReliefSection(u0=0.0, u1=1.0, v0=0.0, v1=1.0, offset_m=0.0, source_camera_ids=[w.view.id])
            ]
            for k in range(levels - 1):
                cy = (k + 0.50) * p
                w.opening(0.50 * W, cy, 0.28 * W, 0.54 * p, "Window", panes=2)
                w.box(0.50 * W, (k + 0.95) * p, W * 0.96, 0.075 * p, concrete * 0.92, 0.10)

        # Concrete roof cornice
        w.box(0.50 * W, 0.05 * p, W, 0.09 * p, concrete * 0.90, 0.30)
        _build_storefront_ground(w, (levels - 1) * p, concrete, concrete * 0.88, central_canopy=False)
        stacks[f.index] = w.result()
        layouts.append((w, None))
    return layouts


# ---------------------------------------------------------------------------
# 5. Symmetric Green-Extrusion Wing Blocks (Sandanski 19, 17, 15: 0037, 0018, 0049, 0019)
# ---------------------------------------------------------------------------

def _fit_green_wing_block(building, levels: int, height: float, face_samples: dict, stacks: dict, scene=None) -> list:
    if not (6 <= levels <= 10 and 18.0 <= height <= 32.0 and len(building.facades) == 4):
        return []
    long_faces = [f for f in building.facades if 34.0 <= f.length <= 52.0]
    short_faces = [f for f in building.facades if 15.0 <= f.length <= 21.0]
    if len(long_faces) != 2 or len(short_faces) != 2:
        return []

    green_votes = 0
    green_cols = []
    white_cols = []
    for f in building.facades:
        smp = face_samples.get(f.index)
        if not smp or (smp[3] > 0).mean() < 0.14:
            continue
        rgb = smp[2].astype(np.float32)
        m = smp[3] > 0
        h, _ = m.shape
        upper_m = m & (np.arange(h)[:, None] < 0.85 * h)
        r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
        gr = upper_m & (g - r > 5.0) & (g - b > 12.0) & (g > 64) & (rgb.mean(axis=2) < 192)
        wh = upper_m & (np.ptp(rgb, axis=2) < 28) & (rgb.mean(axis=2) > 142)
        if float(gr.sum()) / max(int(upper_m.sum()), 1) >= 0.085:
            green_votes += 1
            green_cols.append(np.percentile(rgb[gr], 60, axis=0))
        if wh.sum() >= 60:
            white_cols.append(np.percentile(rgb[wh], 78, axis=0))

    # Sibling transfer (e.g. Sandanski 15 borrowing green_wing_block from 17 or 19 when occluded!)
    if green_votes == 0 and scene:
        for other in scene:
            if other.id == building.id or len(other.facades) != 4:
                continue
            if float(np.linalg.norm(np.subtract(other.centroid_local, building.centroid_local))) > 160.0:
                continue
            o_long = sorted(f.length for f in other.facades)
            m_long = sorted(f.length for f in building.facades)
            if abs(o_long[-1] - m_long[-1]) / max(m_long[-1], 1.0) > 0.22:
                continue
            cols = [np.asarray(p.color_rgb, dtype=np.float32) for f in other.facades for p in f.pieces if p.color_rgb]
            if not cols:
                continue
            arr = np.vstack(cols)
            gm = (arr[:, 1] - arr[:, 0] > 10) & (arr[:, 1] - arr[:, 2] > 18)
            if gm.mean() >= 0.12 and any(f.roof_spans for f in other.facades):
                green_votes = 1
                green_cols.append(np.median(arr[gm], axis=0))
                wm = (np.ptp(arr, axis=1) < 22) & (arr.mean(axis=1) > 175)
                if wm.any():
                    white_cols.append(np.median(arr[wm], axis=0))
                break
    if green_votes == 0:
        return []

    green = np.clip(np.median(green_cols, axis=0) if green_cols else np.array([108.0, 134.0, 88.0]), 65.0, 178.0)
    if green[1] - green[0] < 12.0:
        green = np.array([108.0, 134.0, 88.0])
    concrete = np.clip(np.median(white_cols, axis=0) if white_cols else np.array([214.0, 218.0, 208.0]), 190.0, 234.0)
    green_roof = green * 0.76
    layouts = []
    roof_master = None
    roof_rear = None

    for f in building.facades:
        w = _make_wall(building, f, levels, face_samples.get(f.index))
        W = float(w.w)
        p = w.pitch
        if f in long_faces:
            # Symmetric green-extrusion wing block (0037_osm, 0018_osm, 0049_osm):
            # [0.00..0.16] extruded green end bay (+1.35m) with windows
            # [0.16..0.41] recessed white terrace & window wing (0.0m)
            # [0.41..0.59] raised central white concrete stair/balcony core (+0.90m)
            # [0.59..0.84] symmetric white terrace & window wing (0.0m)
            # [0.84..1.00] symmetric extruded green end bay (+1.35m) with windows!
            strips_norm = [
                (0.000, 0.165, green, 1.35),
                (0.165, 0.415, concrete, 0.0),
                (0.415, 0.585, concrete * 1.02, 0.90),
                (0.585, 0.835, concrete, 0.0),
                (0.835, 1.000, green, 1.35),
            ]
            w.surface(concrete, np.arange(1, levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm])

            for k in range(levels - 1):
                cy = (k + 0.50) * p
                # Green extruded end bays: crisp window verticals
                for ux in (0.055, 0.120, 0.880, 0.945):
                    w.opening(ux * W, cy, 0.044 * W, 0.54 * p, "Window", panes=1)
                # Recessed white wings: alternating terrace vertical + double-window vertical + terrace vertical
                for s_i, ux in enumerate((0.225, 0.355, 0.645, 0.775)):
                    closed = _is_cell_closed(w, ux * W, cy, 0.088 * W, p, k + s_i)
                    par_c = green * 0.92 if (k % 3 == 0) else concrete * 0.94
                    _place_glazed_terrace(
                        w, ux * W, cy, 0.090 * W, p, par_c, np.array(FRAME, dtype=np.float32),
                        closed=closed, panes=3, rail_accent_rgb=green_roof,
                    )
                for ux in (0.290, 0.710):
                    w.opening(ux * W, cy, 0.048 * W, 0.56 * p, "Window", panes=2)
                # Central raised white core: paired window verticals + central terrace/entry axis
                for ux in (0.455, 0.545):
                    w.opening(ux * W, cy, 0.046 * W, 0.54 * p, "Window", panes=1)

            _build_storefront_ground(w, (levels - 1) * p, concrete, green, central_canopy=True)

            # Stepped sloped green-fascia roofline matching 0037_osm!
            h_base = float(height)
            g_col = color(green)
            gf_col = color(green_roof)
            c_col = color(concrete)
            w.face.roof_spans = [
                _rspan(w, u0=0.000, u1=0.085, left_m=h_base + 0.55, right_m=h_base + 1.55, offset_m=1.35, canopy_m=1.65, color_rgb=g_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.085, u1=0.165, left_m=h_base + 1.55, right_m=h_base + 0.85, offset_m=1.35, canopy_m=1.65, color_rgb=g_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.165, u1=0.415, left_m=h_base + 0.45, right_m=h_base + 0.45, offset_m=0.00, canopy_m=0.45, color_rgb=c_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.415, u1=0.500, left_m=h_base + 1.15, right_m=h_base + 1.75, offset_m=0.90, canopy_m=1.20, color_rgb=c_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.500, u1=0.585, left_m=h_base + 1.75, right_m=h_base + 1.15, offset_m=0.90, canopy_m=1.20, color_rgb=c_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.585, u1=0.835, left_m=h_base + 0.45, right_m=h_base + 0.45, offset_m=0.00, canopy_m=0.45, color_rgb=c_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.835, u1=0.915, left_m=h_base + 0.85, right_m=h_base + 1.55, offset_m=1.35, canopy_m=1.65, color_rgb=g_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.915, u1=1.000, left_m=h_base + 1.55, right_m=h_base + 0.55, offset_m=1.35, canopy_m=1.65, color_rgb=g_col, fascia_rgb=gf_col),
            ]
            w.face.cross_roof = [[0.0, 0.0], [0.35, 0.75], [0.65, 0.75], [1.0, 0.0]]
            if roof_master is None:
                roof_master = w.face
            else:
                roof_rear = w.face
        else:
            # Short side facade (0019_osm): extruded green bay with windows + white terrace & window verticals!
            strips_norm = [
                (0.000, 0.340, green, 1.10),
                (0.340, 0.660, concrete, 0.0),
                (0.660, 1.000, concrete * 0.96, 0.45),
            ]
            w.surface(concrete, np.arange(1, levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm])
            for k in range(levels - 1):
                cy = (k + 0.50) * p
                w.opening(0.170 * W, cy, 0.14 * W, 0.54 * p, "Window", panes=2)
                _place_glazed_terrace(
                    w, 0.500 * W, cy, 0.27 * W, p, green * 0.90, np.array(FRAME, dtype=np.float32),
                    closed=(k % 2 == 0), panes=3, rail_accent_rgb=green_roof,
                )
                w.opening(0.830 * W, cy, 0.14 * W, 0.54 * p, "Window", panes=2)
            _build_storefront_ground(w, (levels - 1) * p, concrete, green, central_canopy=False)

        stacks[f.index] = w.result()
        layouts.append((w, None))

    if roof_master is not None and roof_rear is not None:
        roof_rear.depth_donor_face = roof_master.index
    return layouts


def fit_specialized_blocks(building, levels: int, height: float, wall_samples_fn, fused_fn, stacks: dict, scene=None) -> list:
    """Detect and reconstruct specialized low/mid-rise malls, arched pavilions, stepped blocks,
    zigzag brick blocks, and green-extrusion wing blocks."""
    face_samples = {}
    for f in building.facades:
        if f.coverage >= 0.12 and f.length >= 4.0:
            smp = _best_face_sample(f, height, wall_samples_fn, fused_fn)
            if smp is not None:
                face_samples[f.index] = smp

    for fitter in (
        lambda: _fit_terraced_mall(building, levels, height, face_samples, stacks),
        lambda: _fit_arched_pavilion(building, levels, height, face_samples, stacks),
        lambda: _fit_stepped_two_block(building, levels, height, face_samples, stacks),
        lambda: _fit_zigzag_brick_block(building, levels, height, face_samples, stacks),
        lambda: _fit_green_wing_block(building, levels, height, face_samples, stacks, scene=scene),
    ):
        layouts = fitter()
        if layouts:
            return layouts
    return []
