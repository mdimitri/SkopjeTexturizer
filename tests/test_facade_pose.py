import unittest

import cv2
import numpy as np

from backend.facade_pose import FacadeTie, _WallPhoto, _flow_matches, _residual, optimize_facade_ties
from backend.facade_reconstructor import _View, _sample, _wall_points
from backend.facade_visibility import scene_depth
from backend.geometry import build_facades, project_points
from backend.models import BuildingPrism, CameraCapture, FacadeInfo


class FacadePoseTest(unittest.TestCase):
    def test_rectified_flow_matches_only_coherent_features(self):
        rng = np.random.default_rng(42)
        first = cv2.GaussianBlur(rng.integers(10, 245, (120, 144), dtype=np.uint8), (3, 3), 0)
        moved = cv2.warpAffine(first, np.float32([[1, 0, 3], [0, 1, -2]]), (144, 120))
        unrelated = rng.integers(10, 245, first.shape, dtype=np.uint8)
        valid = np.ones(first.shape, dtype=bool)
        params = dict(x=0.0, y=2.5, z=20.0, yaw=180.0, pitch=0.0, roll=0.0, fov=71.0, width=1000, height=800)
        facade = FacadeInfo(index=0, p0=[-4, 0], p1=[4, 0], length=8, normal=[0, 1])
        a = _WallPhoto(first, valid, params, 6)
        points = _flow_matches(a, _WallPhoto(moved, valid, params, 6), facade)
        self.assertIsNotNone(points)
        self.assertGreater(len(points[0]), 30)
        self.assertIsNone(_flow_matches(a, _WallPhoto(unrelated, valid, params, 6), facade))

    def test_feature_pass_reduces_held_out_error_and_keeps_corrections_bounded(self):
        x, y = np.meshgrid(np.linspace(-4, 4, 10), np.linspace(0.7, 5.2, 6))
        wall = np.stack((x.ravel(), y.ravel(), np.zeros(x.size)), axis=-1)
        params = dict(x=0.0, y=2.5, z=20.0, yaw=180.0, pitch=0.0, roll=0.0, fov=71.0, width=1000, height=800)
        truthful = {"a": dict(params, x=-3.0, yaw=171.0), "z": params}
        measured = {"a": dict(truthful["a"], x=-2.3, yaw=175.0, pitch=2.8), "z": params}
        tie = FacadeTie(
            "a", "z", project_points(wall, truthful["a"])[0], project_points(wall, truthful["z"])[0],
            np.zeros(3), np.array([0, 0, 1]),
        )
        updates, quality = optimize_facade_ties(measured, [tie])
        self.assertIn("a", updates)
        self.assertNotIn("z", updates)
        self.assertLess(quality["after_px"], quality["before_px"] * 0.3)
        self.assertLessEqual(abs(updates["a"]["x"] - measured["a"]["x"]), 3)
        self.assertLess(np.abs(_residual(tie, dict(measured, **updates))).mean(), 3)
        refused, rejected = optimize_facade_ties(measured, [tie], preserve_silhouette=lambda *_: False)
        self.assertEqual(refused, {})
        self.assertEqual(rejected["before_px"], rejected["after_px"])

    def test_distance_and_surface_ownership_hold_even_with_a_full_semantic_mask(self):
        def building(name, z):
            footprint = [[-4, z - 1], [4, z - 1], [4, z], [-4, z]]
            return BuildingPrism(id=name, footprint_latlon=[], footprint_local=footprint,
                                 centroid_local=[0, z - 0.5], facades=build_facades(footprint), height=6)

        front, back = building("front", 5), building("back", 0)
        target = FacadeInfo(index=2, p0=back.facades[2].p0, p1=back.facades[2].p1, length=8, normal=[0, 1])
        params = dict(x=0, y=3, z=12, yaw=180, pitch=0, roll=0, fov=75, width=640, height=400)
        cam = CameraCapture(id="c", filename="", image_path="", lat=0, lon=0)
        rgb = np.full((400, 640, 3), 140, dtype=np.uint8)
        support = np.full(rgb.shape[:2], 10, dtype=np.float32)
        points = _wall_points(target, 6, (64, 96))
        blocked = scene_depth(cam, params, [back, front], ownership=True)
        clear = scene_depth(cam, params, [back], ownership=True)
        _, excluded = _sample(points, _View("c", params, rgb, support, blocked, building_id="back"),
                              1.0, facade_index=2)
        _, observed = _sample(points, _View("c", params, rgb, support, clear, building_id="back"),
                              1.0, facade_index=2)
        _, too_far = _sample(points, _View("c", params, rgb, support, clear, max_distance=10, building_id="back"),
                             1.0, facade_index=2)
        self.assertFalse(excluded.any())
        self.assertTrue(observed.any())
        self.assertFalse(too_far.any())
