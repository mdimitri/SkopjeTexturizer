import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cv2
import numpy as np
from shapely.geometry import Polygon

from backend import segmentation
from backend.facade_reconstructor import _View, _sample, _source_disagreement, _wall_points
from backend.facade_registration import harmonize_samples
from backend.facade_relief import OFFSETS, fit_relief, fitted_outline
from backend.facade_visibility import scene_depth
from backend.geometry import build_facades
from backend.models import BuildingPrism, CameraCapture, FacadeInfo


class FacadeVisibilityReliefTest(unittest.TestCase):
    def test_foreground_building_masks_the_wall_behind_it(self):
        footprint = [[-0.8, 4], [0.8, 4], [0.8, 5], [-0.8, 5]]
        foreground = BuildingPrism(
            id="front", footprint_latlon=[], footprint_local=footprint,
            centroid_local=[0, 4.5], facades=build_facades(footprint), height=6,
        )
        camera = CameraCapture(id="c", filename="", image_path="", lat=0, lon=0)
        params = dict(x=0, y=3, z=10, yaw=180, pitch=0, roll=0, fov=75, width=640, height=400)
        depth = scene_depth(camera, params, [foreground])
        target = FacadeInfo(index=0, p0=[-4, 0], p1=[4, 0], length=8, normal=[0, 1])
        view = _View("c", params, np.full((400, 640, 3), 130, dtype=np.uint8),
                     np.full((400, 640), 10, dtype=np.float32), depth)
        _, weight = _sample(_wall_points(target, 6, (64, 96)), view, 1.0)
        self.assertEqual(float(weight[32, 48]), 0)
        self.assertGreater(float(weight[32, 4]), 0)

    def test_reconstructs_bay_relief_when_independent_views_agree(self):
        facade = FacadeInfo(index=0, p0=[0, 0], p1=[10, 0], length=10, normal=[0, 1])
        images = np.zeros((5, 3, 64, 96, 3), dtype=np.uint8)
        stripes = np.arange(96) % 12 < 6
        pattern = np.broadcast_to(np.where(stripes, 220, 40)[None, :, None], (64, 96, 3))
        for i in range(5):
            for j in range(3):
                images[i, j] = np.roll(pattern, j * 3 if OFFSETS[i] != 0.5 else 0, axis=1)
        weights = np.ones(images.shape[:-1], dtype=np.float32)
        views = [_View(str(i), {"x": x, "z": 10}, None, None) for i, x in enumerate((-5, 5, 15))]
        _, chosen = fit_relief(facade, views, images, weights)
        self.assertTrue(np.all(chosen == OFFSETS.index(0.5)))
        _, single = fit_relief(facade, views[:1], images[:, :1], weights[:, :1])
        self.assertFalse(any(single))

        facades = build_facades([[0, 0], [10, 0], [10, 5], [0, 5]])
        neutral = ([0, 100], [0])
        outline = fitted_outline(facades, [([0, 30, 70, 100], [0, 2, 0]), neutral, neutral, neutral])
        self.assertTrue(Polygon(outline).is_valid)
        self.assertIn([3, -0.5], outline)

    def test_small_translation_aligns_views_without_touching_missing_pixels(self):
        rng = np.random.default_rng(42)
        reference = cv2.GaussianBlur(rng.integers(30, 220, (72, 100, 3), dtype=np.uint8), (3, 3), 0)
        translated = cv2.warpAffine(reference, np.float32([[1, 0, 3], [0, 1, -2]]), (100, 72))
        colors = np.stack([reference, translated])
        weights = np.ones(colors.shape[:-1], dtype=np.float32)
        weights[1, :, :3] = 0
        weights[1, -2:, :] = 0
        fitted, support = harmonize_samples(colors, weights)
        interior = np.s_[10:-10, 10:-10]
        before = np.mean((colors[0][interior].astype(float) - colors[1][interior])**2)
        after = np.mean((fitted[0][interior] - fitted[1][interior])**2)
        self.assertLess(after, before * 0.15)
        self.assertTrue(np.any(support[1] == 0))

    def test_refitting_rejects_a_mask_saved_for_a_replaced_image(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            photo = folder / "test.jpg"
            photo.write_bytes(b"first capture")
            stat = photo.stat()
            label = "YOLO26 (test Cityscapes Semantic)"
            camera = CameraCapture(id="c", filename=photo.name, image_path=str(photo), lat=0, lon=0,
                                   segmented=True, segmentation_backend=label)
            metadata = {"key": {"image": str(photo.resolve()), "size": stat.st_size, "mtime_ns": stat.st_mtime_ns},
                        "backend": label}
            (folder / "c_mask.json").write_text(json.dumps(metadata), encoding="utf-8")
            cv2.imwrite(str(folder / "c_mask.png"), np.full((8, 8), 255, dtype=np.uint8))
            with patch.object(segmentation, "MASKS_DIR", folder):
                self.assertIsNotNone(segmentation.load_verified_mask(camera))
                photo.write_bytes(b"a different capture at the same path")
                self.assertIsNone(segmentation.load_verified_mask(camera))

    def test_source_disagreement_uses_only_pixels_observed_by_both_views(self):
        colors = np.array([[[[10, 20, 30], [0, 0, 0]]], [[[20, 30, 40], [255, 255, 255]]]])
        weights = np.array([[[1, 0]], [[1, 1]]])
        error, samples = _source_disagreement(colors, weights)
        self.assertEqual((error, samples), (300, 1))
