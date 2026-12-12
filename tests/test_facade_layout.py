import unittest
from types import SimpleNamespace

import numpy as np

from backend.facade_completion import _hidden_center, complete_wall
from backend.facade_layout import Box, aligned_centers, align_details, align_observations, detect_levels
from backend.facade_reconstructor import _floor_bounds
from backend.facade_reference import _column_pitch
from backend.models import FacadeElementPlacement, FacadeInfo, FacadePiece


class LayoutTest(unittest.TestCase):
    def setUp(self):
        self.face = FacadeInfo(index=0, p0=[0, 0], p1=[9, 0], length=9, normal=[0, 1])

    def test_masked_repeat_overrides_bad_height_prior(self):
        rgb = np.full((120, 60, 3), 180, np.float32)
        rgb.reshape(6, 20, 60, 3)[:, 4:13, :] = 52
        weight = np.ones(rgb.shape[:2])
        weight[:, :20] = 0
        rgb[:, :20] = 0
        self.assertEqual(detect_levels(rgb, weight, 18, 5), 6)
        self.assertEqual(detect_levels(rgb, 1-weight, 18, 5), 5)
        weight[40:] = 0
        self.assertEqual(detect_levels(rgb, weight, 18, 5), 5)

    def test_rows_columns_and_offset_exceptions(self):
        boxes = [Box(x, y, 1.2, 1.5, "window", plane, floor)
                 for x, y, plane, floor in [(1, 2, 0, 0), (1.1, 5, 0, 1), (1.2, 8, 0, 2),
                                             (4, 5.12, -1, 1), (1.14, 11, -1, 3), (2, 5.55, 0, 1)]]
        result = aligned_centers(boxes)
        self.assertEqual([x for x, y in result[:3]], [1.1]*3)
        self.assertEqual(result[1][1], result[3][1])
        self.assertEqual(result[4:], [[1.14, 11], [2, 5.55]])

    def test_paint_stripe_cannot_create_half_storey(self):
        rgb = np.zeros((96, 48, 3))
        rgb[15:21] = 255
        bounds = _floor_bounds(rgb, np.ones((96, 48)), 8)
        self.assertGreaterEqual(min(np.diff(bounds)), 9)

    def test_repeat_pitch_requires_agreement_on_one_plane(self):
        stack = [SimpleNamespace(u=.2, v=y/24, category="Window", width=1.2, surface_offset_m=0)
                 for y in [4, 6.6, 9.2, 13]]
        self.assertAlmostEqual(_column_pitch(stack[0], stack, 12, 24, 3/24), 2.6/24)
        stack[1].surface_offset_m = -.5
        self.assertEqual(_column_pitch(stack[0], stack, 12, 24, 3/24), 3/24)

    def test_subpixel_geometry_and_plane_cut(self):
        floors = [SimpleNamespace(top=i*30, bottom=(i+1)*30, details=[
            SimpleNamespace(x=x, y=8, width=12, height=14)]) for i, x in enumerate([8, 9])]
        align_details(floors, (60, 90), 9, 6, [20])
        self.assertEqual([f.details[0].x for f in floors], [8, 9])
        align_details(floors, (60, 90), 9, 6)
        self.assertEqual([f.details[0].x for f in floors], [8.5, 8.5])

    def test_orthogonality_and_provenance(self):
        opening = FacadeElementPlacement(id="a", model_id="w", category="Window",
            source_observation_id="observation", surface_offset_m=-1.2,
            outline_uv=[[.2, .3], [.21, .5], [.39, .51], [.4, .31]])
        original = opening.model_copy(deep=True)
        manual = opening.model_copy(update={"source": "manual"})
        align_observations([opening, manual], self.face, 9)
        self.assertEqual(manual.outline_uv, original.outline_uv)
        self.assertEqual(opening.surface_offset_m, -1.2)
        self.assertEqual(opening.source_observation_id, "observation")
        for axis in zip(*opening.outline_uv):
            self.assertEqual(len(set(axis)), 2)

    def test_depth_subdivision_does_not_create_floors(self):
        self.face.floor_edges_v = [0, .35, .68, 1]
        self.face.pieces = [FacadePiece(u0=0, u1=1, v0=a, v1=b, color_rgb=[50]*3)
                            for a, b in [(0, .35), (.35, .49), (.49, .68), (.68, 1)]]
        _, counts = complete_wall(SimpleNamespace(height=9), self.face,
                                  np.zeros((90, 90), bool), None, [], [])
        self.assertEqual(counts.bays, 9)

    def test_occluded_center_uses_repeated_stack_and_local_row(self):
        elements = [SimpleNamespace(u=x, v=y, family="window", width=1.2, height=1.3)
                    for x, y in [(.2, .17), (.2, .83), (.53, .47), (.8, .47)]]
        result = _hidden_center(elements, self.face, [(0, .33), (.33, .67), (.67, 1)],
                                1, "window", .17, 1.2, 1.3, 9)
        self.assertEqual(result, (.2, .47))
