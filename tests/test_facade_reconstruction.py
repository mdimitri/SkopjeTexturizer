import unittest

import numpy as np

from backend.facade_reconstructor import _View, _consensus, _evaluate, _fit_arrays, _paint, _sample, _wall_points
from backend.models import FacadeInfo


class FacadeReconstructionTest(unittest.TestCase):
    def setUp(self):
        self.shape = (96, 144)
        self.rgb = np.zeros((*self.shape, 3), dtype=np.uint8)
        self.rgb[:47] = [190, 166, 142]
        self.rgb[47:] = [138, 150, 164]
        self.rgb[14:35, 18:34] = [44, 60, 76]
        self.rgb[16:29, 66:100] = [221, 218, 210]
        self.rgb[63:96, 20:37] = [52, 49, 48]
        first = np.ones(self.shape, dtype=np.float32)
        first[9:42, :13] = 0
        second = np.ones(self.shape, dtype=np.float32)
        second[49:85, 100:] = 0
        self.samples = [(1, None, self.rgb, weight) for weight in (first, second, np.ones_like(first))]

    def test_selects_floor_break_and_details_from_independent_training_views(self):
        floors, _, _ = _fit_arrays(self.samples[:2], 2, 10.0, 6.0, [205, 200, 192])
        self.assertAlmostEqual(floors[0].bottom, 47, delta=3)
        self.assertGreaterEqual(sum(len(floor.details) for floor in floors), 3)
        rendered = _paint(floors, self.shape, (192, 288))
        self.assertTupleEqual(rendered.shape, (192, 288, 3))
        self.assertTrue(np.all(rendered[18, 116] == rendered[18, 206]))
        before, after, count = _evaluate(self.samples, 2, 10.0, 6.0, self.shape)
        self.assertGreater(count, 10000)
        self.assertLess(after, before * 0.4)

    def test_cannot_score_held_out_without_a_second_view(self):
        self.assertTrue(np.all(_evaluate(self.samples[:1], 2, 10.0, 6.0, self.shape) == 0))

    def test_masks_hide_non_building_rectangles(self):
        weights = np.ones(self.shape, dtype=np.float32)
        weights[:, 30:70] = 0
        rgb = np.full_like(self.rgb, 200)
        rgb[:, 30:70] = [10, 140, 40]
        floors, _, _ = _fit_arrays([(1, None, rgb, weights)], 2, 9.0, 6.0, [205, 200, 192])
        self.assertEqual(sum(len(floor.details) for floor in floors), 0)
        self.assertTrue(np.all(_paint(floors, self.shape, self.shape) == 200))

    def test_distance_and_visible_pixel_area_survive_color_consensus(self):
        facade = FacadeInfo(index=0, p0=[-4, 0], p1=[4, 0], length=8, normal=[0, 1])
        points = _wall_points(facade, 6, self.shape)
        params = dict(x=0, y=3, z=9, yaw=180, pitch=0, roll=0, fov=75, width=640, height=400)
        full = np.full((400, 640), 10, dtype=np.float32)
        partial = full.copy()
        partial[:, 320:] = 0
        near_rgb = np.full((400, 640, 3), 180, dtype=np.uint8)
        far_rgb = np.full_like(near_rgb, 70)
        near, near_weight = _sample(points, _View("near", params, near_rgb, full), 1.0)
        _, part_weight = _sample(points, _View("partial", params, near_rgb, partial), 1.0)
        far, far_weight = _sample(points, _View("far", dict(params, z=45), far_rgb, full), 1.0)

        self.assertGreater(float(near_weight.mean()), float(far_weight.mean()) * 20)
        self.assertGreater(float(near_weight[30, 120]), float(part_weight[30, 120]) * 1.2)
        mixed, _, _ = _consensus(np.stack([near, far, far]), np.stack([near_weight, far_weight, far_weight]))
        self.assertGreater(float(mixed.mean()), 170)


if __name__ == "__main__":
    unittest.main()
