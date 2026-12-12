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
