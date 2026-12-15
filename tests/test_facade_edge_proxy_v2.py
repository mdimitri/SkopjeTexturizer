import unittest

import cv2
import numpy as np

from backend.facade_edge_proxy_v2 import (
    EdgeProxy, edge_energy, robust_summary, usable_cameras,
)


def _wall(windows, shape=(400, 600)):
    h, w = shape
    rgb = np.full((h, w, 3), (205, 198, 188), np.uint8)
    rng = np.random.default_rng(3)
    rgb = np.clip(rgb.astype(np.int16) + rng.integers(-3, 4, rgb.shape), 0, 255).astype(np.uint8)
    for x0, y0, x1, y1 in windows:
        rgb[y0:y1, x0:x1] = (70, 80, 95)
    return cv2.GaussianBlur(rgb, (0, 0), 0.8)


def _quad(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


class EdgeProxyTests(unittest.TestCase):
    def setUp(self):
        self.box = (200, 120, 300, 250)
        self.rgb = _wall([self.box])
        self.support = np.full(self.rgb.shape[:2], 50.0, np.float32)
        self.proxy = EdgeProxy(self.rgb, self.support)

    def test_maps_are_soft_and_oriented(self):
        ev, eh = edge_energy(self.rgb)
        for m in (ev, eh):
            self.assertGreaterEqual(float(m.min()), 0.0)
            self.assertLessEqual(float(m.max()), 1.0)
        # left side of the window: vertical channel strong, horizontal weak
        self.assertGreater(ev[180, 198:203].max(), 0.8)
        self.assertLess(eh[180, 198:203].max(), 0.3)
        self.assertGreater(eh[118:123, 250].max(), 0.8)
        self.assertLess(ev[118:123, 250].max(), 0.3)
        self.assertLess(float(ev[300:380, 50:150].mean()), 0.1)

    def test_aligned_outline_scores_high_shift_lowers_it(self):
        aligned = self.proxy.score_outline(_quad(*self.box))
        shifted = self.proxy.score_outline(_quad(*(np.array(self.box) + 15)))
        self.assertIsNotNone(aligned)
        self.assertGreater(aligned.combined, 0.75)
        self.assertGreater(aligned.vertical, 0.75)
        self.assertGreater(aligned.horizontal, 0.75)
        self.assertLess(shifted.combined, 0.35)
        small = self.proxy.score_outline(_quad(*(np.array(self.box) + 2)))
        self.assertGreater(small.combined, shifted.combined + 0.3)  # soft tolerance, not a cliff

    def test_unobserved_outline_is_skipped(self):
        support = self.support.copy()
        support[:, :250] = 0.0  # left half of the box not seen (e.g. foliage)
        proxy = EdgeProxy(self.rgb, support)
        self.assertIsNone(proxy.score_outline(_quad(190, 110, 210, 260)))
        part = proxy.score_outline(_quad(*self.box), min_seen=0.3)
        self.assertIsNotNone(part)
        self.assertLess(part.seen_fraction, 0.7)

    def test_missing_element_raises_missed_edge_ratio(self):
        rgb = _wall([self.box, (400, 120, 500, 250)])
        proxy = EdgeProxy(rgb, self.support)
        facade = _quad(20, 20, 580, 380)
        both = proxy.missed_edge(facade, [_quad(*self.box), _quad(400, 120, 500, 250)])
        one = proxy.missed_edge(facade, [_quad(*self.box)])
        shifted = proxy.missed_edge(facade, [_quad(*self.box), _quad(440, 160, 540, 290)])
        self.assertLess(both.ratio, 0.15)
        self.assertGreater(one.ratio, 0.4)
        self.assertGreater(shifted.ratio, both.ratio + 0.15)

    def test_robust_summary_ignores_outliers_and_nan(self):
        s = robust_summary([0.8, 0.82, 0.79, 0.81, 0.8, float("nan"), 0.0, 0.8, 0.83, 0.78, 0.81])
        self.assertAlmostEqual(s["median"], 0.8, delta=0.02)
        self.assertEqual(s["n"], 10)

    def test_usable_cameras_drops_missing_image(self):
        class Cam:
            id = "x"
            image_path = ""
        self.assertEqual(usable_cameras([Cam()]), [])
        self.assertEqual(usable_cameras({"x": Cam()}), {})


if __name__ == "__main__":
    unittest.main()
