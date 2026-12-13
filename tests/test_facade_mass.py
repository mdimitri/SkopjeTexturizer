import unittest
from types import SimpleNamespace

import numpy as np

from backend.facade_layouts import extend_layouts
from backend.facade_mass import fit_wings, roof_lines, skyline
from backend.facade_wings import floating_panels, mass_profile, terrace_returns
from backend.models import FacadeInfo


class WingTest(unittest.TestCase):
    def test_skyline_can_use_alternate_crop_without_double_counting_color(self):
        from unittest.mock import patch
        from backend import facade_reconstructor as fitter

        views = [SimpleNamespace(id=i, location=(0., 0.)) for i in ("wide", "close")]
        weights = np.ones((8, 8))
        with patch.object(fitter, "_wall_points"), patch.object(
            fitter, "_front_views", return_value=[(v, 1.) for v in views]
        ), patch.object(fitter, "_sample", return_value=(None, weights)):
            args = SimpleNamespace(index=0), views, 30, weights.shape
            self.assertEqual(len(fitter._wall_samples(*args)), 1)
            crops = fitter._wall_samples(*args, independent=False)
            self.assertEqual([v.id for _, v, _, _ in crops], ["close", "wide"])

    def test_return_balconies_follow_the_inward_walls_only(self):
        w = SimpleNamespace(w=600, face=SimpleNamespace(length=44))
        bays = [(0, 40, True, 40), (110, 160, True, 40), (440, 490, True, 40), (560, 600, True, 40)]
        depths = np.full(600, 4.0)
        depths[175:425] = -3.5
        self.assertEqual(terrace_returns(w, bays, depths), {110: (175, 1, 4.0), 440: (425, -1, 4.0)})
        self.assertEqual(terrace_returns(w, bays, depths * 0.4), {})

    def test_opposite_eaves_and_protected_rear(self):
        stacks = {}
        layout = fit_wings(self.b, self.f, 8, [(10, SimpleNamespace(id="view"), self.rgb, self.mask)], stacks)
        rear = FacadeInfo(index=0, p0=[36, -15], p1=[0, -15], normal=[0, -1], length=36, coverage=0.65)
        self.b.facades = [rear, self.f]
        self.b.facade_elements = []
        extend_layouts(self.b, [layout], stacks)
        self.assertFalse(rear.roof_spans)
        rear.coverage = 0
        extend_layouts(self.b, [layout], stacks)
        self.assertEqual(rear.depth_donor_face, self.f.index)
        self.assertTrue(all(e.source == "inferred" for e in stacks[0][0]))
        for front, back in zip(self.f.roof_spans, reversed(rear.roof_spans), strict=True):
            self.assertAlmostEqual(front.u0 + back.u1, 1)
            self.assertEqual(front.left_m, back.right_m)
            self.assertEqual(front.right_m, back.left_m)
            self.assertEqual(front.offset_m, back.offset_m)

    def test_paired_wings_require_matching_stacks_and_roof(self):
        w = SimpleNamespace(w=600, height=28, pitch=42, face=SimpleNamespace(length=44))
        roof = [(0, 170, 31, 29), (170, 433, 26, 26), (433, 600, 29, 31)]
        labels = np.zeros(600, int)
        labels[170:433] = 2
        labels[258:294] = 1
        half = [(4, 38, True, 40), (70, 84, False, 40), (105, 156, True, 40)]
        stacks = half + [(220, 239, False, 40)] + [(600 - b, 600 - a, k, p) for a, b, k, p in reversed(half)]
        _, fitted, d = mass_profile(w, roof, stacks, labels.copy())
        np.testing.assert_array_equal(d, d[::-1])
        self.assertAlmostEqual(d[0] - d[300], 7.9, delta=0.2)
        self.assertEqual(sum(k for _, _, k, _ in fitted), 6)
        for partial in (stacks[:-1], half):
            _, _, d = mass_profile(w, roof, partial, labels.copy())
            self.assertLess(np.ptp(d), 3.0)

    def test_floating_cladding_requires_windows_without_balconies(self):
        w = SimpleNamespace(w=600, pitch=42, face=SimpleNamespace(length=44))
        labels = np.zeros(600, int)
        labels[200:365] = 1
        stacks = [(225, 245, False, 40), (292, 318, False, 40)]
        roof = [(0, 198, 28, 28), (198, 360, 27, 28), (360, 600, 26, 26)]
        offset = floating_panels(w, labels.copy(), stacks, roof)
        self.assertTrue(np.all(offset[198:360] == 1))
        self.assertEqual(np.count_nonzero(offset), 162)
        self.assertFalse(floating_panels(w, labels, stacks + [(330, 360, True, 40)], roof).any())

    def setUp(self):
        self.b = SimpleNamespace(id="generated", height=24)
        self.f = FacadeInfo(index=1, p0=[0, 0], p1=[36, 0], normal=[0, 1], length=36)
        self.rgb = np.full((454, 504, 3), 235, np.uint8)
        self.mask = np.zeros((454, 504), bool)
        for x in range(504):
            y = round(80 + x * 0.22) if x < 160 else 147 if x < 340 else round(117 - (x - 340) * 0.2)
            self.mask[y:, x] = True
            self.rgb[y:, x] = 175
            self.rgb[y : y + 9, x] = 45
            if 160 <= x < 340:
                self.rgb[y + 9 : y + 110, x] = [54, 79, 115]
        for x in (20, 95, 355, 432):
            for y in range(142, 420, 42):
                self.rgb[y : y + 22, x : x + 52] = 50
                self.rgb[y + 22 : y + 33, x : x + 52] = [188, 151, 82]
        self.mask[320:] = False

    def test_skyline_needs_sky_and_step_evidence(self):
        self.assertIsNone(skyline(np.full(self.mask.shape, 100.0), self.mask))
        self.assertEqual(roof_lines(np.array([[0, 40], [504, 40]]), 504, 336), [])
        self.mask[:150] = False
        self.rgb[:150] = 220
        stacks = {}
        self.assertIsNone(
            fit_wings(self.b, self.f, 8, [(10, SimpleNamespace(id="flat"), self.rgb, self.mask)], stacks)
        )
        self.assertFalse(stacks)

    def test_opposing_slopes_solid_balconies_and_color(self):
        stacks = {}
        fit_wings(self.b, self.f, 8, [(10, SimpleNamespace(id="view"), self.rgb, self.mask)], stacks)
        spans = self.f.roof_spans
        self.assertAlmostEqual(sum(s.u1 - s.u0 for s in spans), 1.0)
        self.assertTrue(any(s.left_m > s.right_m for s in spans))
        self.assertTrue(any(s.left_m < s.right_m for s in spans))
        self.assertTrue(any(s.color_rgb[2] > s.color_rgb[0] + 30 for s in spans))
        self.assertTrue(all(s.canopy_m > s.offset_m for s in spans))
        details = stacks[1][0]
        rails = [e for e in details if e.category == "Balcony"]
        self.assertGreater(len(rails), 8)
        for item in details:
            section = next(s for s in spans if s.u0 <= item.u < s.u1)
            self.assertLess(
                item.v * self.b.height + item.height / 2, min(section.left_m, section.right_m) - 0.32
            )
        for rail in rails:
            self.assertGreater(rail.surface_offset_m, 0.9)
        self.assertTrue(any(e.source == "inferred" and e.category == "Window" for e in details))
        self.assertEqual(self.f, FacadeInfo.model_validate_json(self.f.model_dump_json()))

    def _render_stepped_view(self, face, height, levels, bays, verticals, cam, tree_ranges=()):
        import cv2
        from backend.facade_reconstructor import _View
        from backend.geometry import project_points

        W, H = cam["width"], cam["height"]
        img = np.broadcast_to(np.array([215, 232, 248], np.uint8), (H, W, 3)).copy()
        mask = np.zeros((H, W), np.uint8)
        zbuf = np.full((H, W), 1e9, np.float32)
        p0 = np.array([face.p0[0], 0.0, face.p0[1]])
        along = np.array([face.p1[0], 0.0, face.p1[1]]) - p0
        nrm = np.array([face.normal[0], 0.0, face.normal[1]])

        def quad(u0, u1, y0, y1, depth_m, col, is_bldg=True):
            pts = np.array([
                p0 + u0 * along + depth_m * nrm + [0, y0, 0],
                p0 + u1 * along + depth_m * nrm + [0, y0, 0],
                p0 + u1 * along + depth_m * nrm + [0, y1, 0],
                p0 + u0 * along + depth_m * nrm + [0, y1, 0],
            ])
            uv, d = project_points(pts, cam)
            if np.any(d <= 0.5):
                return
            poly = np.rint(uv).astype(np.int32)
            x0, y_lo = np.maximum(0, poly.min(0))
            x1, y_hi = np.minimum([W, H], poly.max(0) + 1)
            if x1 <= x0 or y_hi <= y_lo:
                return
            sub = np.zeros((y_hi - y_lo, x1 - x0), np.uint8)
            cv2.fillPoly(sub, [poly - [x0, y_lo]], 1)
            hit = (sub > 0) & (float(d.mean()) < zbuf[y_lo:y_hi, x0:x1])
            if not hit.any():
                return
            zbuf[y_lo:y_hi, x0:x1][hit] = float(d.mean())
            img[y_lo:y_hi, x0:x1][hit] = np.clip(col, 0, 255).astype(np.uint8)
            mask[y_lo:y_hi, x0:x1][hit] = 255 if is_bldg else 0

        for b in sorted(bays, key=lambda item: item["depth_m"]):
            col = np.array([218, 214, 206], np.float32) * b.get("shade", 1.0)
            quad(b["u0"], b["u1"], 0.0, b["roof_m"], b["depth_m"], col)
            quad(b["u0"], b["u1"], b["roof_m"] - 0.55, b["roof_m"], b["depth_m"] + 0.05, [50, 50, 52])
        pitch = height / levels
        for v in verticals:
            bay = next(b for b in bays if b["u0"] - 1e-4 <= (v["u0"] + v["u1"]) / 2 <= b["u1"] + 1e-4)
            shade, d_m = bay.get("shade", 1.0), bay["depth_m"]
            for fl in range(1, max(2, int((bay["roof_m"] - 0.6) / pitch))):
                yc = (fl + 0.5) * pitch
                if v["kind"] == "balcony":
                    quad(v["u0"], v["u1"], yc - 0.42 * pitch, yc + 0.38 * pitch, d_m + 0.04, np.array([38, 42, 46]) * shade)
                    quad(v["u0"], v["u1"], yc - 0.42 * pitch, yc - 0.08 * pitch, d_m + 0.55, np.array([205, 198, 188]) * shade)
                else:
                    quad(v["u0"], v["u1"], yc - 0.25 * pitch, yc + 0.25 * pitch, d_m + 0.04, np.array([48, 56, 62]) * shade)
        for tu0, tu1 in tree_ranges:
            quad(tu0, tu1, 0.0, height * 0.85, 5.0, [45, 92, 38], is_bldg=False)
        support = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 3)
        return _View(cam["id"], dict(cam), img, support, None, (cam["x"], cam["z"]), 100.0, "b1")

    def test_multiview_fusion_recovers_recessed_verticals_and_occluded_edges(self):
        import math
        from backend.facade_reconstructor import _extended_walls

        L, H, N = 52.0, 24.0, 8
        face = FacadeInfo(index=0, p0=[0.0, 0.0], p1=[L, 0.0], normal=[0.0, 1.0], length=L, coverage=0.8)
        bldg = SimpleNamespace(id="b1", height=H, facades=[face])
        bays = [
            dict(u0=0.00, u1=0.35, depth_m=2.0, roof_m=26.0, shade=1.0),
            dict(u0=0.35, u1=0.62, depth_m=-2.6, roof_m=23.2, shade=0.66),
            dict(u0=0.62, u1=1.00, depth_m=1.8, roof_m=25.8, shade=0.96),
        ]
        verts = [
            dict(u0=0.03, u1=0.12, kind="balcony"),
            dict(u0=0.16, u1=0.20, kind="window"),
            dict(u0=0.24, u1=0.33, kind="balcony"),
            dict(u0=0.38, u1=0.415, kind="window"),
            dict(u0=0.44, u1=0.475, kind="window"),
            dict(u0=0.50, u1=0.535, kind="window"),
            dict(u0=0.56, u1=0.595, kind="window"),
            dict(u0=0.66, u1=0.75, kind="balcony"),
            dict(u0=0.80, u1=0.84, kind="window"),
            dict(u0=0.88, u1=0.96, kind="balcony"),
        ]

        def cam(cid, x, z, tx, fov):
            yaw = math.degrees(math.atan2(tx - x, -z)) % 360
            pitch = math.degrees(math.atan2(12.0 - 2.5, math.hypot(tx - x, -z)))
            return dict(id=cid, x=x, y=2.5, z=z, yaw=yaw, pitch=pitch, roll=0.0, fov=fov, width=1024, height=576)

        views = [
            self._render_stepped_view(face, H, N, bays, verts, cam("main", 18.0, 32.0, 22.0, 68), [(0.78, 1.0)]),
            self._render_stepped_view(face, H, N, bays, verts, cam("right", 44.0, 27.0, 42.0, 68), [(0.0, 0.36)]),
            self._render_stepped_view(face, H, N, bays, verts, cam("mid", 28.0, 34.0, 26.0, 74), [(0.82, 1.0)]),
        ]
        stacks = {}
        self.assertIsNotNone(fit_wings(bldg, face, N, _extended_walls(face, views, H), stacks))
        openings = [e for e in stacks[0][0] if e.category in ("Window", "Balcony")]
        cols = []
        for e in sorted(openings, key=lambda item: item.u):
            if not cols or abs(e.u - cols[-1]) > 0.015:
                cols.append(e.u)
        # All 4 shadowed recessed windows and the right-edge verticals from the secondary camera are recovered.
        for expected in (0.40, 0.46, 0.52, 0.58, 0.82, 0.92):
            self.assertTrue(any(abs(u - expected) < 0.03 for u in cols), f"Missing vertical near u={expected}: {cols}")
        # Central bay is geometrically recessed while flanking bays protrude without any blue-paint cue.
        center = next(s for s in face.roof_spans if s.u0 <= 0.48 < s.u1)
        left = next(s for s in face.roof_spans if s.u0 <= 0.18 < s.u1)
        right = next(s for s in face.roof_spans if s.u0 <= 0.82 < s.u1)
        self.assertLess(center.offset_m, -1.5)
        self.assertGreater(left.offset_m, 1.0)
        self.assertGreater(right.offset_m, 1.0)

    def test_occluded_columns_complete_from_bay_rhythm_without_filling_blank_wall(self):
        from backend.facade_mass import _complete_occluded_stacks

        mask = np.ones((300, 300), bool)
        mask[:, 150:210] = False  # Genuinely obstructed stretch
        w = SimpleNamespace(h=300, w=300, mask=mask)
        y = np.full(300, 40.0)
        roof = [(0, 300, 24.0, 24.0)]
        observed = [(30, 50, False, 40.0), (90, 110, False, 40.0)]
        completed = _complete_occluded_stacks(w, observed, roof, y)
        # Fills the unobservable slot around x=160, but NOT the clearly observed blank wall at x=220..280.
        self.assertTrue(any(145 <= (a + b) / 2 <= 185 for a, b, _, _ in completed))
        self.assertFalse(any((a + b) / 2 >= 215 for a, b, _, _ in completed))

    def test_paired_wings_collects_center_verticals_from_right_half_too(self):
        from backend.facade_wings import paired_wings

        w = SimpleNamespace(w=600, height=28, pitch=42, face=SimpleNamespace(length=44))
        roof = [(0, 170, 31, 29), (170, 430, 26, 26), (430, 600, 29, 31)]
        labels = np.zeros(600, int)
        half = [(4, 38, True, 40), (70, 84, False, 40), (105, 156, True, 40)]
        # Central verticals detected ONLY on the right half of the recessed core (x=330..395).
        right_center = [(330, 350, False, 40), (375, 395, False, 40)]
        stacks = half + right_center + [(600 - b, 600 - a, k, p) for a, b, k, p in reversed(half)]
        _, fitted, edge = paired_wings(w, roof, stacks, labels)
        center_centers = sorted((a + b) / 2 for a, b, _, _ in fitted if edge < a and b < 600 - edge)
        # Both right-half verticals survive AND mirror symmetrically onto the left half (215, 260, 340, 385).
        self.assertEqual(len(center_centers), 4)
        for expected in (215, 260, 340, 385):
            self.assertTrue(any(abs(c - expected) < 12 for c in center_centers), center_centers)

    def test_symmetric_twin_wings_keep_symmetry_and_deep_recess_under_pose_drift(self):
        import math
        from backend.facade_reconstructor import _extended_walls

        L, H, N = 46.0, 26.0, 8
        face = FacadeInfo(index=0, p0=[0.0, 0.0], p1=[L, 0.0], normal=[0.0, 1.0], length=L, coverage=0.8)
        bldg = SimpleNamespace(id="b_sym", height=H, facades=[face])
        bays = [
            dict(u0=0.00, u1=0.32, depth_m=3.8, roof_m=28.5, shade=1.0),
            dict(u0=0.32, u1=0.68, depth_m=-3.4, roof_m=24.8, shade=0.62),
            dict(u0=0.68, u1=1.00, depth_m=3.8, roof_m=28.5, shade=0.96),
        ]
        verts = [
            dict(u0=0.02, u1=0.11, kind="balcony"),
            dict(u0=0.14, u1=0.18, kind="window"),
            dict(u0=0.21, u1=0.30, kind="balcony"),
            dict(u0=0.36, u1=0.40, kind="window"),
            dict(u0=0.43, u1=0.47, kind="window"),
            dict(u0=0.53, u1=0.57, kind="window"),
            dict(u0=0.60, u1=0.64, kind="window"),
            dict(u0=0.70, u1=0.79, kind="balcony"),
            dict(u0=0.82, u1=0.86, kind="window"),
            dict(u0=0.89, u1=0.98, kind="balcony"),
        ]

        def cam(cid, x, z, tx, fov):
            yaw = math.degrees(math.atan2(tx - x, -z)) % 360
            pitch = math.degrees(math.atan2(12.0 - 2.5, math.hypot(tx - x, -z)))
            return dict(id=cid, x=x, y=2.5, z=z, yaw=yaw, pitch=pitch, roll=0.0, fov=fov, width=1024, height=576)

        v1 = self._render_stepped_view(face, H, N, bays, verts, cam("v1", 16.0, 32.0, 23.0, 72), [(0.34, 0.49)])
        v2 = self._render_stepped_view(face, H, N, bays, verts, cam("v2", 34.0, 30.0, 23.0, 72), [(0.34, 0.48)])
        # Inject realistic Street View calibration jitter on v2.
        v2.params["x"] += 0.9
        v2.params["yaw"] -= 1.1

        stacks = {}
        self.assertIsNotNone(fit_wings(bldg, face, N, _extended_walls(face, [v1, v2], H), stacks))
        left_d = next(s.offset_m for s in face.roof_spans if s.u0 <= 0.16 < s.u1)
        ctr_d = next(s.offset_m for s in face.roof_spans if s.u0 <= 0.50 < s.u1)
        right_d = next(s.offset_m for s in face.roof_spans if s.u0 <= 0.84 < s.u1)
        # Left and right wings remain strictly symmetric and the central core stays deeply recessed.
        self.assertAlmostEqual(left_d, right_d, delta=0.05)
        self.assertLess(ctr_d, -2.0)
        self.assertGreater(left_d - ctr_d, 5.0)
        # Both left and right halves of the occluded center have verticals.
        ctr_us = [e.u for e in stacks[0][0] if e.category == "Window" and 0.34 < e.u < 0.66]
        self.assertTrue(any(u < 0.48 for u in ctr_us))
        self.assertTrue(any(u > 0.52 for u in ctr_us))

    def test_asymmetric_recessed_right_wing_gets_full_recess_depth(self):
        view = SimpleNamespace(params=dict(x=18.0, y=2.5, z=28.0))
        face = FacadeInfo(index=0, p0=[0.0, 0.0], p1=[40.0, 0.0], normal=[0.0, 1.0], length=40.0)
        w = SimpleNamespace(w=560, height=24.0, pitch=42.0, face=face, view=view)
        # Left/center bays at nominal 24.5 m; right bay drops 1.8 m after roof_lines 0.55 damping.
        roof = [(0, 220, 24.8, 24.8), (220, 380, 24.5, 24.5), (380, 560, 22.7, 22.7)]
        labels = np.zeros(560, int)
        stacks = [(20, 60, True, 40), (140, 180, True, 40), (260, 300, False, 40), (430, 460, False, 40)]
        _, _, d = mass_profile(w, roof, stacks, labels)
        self.assertLess(float(d[450]), -2.5)
        self.assertGreater(float(d[100] - d[450]), 2.5)

    def test_twin_wing_step_respects_building_footprint_depth_and_roof_order(self):
        fp = [[0.0, 0.0], [45.0, 0.0], [45.0, -20.0], [0.0, -20.0]]
        bldg = SimpleNamespace(id="thin_twin", height=34.0, footprint_local=fp)
        face = FacadeInfo(index=0, p0=[0.0, 0.0], p1=[45.0, 0.0], normal=[0.0, 1.0], length=45.0)
        w = SimpleNamespace(w=600, height=34.0, pitch=42.0, face=face, building=bldg)
        roof = [(0, 180, 33.0, 30.5), (180, 420, 28.9, 28.9), (420, 600, 30.5, 33.0)]
        labels = np.zeros(600, int)
        labels[180:420] = 2
        half = [(4, 38, True, 40), (70, 84, False, 40), (105, 156, True, 40)]
        stacks = half + [(220, 239, False, 40)] + [(600 - b, 600 - a, k, p) for a, b, k, p in reversed(half)]
        _, _, d = mass_profile(w, roof, stacks, labels)
        step = float(d[0] - d[300])
        self.assertGreater(step, 3.8)
        self.assertLessEqual(step, 8.0)
        self.assertGreaterEqual(20 - .9*step, .6*20)

    def test_partial_reprojection_does_not_replace_a_distinct_column(self):
        from backend.facade_mass import _retain_columns
        first = [(30, 50, True, 40), (90, 110, False, 40)]
        second = [(32, 52, True, 40), (144, 164, False, 40)]
        self.assertEqual(_retain_columns(second, first), [second[0], first[1], second[1]])

    def test_visible_gap_requires_local_contrast(self):
        from backend.facade_mass import _bridge_visible_gaps
        columns = [(x-7, x+7, False, 42) for x in (20, 50, 110)]
        mask = np.ones((140, 130), bool)
        energy = np.zeros(130)
        self.assertEqual(_bridge_visible_gaps(columns, energy, mask), columns)
        energy[70:90] = 9
        self.assertEqual(len(_bridge_visible_gaps(columns, energy, mask)), 4)

    def test_long_wall_does_not_merge_close_verticals(self):
        from backend.facade_wings import _symmetrize_stacks
        stacks = [(120, 134, False, 40), (151, 165, False, 40)]
        self.assertEqual(len(_symmetrize_stacks(stacks, 1300, 320)), 4)

    def test_return_straddling_step_uses_nearest_terrace(self):
        w = SimpleNamespace(w=560, face=SimpleNamespace(length=40))
        depths = np.full(560, 4.)
        depths[210:] = -2.
        stacks = [(114, 156, True, 40), (161, 222, True, 40)]
        self.assertEqual(terrace_returns(w, stacks, depths), {161: (222, 1, 4.)})

    def test_recessed_roof_requires_steps_and_mirrors_left(self):
        from backend.facade_mass import recessed_eaves
        roof = [(0, 100, 25., 24.), (100, 300, 22., 22.), (300, 400, 24., 25.)]
        depths = np.full(400, 3.3)
        depths[100:300] = -2.7
        returns = {50: (100, 1, 3.3), 310: (300, -1, 3.3)}
        y = np.full(400, 120)
        def run():
            mask = np.arange(460)[:, None] >= y
            w = SimpleNamespace(w=400, h=460, mask=mask, gray=np.where(mask, 60., 210.))
            return recessed_eaves(w, roof, depths, returns)
        self.assertEqual(run(), (roof, {}))
        self.assertAlmostEqual(depths[200], -2.7)
        y[130:165] = 110
        y[165:200] = 100
        sections, cap = run()
        self.assertGreater(len(sections), 3)
        self.assertAlmostEqual(depths[0]-depths[200], 4.2)
        for a,b,left,right in sections[1:-1]:
            self.assertIn((400-b,400-a,right,left),sections)
            self.assertEqual(cap[a],cap[400-b])

    def test_recessed_side_panels_meet_front_and_back(self):
        from backend.facade_end import join_stepped_ends
        from backend.models import FacadePiece
        points = [[0,0],[30,0],[30,18],[0,18]]
        faces = []
        for i, normal in enumerate([[0,-1],[1,0],[0,1],[-1,0]]):
            f = FacadeInfo(index=i, p0=points[i], p1=points[(i+1)%4],
                           normal=normal, length=18 if i%2 else 30)
            f.pieces = [FacadePiece(u0=0,u1=1,v0=0,v1=1,color_rgb=[80]*3,offset_m=0 if i%2 else -4)]
            if not i%2:
                f.roof_spans = [SimpleNamespace(u0=0,u1=1,offset_m=-4)]
            faces.append(f)
        block = SimpleNamespace(facades=faces,facade_elements=[])
        join_stepped_ends(block)
        for f in faces[1::2]:
            self.assertTrue(f.joined_corners)
            self.assertAlmostEqual(f.pieces[0].u0*18,4)
            self.assertAlmostEqual(f.pieces[0].u1*18,14)
        self.assertEqual(len(block.fitted_footprint_local),4)

    def test_symmetric_wings_correct_only_an_unsupported_bevel(self):
        from backend.geometry import build_facades, fitted_faces
        from backend.models import BuildingPrism, FacadePiece, RoofSpan
        from backend.facade_end import reconcile_wing_corner
        points = [[0,0], [40,0], [44,4], [44,20], [0,20]]
        faces = build_facades(points)
        building = BuildingPrism(id="block", footprint_local=points, footprint_latlon=[],
                                  centroid_local=[22,10], facades=faces)
        faces[0].coverage = .6
        faces[0].source_camera_ids = ["camera"]
        faces[3].depth_donor_face = 0
        for face in (faces[0], faces[3]):
            for i, d in enumerate([1, 0, -4, -4, 0, 1]):
                bounds = dict(u0=i/6, u1=(i+1)/6, offset_m=d, color_rgb=[150]*3)
                face.pieces.append(FacadePiece(**bounds, v0=0, v1=1))
                face.roof_spans.append(RoofSpan(**bounds, left_m=25, right_m=25,
                                                canopy_m=d+.6, source_camera_id="camera"))
        faces[1].coverage = .5
        reconcile_wing_corner(building)
        self.assertFalse(building.fitted_axes)
        faces[1].coverage = .04
        reconcile_wing_corner(building)
        self.assertEqual([f.length for f in fitted_faces(building)], [40,22,40,22])
        self.assertEqual(building.footprint_local, points)
        self.assertEqual(max(x for x,y in building.fitted_footprint_local), 40)
