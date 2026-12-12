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
