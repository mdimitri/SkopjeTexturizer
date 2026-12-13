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
