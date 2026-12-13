import unittest
from types import SimpleNamespace

import cv2
import numpy as np

from backend.calibration import _sky_above
from backend.facade_frontage import fuse, lines
from backend.facade_periodic import _projection_depth, fit_repetition, rhythm
from backend.models import FacadeInfo


class EvidenceTests(unittest.TestCase):
    def test_periodic_bay_depth_scales_and_caps(self):
        self.assertAlmostEqual(_projection_depth(5), 1.8)
        self.assertAlmostEqual(_projection_depth(9), 2.4)

    def test_partial_periodic_wall(self):
        image = np.full((480, 360, 3), 170, np.uint8)
        mask = np.ones(image.shape[:2], np.float32)
        for x in (38, 126, 233):
            for y in range(10, 420, 48):
                image[y : y + 26, x : x + 42] = 45
        mask[220:, 110:180] = 0
        face = FacadeInfo(index=1, p0=[0, 0], p1=[20, 0], normal=[0, 1], length=20)
        building = SimpleNamespace(height=30, id="generated")
        stacks = {}
        result = fit_repetition(building, face, 10, [(100, SimpleNamespace(id="a"), image, mask)], stacks)
        self.assertIsNotNone(result)
        openings = [e for e in stacks[1][0] if e.category == "Window"]
        self.assertGreaterEqual(len({e.u for e in openings}), 3)
        self.assertTrue(any(e.source == "inferred" for e in openings))
        self.assertEqual(len({round(e.v, 5) for e in openings}), 9)
        self.assertAlmostEqual(sum(p.u1 - p.u0 for p in face.pieces), 1)

    def test_mask_edges_and_harmonics_do_not_create_floors(self):
        image = np.full((600, 180), 200, np.float32)
        mask = np.ones_like(image, bool)
        mask[::3] = False
        self.assertIsNone(rhythm(image, mask, 12))
        image[::150] = 30
        image[1::150] = 30
        self.assertIsNone(rhythm(image, np.ones_like(mask), 12))

    def test_shifted_views_and_invalid_pixels(self):
        image = np.random.default_rng(42).integers(0, 255, (160, 360, 3), dtype=np.uint8)
        image = cv2.GaussianBlur(image, (3, 3), 0.65)
        valid = np.ones(image.shape[:2], np.float32)
        anchor = valid.copy()
        anchor[:, :90] = 0
        blank = np.zeros_like(image)
        a = image.copy()
        a[:, :90] = 0
        other = np.roll(image, 40, axis=1)
        fused, weight, ids = fuse([(1, "a", a, anchor), (1, "b", other, valid), (1, "c", blank, valid)])
        self.assertEqual(ids, ["a", "b"])
        self.assertTrue(np.all(weight[:, :90] > 0))
        self.assertLess(np.abs(fused.astype(float) - image).mean(), 1)

    def test_visible_opening_bands(self):
        rgb = np.full((180, 500, 3), 210, np.uint8)
        for x in range(15, 480, 72):
            rgb[68:90, x : x + 40] = 50
        _, top, height, _ = lines(rgb, np.ones(rgb.shape[:2], bool), 50)
        self.assertAlmostEqual(top, 68, delta=3)
        self.assertAlmostEqual(height, 22, delta=4)

    def test_foliage_is_not_sky(self):
        self.assertFalse(_sky_above(np.full((40, 40, 3), [72, 160, 50], np.uint8), 20, 22))
        self.assertTrue(_sky_above(np.full((40, 40, 3), [214, 184, 147], np.uint8), 20, 22))
