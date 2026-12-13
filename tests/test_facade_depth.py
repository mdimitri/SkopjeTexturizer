import unittest

import numpy as np

from backend.facade_depth import plane_depth, triangulate
from backend.facade_towers import _join_corners
from backend.geometry import build_facades
from backend.models import FacadePiece


class DepthTest(unittest.TestCase):
    def test_signed_distances_are_subpixel_and_not_limited_to_one_metre(self):
        a, b = (.25, .05, 32), (.83, .06, 26)
        for z in (-3.82, 4.32):
            def project(cam):
                camera = np.array([cam[0]*360, (1-cam[1])*480])
                return (np.array([180, 240])-camera*z/cam[2])/(1-z/cam[2])
            match = np.array([[*project(a), *project(b)]])
            result = triangulate(match, a, b, (480, 360), 30)
            self.assertAlmostEqual(result[0, 2], z)
            self.assertAlmostEqual(result[0, 3], 0.)

    def test_no_parallax_or_wrong_floor(self):
        a = (.5, .08, 30)
        match = np.array([[110, 150, 112, 150]])
        self.assertFalse(len(triangulate(match, a, a, (480, 360), 30)))
        match[0, 3] += 30
        self.assertFalse(len(triangulate(match, a, (.9, .08, 30), (480, 360), 30)))

    def test_dominant_plane_needs_vertical_support(self):
        points = np.array([[.4, i/15, -2.63 if i < 10 else 3.5, 0] for i in range(15)])
        depth, count = plane_depth(points)
        self.assertEqual(count, 10)
        self.assertAlmostEqual(depth, -2.63)
        points[:, 1] = .5
        self.assertIsNone(plane_depth(points))

    def test_wings_meet_without_changing_original_footprint(self):
        faces = build_facades([[0, 0], [24, 0], [24, 30], [0, 30]])
        for f in faces:
            f.pieces = [FacadePiece(u0=0, u1=1, v0=0, v1=1, color_rgb=[100]*3)]
        faces[0].wing_offset_m = -2.7
        self.assertTrue(_join_corners(faces))
        self.assertEqual(faces[1].p0, [24, 0])
        self.assertAlmostEqual(faces[1].pieces[0].u0, .09)
        self.assertAlmostEqual(faces[3].pieces[0].u1, .91)

    def test_measure_bay_depths_recovers_extruded_and_recessed_bays(self):
        from types import SimpleNamespace
        from backend.facade_depth import _warp_to_plane, measure_bay_depths
        from backend.models import FacadeInfo

        face = FacadeInfo(index=0, p0=[0.0, 0.0], p1=[30.0, 0.0], normal=[0.0, 1.0], length=30.0)
        h, w = 240, 420
        rng = np.random.default_rng(7)
        base = np.full((h, w, 3), 180, np.uint8)
        for x in range(20, w - 20, 32):
            for y in range(40, h - 20, 38):
                base[y : y + 18, x : x + 16] = rng.integers(40, 80)
        base[:35] = 235
        base_mask = np.ones((h, w), bool)
        base_mask[:35] = False

        # Synthesize two cameras observing bay 0 at +2.5 m and bay 1 at -2.5 m,
        # with an exposure gain/offset difference on camera B.
        ys, xs = np.meshgrid(np.arange(h, dtype=np.float32), np.arange(w, dtype=np.float32), indexing="ij")
        cams = [
            SimpleNamespace(id="a", location=(6.0, 26.0), params=dict(x=6.0, y=2.5, z=26.0)),
            SimpleNamespace(id="b", location=(24.0, 26.0), params=dict(x=24.0, y=2.5, z=26.0)),
        ]
        samples = []
        for idx, view in enumerate(cams):
            cam_tuple = (view.params["x"] / 30.0, view.params["y"] / 24.0, view.params["z"])
            rgb = np.full((h, w, 3), 235, np.uint8)
            msk = np.zeros((h, w), bool)
            for (lo, hi), true_z in (((0, 210), 2.5), ((210, 420), -2.5)):
                # Inverse warp: sample plane true_z onto z=0 canvas by projecting -true_z inverse.
                scale = (cam_tuple[2] - true_z) / cam_tuple[2]
                cx, cy = cam_tuple[0] * w, (1.0 - cam_tuple[1]) * h
                mx = (cx + scale * (xs[:, lo:hi] - cx)).astype(np.float32)
                my = (cy + scale * (ys[:, lo:hi] - cy)).astype(np.float32)
                import cv2
                rgb[:, lo:hi] = cv2.remap(base, mx, my, cv2.INTER_LINEAR, borderValue=(235, 235, 235))
                msk[:, lo:hi] = cv2.remap(base_mask.astype(np.float32), mx, my, cv2.INTER_NEAREST) > 0.5
            if idx == 1:
                rgb = np.clip(rgb.astype(np.float32) * 0.8 + 18, 0, 255).astype(np.uint8)
            samples.append((10.0, view, rgb, msk))

        measured = measure_bay_depths(face, [(0, 210), (210, 420)], samples, 24.0)
        self.assertIn((0, 210), measured)
        self.assertIn((210, 420), measured)
        self.assertAlmostEqual(measured[(0, 210)][0], 2.5, delta=0.5)
        self.assertAlmostEqual(measured[(210, 420)][0], -2.5, delta=0.5)

