"""Multi-face architectural typology detection and 3D reconstruction for compact apartment towers.

Covers five recurring high-rise/mid-rise tower families from multi-view rectified facade evidence
and cross-building sibling consensus (without building-ID hardcoding):
1. Stepped Blue-Metal Crown Towers (slanted/extruded blue corrugated crown + sloped blue roof,
   central white concrete extrusion with ~30cm divider & twin windows or twin terraces, flanking
   recessed terraces, concrete window/grid side walls, and blue-pillar corner terraces).
2. High-Rise Brick-and-Concrete Towers (outer red-brick wings interrupted by concrete floor slabs,
   ground-floor commercial storefronts, pitched dark-red metal roofs; supports both recessed-core
   corner-terrace towers and central-extruded-terrace gable towers with 3-to-2 side terraces).
3. White/Beige Concrete + Brown-Plaster Loggia Towers (main faces with recessed 5-6 pane brown
   closed terraces, extruded twin-window concrete wings with top-2-floor un-extruded single-window
   setback, lower-third brown balconies, and ground entrance canopy; side faces with twin wide
   brown closed loggias separated by a ~1m extruded white concrete central pillar).
4. Diagonal-Roof Brick-Corner Towers (inward-sloping V/diagonal roofs, extruded white-concrete
   corners with windows, vertical red-brick bands with windows, and central recessed twin terraces;
   supports 4-face footprints as well as 5-face footprints with a collinear edge split).
5. Split-Recess Green-Accent Towers (deep central recess separating two white wings with ~40cm
   recessed solid outer strips and twin window verticals; perpendicular faces with outer concrete,
   tall window, terrace, tall window, and central olive-green extruded bay + outward-slanted
   green-fascia roofs, across both 11-storey and 6-storey variants).
"""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
import math

import cv2
import numpy as np

from .facade_layouts import FRAME, GLASS, Wall, color
from .facade_relief import apply_relief_sections
from .models import FacadeElementPlacement, FacadePiece, FacadeReliefSection, RoofSpan


@dataclass
class SideGroup:
    """One of the 4 principal orthogonal sides of a compact tower (grouping collinear segments)."""

    axis_idx: int
    normal: np.ndarray
    total_length: float
    faces: list  # list of (FacadeInfo, u_global_start, u_global_end)


def _principal_sides(building) -> list[SideGroup] | None:
    """Group a 4- or 5-facade tower footprint into 4 orthogonal principal sides."""
    facs = [f for f in building.facades if f.length >= 1.5]
    if not (4 <= len(facs) <= 5):
        return None
    groups: list[list] = []
    for f in facs:
        n = np.asarray(f.normal, dtype=np.float64)
        if groups and float(np.dot(np.asarray(groups[-1][0].normal), n)) > 0.985:
            groups[-1].append(f)
        else:
            groups.append([f])
    if len(groups) > 1 and float(np.dot(np.asarray(groups[0][0].normal), np.asarray(groups[-1][0].normal))) > 0.985:
        groups[0] = groups[-1] + groups[0]
        groups.pop()
    if len(groups) != 4:
        return None
    sides: list[SideGroup] = []
    for idx, grp in enumerate(groups):
        tot = sum(f.length for f in grp)
        if tot < 13.5:
            return None
        n_avg = np.sum([np.asarray(f.normal, dtype=np.float64) * f.length for f in grp], axis=0)
        n_norm = float(np.linalg.norm(n_avg))
        if n_norm < 1e-6:
            return None
        n_avg /= n_norm
        cur = 0.0
        mapped = []
        for f in grp:
            mapped.append((f, cur / tot, (cur + f.length) / tot))
            cur += f.length
        sides.append(SideGroup(idx, n_avg, float(tot), mapped))
    for i in range(4):
        if abs(float(np.dot(sides[i].normal, sides[i - 1].normal))) > 0.14:
            return None
    lengths = [s.total_length for s in sides]
    if max(lengths) > 1.38 * min(lengths) or max(lengths) > 33.5:
        return None
    return sides


def _best_side_sample(side: SideGroup, height: float, levels: int, wall_samples_fn, fused_fn):
    """Return the best fused (score, view, rgb, weight) rectified canvas for a SideGroup."""
    primary_face = max((f for f, _, _ in side.faces), key=lambda x: x.length)
    h_px = min(760, max(160, round(420 * height / max(primary_face.length, 8.0))))
    raw = wall_samples_fn(primary_face, (h_px, 420))
    if not raw:
        return None
    fused = fused_fn(raw)
    if fused is not None and (fused[3] > 0).mean() >= (raw[0][3] > 0).mean() + 0.03:
        return fused
    return raw[0]


def _classify_tower_evidence(building, levels: int, height: float, side_samples: dict[int, tuple], sides: list[SideGroup]) -> tuple[str | None, dict]:
    """Score the 5 architectural tower families from multi-face rectified RGB & gradient cues."""
    valid_sides = [
        (s, side_samples[s.axis_idx])
        for s in sides
        if s.axis_idx in side_samples and (side_samples[s.axis_idx][3] > 0).mean() >= 0.14
    ]
    if not valid_sides:
        return None, {}

    blue_scores = []
    green_scores = []
    diag_brick_scores = []
    jane_brick_scores = []
    biser_main_scores = []
    biser_side_scores = []

    sampled_colors = {
        "blue": [],
        "concrete": [],
        "brick": [],
        "brown": [],
        "green": [],
    }
    max_warm_masonry_frac = 0.0

    min_len = min(s.total_length for s in sides)
    max_len = max(s.total_length for s in sides)

    for side, (_, _, rgb_u8, weight) in valid_sides:
        rgb = rgb_u8.astype(np.float32)
        mask = weight > 0
        h, w = mask.shape
        cov = float(mask.mean())
        if cov < 0.14:
            continue
        r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
        lum = rgb.mean(axis=2)
        ptp = np.ptp(rgb, axis=2)

        # Spatial masks (exclude top 3.5% sky-bleed fringe from crown material checks)
        ys = np.arange(h)[:, None]
        xs = np.arange(w)[None, :] / float(w)
        upper_cut = min(0.32, max(0.18, 2.75 / max(levels, 6)))
        upper = mask & (ys >= 0.035 * h) & (ys < upper_cut * h)
        lower = mask & (ys >= upper_cut * h) & (ys < 0.88 * h)
        body = mask & (ys >= 0.10 * h) & (ys < 0.88 * h)

        if body.sum() >= 200:
            warm_m = body & (r - g > 13.0) & (r - b > 22.0) & (r > 68)
            max_warm_masonry_frac = max(max_warm_masonry_frac, float(warm_m.sum()) / float(body.sum()))

        # 1. Blue-slate metal crown check (levels >= 8)
        if levels >= 8 and upper.sum() >= 120 and lower.sum() >= 200:
            cool_px = upper & ((b - r > 8.0) | ((b - 0.5 * (r + g) > 5.5) & (b > 78) & (lum < 190)))
            up_cool = float(np.median((b - r)[upper]))
            lo_cool = float(np.median((b - r)[lower]))
            lo_pale = lower & (ptp < 28) & (lum > 142)
            lo_brick = lower & (r - g > 16) & (r - b > 24)
            body_blue = lower & (b - r > 9.0) & (b > 75) & (lum < 175)
            cool_frac = float(cool_px.sum()) / max(int(upper.sum()), 1)
            if (
                cool_frac >= 0.20
                and (up_cool - lo_cool >= 8.0 or (up_cool - lo_cool >= 5.0 and float(body_blue.sum()) / max(int(lower.sum()), 1) >= 0.045))
                and float(lo_pale.sum()) / max(int(lower.sum()), 1) >= 0.25
                and float(lo_brick.sum()) / max(int(lower.sum()), 1) < 0.04
            ):
                blue_scores.append(cov * (cool_frac + 0.04 * max(0.0, up_cool - lo_cool)))
                sampled_colors["blue"].append(np.median(rgb[cool_px], axis=0))
                sampled_colors["concrete"].append(np.percentile(rgb[lo_pale], 78, axis=0))

        # 2. Olive/sage-green accent split tower check (levels in 5..13)
        if 5 <= levels <= 13 and body.sum() >= 250:
            mid_band = body & (xs >= 0.33) & (xs <= 0.67)
            eave_band = mask & (ys < 0.14 * h)
            green_px = (body | eave_band) & (g - r > 2.5) & (g - b > 8.5) & (g > 72) & (lum < 198)
            mid_green = mid_band & (g - r > 2.0) & (g - b > 8.0) & (g > 72)
            eave_green = eave_band & (g - r > 2.5) & (g - b > 7.5) & (g > 65)
            pale_outer = body & ((xs < 0.32) | (xs > 0.68)) & (ptp < 28) & (lum > 138)
            red_any = body & (r - g > 18) & (r - b > 26)
            mid_g_frac = float(mid_green.sum()) / max(int(mid_band.sum()), 1)
            eave_g_frac = float(eave_green.sum()) / max(int(eave_band.sum()), 1)
            if (
                (mid_g_frac >= 0.085 or (eave_g_frac >= 0.10 and float(green_px.sum()) >= 140))
                and float(pale_outer.sum()) / max(int((body & ((xs < 0.32) | (xs > 0.68))).sum()), 1) >= 0.24
                and float(red_any.sum()) / max(int(body.sum()), 1) < 0.035
            ):
                green_scores.append(cov * (mid_g_frac * 1.5 + eave_g_frac))
                if green_px.any():
                    sampled_colors["green"].append(np.percentile(rgb[green_px], 62, axis=0))
                if pale_outer.any():
                    sampled_colors["concrete"].append(np.percentile(rgb[pale_outer], 78, axis=0))

        # 3 & 4. Red-brick high-rise checks: distinguish Diagonal Brick-Corner (Sandanski 7)
        # vs Brick-Concrete Wing/Gable Towers (Jane_kafeni) vs Bato (central-only brick).
        if levels >= 9 and body.sum() >= 250:
            brick_px = body & (r - g > 17.0) & (r - b > 26.0) & ((r - g) / np.maximum(r - b, 1.0) > 0.44) & (r > 78)
            pale_px = body & (ptp < 32) & (lum > 142)

            edge_zone = body & ((xs < 0.15) | (xs > 0.85))
            mid_wing_zone = body & (((xs >= 0.15) & (xs <= 0.34)) | ((xs >= 0.66) & (xs <= 0.85)))
            outer_third = body & ((xs < 0.35) | (xs > 0.65))

            edge_pale_frac = float((edge_zone & pale_px).sum()) / max(int(edge_zone.sum()), 1)
            edge_brick_frac = float((edge_zone & brick_px).sum()) / max(int(edge_zone.sum()), 1)
            mid_wing_brick_frac = float((mid_wing_zone & brick_px).sum()) / max(int(mid_wing_zone.sum()), 1)
            outer_brick_frac = float((outer_third & brick_px).sum()) / max(int(outer_third.sum()), 1)

            # Check horizontal slab periodicity in edge_zone: Sandanski 7 has smooth solid vertical
            # off-white corner piers (low vertical gradient outside single window), whereas Asnom 72
            # has deep horizontal cantilevered corner balconies every floor.
            edge_dy = np.abs(lum[3:, :] - lum[:-3, :]) * (edge_zone[3:, :] & edge_zone[:-3, :])
            edge_horiz_energy = float(edge_dy.sum()) / max(int(edge_zone[3:, :].sum()), 1)

            if (
                edge_pale_frac >= 0.24
                and edge_brick_frac < 0.12
                and mid_wing_brick_frac >= 0.11
                and edge_horiz_energy < 18.0
            ):
                diag_brick_scores.append(cov * 1.45 * (edge_pale_frac + mid_wing_brick_frac))
                if brick_px.any():
                    sampled_colors["brick"].append(np.percentile(rgb[brick_px], 65, axis=0))
                if pale_px.any():
                    sampled_colors["concrete"].append(np.percentile(rgb[pale_px], 80, axis=0))
            elif outer_brick_frac >= 0.10 and float(pale_px.sum()) / max(int(body.sum()), 1) >= 0.10:
                jane_brick_scores.append(cov * outer_brick_frac)
                if brick_px.any():
                    sampled_colors["brick"].append(np.percentile(rgb[brick_px], 65, axis=0))
                if pale_px.any():
                    sampled_colors["concrete"].append(np.percentile(rgb[pale_px], 78, axis=0))

        # 5. Beige/White Concrete + Warm Brown Loggia Towers (Biser_kuli: levels >= 10)
        # Main face (~20.5-22.6m): wide pale concrete wings [0..0.33, 0.67..1] + warm brown center [0.34..0.66].
        # Side face (~17.9-19.3m): wide brown closed loggias [0.09..0.46, 0.54..0.91] + pale central pillar [0.46..0.54].
        if levels >= 10 and max_len >= 1.08 * min_len and max_len <= 23.4 and body.sum() >= 250:
            is_red_brick = (r - g > 20.0) & (r - b > 30.0) & ((r - g) / np.maximum(r - b, 1.0) > 0.50) & (r > 105)
            brown_px = body & (~is_red_brick) & (r - b > 14.0) & (r - b < 64.0) & (r - g > 5.0) & (r - g < 30.0) & (r > 62) & (r < 178)
            pale_px = body & (ptp < 28) & (lum > 142)
            is_main = side.total_length >= 0.5 * (min_len + max_len)
            if is_main:
                wings_z = body & ((xs < 0.33) | (xs > 0.67))
                ctr_z = body & (xs >= 0.34) & (xs <= 0.66)
                w_pale = float((wings_z & pale_px).sum()) / max(int(wings_z.sum()), 1)
                c_brown = float((ctr_z & brown_px).sum()) / max(int(ctr_z.sum()), 1)
                # Lower third of wings also carries brown balconies
                lo_wings = wings_z & (ys >= 0.58 * h)
                lo_w_brown = float((lo_wings & brown_px).sum()) / max(int(lo_wings.sum()), 1)
                if w_pale >= 0.28 and (c_brown >= 0.12 or lo_w_brown >= 0.12):
                    biser_main_scores.append(cov * (w_pale + c_brown + 0.5 * lo_w_brown))
                    if brown_px.any():
                        sampled_colors["brown"].append(np.percentile(rgb[brown_px], 60, axis=0))
                    if pale_px.any():
                        sampled_colors["concrete"].append(np.percentile(rgb[pale_px], 78, axis=0))
            else:
                bays_z = body & (((xs >= 0.09) & (xs <= 0.45)) | ((xs >= 0.55) & (xs <= 0.91)))
                pil_z = body & (xs >= 0.46) & (xs <= 0.54)
                b_brown = float((bays_z & brown_px).sum()) / max(int(bays_z.sum()), 1)
                p_pale = float((pil_z & pale_px).sum()) / max(int(pil_z.sum()), 1)
                if b_brown >= 0.16 and p_pale >= 0.18:
                    biser_side_scores.append(cov * (b_brown + p_pale))
                    if brown_px.any():
                        sampled_colors["brown"].append(np.percentile(rgb[brown_px], 60, axis=0))
                    if pale_px.any():
                        sampled_colors["concrete"].append(np.percentile(rgb[pale_px], 78, axis=0))

    # Resolve winning typology (enforce cross-face masonry exclusion on white+blue and white+green towers)
    totals = {
        "blue_crown": sum(blue_scores) if max_warm_masonry_frac < 0.06 else 0.0,
        "green_split": sum(green_scores) if max_warm_masonry_frac < 0.07 else 0.0,
        "diag_brick_corner": sum(diag_brick_scores),
        "brick_concrete": sum(jane_brick_scores),
        # Require at least side-loggia evidence OR two confirming faces so Bato's brick core never triggers Biser
        "brown_loggia": (sum(biser_main_scores) + sum(biser_side_scores))
        if (biser_side_scores or len(biser_main_scores) >= 2)
        else 0.0,
    }
    best_kind, best_val = max(totals.items(), key=lambda kv: kv[1])
    if best_val < 0.12:
        return None, {}
    # Disambiguate brown_loggia vs brick_concrete only when side twin-brown-loggia is clearly brown plaster (not red brick)
    if totals["brown_loggia"] > 0.25 and biser_side_scores and best_kind == "brick_concrete" and totals["brick_concrete"] < 0.30:
        best_kind = "brown_loggia"

    palette = {}
    for k, arr in sampled_colors.items():
        if arr:
            palette[k] = np.median(arr, axis=0)
    return best_kind, palette


def _rspan(w: Wall, **kwargs) -> RoofSpan:
    return RoofSpan(source_camera_id=str(getattr(w.view, "id", "inferred")), **kwargs)


def _make_wall_for_face(building, face, levels: int, sample) -> Wall:
    if sample is None:
        h_px = max(160, round(320 * building.height / max(face.length, 6.0)))
        sample = (
            0.0,
            SimpleNamespace(id="inferred"),
            np.zeros((h_px, 320, 3), dtype=np.uint8),
            np.zeros((h_px, 320), dtype=np.float32),
        )
    return Wall(building, face, levels, sample)


def _slice_sample_for_subface(sample, u0_g: float, u1_g: float):
    """Crop a principal-side sample to a collinear sub-facade's [u0_g, u1_g] span."""
    if sample is None or (u0_g <= 1e-4 and u1_g >= 1.0 - 1e-4):
        return sample
    sc, view, rgb, wgt = sample
    cols = rgb.shape[1]
    c0 = max(0, min(cols - 2, int(round(u0_g * cols))))
    c1 = max(c0 + 2, min(cols, int(round(u1_g * cols))))
    return (sc, view, rgb[:, c0:c1].copy(), wgt[:, c0:c1].copy())


def _place_glazed_terrace(
    w: Wall,
    cx: float,
    cy: float,
    width_px: float,
    pitch_px: float,
    parapet_rgb: np.ndarray,
    frame_rgb: np.ndarray,
    *,
    closed: bool = True,
    panes: int = 4,
    rail_accent_rgb: np.ndarray | None = None,
):
    """Place a detailed 3D terrace bay (either glazed/closed with multi-pane PVC windows or open loggia)."""
    if closed:
        # Upper multi-pane glazed window above colored parapet spandrel
        win_h = 0.56 * pitch_px
        win_y = cy - 0.14 * pitch_px
        w.opening(cx, win_y, width_px * 0.94, win_h, "Window", panes=panes)
        par_h = 0.34 * pitch_px
        par_y = cy + 0.31 * pitch_px
        w.box(cx, par_y, width_px * 0.98, par_h, parapet_rgb, 0.36, "Balcony", observed=True)
        w.box(cx, cy + 0.13 * pitch_px, width_px * 1.01, 0.045 * pitch_px, frame_rgb, 0.41)
        w.box(cx, cy + 0.48 * pitch_px, width_px * 1.02, 0.06 * pitch_px, frame_rgb * 0.92, 0.42)
    else:
        # Recessed balcony door/window + dark loggia shadow + projecting front parapet & handrail
        w.opening(cx, cy - 0.05 * pitch_px, width_px * 0.84, 0.72 * pitch_px, "Window", panes=max(2, panes - 1))
        for side in (-1, 1):
            w.box(cx + side * width_px * 0.47, cy, width_px * 0.055, 0.94 * pitch_px, frame_rgb * 0.90, 0.38)
        w.box(cx, cy + 0.30 * pitch_px, width_px * 0.98, 0.30 * pitch_px, parapet_rgb, 0.42, "Balcony", observed=True)
        rail_c = rail_accent_rgb if rail_accent_rgb is not None else frame_rgb
        w.box(cx, cy + 0.11 * pitch_px, width_px * 1.0, 0.04 * pitch_px, rail_c, 0.45)
        w.box(cx, cy + 0.47 * pitch_px, width_px * 1.02, 0.065 * pitch_px, frame_rgb * 0.94, 0.45)


def _is_cell_closed(w: Wall, cx: float, cy: float, width_px: float, pitch_px: float, default_seed: int) -> bool:
    """Detect from rectified photo whether an individual terrace floor is glazed/closed vs open dark recess."""
    y0 = max(0, int(round(cy - 0.36 * pitch_px)))
    y1 = min(w.h, int(round(cy + 0.06 * pitch_px)))
    x0 = max(0, int(round(cx - 0.38 * width_px)))
    x1 = min(w.w, int(round(cx + 0.38 * width_px)))
    if y1 > y0 + 2 and x1 > x0 + 2:
        sub_m = w.mask[y0:y1, x0:x1]
        if sub_m.mean() >= 0.45:
            vals = w.gray[y0:y1, x0:x1][sub_m]
            # Bright frames/blinds or strong vertical mullion contrast indicates closed glazing
            return bool(np.percentile(vals, 78) > 122.0 or np.std(vals) > 26.0)
    return (default_seed % 3) != 0


def _build_storefront_ground(w: Wall, y_top: float, concrete: np.ndarray, trim: np.ndarray, *, central_canopy: bool = False):
    """Build commercial storefront ground floor with display glazing, doors, and concrete canopy fascia."""
    gf_h = max(4.0, w.h - y_top)
    cy = y_top + 0.52 * gf_h
    # Continuous fascia beam above ground storefronts
    w.box(w.w * 0.5, y_top + 0.07 * gf_h, w.w * 0.96, 0.12 * gf_h, concrete * 0.88, 0.48)
    n_bays = max(5, min(9, int(round(w.face.length / 3.1))))
    margin = 0.03 * w.w
    usable = w.w - 2 * margin
    bay_w = usable / n_bays
    mid_idx = n_bays // 2
    for bi in range(n_bays):
        bx = margin + (bi + 0.5) * bay_w
        is_door = bi == mid_idx or (n_bays >= 7 and bi in (1, n_bays - 2))
        w.opening(
            bx,
            y_top + (0.56 if is_door else 0.50) * gf_h,
            bay_w * 0.86,
            (0.86 if is_door else 0.72) * gf_h,
            "Door" if is_door else "Window",
            panes=1 if is_door else 2,
        )
        # Pier mullion between shop bays
        if bi > 0:
            w.box(margin + bi * bay_w, cy, bay_w * 0.10, 0.86 * gf_h, trim * 0.92, 0.18)
    if central_canopy:
        # Large slab-covered central entrance portal (e.g. Biser kuli)
        w.box(w.w * 0.5, y_top + 0.05 * gf_h, w.w * 0.34, 0.11 * gf_h, concrete * 0.96, 1.45)
        for sgn in (-1, 1):
            w.box(w.w * (0.5 + sgn * 0.155), cy, w.w * 0.022, 0.90 * gf_h, concrete * 0.92, 0.85)


# ---------------------------------------------------------------------------
# 1. Stepped Blue-Metal Crown Towers (Asnom 38/154, 40/156, 42/158)
# ---------------------------------------------------------------------------

def _paint_blue_crown_face(w: Wall, palette: dict, height: float, is_primary_pair: bool):
    concrete = np.clip(palette.get("concrete", np.array([214.0, 214.0, 208.0])), 188.0, 232.0)
    blue_metal = np.clip(palette.get("blue", np.array([86.0, 114.0, 142.0])), 55.0, 165.0)
    # Ensure unmistakable architectural blue-slate hue even under warm sunlight
    if blue_metal[2] - blue_metal[0] < 18.0:
        avg_l = float(np.clip(blue_metal.mean(), 88.0, 132.0))
        blue_metal = np.array([avg_l * 0.74, avg_l * 0.96, min(178.0, avg_l * 1.22)])
    blue_dark = blue_metal * 0.82
    concrete_recess = concrete * 0.90

    p = w.pitch
    # Determine whether top 2 or 3 floors carry the blue corrugated metal crown
    crown_floors = 3 if levels_crown_is_three(w, p) else 2
    crown_y = crown_floors * p

    # Detect whether the central extruded core [0.38..0.62] holds paired terraces (Asnom 42/158)
    # vs paired window verticals separated by the 30cm central concrete fin (Asnom 38/154, 40/156).
    central_terraces = _detect_central_terraces_on_blue_tower(w, crown_y)

    # Symmetric 3D horizontal layout:
    # [0.00..0.028] blue corner pillar (+0.55m)
    # [0.028..0.115] corner terrace vertical (+0.45m)
    # [0.115..0.255] white concrete side wall with 2 window/grid verticals (+0.35m)
    # [0.255..0.270] ~30cm slightly extruded vertical concrete divider wall (+0.65m)
    # [0.270..0.375] recessed/flush terrace vertical (+0.05m)
    # [0.375..0.492] left half of central white concrete extrusion (+1.55m)
    # [0.492..0.508] ~35cm central extruded vertical concrete wall (+1.88m)
    # [0.508..0.625] right half of central white concrete extrusion (+1.55m)
    # ... exact mirror to right corner [0.972..1.00]!
    W = float(w.w)
    strips_norm = [
        (0.000, 0.028, blue_dark, 0.55),
        (0.028, 0.115, concrete_recess, 0.45),
        (0.115, 0.255, concrete, 0.35),
        (0.255, 0.270, concrete * 1.03, 0.65),
        (0.270, 0.375, concrete_recess * 0.95, 0.05),
        (0.375, 0.492, concrete, 1.55),
        (0.492, 0.508, concrete * 1.04, 1.88),
        (0.508, 0.625, concrete, 1.55),
        (0.625, 0.730, concrete_recess * 0.95, 0.05),
        (0.730, 0.745, concrete * 1.03, 0.65),
        (0.745, 0.885, concrete, 0.35),
        (0.885, 0.972, concrete_recess, 0.45),
        (0.972, 1.000, blue_dark, 0.55),
    ]
    strips_px = [(a * W, b * W, col, d) for a, b, col, d in strips_norm]
    w.surface(concrete, np.arange(1, w.levels) * p, strips_px, cap=(crown_y, blue_metal))

    # Give the top blue metal crown stepped extrusion relief (+0.28m proud of lower concrete body)
    crown_v0 = 1.0 - crown_y / w.h
    extra_crown_relief = [
        FacadeReliefSection(
            u0=0.028, u1=0.375, v0=crown_v0, v1=1.0, offset_m=0.78, source_camera_ids=[w.view.id]
        ),
        FacadeReliefSection(
            u0=0.375, u1=0.625, v0=crown_v0, v1=1.0, offset_m=1.92, source_camera_ids=[w.view.id]
        ),
        FacadeReliefSection(
            u0=0.625, u1=0.972, v0=crown_v0, v1=1.0, offset_m=0.78, source_camera_ids=[w.view.id]
        ),
    ]
    w.face.relief_sections.extend(extra_crown_relief)
    w.face.pieces = apply_relief_sections(w.face.pieces, extra_crown_relief)
    for piece in w.face.pieces:
        if piece.v0 >= crown_v0 - 1e-4:
            is_ctr = 0.37 <= 0.5 * (piece.u0 + piece.u1) <= 0.63
            piece.color_rgb = color(blue_metal if is_ctr else blue_metal * 0.92)

    # Vertical corrugation ribs on the blue metal crown
    rib_step = max(3.5, 0.13 * p)
    for rx in np.arange(0.035 * W, 0.965 * W, rib_step):
        u_r = rx / W
        in_ctr = 0.375 < u_r < 0.625
        w.box(rx, 0.5 * crown_y, 0.022 * p, crown_y * 0.94, blue_dark * 0.88, 0.04)
        if in_ctr:
            w.details[-1].surface_offset_m = 1.93
        else:
            w.details[-1].surface_offset_m = 0.79

    # Populate crown floors (windows across all stepped blue sections)
    crown_cols = [0.072, 0.152, 0.218, 0.322, 0.434, 0.566, 0.678, 0.782, 0.848, 0.928]
    for k in range(crown_floors):
        cy = (k + 0.52) * p
        for u_c in crown_cols:
            ww = (0.062 if 0.37 < u_c < 0.63 else 0.048) * W
            w.opening(u_c * W, cy, ww, 0.54 * p, "Window", panes=2 if ww > 0.42 * p else 1)

    # Populate lower concrete floors (from crown_floors down to ground podium)
    for k in range(crown_floors, w.levels - 1):
        cy = (k + 0.50) * p
        # 1. Outer corner terraces with blue parapet blocks (some closed, some open)
        for side_idx, u_c in enumerate((0.072, 0.928)):
            closed = _is_cell_closed(w, u_c * W, cy, 0.082 * W, p, k + side_idx)
            _place_glazed_terrace(
                w, u_c * W, cy, 0.082 * W, p, blue_metal, np.array(FRAME, dtype=np.float32),
                closed=closed, panes=3, rail_accent_rgb=blue_dark,
            )
        # 2. Two window verticals on white concrete side walls [0.115..0.255] & [0.745..0.885]
        for u_c in (0.150, 0.218, 0.782, 0.850):
            w.opening(u_c * W, cy, 0.048 * W, 0.56 * p, "Window", panes=1)
        # 3. Flanking recessed/closed terrace verticals [0.270..0.375] & [0.625..0.730]
        for side_idx, u_c in enumerate((0.322, 0.678)):
            closed = _is_cell_closed(w, u_c * W, cy, 0.096 * W, p, k * 2 + side_idx + 1)
            par_col = blue_metal * 0.94 if (k % 3 == 0) else concrete * 0.92
            _place_glazed_terrace(
                w, u_c * W, cy, 0.098 * W, p, par_col, np.array(FRAME, dtype=np.float32),
                closed=closed, panes=3,
            )
        # 4. Central extruded core [0.375..0.625] split by ~35cm central vertical concrete fin
        for side_idx, u_c in enumerate((0.434, 0.566)):
            if central_terraces:
                closed = _is_cell_closed(w, u_c * W, cy, 0.104 * W, p, k + side_idx + 2)
                par_col = blue_metal if (k % 2 == 0) else concrete * 0.94
                _place_glazed_terrace(
                    w, u_c * W, cy, 0.106 * W, p, par_col, np.array(FRAME, dtype=np.float32),
                    closed=closed, panes=3, rail_accent_rgb=blue_metal,
                )
            else:
                w.opening(u_c * W, cy, 0.076 * W, 0.58 * p, "Window", panes=2)

    # Ground floor entrance & commercial/lobby glazing
    _build_storefront_ground(w, (w.levels - 1) * p, concrete, concrete * 0.88, central_canopy=True)

    # Sync element surface_offset_m with stepped crown/lower relief sections
    for el in w.details:
        sec = next(
            (
                s for s in reversed(w.face.relief_sections)
                if s.u0 - 1e-4 <= el.u <= s.u1 + 1e-4 and s.v0 - 1e-4 <= el.v <= s.v1 + 1e-4
            ),
            None,
        )
        if sec is not None:
            el.surface_offset_m = sec.offset_m

    # Intricate sloped blue-clad 3D roof following the stepped verticals
    if is_primary_pair:
        b_col = color(blue_metal)
        f_col = color(blue_dark)
        h_base = float(height)
        w.face.roof_spans = [
            _rspan(w, u0=0.000, u1=0.115, left_m=h_base + 0.45, right_m=h_base + 0.95, offset_m=0.55, canopy_m=0.75, color_rgb=b_col, fascia_rgb=f_col),
            _rspan(w, u0=0.115, u1=0.270, left_m=h_base + 0.95, right_m=h_base + 1.35, offset_m=0.78, canopy_m=0.95, color_rgb=b_col, fascia_rgb=f_col),
            _rspan(w, u0=0.270, u1=0.375, left_m=h_base + 1.35, right_m=h_base + 0.85, offset_m=0.55, canopy_m=0.75, color_rgb=b_col, fascia_rgb=f_col),
            _rspan(w, u0=0.375, u1=0.500, left_m=h_base + 1.45, right_m=h_base + 2.15, offset_m=1.92, canopy_m=2.12, color_rgb=b_col, fascia_rgb=f_col),
            _rspan(w, u0=0.500, u1=0.625, left_m=h_base + 2.15, right_m=h_base + 1.45, offset_m=1.92, canopy_m=2.12, color_rgb=b_col, fascia_rgb=f_col),
            _rspan(w, u0=0.625, u1=0.730, left_m=h_base + 0.85, right_m=h_base + 1.35, offset_m=0.55, canopy_m=0.75, color_rgb=b_col, fascia_rgb=f_col),
            _rspan(w, u0=0.730, u1=0.885, left_m=h_base + 1.35, right_m=h_base + 0.95, offset_m=0.78, canopy_m=0.95, color_rgb=b_col, fascia_rgb=f_col),
            _rspan(w, u0=0.885, u1=1.000, left_m=h_base + 0.95, right_m=h_base + 0.45, offset_m=0.55, canopy_m=0.75, color_rgb=b_col, fascia_rgb=f_col),
        ]
        w.face.cross_roof = [[0.0, 0.0], [0.22, 0.55], [0.50, 0.95], [0.78, 0.55], [1.0, 0.0]]


def levels_crown_is_three(w: Wall, p: float) -> bool:
    """Detect whether the blue corrugated crown spans 3 storeys vs 2 storeys."""
    if w.levels <= 10:
        return False
    r0, r1 = int(round(2.05 * p)), min(w.h, int(round(3.05 * p)))
    if r1 <= r0 + 4:
        return w.levels in (12, 13)
    band_m = w.mask[r0:r1, :]
    if band_m.mean() < 0.20:
        return w.levels == 12
    sub = w.rgb[r0:r1, :][band_m]
    cool = ((sub[:, 2] - sub[:, 0]) > 6.5) & (sub.mean(axis=1) < 185.0)
    return bool(cool.mean() >= 0.16)


def _detect_central_terraces_on_blue_tower(w: Wall, crown_y: float) -> bool:
    """Distinguish central twin terraces (Asnom 42/158) from central twin windows on white concrete (38/154, 40/156)."""
    y0 = min(w.h - 4, max(0, int(round(crown_y + 0.3 * w.pitch))))
    y1 = min(w.h, int(round(0.84 * w.h)))
    x0, x1 = int(round(0.38 * w.w)), int(round(0.62 * w.w))
    if y1 <= y0 + 8 or x1 <= x0 + 8:
        return False
    m = w.mask[y0:y1, x0:x1]
    if m.mean() < 0.25:
        return False
    sub_rgb = w.rgb[y0:y1, x0:x1][m]
    sub_lum = sub_rgb.mean(axis=1)
    # Central terraces have dark open loggia cavities + blue parapet blocks -> lower median luminance & blue parapets
    dark_frac = float((sub_lum < 118.0).mean())
    blue_parapet_frac = float(((sub_rgb[:, 2] - sub_rgb[:, 0] > 7.5) & (sub_lum < 175.0)).mean())
    return bool(dark_frac >= 0.24 or blue_parapet_frac >= 0.085)


# ---------------------------------------------------------------------------
# 2. High-Rise Brick-and-Concrete Towers (Jane_kafeni: Asnom 68, 70, 72)
# ---------------------------------------------------------------------------

def _is_gable_terrace_brick_tower(levels: int, side_samples: dict[int, tuple], sides: list[SideGroup]) -> bool:
    """Distinguish Sub-design B (Asnom 68/70: central extruded terrace + outer brick strips, 15-18 lvl)
    from Sub-design A (Asnom 72: central recessed core + outer wide corner terraces, 12 lvl)."""
    if levels >= 14:
        return True
    # Also check image evidence: on Sub-design B, extreme outer edges [0..0.14, 0.86..1] are red brick,
    # whereas on Sub-design A, extreme outer edges are wide concrete corner terraces.
    brick_edge_votes = 0
    for s in sides:
        smp = side_samples.get(s.axis_idx)
        if not smp or (smp[3] > 0).mean() < 0.20:
            continue
        rgb = smp[2].astype(np.float32)
        m = (smp[3] > 0)
        h, w = m.shape
        xs = np.arange(w)[None, :] / float(w)
        ys = np.arange(h)[:, None] / float(h)
        ez = m & (ys > 0.12) & (ys < 0.86) & ((xs < 0.14) | (xs > 0.86))
        if ez.sum() >= 80:
            br = ez & (rgb[:, :, 0] - rgb[:, :, 1] > 18) & (rgb[:, :, 0] - rgb[:, :, 2] > 26)
            if float(br.sum()) / float(ez.sum()) >= 0.24:
                brick_edge_votes += 1
    return brick_edge_votes >= 2


def _paint_jane_recessed_wing_tower_face(w: Wall, palette: dict, height: float, is_front_back: bool, is_roof_master: bool):
    """Sub-design A (Asnom 72):
    - Front/back (0033_osm): deep central recess covered by roof slab (central white vertical + 2 narrow
      recessed terrace/window verticals); extruded left & right wings each from center outward:
      [window | red brick with floor slabs | window | wide corner terrace (some closed)]; ground storefronts.
    - Side (0035_osm): central recess with 2 closed terrace verticals; extruded left & right wings with
      closed terrace vertical near recess + wide red brick interrupted by floor planes; slanted dark-red roof.
    """
    brick = np.clip(palette.get("brick", np.array([174.0, 96.0, 78.0])), 75.0, 215.0)
    if brick[0] - brick[2] < 38.0:
        brick = np.array([172.0, 96.0, 76.0])
    concrete = np.clip(palette.get("concrete", np.array([212.0, 208.0, 200.0])), 182.0, 232.0)
    dark_red_roof = np.array([132.0, 62.0, 54.0])
    W = float(w.w)
    p = w.pitch

    if is_front_back:
        # From center (0.50) outward on right [0.50..1.00] (and symmetric on left [0.00..0.50]):
        # [0.486..0.514] central white concrete vertical fin (-0.35m)
        # [0.514..0.615] narrow recessed terrace/window vertical (-0.75m)
        # [0.615..0.680] inner window vertical on white concrete (+0.65m)
        # [0.680..0.755] red brick vertical interrupted by concrete floor slabs (+0.65m)
        # [0.755..0.815] second window vertical on white concrete (+0.65m)
        # [0.815..1.000] wide outer corner terrace vertical (+0.92m)
        strips_norm = [
            (0.000, 0.185, concrete * 0.96, 0.92),
            (0.185, 0.245, concrete, 0.65),
            (0.245, 0.320, brick, 0.65),
            (0.320, 0.385, concrete, 0.65),
            (0.385, 0.486, concrete * 0.84, -0.75),
            (0.486, 0.514, concrete * 1.02, -0.30),
            (0.514, 0.615, concrete * 0.84, -0.75),
            (0.615, 0.680, concrete, 0.65),
            (0.680, 0.755, brick, 0.65),
            (0.755, 0.815, concrete, 0.65),
            (0.815, 1.000, concrete * 0.96, 0.92),
        ]
        w.surface(concrete, np.arange(1, w.levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm])

        # Projecting concrete roof slab covering the central recessed section (0033_osm)
        w.box(0.50 * W, 0.08 * p, 0.24 * W, 0.14 * p, concrete * 0.98, 1.45)

        for k in range(w.levels - 1):
            cy = (k + 0.50) * p
            y_slab = (k + 0.95) * p
            # Concrete floor planes interrupting the red brick verticals
            for u_b, bw in ((0.2825, 0.075), (0.7175, 0.075)):
                w.box(u_b * W, y_slab, bw * W, 0.095 * p, concrete * 0.96, 0.14)
            # Two window verticals per wing flanking the red brick vertical
            for u_w in (0.215, 0.3525, 0.6475, 0.785):
                w.opening(u_w * W, cy, 0.048 * W, 0.56 * p, "Window", panes=1)
            # Narrow recessed terrace/window verticals flanking the central white vertical fin
            for s_i, u_rt in enumerate((0.435, 0.565)):
                _place_glazed_terrace(
                    w, u_rt * W, cy, 0.088 * W, p, concrete * 0.86, np.array(FRAME, dtype=np.float32),
                    closed=(k % 3 == 1), panes=2,
                )
            # Wide outer corner terraces (some closed with windows, some open)
            for s_i, u_ct in enumerate((0.0925, 0.9075)):
                closed = _is_cell_closed(w, u_ct * W, cy, 0.175 * W, p, k + s_i)
                par_c = brick * 0.86 if not closed else concrete * 0.92
                _place_glazed_terrace(
                    w, u_ct * W, cy, 0.175 * W, p, par_c, np.array(FRAME, dtype=np.float32),
                    closed=closed, panes=4,
                )
    else:
        # Side facade (0035_osm): central recess with 2 sets of closed terraces; two extruded sections
        # with vertical of closed terraces near central recess + outer brick walls interrupted by floor planes.
        strips_norm = [
            (0.000, 0.215, brick, 0.65),
            (0.215, 0.350, concrete * 0.95, 0.65),
            (0.350, 0.490, concrete * 0.86, -0.65),
            (0.490, 0.510, concrete, -0.35),
            (0.510, 0.650, concrete * 0.86, -0.65),
            (0.650, 0.785, concrete * 0.95, 0.65),
            (0.785, 1.000, brick, 0.65),
        ]
        w.surface(brick, np.arange(1, w.levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm])
        for k in range(w.levels - 1):
            cy = (k + 0.50) * p
            y_slab = (k + 0.95) * p
            # Concrete floor planes interrupting outer red-brick wings + small outer window vertical
            for u_b, bw in ((0.1075, 0.215), (0.8925, 0.215)):
                w.box(u_b * W, y_slab, bw * W, 0.095 * p, concrete * 0.96, 0.14)
            for u_w in (0.065, 0.935):
                w.opening(u_w * W, cy, 0.052 * W, 0.54 * p, "Window", panes=1)
            # Closed terraces on extruded wing near central recess
            for s_i, u_wt in enumerate((0.2825, 0.7175)):
                _place_glazed_terrace(
                    w, u_wt * W, cy, 0.122 * W, p, concrete * 0.92, np.array(FRAME, dtype=np.float32),
                    closed=True, panes=3,
                )
            # Two sets of closed terraces inside central recess
            for s_i, u_ct in enumerate((0.420, 0.580)):
                _place_glazed_terrace(
                    w, u_ct * W, cy, 0.125 * W, p, concrete * 0.86, np.array(FRAME, dtype=np.float32),
                    closed=True, panes=3,
                )

    _build_storefront_ground(w, (w.levels - 1) * p, concrete, concrete * 0.90, central_canopy=is_front_back)

    if is_roof_master:
        h_base = float(height)
        r_col = color(dark_red_roof)
        f_col = color(dark_red_roof * 0.82)
        w.face.roof_spans = [
            _rspan(w, u0=0.000, u1=0.385, left_m=h_base + 0.45, right_m=h_base + 1.55, offset_m=0.72, canopy_m=0.95, color_rgb=r_col, fascia_rgb=f_col),
            _rspan(w, u0=0.385, u1=0.615, left_m=h_base + 0.95, right_m=h_base + 0.95, offset_m=-0.30, canopy_m=0.10, color_rgb=color(concrete), fascia_rgb=f_col),
            _rspan(w, u0=0.615, u1=1.000, left_m=h_base + 1.55, right_m=h_base + 0.45, offset_m=0.72, canopy_m=0.95, color_rgb=r_col, fascia_rgb=f_col),
        ]
        w.face.cross_roof = [[0.0, 0.0], [0.5, 0.75], [1.0, 0.0]]


def _paint_jane_gable_brick_tower_face(w: Wall, palette: dict, height: float, is_front_back: bool, is_roof_master: bool):
    """Sub-design B (Asnom 70 & Asnom 68):
    - Front & symmetric back (0035_osm left, 0000_osm left, 0021_osm, 0020_osm):
      Central vertical of slightly extruded concrete terraces, flanked symmetrically by
      [narrow+wide window verticals | narrow strip of brick with floor slabs | window vertical |
       wide outer strip of brick interrupted by concrete floor planes]; pitched gable roof falling to sides.
    - Left & right sides (0000_osm right, 0018_osm):
      Top 3 floors have 3 verticals of wide terraces; lower floors transition to 2 outer terrace verticals
      with middle section of symmetric double windows + brick verticals + ~30cm central concrete vertical.
    """
    brick = np.clip(palette.get("brick", np.array([174.0, 96.0, 78.0])), 75.0, 215.0)
    if brick[0] - brick[2] < 38.0:
        brick = np.array([172.0, 96.0, 76.0])
    concrete = np.clip(palette.get("concrete", np.array([214.0, 210.0, 202.0])), 184.0, 232.0)
    dark_red_roof = np.array([132.0, 62.0, 54.0])
    W = float(w.w)
    p = w.pitch

    if is_front_back:
        # Symmetrical front & back:
        # [0.000..0.155] wide outer strip of red brick interrupted by concrete floor planes (+0.15m)
        # [0.155..0.220] window vertical on concrete (+0.10m)
        # [0.220..0.280] narrow strip of red brick interrupted by floor slabs (+0.15m)
        # [0.280..0.405] wide + narrow window verticals on white concrete (+0.20m)
        # [0.405..0.595] central vertical of slightly extruded white concrete terraces (+0.95m)
        # ... exact symmetric mirror to [0.845..1.000]!
        strips_norm = [
            (0.000, 0.155, brick, 0.15),
            (0.155, 0.220, concrete, 0.10),
            (0.220, 0.280, brick, 0.15),
            (0.280, 0.405, concrete, 0.20),
            (0.405, 0.595, concrete * 0.98, 0.95),
            (0.595, 0.720, concrete, 0.20),
            (0.720, 0.780, brick, 0.15),
            (0.780, 0.845, concrete, 0.10),
            (0.845, 1.000, brick, 0.15),
        ]
        w.surface(brick, np.arange(1, w.levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm])

        for k in range(w.levels - 1):
            cy = (k + 0.50) * p
            y_slab = (k + 0.95) * p
            # Concrete floor planes interrupting both outer wide brick strips and inner narrow brick strips
            for u_b, bw in ((0.0775, 0.155), (0.250, 0.060), (0.750, 0.060), (0.9225, 0.155)):
                w.box(u_b * W, y_slab, bw * W, 0.092 * p, concrete * 0.96, 0.14)
            # Outer window vertical (between wide and narrow brick strips)
            for u_w in (0.1875, 0.8125):
                w.opening(u_w * W, cy, 0.048 * W, 0.56 * p, "Window", panes=1)
            # Wide + narrow window verticals flanking the central terrace extrusion
            for u_wide, u_nar in ((0.322, 0.378), (0.678, 0.622)):
                w.opening(u_wide * W, cy, 0.058 * W, 0.56 * p, "Window", panes=2)
                w.opening(u_nar * W, cy, 0.032 * W, 0.52 * p, "Window", panes=1)
            # Central vertical of slightly extruded concrete terraces
            closed = _is_cell_closed(w, 0.50 * W, cy, 0.175 * W, p, k)
            _place_glazed_terrace(
                w, 0.50 * W, cy, 0.176 * W, p, concrete * 0.96, np.array(FRAME, dtype=np.float32),
                closed=closed, panes=4,
            )

        if is_roof_master:
            # Symmetric pitched dark-red gable roof falling from center (u=0.50) to left & right sides
            h_base = float(height)
            r_col = color(dark_red_roof)
            f_col = color(dark_red_roof * 0.82)
            w.face.roof_spans = [
                _rspan(w, u0=0.000, u1=0.405, left_m=h_base + 0.45, right_m=h_base + 1.85, offset_m=0.20, canopy_m=0.48, color_rgb=r_col, fascia_rgb=f_col),
                _rspan(w, u0=0.405, u1=0.500, left_m=h_base + 1.85, right_m=h_base + 2.35, offset_m=0.95, canopy_m=1.18, color_rgb=r_col, fascia_rgb=f_col),
                _rspan(w, u0=0.500, u1=0.595, left_m=h_base + 2.35, right_m=h_base + 1.85, offset_m=0.95, canopy_m=1.18, color_rgb=r_col, fascia_rgb=f_col),
                _rspan(w, u0=0.595, u1=1.000, left_m=h_base + 1.85, right_m=h_base + 0.45, offset_m=0.20, canopy_m=0.48, color_rgb=r_col, fascia_rgb=f_col),
            ]
    else:
        # Symmetric side facade (0000_osm right, 0018_osm):
        # Top 3 floors: THREE verticals of wide terraces (left, center, right).
        # Below top 3 floors: TWO outer verticals of terraces + middle section with symmetric
        # verticals of double windows & brick verticals + ~30cm central white concrete vertical!
        strips_norm = [
            (0.000, 0.035, brick, 0.15),
            (0.035, 0.275, concrete * 0.96, 0.82),
            (0.275, 0.340, brick, 0.15),
            (0.340, 0.435, concrete, 0.15),
            (0.435, 0.492, brick, 0.15),
            (0.492, 0.508, concrete * 1.03, 0.38),
            (0.508, 0.565, brick, 0.15),
            (0.565, 0.660, concrete, 0.15),
            (0.660, 0.725, brick, 0.15),
            (0.725, 0.965, concrete * 0.96, 0.82),
            (0.965, 1.000, brick, 0.15),
        ]
        w.surface(brick, np.arange(1, w.levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm])

        # Add upper-3-floor central terrace relief block [0.365..0.635]
        top3_v0 = 1.0 - (3.0 * p) / w.h
        top3_sec = [
            FacadeReliefSection(u0=0.365, u1=0.635, v0=top3_v0, v1=1.0, offset_m=0.82, source_camera_ids=[w.view.id])
        ]
        w.face.relief_sections.extend(top3_sec)
        w.face.pieces = apply_relief_sections(w.face.pieces, top3_sec)
        for piece in w.face.pieces:
            if piece.v0 >= top3_v0 - 1e-4 and 0.365 <= 0.5 * (piece.u0 + piece.u1) <= 0.635:
                piece.color_rgb = color(concrete * 0.96)

        for k in range(w.levels - 1):
            cy = (k + 0.50) * p
            y_slab = (k + 0.95) * p
            # Outer left & right terrace verticals run top-to-bottom
            for s_i, u_ot in enumerate((0.155, 0.845)):
                closed = _is_cell_closed(w, u_ot * W, cy, 0.225 * W, p, k + s_i)
                _place_glazed_terrace(
                    w, u_ot * W, cy, 0.228 * W, p, concrete * 0.95, np.array(FRAME, dtype=np.float32),
                    closed=closed, panes=4,
                )
            if k < 3:
                # Top 3 floors: 3rd central wide terrace vertical!
                closed_c = _is_cell_closed(w, 0.50 * W, cy, 0.25 * W, p, k + 2)
                _place_glazed_terrace(
                    w, 0.50 * W, cy, 0.255 * W, p, concrete * 0.95, np.array(FRAME, dtype=np.float32),
                    closed=closed_c, panes=4,
                )
            else:
                # Lower floors: concrete floor slabs across the 4 brick strips + symmetric double windows!
                for u_b, bw in ((0.3075, 0.065), (0.4635, 0.057), (0.5365, 0.057), (0.6925, 0.065)):
                    w.box(u_b * W, y_slab, bw * W, 0.092 * p, concrete * 0.96, 0.14)
                for u_dw in (0.3875, 0.6125):
                    w.opening(u_dw * W, cy, 0.078 * W, 0.56 * p, "Window", panes=2)

        for el in w.details:
            sec = next(
                (
                    s for s in reversed(w.face.relief_sections)
                    if s.u0 - 1e-4 <= el.u <= s.u1 + 1e-4 and s.v0 - 1e-4 <= el.v <= s.v1 + 1e-4
                ),
                None,
            )
            if sec is not None:
                el.surface_offset_m = sec.offset_m

    _build_storefront_ground(w, (w.levels - 1) * p, concrete, concrete * 0.90, central_canopy=False)


# ---------------------------------------------------------------------------
# 3. White/Beige Concrete + Brown-Plaster Loggia Towers (Biser_kuli: 72, 74, 76)
# ---------------------------------------------------------------------------

def _paint_brown_loggia_tower_face(w: Wall, palette: dict, is_main_face: bool):
    """Biser kuli sibling design:
    - Main faces (~20.5-22.6m, 0001_osm, 0036_osm, 0003_osm):
      Symmetric central recess with brown closed terraces (5-6 window panes); left & right extruded
      beige/gray concrete wings with TWO window verticals in their centers, UN-EXTRUDED top 2 floors
      with single centered window vertical, brown terraces on bottom ~1/3 (and locally brown floors),
      and ground floor with large slab-covered central entrance & side window displays.
    - Side faces (~17.9-19.3m, 0042_osm & 0003_osm right):
      Symmetric TWO wide sets of brown closed terraces (5-6 windows each) separated by a ~1m wide
      slightly extruded white concrete central pillar.
    """
    concrete = np.clip(palette.get("concrete", np.array([208.0, 204.0, 194.0])), 182.0, 228.0)
    brown = np.clip(palette.get("brown", np.array([154.0, 102.0, 74.0])), 70.0, 185.0)
    if brown[0] - brown[2] < 28.0:
        brown = np.array([152.0, 98.0, 68.0])
    white_pillar = np.clip(concrete * 1.06, 200.0, 238.0)
    W = float(w.w)
    p = w.pitch

    if is_main_face:
        strips_norm = [
            (0.000, 0.340, concrete, 0.92),
            (0.340, 0.490, brown * 0.94, -0.75),
            (0.490, 0.510, white_pillar, -0.35),
            (0.510, 0.660, brown * 0.94, -0.75),
            (0.660, 1.000, concrete, 0.92),
        ]
        w.surface(concrete, np.arange(1, w.levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm])

        # Top 2 floors on left & right wings are NOT extruded (set back to offset 0.0m)!
        top2_v0 = 1.0 - (2.0 * p) / w.h
        top_setback = [
            FacadeReliefSection(u0=0.000, u1=0.340, v0=top2_v0, v1=1.0, offset_m=0.0, source_camera_ids=[w.view.id]),
            FacadeReliefSection(u0=0.660, u1=1.000, v0=top2_v0, v1=1.0, offset_m=0.0, source_camera_ids=[w.view.id]),
        ]
        w.face.relief_sections.extend(top_setback)
        w.face.pieces = apply_relief_sections(w.face.pieces, top_setback)

        lower_brown_start = max(3, int(round((w.levels - 1) * 0.66)))
        for k in range(w.levels - 1):
            cy = (k + 0.50) * p
            # Central recessed brown closed terraces (5-6 window panes across the recess)
            for u_ct in (0.415, 0.585):
                _place_glazed_terrace(
                    w, u_ct * W, cy, 0.138 * W, p, brown, np.array(FRAME, dtype=np.float32),
                    closed=True, panes=3,
                )
            if k < 2:
                # Top 2 un-extruded floors: single centered window vertical on each wing
                for u_sw in (0.170, 0.830):
                    w.opening(u_sw * W, cy, 0.072 * W, 0.54 * p, "Window", panes=2)
            else:
                # Check if this wing floor has a brown projecting terrace (bottom ~1/3 or locally warm brown)
                for wing_side, (u_wing, u_w1, u_w2) in enumerate(((0.170, 0.112, 0.228), (0.830, 0.772, 0.888))):
                    has_brown_balc = k >= lower_brown_start or _wing_floor_is_brown(w, u_wing * W, cy, 0.24 * W, p)
                    if has_brown_balc:
                        closed_b = _is_cell_closed(w, u_wing * W, cy, 0.26 * W, p, k + wing_side)
                        _place_glazed_terrace(
                            w, u_wing * W, cy, 0.275 * W, p, brown, np.array(FRAME, dtype=np.float32),
                            closed=closed_b, panes=4,
                        )
                    else:
                        # Extruded beige concrete wing with TWO verticals of wide windows
                        for uw in (u_w1, u_w2):
                            w.opening(uw * W, cy, 0.082 * W, 0.54 * p, "Window", panes=2)

        _build_storefront_ground(w, (w.levels - 1) * p, concrete, white_pillar, central_canopy=True)
    else:
        # Side facade (0042_osm & 0003_osm right):
        # Two wide brown closed terraces (5-6 windows each) + central ~1m extruded white concrete pillar!
        pillar_half = max(0.026, min(0.034, 0.55 / max(w.face.length, 16.0)))
        strips_norm = [
            (0.000, 0.075, concrete, 0.25),
            (0.075, 0.500 - pillar_half, brown, 0.05),
            (0.500 - pillar_half, 0.500 + pillar_half, white_pillar, 0.55),
            (0.500 + pillar_half, 0.925, brown, 0.05),
            (0.925, 1.000, concrete, 0.25),
        ]
        w.surface(concrete, np.arange(1, w.levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm])

        bay_l_u = 0.5 * (0.075 + (0.500 - pillar_half))
        bay_r_u = 0.5 * ((0.500 + pillar_half) + 0.925)
        bay_w_u = (0.500 - pillar_half) - 0.075
        for k in range(w.levels - 1):
            cy = (k + 0.50) * p
            for u_bt in (bay_l_u, bay_r_u):
                _place_glazed_terrace(
                    w, u_bt * W, cy, bay_w_u * 0.96 * W, p, brown, np.array(FRAME, dtype=np.float32),
                    closed=True, panes=5,
                )
        _build_storefront_ground(w, (w.levels - 1) * p, concrete, white_pillar, central_canopy=False)

    for el in w.details:
        sec = next(
            (
                s for s in reversed(w.face.relief_sections)
                if s.u0 - 1e-4 <= el.u <= s.u1 + 1e-4 and s.v0 - 1e-4 <= el.v <= s.v1 + 1e-4
            ),
            None,
        )
        if sec is not None:
            el.surface_offset_m = sec.offset_m


def _wing_floor_is_brown(w: Wall, cx: float, cy: float, width_px: float, pitch_px: float) -> bool:
    """Detect intermittent brown terraces on mid/upper concrete wing floors where directly observed."""
    y0 = max(0, int(round(cy + 0.04 * pitch_px)))
    y1 = min(w.h, int(round(cy + 0.46 * pitch_px)))
    x0 = max(0, int(round(cx - 0.42 * width_px)))
    x1 = min(w.w, int(round(cx + 0.42 * width_px)))
    if y1 <= y0 + 2 or x1 <= x0 + 4:
        return False
    m = w.mask[y0:y1, x0:x1]
    if m.mean() < 0.55:
        return False
    px = w.rgb[y0:y1, x0:x1][m]
    med = np.median(px, axis=0)
    return bool((med[0] - med[2]) > 24.0 and (med[0] - med[1]) > 8.0 and med[0] < 180.0)


# ---------------------------------------------------------------------------
# 4. Diagonal-Roof Brick-Corner Twin Towers (Sandanski 7: 0053_osm)
# ---------------------------------------------------------------------------

def _paint_diagonal_brick_corner_subface(
    w: Wall, palette: dict, height: float, u0_g: float, u1_g: float, is_roof_master: bool
):
    """Sandanski 7 twin tower design mapped across global side coordinate U in [u0_g, u1_g]:
    - Extruded white-concrete corners [0.00..0.18, 0.82..1.00] (+1.05m) with single window vertical
    - Extruded red-brick verticals [0.18..0.32, 0.68..0.82] (+0.55m) with window vertical & slab lines
    - Central deep recess [0.32..0.68] (-0.85m) with TWO verticals of terraces separated by central pier
    - Inward-sloping diagonal roofs from outer corners down toward the central recess!
    """
    concrete = np.clip(palette.get("concrete", np.array([218.0, 214.0, 204.0])), 192.0, 236.0)
    brick = np.clip(palette.get("brick", np.array([176.0, 98.0, 76.0])), 80.0, 215.0)
    if brick[0] - brick[2] < 38.0:
        brick = np.array([176.0, 98.0, 76.0])
    roof_red = np.array([136.0, 64.0, 52.0])
    span_g = max(1e-4, u1_g - u0_g)
    W = float(w.w)
    p = w.pitch

    global_strips = [
        (0.000, 0.180, concrete, 1.05),
        (0.180, 0.320, brick, 0.55),
        (0.320, 0.488, concrete * 0.88, -0.85),
        (0.488, 0.512, concrete, -0.40),
        (0.512, 0.680, concrete * 0.88, -0.85),
        (0.680, 0.820, brick, 0.55),
        (0.820, 1.000, concrete, 1.05),
    ]
    local_strips = []
    for ga, gb, col, d in global_strips:
        ca, cb = max(u0_g, ga), min(u1_g, gb)
        if cb > ca + 1e-4:
            la = (ca - u0_g) / span_g
            lb = (cb - u0_g) / span_g
            local_strips.append((la * W, lb * W, col, d))
    w.surface(concrete, np.arange(1, w.levels) * p, local_strips)

    def to_local_px(u_global: float, w_global: float) -> tuple[float, float] | None:
        if u_global + 0.5 * w_global <= u0_g + 0.005 or u_global - 0.5 * w_global >= u1_g - 0.005:
            return None
        lu = (u_global - u0_g) / span_g
        lw = w_global / span_g
        if lu - 0.5 * lw < 0.005 or lu + 0.5 * lw > 0.995:
            return None
        return lu * W, lw * W

    for k in range(w.levels - 1):
        cy = (k + 0.50) * p
        y_slab = (k + 0.95) * p
        # Outer white concrete corner window verticals
        for ug in (0.095, 0.905):
            mapped = to_local_px(ug, 0.058)
            if mapped:
                w.opening(mapped[0], cy, mapped[1], 0.54 * p, "Window", panes=1)
        # Red-brick verticals with concrete slab lines & window vertical
        for ug in (0.250, 0.750):
            slab_m = to_local_px(ug, 0.136)
            if slab_m:
                w.box(slab_m[0], y_slab, slab_m[1], 0.088 * p, concrete * 0.96, 0.12)
            win_m = to_local_px(ug, 0.056)
            if win_m:
                w.opening(win_m[0], cy, win_m[1], 0.54 * p, "Window", panes=1)
        # Central recessed twin terrace verticals
        for s_i, ug in enumerate((0.404, 0.596)):
            ter_m = to_local_px(ug, 0.152)
            if ter_m:
                closed = _is_cell_closed(w, ter_m[0], cy, ter_m[1], p, k + s_i)
                par_c = np.array([178.0, 154.0, 110.0]) if not closed else concrete * 0.92
                _place_glazed_terrace(
                    w, ter_m[0], cy, ter_m[1], p, par_c, np.array(FRAME, dtype=np.float32),
                    closed=closed, panes=3,
                )

    _build_storefront_ground(w, (w.levels - 1) * p, concrete, concrete * 0.90, central_canopy=False)

    if is_roof_master and span_g >= 0.75:
        # Inward-sloping diagonal roofs: high at outer corners (+2.15m), sloping diagonally inward to central recess (+0.45m)!
        h_base = float(height)
        c_col = color(concrete)
        f_col = color(roof_red)
        global_rspans = [
            (0.000, 0.180, h_base + 2.15, h_base + 1.45, 1.05, 1.25, c_col, f_col),
            (0.180, 0.320, h_base + 1.45, h_base + 0.65, 0.55, 0.78, color(brick), f_col),
            (0.320, 0.680, h_base + 0.50, h_base + 0.50, -0.40, -0.10, c_col, f_col),
            (0.680, 0.820, h_base + 0.65, h_base + 1.45, 0.55, 0.78, color(brick), f_col),
            (0.820, 1.000, h_base + 1.45, h_base + 2.15, 1.05, 1.25, c_col, f_col),
        ]
        rspans = []
        for ga, gb, hl, hr, off_m, can_m, rc, fc in global_rspans:
            ca, cb = max(u0_g, ga), min(u1_g, gb)
            if cb > ca + 1e-3:
                t0 = (ca - ga) / max(gb - ga, 1e-5)
                t1 = (cb - ga) / max(gb - ga, 1e-5)
                l_interp = hl + t0 * (hr - hl)
                r_interp = hl + t1 * (hr - hl)
                rspans.append(
                    _rspan(
                        w,
                        u0=round((ca - u0_g) / span_g, 4),
                        u1=round((cb - u0_g) / span_g, 4),
                        left_m=float(l_interp),
                        right_m=float(r_interp),
                        offset_m=off_m,
                        canopy_m=can_m,
                        color_rgb=rc,
                        fascia_rgb=fc,
                    )
                )
        w.face.roof_spans = rspans


# ---------------------------------------------------------------------------
# 5. Split-Recess Green-Accent Towers (Sandanski 45, 49, 53 [11 lvl] & 47, 51 [6 lvl])
# ---------------------------------------------------------------------------

def _is_split_canyon_axis(side_samples: dict[int, tuple], sides: list[SideGroup]) -> int:
    """Identify which orthogonal axis pair (0/2 vs 1/3) is the green-extruded terrace cross face
    vs the split-canyon twin-wing face.
    - On 45, 49, 53: shorter faces (~18.3-21.2m, fac 0/2) are the split-canyon white faces (0188_osm, 0166_osm),
      and longer faces (~22.5-23.2m, fac 1/3) are the green-extruded terrace faces (0177_osm, 0128_osm).
    - Also verify via green-center pixel signal so 6-storey 47/51 lock onto the exact orientation.
    """
    pair_green = [0.0, 0.0]
    pair_len = [
        0.5 * (sides[0].total_length + sides[2].total_length),
        0.5 * (sides[1].total_length + sides[3].total_length),
    ]
    for idx_s, s in enumerate(sides):
        smp = side_samples.get(s.axis_idx)
        if not smp or (smp[3] > 0).mean() < 0.15:
            continue
        rgb = smp[2].astype(np.float32)
        m = smp[3] > 0
        h, w = m.shape
        xs = np.arange(w)[None, :] / float(w)
        ys = np.arange(h)[:, None] / float(h)
        mid = m & (ys > 0.12) & (ys < 0.86) & (xs >= 0.34) & (xs <= 0.66)
        if mid.sum() >= 60:
            gr = mid & (rgb[:, :, 1] - rgb[:, :, 0] > 2.5) & (rgb[:, :, 1] - rgb[:, :, 2] > 8.5)
            pair_green[idx_s % 2] += float(gr.sum()) / float(mid.sum())
    if abs(pair_green[0] - pair_green[1]) > 0.04:
        # The pair with stronger central green extrusion is the green-terrace face; the OTHER pair is split-canyon
        green_pair = 0 if pair_green[0] > pair_green[1] else 1
        return 1 - green_pair
    # Fallback to footprint geometry: split-canyon face is narrower on 11-lvl (18.3-21.2m vs 22.5-23.2m)
    if abs(pair_len[0] - pair_len[1]) > 0.6:
        return 0 if pair_len[0] < pair_len[1] else 1
    return 0


def _paint_green_split_tower_face(w: Wall, palette: dict, height: float, is_split_face: bool, is_roof_master: bool):
    """Aerodrom Zeleni tower family (Sandanski 45, 49, 53 & 47, 51):
    - Split-canyon face (0188_osm, 0166_osm, 0191_osm):
      Deep central recess [0.43..0.57] (-3.2m, with interior windows & terraces) separating two white
      sections [0.15..0.43] and [0.57..0.85] (+0.42m, each with TWO verticals of windows), and ~42cm
      recessed outer concrete wall verticals [0.00..0.15] & [0.85..1.00] (0.0m, kept as solid wall!).
    - Green-extruded cross face (0177_osm, 0128_osm, 0170_osm):
      L-to-R: [white concrete | tall window | projecting terrace | tall window |
               olive-green extruded bay (+1.15m) with window + central small terrace + window |
               tall window | projecting terrace | tall window | white concrete]
      + outward-slanted green-fascia roofs (0110_osm, 0170_osm)!
    """
    concrete = np.clip(palette.get("concrete", np.array([218.0, 220.0, 212.0])), 194.0, 236.0)
    green = np.clip(palette.get("green", np.array([138.0, 162.0, 112.0])), 82.0, 185.0)
    if green[1] - green[0] < 10.0 or green[1] - green[2] < 18.0:
        green = np.array([136.0, 162.0, 110.0])
    green_roof = green * 0.78
    W = float(w.w)
    p = w.pitch
    mansard = w.levels <= 7

    if is_split_face:
        # Outer strips at 0.0m (safe on OSM corners!), main 2-window wings at +0.42m (so outer vertical is
        # recessed by 42cm!), and deep central canyon [0.43..0.57] at -3.20m!
        strips_norm = [
            (0.000, 0.155, concrete * 0.96, 0.0),
            (0.155, 0.430, concrete, 0.42),
            (0.430, 0.570, concrete * 0.82, -3.20),
            (0.570, 0.845, concrete, 0.42),
            (0.845, 1.000, concrete * 0.96, 0.0),
        ]
        cap = (0.85 * p, green_roof) if mansard else None
        w.surface(concrete, np.arange(1, w.levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm], cap=cap)

        start_floor = 1 if mansard else 0
        if mansard:
            for u_dw in (0.24, 0.35, 0.65, 0.76):
                w.opening(u_dw * W, 0.45 * p, 0.052 * W, 0.44 * p, "Window", panes=1)

        for k in range(start_floor, w.levels - 1):
            cy = (k + 0.50) * p
            # Two verticals of windows on each white wing (outer [0..0.155] & [0.845..1] remain solid wall as in 0166_osm & 0188_osm!)
            for u_w in (0.228, 0.356, 0.644, 0.772):
                w.opening(u_w * W, cy, 0.062 * W, 0.58 * p, "Window", panes=1)
            # Deep interior recess wall (0191_osm): rich recessed terrace & window vertical inside canyon
            _place_glazed_terrace(
                w, 0.50 * W, cy, 0.118 * W, p, green * 0.90, np.array(FRAME, dtype=np.float32),
                closed=(k % 2 == 1), panes=2,
            )

        _build_storefront_ground(w, (w.levels - 1) * p, concrete, green * 0.85, central_canopy=False)
    else:
        # Eastern / Western face (0177_osm, 0128_osm, 0170_osm):
        # [0.000..0.115] white concrete outer pier (0.0m)
        # [0.115..0.175] tall narrow window vertical (0.0m)
        # [0.175..0.295] terrace vertical (+0.52m)
        # [0.295..0.355] tall narrow window vertical (0.0m)
        # [0.355..0.645] olive-green extruded bay (+1.15m) with window [0.395], central small terrace [0.500], window [0.605]
        # [0.645..0.705] tall narrow window vertical (0.0m)
        # [0.705..0.825] terrace vertical (+0.52m)
        # [0.825..0.885] tall narrow window vertical (0.0m)
        # [0.885..1.000] white concrete outer pier (0.0m)
        strips_norm = [
            (0.000, 0.175, concrete, 0.0),
            (0.175, 0.295, concrete * 0.95, 0.52),
            (0.295, 0.355, concrete, 0.0),
            (0.355, 0.645, green, 1.15),
            (0.645, 0.705, concrete, 0.0),
            (0.705, 0.825, concrete * 0.95, 0.52),
            (0.825, 1.000, concrete, 0.0),
        ]
        cap = (0.85 * p, green_roof) if mansard else None
        w.surface(concrete, np.arange(1, w.levels) * p, [(a * W, b * W, c, d) for a, b, c, d in strips_norm], cap=cap)

        start_floor = 1 if mansard else 0
        if mansard:
            for u_dw in (0.235, 0.402, 0.500, 0.598, 0.765):
                w.opening(u_dw * W, 0.45 * p, 0.052 * W, 0.44 * p, "Window", panes=1)

        for k in range(start_floor, w.levels - 1):
            cy = (k + 0.50) * p
            # Four tall narrow window verticals flanking the side terrace bays
            for u_tw in (0.145, 0.325, 0.675, 0.855):
                w.opening(u_tw * W, cy, 0.044 * W, 0.66 * p, "Window", panes=1)
            # Left & right terrace verticals
            for s_i, u_tr in enumerate((0.235, 0.765)):
                closed = _is_cell_closed(w, u_tr * W, cy, 0.112 * W, p, k + s_i)
                par_c = green * 0.92 if (k % 3 == 1) else concrete * 0.92
                _place_glazed_terrace(
                    w, u_tr * W, cy, 0.112 * W, p, par_c, np.array(FRAME, dtype=np.float32),
                    closed=closed, panes=3, rail_accent_rgb=green_roof,
                )
            # Green extruded bay: left & right window verticals + central small terrace vertical!
            for u_gw in (0.398, 0.602):
                w.opening(u_gw * W, cy, 0.052 * W, 0.54 * p, "Window", panes=1)
            closed_gt = _is_cell_closed(w, 0.500 * W, cy, 0.098 * W, p, k + 2)
            _place_glazed_terrace(
                w, 0.500 * W, cy, 0.098 * W, p, green * 0.88, np.array(FRAME, dtype=np.float32),
                closed=closed_gt, panes=2, rail_accent_rgb=green_roof,
            )

        _build_storefront_ground(w, (w.levels - 1) * p, concrete, green, central_canopy=True)

        if is_roof_master:
            # Outward-slanted green-fascia roof overhangs (0110_osm, 0177_osm, 0170_osm)
            h_base = float(height)
            g_col = color(green)
            gf_col = color(green_roof)
            c_col = color(concrete)
            rise = 1.45 if mansard else 1.25
            w.face.roof_spans = [
                _rspan(w, u0=0.000, u1=0.355, left_m=h_base + 0.45, right_m=h_base + rise, offset_m=0.35, canopy_m=0.85, color_rgb=c_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.355, u1=0.500, left_m=h_base + rise + 0.25, right_m=h_base + rise + 0.75, offset_m=1.15, canopy_m=1.55, color_rgb=g_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.500, u1=0.645, left_m=h_base + rise + 0.75, right_m=h_base + rise + 0.25, offset_m=1.15, canopy_m=1.55, color_rgb=g_col, fascia_rgb=gf_col),
                _rspan(w, u0=0.645, u1=1.000, left_m=h_base + rise, right_m=h_base + 0.45, offset_m=0.35, canopy_m=0.85, color_rgb=c_col, fascia_rgb=gf_col),
            ]
            w.face.cross_roof = [[0.0, 0.0], [0.42, 0.48], [0.50, -0.15], [0.58, 0.48], [1.0, 0.0]]


# ---------------------------------------------------------------------------
# Entry point: multi-face & sibling-aware compact tower fitter
# ---------------------------------------------------------------------------

def _sibling_tower_hint(building, levels: int, sides: list[SideGroup], scene) -> tuple[str | None, dict]:
    """Borrow an already-reconstructed sibling tower's typology & palette when foliage occludes this tower."""
    if not scene:
        return None, {}
    my_lens = sorted(s.total_length for s in sides)
    best = None
    for other in scene:
        if other.id == building.id or not other.facades:
            continue
        dist = float(np.linalg.norm(np.subtract(other.centroid_local, building.centroid_local)))
        if dist > 180.0:
            continue
        other_lvl = round(other.levels or other.height / 3.2)
        if abs(other_lvl - levels) > 3 and abs(other.height - building.height) > 10.5:
            continue
        o_sides = _principal_sides(other)
        if not o_sides:
            continue
        o_lens = sorted(s.total_length for s in o_sides)
        if max(abs(a - b) / max(b, 1.0) for a, b in zip(my_lens, o_lens)) > 0.16:
            continue
        # Inspect reconstructed colors & roof/relief tags on the sibling
        all_cols = [np.asarray(p.color_rgb, dtype=np.float32) for f in other.facades for p in f.pieces if p.color_rgb]
        if not all_cols:
            continue
        arr = np.vstack(all_cols)
        r, g, b = arr[:, 0], arr[:, 1], arr[:, 2]
        # Detect green_split, blue_crown, brown_loggia, diag_brick_corner, or brick_concrete on sibling
        green_m = (g - r > 8) & (g - b > 16)
        blue_m = (b - r > 16) & (b > 80)
        brick_m = (r - g > 45) & (r - b > 65)
        brown_m = (r - b > 40) & (r - g > 20) & (r - g < 65) & (r < 175)
        pale_m = (np.ptp(arr, axis=1) < 22) & (arr.mean(axis=1) > 180)
        pal = {}
        if pale_m.any():
            pal["concrete"] = np.median(arr[pale_m], axis=0)
        kind = None
        if green_m.mean() >= 0.08:
            kind = "green_split"
            pal["green"] = np.median(arr[green_m], axis=0)
        elif blue_m.mean() >= 0.08:
            kind = "blue_crown"
            pal["blue"] = np.median(arr[blue_m], axis=0)
        elif any(len(f.roof_spans) == 5 for f in other.facades) and brick_m.any():
            kind = "diag_brick_corner"
            pal["brick"] = np.median(arr[brick_m], axis=0)
        elif brown_m.mean() >= 0.12 and not any(f.roof_spans for f in other.facades):
            kind = "brown_loggia"
            pal["brown"] = np.median(arr[brown_m], axis=0)
        elif brick_m.mean() >= 0.10 and any(f.roof_spans for f in other.facades):
            kind = "brick_concrete"
            pal["brick"] = np.median(arr[brick_m], axis=0)
        if kind and (best is None or dist < best[0]):
            best = (dist, kind, pal)
    return (best[1], best[2]) if best else (None, {})


def fit_tower_types(building, levels: int, height: float, wall_samples_fn, fused_fn, stacks: dict, scene=None) -> list:
    """Detect and reconstruct 4-sided (or 5-facade collinear-split) architectural towers across all faces."""
    if levels < 6:
        return []
    sides = _principal_sides(building)
    if not sides:
        return []

    side_samples = {}
    for s in sides:
        smp = _best_side_sample(s, height, levels, wall_samples_fn, fused_fn)
        if smp is not None:
            side_samples[s.axis_idx] = smp

    kind, palette = _classify_tower_evidence(building, levels, height, side_samples, sides)
    if kind is None:
        kind, palette = _sibling_tower_hint(building, levels, sides, scene)
    if kind is None:
        return []

    min_len = min(s.total_length for s in sides)
    max_len = max(s.total_length for s in sides)
    mid_len = 0.5 * (min_len + max_len)

    # Determine primary front/back pair for roof bridging and main-vs-side orientation
    if kind == "green_split":
        split_pair = _is_split_canyon_axis(side_samples, sides)
        roof_pair = 1 - split_pair
    else:
        # Pair with larger total length (usually front/back) carries the bridged 3D roof spans
        len_pair0 = sides[0].total_length + sides[2].total_length
        len_pair1 = sides[1].total_length + sides[3].total_length
        roof_pair = 0 if len_pair0 >= len_pair1 else 1
        split_pair = 1 - roof_pair

    gable_subdesign = (
        _is_gable_terrace_brick_tower(levels, side_samples, sides) if kind == "brick_concrete" else False
    )

    layouts = []
    roof_master_face = None
    roof_rear_face = None

    for s in sides:
        is_roof_axis = (s.axis_idx % 2) == roof_pair
        is_master_side = s.axis_idx == roof_pair
        is_rear_side = s.axis_idx == (roof_pair + 2)
        smp = side_samples.get(s.axis_idx)

        for face, u0_g, u1_g in s.faces:
            sub_smp = _slice_sample_for_subface(smp, u0_g, u1_g)
            w = _make_wall_for_face(building, face, levels, sub_smp)
            want_roof = is_roof_axis and (len(s.faces) == 1 or (u1_g - u0_g) >= 0.75)

            if kind == "blue_crown":
                _paint_blue_crown_face(w, palette, height, is_primary_pair=want_roof)
            elif kind == "brick_concrete":
                if gable_subdesign:
                    _paint_jane_gable_brick_tower_face(
                        w, palette, height, is_front_back=is_roof_axis, is_roof_master=want_roof
                    )
                else:
                    _paint_jane_recessed_wing_tower_face(
                        w, palette, height, is_front_back=is_roof_axis, is_roof_master=want_roof
                    )
            elif kind == "brown_loggia":
                is_main = s.total_length >= mid_len - 0.15
                _paint_brown_loggia_tower_face(w, palette, is_main_face=is_main)
            elif kind == "diag_brick_corner":
                _paint_diagonal_brick_corner_subface(
                    w, palette, height, u0_g, u1_g, is_roof_master=want_roof
                )
            elif kind == "green_split":
                is_split = (s.axis_idx % 2) == split_pair
                _paint_green_split_tower_face(
                    w, palette, height, is_split_face=is_split, is_roof_master=want_roof
                )

            if w.face.roof_spans:
                if is_master_side and roof_master_face is None:
                    roof_master_face = w.face
                elif is_rear_side and roof_rear_face is None:
                    roof_rear_face = w.face

            stacks[face.index] = w.result()
            layouts.append((w, None))

    # Pair front & opposite rear roof_spans so Viewer3D sweeps one continuous 3D roof across the full tower!
    if roof_master_face is not None and roof_rear_face is not None:
        roof_rear_face.depth_donor_face = roof_master_face.index

    return layouts
