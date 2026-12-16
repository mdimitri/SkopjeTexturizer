import unittest
from types import SimpleNamespace

import numpy as np

from backend.facade_stacks import compatible_grid, detect_stacks, fit_stacks
from backend.models import FacadeInfo, FacadePiece


class StackTests(unittest.TestCase):
    def setUp(self):
        self.face = FacadeInfo(index=1, length=24, p0=[0, 0], p1=[24, 0], normal=[0, 1],
            pieces=[FacadePiece(u0=0, u1=1, v0=0, v1=1, offset_m=.5, color_rgb=[160]*3)])
        self.building = SimpleNamespace(id="tower", levels=10, height=30)
        self.rgb = np.full((300, 240, 3), 150, np.uint8)
        self.weight = np.ones((300, 240), np.float32)
        for x in (40, 145):
            for y in range(0, 300, 30):
                self.rgb[y:y+18, x:x+55] = 45
                self.rgb[y:y+18, x+20:x+34] = 85
                self.rgb[y+18:y+30, x:x+55] = 225

    def sample(self, camera, weight):
        return weight.sum(), SimpleNamespace(id=camera), self.rgb, weight

    def test_constant_and_mask_edges_are_not_architecture(self):
        self.weight[::3] = 0
        self.rgb.fill(100)
        self.assertIsNone(detect_stacks(self.rgb, self.weight, 24, 10))

    def test_isolated_stack_does_not_replace_general_fitter(self):
        self.rgb[:, 125:] = 150
        self.assertIsNone(detect_stacks(self.rgb, self.weight, 24, 10))

    def test_detects_centers_and_pitch_across_occlusion(self):
        self.weight[90:150] = 0
        result = detect_stacks(self.rgb, self.weight, 24, 10)
        columns, pitch, _ = result
        self.assertAlmostEqual(pitch, 30, delta=.5)
        np.testing.assert_allclose([(c.left+c.right)/2 for c in columns], [67.5, 172.5], atol=2)
        details, observed, hidden = fit_stacks(self.building, self.face,
            [self.sample("main", self.weight)], self.weight > 0)
        self.assertGreaterEqual(hidden, 2)
        self.assertGreater(observed, hidden)
        self.assertTrue(all(e.rectangular and e.surface_offset_m == .5 for e in details))
        self.assertEqual(len({e.id for e in details}), len(details))
        self.assertAlmostEqual(sum((p.u1-p.u0)*(p.v1-p.v0) for p in self.face.pieces), 1)
        self.assertTrue(any(e.category.startswith("Pane") for e in details))
        self.assertTrue(any(e.source == "inferred" for e in details))

    def test_secondary_sample_fills_missing_bay_with_provenance(self):
        self.weight[90:150] = 0
        other = np.ones_like(self.weight) * .5
        details, _, hidden = fit_stacks(self.building, self.face,
            [self.sample("main", self.weight), self.sample("other", other)], other > 0)
        self.assertEqual(hidden, 0)
        self.assertTrue(any(e.source_camera_ids == ["other"] and e.source == "fitted" for e in details))

    def test_conflicting_projection_is_rejected(self):
        baseline = detect_stacks(self.rgb, self.weight, 24, 10)
        shifted = detect_stacks(np.roll(self.rgb, 20, axis=1), self.weight, 24, 10)
        self.assertTrue(compatible_grid(baseline, baseline, 240))
        self.assertFalse(compatible_grid(baseline, shifted, 240))

    def test_visible_blank_is_not_filled(self):
        self.rgb[120:150, 40:95] = 150
        details, _, _ = fit_stacks(self.building, self.face,
            [self.sample("main", self.weight)], self.weight > 0)
        self.assertFalse(any(e.u < .5 and .51 < e.v < .59 for e in details))

    def test_phase_shifted_protruding_bays_and_symmetric_recess_infill(self):
        # Simulate two protruding terrace stacks with a 5px parallax phase offset plus a
        # split-level protruding central stairwell (12px phase offset), so single-phase voting fails.
        rgb = np.full((300, 240, 3), 155, np.uint8)
        weight = np.ones((300, 240), np.float32)
        for x, shift in ((36, 5), (150, 7)):
            for y in range(shift, 275, 30):
                rgb[y:y+16, x:x+54] = 45
                rgb[y+16:y+30, x:x+54] = 225
        for y in range(15, 275, 30):
            rgb[y:y+18, 108:132] = 40
            rgb[y+18:y+30, 108:132] = 215
        result = detect_stacks(rgb, weight, 28, 10)
        self.assertIsNotNone(result)
        cols, pitch, _ = result
        wide = sorted((c.left + c.right) / 2 for c in cols if (c.right - c.left) >= 1.45 * pitch)
        self.assertEqual(len(wide), 2)
        self.assertTrue(any(104 <= (c.left + c.right) / 2 <= 136 for c in cols))

    def test_distant_low_resolution_hazy_facade_recovers_stacks_without_flat_wall_false_positives(self):
        import cv2
        from backend.facade_layouts import enhance_detection_gray

        # Simulate a crisp tower facade rendered at very low distant resolution (48x60 px) with haze,
        # then upsampled back onto the 240x300 rectified wall grid.
        hi = np.full((300, 240, 3), 185, dtype=np.uint8)
        for x0, x1 in ((32, 92), (148, 208)):
            for y in range(10, 280, 30):
                hi[y:y+16, x0:x1] = 88
                hi[y+16:y+30, x0:x1] = 178
        low = cv2.resize(hi, (48, 60), interpolation=cv2.INTER_AREA)
        # Atmospheric haze compresses contrast and lifts shadows
        hazy = np.clip(low.astype(np.float32) * 0.58 + 62.0, 0, 255).astype(np.uint8)
        up = cv2.resize(hazy, (240, 300), interpolation=cv2.INTER_LINEAR)
        weight = np.ones((300, 240), dtype=np.float32)

        result = detect_stacks(up, weight, 28, 10)
        self.assertIsNotNone(result)
        cols, pitch, _ = result
        self.assertGreaterEqual(len(cols), 2)

        # Flat wall with small sensor noise must NOT be boosted into fake contrast.
        rng = np.random.default_rng(7)
        flat = np.clip(170.0 + rng.normal(0.0, 2.5, size=(120, 120)), 0, 255).astype(np.float32)
        enhanced = enhance_detection_gray(flat, np.ones((120, 120), dtype=bool))
        self.assertLess(float(np.max(np.abs(enhanced - flat))), 1e-3)
