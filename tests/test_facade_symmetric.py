import unittest
from types import SimpleNamespace

import numpy as np

from backend.facade_completion import complete_facades
from backend.facade_layouts import Wall
from backend.facade_symmetric import complete_core, fit_unclassified
from backend.models import FacadeInfo


class SymmetricTest(unittest.TestCase):
    def setUp(self):
        faces = [
            FacadeInfo(index=i, p0=[0, 0], p1=[20, 0], normal=n, length=20, coverage=0.65 if i < 2 else 0)
            for i, n in enumerate(([1, 0], [0, 1], [-1, 0]))
        ]
        self.building = SimpleNamespace(
            id="example", height=30, facades=faces, facade_elements=[], tags={"building": "yes"}
        )
        self.rgb = np.full((480, 360, 3), 185, np.uint8)
        for y in range(0, 480, 48):
            self.rgb[y : y + 4] = 235
            self.rgb[y + 10 : y + 36, 110:250] = 60
        self.mask = np.ones((480, 360))
        self.mask[340:] = 0

    def sample(self, name):
        return [(100, SimpleNamespace(id=name), self.rgb, self.mask)]

    def test_require_independent_views_and_preserve_solid_piers(self):
        stacks = {}
        fit_unclassified(self.building, 10, {0: self.sample("a"), 1: self.sample("a")}, stacks)
        self.assertFalse(stacks)
        fit_unclassified(self.building, 10, {0: self.sample("a"), 1: self.sample("b")}, stacks)
        self.assertEqual(set(stacks), {0, 1, 2})
        complete_facades(self.building, {}, {}, stacks=stacks)
        windows = [e for e in self.building.facade_elements if e.category == "Window"]
        self.assertTrue(windows)
        self.assertTrue(all(0.29 < e.u < 0.71 for e in windows))
        self.assertTrue(all(e.source == "inferred" for e in windows if e.facade_index == 2))
        self.assertTrue(any(e.source == "fitted" for e in windows))

    def test_horizontal_stripes_alone_do_not_generate_balconies(self):
        self.rgb[:] = self.rgb[:, :1]
        stacks = {}
        fit_unclassified(self.building, 10, {0: self.sample("a"), 1: self.sample("b")}, stacks)
        self.assertFalse(stacks)

    def test_persistent_divider_splits_balconies_and_mirrors_recess(self):
        self.rgb[:, 174:186] = 195
        stacks = {}
        fit_unclassified(self.building, 10, {0: self.sample("a"), 1: self.sample("b")}, stacks)
        for face in self.building.facades:
            left, center, right = sorted(face.relief_sections, key=lambda p: p.u0)
            self.assertAlmostEqual(left.offset_m - center.offset_m, 0.5)
            self.assertAlmostEqual(right.offset_m, left.offset_m)
            self.assertAlmostEqual(center.u0, 174 / 360, delta=0.01)
            for item in stacks[face.index][0]:
                half = item.width / (2 * face.length)
                self.assertTrue(item.u + half <= center.u0 + 1e-6 or item.u - half >= center.u1 - 1e-6)

    def test_isolated_bright_patch_does_not_split_balconies(self):
        self.rgb[:48, 174:186] = 245
        stacks = {}
        fit_unclassified(self.building, 10, {0: self.sample("a"), 1: self.sample("b")}, stacks)
        self.assertEqual(len(self.building.facades[0].relief_sections), 1)

    def test_only_borrow_glazing_when_center_hidden_and_flanks_match(self):
        source = Wall(self.building, self.building.facades[0], 10, self.sample("a")[0])
        target = Wall(self.building, self.building.facades[2], 10, self.sample("b")[0])
        source.opening(180, 90, 30, 45)
        flanks = [(10, 50), (88, 130), (238, 280), (318, 358)]
        donors = [(source, [(6, 46), (84, 126), (165, 195), (234, 276), (314, 354)])]
        complete_core(target, flanks, donors)
        self.assertFalse(target.details)
        target.mask[:, 160:210] = False
        complete_core(target, [(45, 80), *flanks[1:]], donors)
        self.assertFalse(target.details)
        complete_core(target, flanks, donors)
        self.assertAlmostEqual(target.details[0].u, 184 / 360)
        self.assertTrue(all(e.source == "inferred" for e in target.details))

    def test_slab_elevations_match_across_shifted_views(self):
        samples = {
            0: self.sample("a"),
            1: [(100, SimpleNamespace(id="b"), np.roll(self.rgb, 7, axis=0), self.mask)],
        }
        stacks = {}
        fit_unclassified(self.building, 10, samples, stacks)
        first, second = self.building.facades[:2]
        self.assertTrue(first.floor_edges_v)
        np.testing.assert_allclose(first.floor_edges_v, second.floor_edges_v)
        rows = [sorted(e.v for e in stacks[k][0] if e.category == "Window") for k in (0, 1)]
        np.testing.assert_allclose(*rows)
