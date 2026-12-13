import unittest
from types import SimpleNamespace

import numpy as np

from backend.facade_end import (
    continue_finish,
    paired_rails,
    side_candidate,
    upper_finish,
)
from backend.facade_finishes import terrace_color
from backend.models import FacadePiece


class SideTest(unittest.TestCase):
    def test_partial_gable_with_lower_rear_and_occluded_base(self):
        x = np.arange(280)
        edge = np.interp(x, [0, 100, 154, 279], [110, 80, 130, 142])
        rows = np.arange(420)[:, None]
        mask = (rows >= edge) & (rows < 280)
        gray = np.where(rows >= edge, 120, 230).astype(np.float32)
        for col in [22, 109, 200, 248]:
            for row in range(165, 280, 38):
                gray[row : row + 18, col : col + 17] = 30
        w = SimpleNamespace(gray=gray, mask=mask, w=280, h=420)
        _, y, _, spans = side_candidate(w)
        self.assertAlmostEqual(y.argmin(), 100, delta=8)
        self.assertGreater(y[-1] - y[0], 26)
        self.assertGreaterEqual(len(spans), 3)
        w.mask = rows >= np.full(280, 142)
        self.assertIsNone(side_candidate(w))

    def test_colored_bands_must_repeat_in_visible_area(self):
        rgb = np.full((160, 40, 3), 145, np.float32)
        w = SimpleNamespace(rgb=rgb, mask=np.ones((160, 40), bool), pitch=40)
        rgb[10:16, 2:38] = [180, 150, 81]
        self.assertIsNone(terrace_color(w, 0, 40))
        rgb[50:56, 2:38] = [180, 150, 81]
        np.testing.assert_allclose(terrace_color(w, 0, 40), [180, 150, 81])
        w.mask[50:] = False
        self.assertIsNone(terrace_color(w, 0, 40))

    def test_side_carries_front_paint_break(self):
        blue = FacadePiece(u0=0, u1=1, v0=0, v1=1, color_rgb=[60, 90, 120], offset_m=0, coverage=0.3)
        face = SimpleNamespace(pieces=[blue])
        self.assertIsNone(upper_finish(face))
        base = [150, 155, 155]
        front = SimpleNamespace(
            pieces=[
                blue.model_copy(update={"v1": 0.68, "color_rgb": base}),
                blue.model_copy(update={"v0": 0.68}),
            ]
        )
        continue_finish(face, upper_finish(front))
        lower, upper = face.pieces
        self.assertEqual((lower.v1, upper.v0), (0.68, 0.68))
        self.assertEqual(lower.color_rgb, base)
        self.assertEqual(upper.color_rgb, blue.color_rgb)

    def test_balcony_pair_requires_visible_matching_bands(self):
        rgb = np.full((120, 100, 3), 140, np.float32)
        w = SimpleNamespace(rgb=rgb, mask=np.ones((120, 100), bool), h=120, w=100)
        args = (w, [(30, 18), (70, 18)], 43, 57, np.zeros(100), 40)
        rgb[50:60, 22:38] = [70, 105, 123]
        self.assertFalse(paired_rails(*args))
        rgb[50:60, 62:78] = [76, 109, 130]
        self.assertEqual(set(paired_rails(*args)), {30, 70})
        w.mask[:, 62:78] = False
        self.assertFalse(paired_rails(*args))
