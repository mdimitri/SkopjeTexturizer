import unittest
from types import SimpleNamespace

import numpy as np

from backend.facade_layouts import extend_layouts, fit_layout
from backend.models import FacadeInfo


class ResidentialLayoutTests(unittest.TestCase):
    def setUp(self):
        self.face = FacadeInfo(index=0, p0=[0, 0], p1=[24, 0], normal=[0, 1], length=24, coverage=0.8)
        self.back = FacadeInfo(index=1, p0=[24, -10], p1=[0, -10], normal=[0, -1], length=24)
        self.building = SimpleNamespace(id="fixture", height=18, facades=[self.face, self.back])
        self.view = SimpleNamespace(id="test", params={"x": 12, "y": 2, "z": 20})
        self.stacks = {}

    def fit(self, image, levels=6, mask=None):
        sample = (1, self.view, image, np.ones(image.shape[:2]) if mask is None else mask)
        return fit_layout(self.building, self.face, levels, [sample], self.stacks)

    def test_brick_needs_both_paint_and_repeated_openings(self):
        image = np.full((360, 480, 3), [155, 75, 60], dtype=np.uint8)
        image[:, 165:315] = 220
        self.assertIsNone(self.fit(image))
        for y in range(10, 300, 60):
            image[y : y + 32, 385:415] = 70
        self.assertTrue(self.fit(image))
        self.assertEqual(self.face.pieces[1].color_rgb, [220] * 3)
        doors = [e for e in self.stacks[0][0] if e.category == "Door"]
        self.assertTrue(doors)
        self.assertTrue(all(abs(e.v * 18 - e.height / 2) < 1e-6 for e in doors))

    def test_slab_repeat_and_hidden_opposite(self):
        image = np.full((300, 480, 3), 210, dtype=np.uint8)
        for y in range(40, 290, 50):
            for x in (200, 310):
                image[y : y + 9, x : x + 60] = 50
        mask = np.ones(image.shape[:2])
        mask[:, :175] = 0
        layout = self.fit(image, mask=mask)
        self.assertTrue(layout)
        extend_layouts(self.building, [layout], self.stacks)
        self.assertTrue(self.stacks[1][0])
        self.assertTrue(all(e.source == "inferred" for e in self.stacks[1][0]))
        self.assertTrue(all(e.source == "inferred" for e in self.stacks[0][0] if e.u < 0.25))
        self.assertTrue(any(e.category == "Balcony" for e in self.stacks[0][0]))

    def test_plain_blue_tower_keeps_existing_stacks(self):
        self.building.height = 30
        cols = [
            SimpleNamespace(model_id="stack-Window", u=u, width=dx, source="fitted")
            for u, dx in [(0.25, 3), (0.42, 1.5), (0.58, 1.5), (0.75, 3)]
        ]
        self.stacks[0] = (cols, 4, 0)
        image = np.full((540, 480, 3), [150, 160, 170], dtype=np.uint8)
        self.assertIsNone(self.fit(image, 9))
        self.assertIs(self.stacks[0][0], cols)
        image[:120, :110:3] = 40
        layout = self.fit(image, 9)
        self.assertTrue(layout)
        left, center, right = self.face.relief_sections
        self.assertAlmostEqual(left.offset_m, 1.5)
        self.assertAlmostEqual(center.offset_m, 3.0)
        self.assertEqual(left.offset_m, right.offset_m)
        self.assertEqual(len([e for e in self.stacks[0][0] if e.category == "Balcony"]), 16)

        side = FacadeInfo(index=2, p0=[24, 0], p1=[24, -26], normal=[1, 0], length=26, coverage=0.17)
        opposite = FacadeInfo(index=3, p0=[0, -26], p1=[0, 0], normal=[-1, 0], length=26, coverage=0.25)
        self.back.p0, self.back.p1 = [24, -26], [0, -26]
        self.building.facades = [self.face, side, self.back, opposite]
        extend_layouts(self.building, [layout], self.stacks)
        self.assertNotIn(3, self.stacks)
        self.assertEqual(side.depth_donor_face, 0)
        self.assertEqual([s.offset_m for s in side.relief_sections], [1.5, 3, 1.5])
        opposite.coverage = 0.01
        extend_layouts(self.building, [layout], self.stacks)
        for a, b in zip(self.stacks[2][0], self.stacks[3][0]):
            self.assertAlmostEqual(a.u + b.u, 1)
            self.assertEqual(a.source, "inferred")
            self.assertEqual(a.surface_offset_m, b.surface_offset_m)
