"""10 thorough out-of-the-box adversarial, invariance, and real-session tests for v2."""

from __future__ import annotations

import json
import os
import unittest

import numpy as np

from backend.facade_fitter_v2 import (
    _align_and_fuse_views,
    _compute_wall_cue_maps,
    _discover_vertical_bays,
    _extract_lsd_profiles,
    _fit_clean_wall_materials,
    _instantiate_bay_openings,
    _regularize_bays_symmetry_and_rhythm,
    _solve_floor_bounds_v2,
    _transfer_unobserved_facades,
    _WallFit,
    _Opening,
)
from backend.facade_reconstructor import reconstruct_building_facades
from backend.models import BuildingPrism, CameraCapture, FacadeInfo, FacadePiece


def _make_rectified_wall(
    shape=(240, 240),
    wall_rgb=(204, 198, 188),
    openings=(),
    crown_rows=0,
    crown_rgb=(85, 112, 138),
    left_wing_cols=0,
    right_wing_cols=0,
    wing_rgb=(162, 92, 74),
):
    h, w = shape
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[:] = wall_rgb
    if left_wing_cols > 0:
        rgb[:, :left_wing_cols] = wing_rgb
    if right_wing_cols > 0:
        rgb[:, w - right_wing_cols :] = wing_rgb
    if crown_rows > 0:
        rgb[:crown_rows, :] = crown_rgb
    for x0, y0, x1, y1, glass_col, frame_col in openings:
        rgb[y0:y1, x0:x1] = frame_col
        rgb[y0 + 2 : y1 - 2, x0 + 2 : x1 - 2] = glass_col
    return rgb


def _run_v2_bay_pipeline(rgb_f32, mask, wall_w_m, wall_h_m, levels):
    h, w = mask.shape
    bounds = _solve_floor_bounds_v2(rgb_f32, mask.astype(np.float32), levels=levels)
    gray, _, _, activity, abs_gx, signed_gy = _compute_wall_cue_maps(rgb_f32, mask, wall_w_m)
    lsd_v, _ = _extract_lsd_profiles(gray, mask, wall_w_m, wall_h_m)
    if lsd_v.max() > 0:
        abs_gx = abs_gx + (lsd_v[None, :] * 18.0) * mask
    bays = _discover_vertical_bays(
        rgb_f32, gray, activity, abs_gx, signed_gy, mask,
        bounds, [0, w], [0], wall_w_m, wall_h_m, levels,
    )
    bays = _regularize_bays_symmetry_and_rhythm(bays, activity, mask, wall_w_m)
    placed, blank_cnt, inf_cnt = _instantiate_bay_openings(
        bays, rgb_f32, gray, activity, mask, bounds,
        wall_w_m, wall_h_m, levels, ["cam0"],
    )
    return bays, placed, blank_cnt, inf_cnt, bounds


class FacadeFitterV2ThoroughTest(unittest.TestCase):
    # ------------------------------------------------------------------
    # Test 1: Real-world unseen building=yes & v1-failed slab regression
    # ------------------------------------------------------------------
    def test_01_real_unseen_vlae_and_novo_lisice_quality(self):
        vlae_path = "saved_sessions/vlae_piramidi.json"
        novo_path = "saved_sessions/novo_lisice_blokovi.json"
        if not (os.path.exists(vlae_path) and os.path.exists(novo_path)):
            self.skipTest("Saved sessions not present")

        # Vlae Piramidi (building=yes brutalist pavilion)
        with open(vlae_path, encoding="utf-8") as fh:
            d = json.load(fh)
        cams = {c["id"]: CameraCapture(**c) for c in d["cameras"]}
        bs = [BuildingPrism(**b) for b in d["buildings"]]
        out = reconstruct_building_facades(bs[0], cams, scene=bs, depth_cache={}, fitter_version="v2")
        f2 = out.facades[2]
        self.assertIsNotNone(f2.main_color_rgb)
        r, g, b = f2.main_color_rgb
        self.assertTrue(50 <= (r + g + b) / 3.0 <= 238, f"Unrealistic wall color: {f2.main_color_rgb}")
        self.assertLess(2 * g - r - b, 16, f"Foliage bleed in wall color: {f2.main_color_rgb}")
        # Verify zero overlapping primary openings on face 2
        ops = [e for e in out.facade_elements if e.facade_index == 2 and e.family in ("window", "projection", "door")]
        self.assertGreaterEqual(len(ops), 4)
        for i in range(len(ops)):
            for j in range(i + 1, len(ops)):
                a, c = ops[i], ops[j]
                dx = abs(a.u - c.u) * f2.length
                dy = abs(a.v - c.v) * out.height
                overlap_x = max(0.0, 0.5 * (a.width + c.width) - dx)
                overlap_y = max(0.0, 0.5 * (a.height + c.height) - dy)
                inter = overlap_x * overlap_y
                min_area = max(1e-4, min(a.width * a.height, c.width * c.height))
                self.assertLess(inter / min_area, 0.12, f"Overlapping openings on Vlae: {a.id} vs {c.id}")

        # Novo Lisice 109m slab (v1 collapsed middle 50% into blank stripes)
        with open(novo_path, encoding="utf-8") as fh:
            dn = json.load(fh)
        ncams = {c["id"]: CameraCapture(**c) for c in dn["cameras"]}
        nbs = [BuildingPrism(**b) for b in dn["buildings"]]
        nout = reconstruct_building_facades(nbs[1], ncams, scene=nbs, depth_cache={}, fitter_version="v2")
        slab_ops = [e for e in nout.facade_elements if e.facade_index == 1 and e.family in ("window", "projection")]
        mid_ops = [e for e in slab_ops if 0.30 <= e.u <= 0.70]
        self.assertGreaterEqual(len(mid_ops), 40, "v2 should recover openings across the middle of the 109m slab")

    # ------------------------------------------------------------------
    # Test 2: Dark brick wall with bright-framed windows (no inversion!)
    # ------------------------------------------------------------------
    def test_02_dark_brick_bright_windows_no_contrast_inversion(self):
        # Dark red brick (138, 72, 54), 3 real window columns at x=30..54, 108..132, 186..210
        openings = [
            (30 + c * 78, 12 + r * 48, 54 + c * 78, 38 + r * 48, (72, 82, 92), (235, 232, 226))
            for r in range(5)
            for c in range(3)
        ]
        rgb = _make_rectified_wall((240, 240), wall_rgb=(138, 72, 54), openings=openings).astype(np.float32)
        mask = np.ones((240, 240), dtype=bool)
        bays, _, _, _, _ = _run_v2_bay_pipeline(rgb, mask, wall_w_m=20.0, wall_h_m=16.0, levels=5)
        self.assertEqual(len(bays), 3)
        # Bay centers must align to the 3 true window columns (42, 120, 198), NOT the brick piers (81, 159)!
        expected_cxs = [42.0, 120.0, 198.0]
        for b, exp in zip(sorted(bays, key=lambda x: x.cx), expected_cxs):
            self.assertAlmostEqual(b.cx, exp, delta=8.0)

    # ------------------------------------------------------------------
    # Test 3: Heavy foliage + sky-bleed contamination immunity
    # ------------------------------------------------------------------
    def test_03_foliage_and_sky_bleed_do_not_pollute_wall_or_glass(self):
        openings = [
            (28 + c * 66, 12 + r * 48, 54 + c * 66, 38 + r * 48, (54, 62, 72), (225, 222, 215))
            for r in range(5)
            for c in range(3)
        ]
        rgb = _make_rectified_wall((240, 220), wall_rgb=(196, 188, 174), openings=openings)
        mask = np.ones((240, 220), dtype=bool)
        # Inject unmasked green foliage bleed along bottom 25% & bright sky bleed at top 10%
        rgb[185:240, :140] = (42, 152, 36)
        rgb[0:18, :] = (182, 218, 252)
        rgb_f = rgb.astype(np.float32)

        bays, placed, _, _, bounds = _run_v2_bay_pipeline(rgb_f, mask, wall_w_m=18.0, wall_h_m=16.0, levels=5)
        self.assertGreaterEqual(len(bays), 3)
        # Clean wall color should reject foliage & sky bleed
        r_c, g_c, b_c = rgb_f[:, :, 0], rgb_f[:, :, 1], rgb_f[:, :, 2]
        lum_c = (r_c + g_c + b_c) / 3.0
        clean_wall = mask & (2.0 * g_c - r_c - b_c < 16.0) & (lum_c >= 55.0) & (lum_c <= 238.0)
        for op in placed:
            clean_wall[int(op.y0):int(op.y1), int(op.x0):int(op.x1)] = False
        lsd_v, lsd_h = _extract_lsd_profiles(rgb_f.mean(axis=2), mask, 18.0, 16.0)
        baseline, _, _ = _fit_clean_wall_materials(
            rgb_f, clean_wall, mask, bounds, [0, 220], [0], lsd_v, lsd_h, 18.0, 5,
        )
        # Baseline must stay warm beige, NOT green or sky-blue
        self.assertLess(float(2 * baseline[1] - baseline[0] - baseline[2]), 12.0)
        self.assertLess(float(baseline[2] - baseline[0]), 10.0)
        # Glass must NOT be green
        for op in placed:
            gr, gg, gb = op.glass_rgb
            self.assertLess(float(2 * gg - gr - gb), 12.0)

    # ------------------------------------------------------------------
    # Test 4: Horizontal mirror invariance (catches directional bias!)
    # ------------------------------------------------------------------
    def test_04_horizontal_mirror_invariance(self):
        # Asymmetric bay layout: narrow window left, wide balcony center-right
        openings = [
            (22, 12 + r * 48, 44, 38 + r * 48, (50, 60, 70), (225, 222, 216)) for r in range(4)
        ] + [
            (116, 10 + r * 48, 166, 42 + r * 48, (50, 60, 70), (225, 222, 216)) for r in range(4)
        ]
        W = 200
        rgb = _make_rectified_wall((192, W), openings=openings).astype(np.float32)
        rgb_flip = rgb[:, ::-1].copy()
        mask = np.ones((192, W), dtype=bool)

        bays_orig, _, _, _, _ = _run_v2_bay_pipeline(rgb, mask, wall_w_m=16.0, wall_h_m=12.8, levels=4)
        bays_flip, _, _, _, _ = _run_v2_bay_pipeline(rgb_flip, mask, wall_w_m=16.0, wall_h_m=12.8, levels=4)

        self.assertEqual(len(bays_orig), len(bays_flip))
        self.assertGreaterEqual(len(bays_orig), 2)
        orig_cxs = sorted(b.cx for b in bays_orig)
        flip_mirrored_cxs = sorted(W - b.cx for b in bays_flip)
        for a, b in zip(orig_cxs, flip_mirrored_cxs):
            self.assertAlmostEqual(a, b, delta=3.5)

    # ------------------------------------------------------------------
    # Test 5: Photometric invariance (haze, underexposure, warm cast)
    # ------------------------------------------------------------------
    def test_05_photometric_haze_shadow_and_color_cast_robustness(self):
        openings = [
            (26 + c * 62, 12 + r * 48, 52 + c * 62, 38 + r * 48, (48, 58, 68), (226, 222, 214))
            for r in range(4)
            for c in range(3)
        ]
        clean = _make_rectified_wall((192, 216), openings=openings).astype(np.float32)
        hazy = np.clip(0.45 * clean + 98.0, 0, 255)
        shadowed = np.clip(0.55 * clean, 0, 255)
        warm_cast = np.clip(clean * np.array([1.14, 1.00, 0.82], dtype=np.float32), 0, 255)
        mask = np.ones((192, 216), dtype=bool)

        for label, img in (("hazy", hazy), ("shadowed", shadowed), ("warm_cast", warm_cast)):
            bays, placed, _, _, _ = _run_v2_bay_pipeline(img, mask, wall_w_m=18.0, wall_h_m=12.8, levels=4)
            self.assertEqual(len(bays), 3, f"Failed bay count under {label}")
            self.assertGreaterEqual(len(placed), 10, f"Failed opening recall under {label}")

    # ------------------------------------------------------------------
    # Test 6: Multi-view pose drift + unmasked transient bus outlier
    # ------------------------------------------------------------------
    def test_06_multiview_shift_alignment_rejects_transient_bus_outlier(self):
        openings = [
            (24 + c * 66, 12 + r * 52, 50 + c * 66, 40 + r * 52, (48, 58, 70), (226, 224, 218))
            for r in range(3)
            for c in range(3)
        ]
        v0 = _make_rectified_wall((156, 224), openings=openings)
        # View 1: shifted by (-3, -2) px and slightly darker
        v1 = np.zeros_like(v0)
        v1[:-2, :-3] = np.clip(v0[2:, 3:].astype(np.float32) * 0.86, 0, 255).astype(np.uint8)
        # View 2: clean alignment EXCEPT a giant unmasked bright-red bus at bottom-left
        v2 = v0.copy()
        v2[108:156, 10:120] = (210, 35, 30)

        w0 = np.ones((156, 224), dtype=np.float32)
        w1 = np.zeros((156, 224), dtype=np.float32)
        w1[:-2, :-3] = 1.0
        w2 = np.ones((156, 224), dtype=np.float32)

        _, _, fused, _, _ = _align_and_fuse_views(
            np.stack([v0, v1, v2]), np.stack([w0, w1, w2]), wall_width_m=18.0, wall_height_m=9.6,
        )
        # Robust 3-view median fusion must reject the bright-red bus on the wall region (y=130, x=80)!
        bus_spot = fused[130, 80]
        self.assertLess(float(bus_spot[0] - bus_spot[2]), 35.0, f"Transient red bus leaked into fused wall: {bus_spot}")

    # ------------------------------------------------------------------
    # Test 7: Non-convex L-shaped footprint & narrow jog wall safety
    # ------------------------------------------------------------------
    def test_07_nonconvex_l_shape_and_narrow_jog_safety(self):
        # 6-face L-shaped building with one narrow 2.1m jog wall and one hidden rear wall
        facades = [
            FacadeInfo(index=0, p0=[0, 0], p1=[20, 0], length=20.0, normal=[0, -1], coverage=0.80,
                       main_color_rgb=[202, 198, 190], floor_edges_v=[0.0, 0.33, 0.67, 1.0],
                       pieces=[FacadePiece(u0=0, u1=1, v0=0, v1=1, color_rgb=[202, 198, 190], coverage=0.8)]),
            FacadeInfo(index=1, p0=[20, 0], p1=[20, 12], length=12.0, normal=[1, 0], coverage=0.0),
            FacadeInfo(index=2, p0=[20, 12], p1=[10, 12], length=10.0, normal=[0, 1], coverage=0.0),
            FacadeInfo(index=3, p0=[10, 12], p1=[10, 14.1], length=2.1, normal=[1, 0], coverage=0.0),
            FacadeInfo(index=4, p0=[10, 14.1], p1=[0, 14.1], length=10.0, normal=[0, 1], coverage=0.0),
            FacadeInfo(index=5, p0=[0, 14.1], p1=[0, 0], length=14.1, normal=[-1, 0], coverage=0.0),
        ]
        b = BuildingPrism(
            id="l_bldg",
            footprint_latlon=[],
            footprint_local=[[0, 0], [20, 0], [20, 12], [10, 12], [10, 14.1], [0, 14.1]],
            centroid_local=[9, 6],
            height=9.6,
            levels=3,
            tags={"building": "yes"},
            facades=facades,
        )
        ops_f0 = [
            _Opening(floor_idx=r, x0=20 + c * 60, y0=10 + r * 32, x1=44 + c * 60, y1=28 + r * 32, observed=True)
            for r in range(3) for c in range(3)
        ]
        wf = {
            0: _WallFit(
                facade_index=0, shape=(96, 200), floor_bounds=[0, 32, 64, 96],
                floor_colors=[np.array([202, 198, 190], dtype=np.float32)] * 3,
                bays=[], openings=ops_f0, edges=[0, 200], choices=[0],
                visible_mask=np.ones((96, 200), dtype=bool),
                fused_rgb=np.full((96, 200, 3), 200, dtype=np.float32),
                best_view=None, camera_ids=["c0"],
                baseline_rgb=np.array([202, 198, 190], dtype=np.float32),
            )
        }
        _transfer_unobserved_facades(b, wf, height_m=9.6)
        # Narrow 2.1m jog wall (face 3) must NOT get bogus transferred elements
        self.assertEqual(sum(1 for e in b.facade_elements if e.facade_index == 3), 0)
        # Every emitted element must have valid normalized bounds
        for e in b.facade_elements:
            self.assertTrue(0.0 <= e.u <= 1.0 and 0.0 <= e.v <= 1.0)
            self.assertGreater(e.width, 0.0)
            self.assertGreater(e.height, 0.0)

    # ------------------------------------------------------------------
    # Test 8: Clean 2-material crown & vertical brick-wing cladding split
    # ------------------------------------------------------------------
    def test_08_clean_crown_and_vertical_wing_material_partitioning(self):
        # 10-storey building: 2-storey steel-blue crown + red-brick outer wings + pale concrete center
        rgb = _make_rectified_wall(
            (300, 240),
            wall_rgb=(206, 202, 194),
            crown_rows=60,
            crown_rgb=(78, 108, 138),
            left_wing_cols=64,
            right_wing_cols=64,
            wing_rgb=(162, 86, 66),
        ).astype(np.float32)
        mask = np.ones((300, 240), dtype=bool)
        bounds = [i * 30 for i in range(11)]
        lsd_v, lsd_h = _extract_lsd_profiles(rgb.mean(axis=2), mask, 24.0, 30.0)

        baseline, floor_cols, pieces = _fit_clean_wall_materials(
            rgb, mask, mask, bounds, [0, 240], [0], lsd_v, lsd_h, 24.0, 10,
        )
        # Must NOT create a noisy 30+ tile mosaic: should be <= 6 crisp architectural panels!
        self.assertLessEqual(len(pieces), 6)
        # Crown color (floor 0) must be distinctly cool blue vs. body
        self.assertGreater(float(floor_cols[0][2] - floor_cols[0][0]), 30.0)
        # Body must have distinct red-brick wing pieces and pale concrete center piece
        body_pieces = [p for p in pieces if p.v0 == 0.0]
        self.assertGreaterEqual(len(body_pieces), 3)
        brick_pieces = [p for p in body_pieces if p.color_rgb[0] - p.color_rgb[2] > 50]
        concrete_pieces = [p for p in body_pieces if abs(p.color_rgb[0] - p.color_rgb[2]) < 25]
        self.assertGreaterEqual(len(brick_pieces), 2)
        self.assertGreaterEqual(len(concrete_pieces), 1)

    # ------------------------------------------------------------------
    # Test 9: Markov 1-floor glare bridge vs. 2-floor genuine blank wall
    # ------------------------------------------------------------------
    def test_09_markov_bridges_single_glare_but_keeps_multifloor_blank_wall(self):
        # 7 upper floors + 1 ground = 8 floors, 3 columns.
        # Col 0: single-floor glare dropout on floor 3 (sandwiched between f2 and f4).
        # Col 2: genuine 2-floor visible blank wall on floors 3 & 4.
        openings = []
        for r in range(8):
            for c in range(3):
                if c == 0 and r == 3:
                    continue  # 1-floor glare dropout
                if c == 2 and r in (3, 4):
                    continue  # 2-floor genuine blank wall
                openings.append((26 + c * 64, 8 + r * 36, 52 + c * 64, 28 + r * 36, (48, 58, 70), (226, 224, 218)))
        rgb = _make_rectified_wall((288, 216), openings=openings).astype(np.float32)
        mask = np.ones((288, 216), dtype=bool)
        bays, placed, blank_cnt, _, _ = _run_v2_bay_pipeline(rgb, mask, wall_w_m=18.0, wall_h_m=24.8, levels=8)
        self.assertEqual(len(bays), 3)
        # Col 0 floor 3 MUST be bridged by Markov continuity
        col0_f3 = [o for o in placed if o.floor_idx == 3 and o.cx < 70]
        self.assertEqual(len(col0_f3), 1, "Single-floor glare dropout should be bridged")
        # Col 2 floors 3 & 4 MUST remain blank (negative evidence respected!)
        col2_blank = [o for o in placed if o.floor_idx in (3, 4) and o.cx > 140]
        self.assertEqual(len(col2_blank), 0, "2-floor visible blank wall should NOT be hallucinated")
        self.assertGreaterEqual(blank_cnt, 2)

    # ------------------------------------------------------------------
    # Test 10: End-to-end 3D CAD / export invariants on real multi-view building
    # ------------------------------------------------------------------
    def test_10_end_to_end_cad_invariants_on_real_tri_biseri_building(self):
        sp = "saved_sessions/tri_biseri.json"
        if not os.path.exists(sp):
            self.skipTest("tri_biseri.json not present")
        with open(sp, encoding="utf-8") as fh:
            d = json.load(fh)
        cams = {c["id"]: CameraCapture(**c) for c in d["cameras"]}
        bs = [BuildingPrism(**b) for b in d["buildings"]]
        out = reconstruct_building_facades(bs[0], cams, scene=bs, depth_cache={}, fitter_version="v2")

        self.assertEqual(out.status, "reconstructed")
        self.assertIsNotNone(out.facade_fit_quality)
        self.assertGreater(len(out.facade_elements), 20)

        for f in out.facades:
            # Floor edges strictly ascending 0..1
            self.assertGreaterEqual(len(f.floor_edges_v), 2)
            self.assertAlmostEqual(f.floor_edges_v[0], 0.0, places=4)
            self.assertAlmostEqual(f.floor_edges_v[-1], 1.0, places=4)
            self.assertTrue(all(a < b for a, b in zip(f.floor_edges_v, f.floor_edges_v[1:])))
            for p in f.pieces:
                self.assertTrue(0.0 <= p.u0 < p.u1 <= 1.0)
                self.assertTrue(0.0 <= p.v0 < p.v1 <= 1.0)
                self.assertTrue(all(0 <= c <= 255 for c in p.color_rgb))

            # Upper-floor column alignment invariant: zero horizontal wobble
            ops = [e for e in out.facade_elements if e.facade_index == f.index and e.family in ("window", "projection") and e.v > 0.14]
            cols = []
            for e in sorted(ops, key=lambda x: x.u):
                if cols and abs(e.u - np.mean([x.u for x in cols[-1]])) * f.length < 0.35:
                    cols[-1].append(e)
                else:
                    cols.append([e])
            for col in cols:
                if len(col) >= 2:
                    self.assertLessEqual(float(np.std([x.u * f.length for x in col])), 0.02)
                    # A stack may change style between observed floors (or inherit that mix on unobserved rear faces).
                    if len({x.category for x in col})>1:
                        self.assertTrue(all(x.source_camera_ids for x in col if x.source=="fitted"))
                        self.assertTrue({x.category for x in col} <= {"Window","Balcony","Storefront"})
                        if (f.coverage or 0.0) >= 0.25:
                            self.assertTrue(any(x.source=="fitted" for x in col))

        for e in out.facade_elements:
            if e.mount == "facade":
                self.assertTrue(0.0 <= e.u <= 1.0 and 0.0 <= e.v <= 1.0)
                self.assertGreater(e.width, 0.0)
                self.assertGreater(e.height, 0.0)
                self.assertGreater(e.depth, 0.0)
                self.assertTrue(all(0 <= c <= 255 for c in e.color_rgb))


if __name__ == "__main__":
    unittest.main()
