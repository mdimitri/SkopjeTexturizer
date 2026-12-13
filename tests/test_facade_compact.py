import unittest
from types import SimpleNamespace

import numpy as np

from backend.facade_compact import fit_compact
from backend.models import FacadeInfo


class CompactTest(unittest.TestCase):
    def setUp(self):
        points = [(0, 0), (22, 0), (22, 22), (0, 22)]
        normals = [(0, -1), (1, 0), (0, 1), (-1, 0)]
        faces = [
            FacadeInfo(index=i, p0=p, p1=points[(i + 1) % 4], normal=normals[i], length=22)
            for i, p in enumerate(points)
        ]
        self.building = SimpleNamespace(facades=faces, id="compact", height=24)
        self.samples = {}
        for i, spans in enumerate(
            [[(100, 156), (220, 245), (310, 366)], [(8, 41), (78, 111), (153, 327), (369, 402)]]
        ):
            rgb = np.full((480, 480, 3), [200, 180, 123], np.uint8)
            for x1, x2 in spans:
                for y in range(12, 420, 60):
                    rgb[y : y + 29, x1:x2] = [60, 70, 80]
                    rgb[y + 7 : y + 11, x1:x2] = [205, 200, 190]
            self.samples[i] = [(1, SimpleNamespace(id=str(i)), rgb, np.ones((480, 480), bool))]

    def fit(self):
        stacks = {}
        fit_compact(self.building, 8, lambda f: self.samples.get(f.index, []), stacks)
        return stacks

    def test_adjacent_patterns_carry_around_unseen_faces(self):
        stacks = self.fit()
        self.assertEqual(len(stacks), 4)
        front, side, back, _ = self.building.facades
        self.assertEqual(sum(r.offset_m > 0 for r in front.relief_sections), 2)
        self.assertLess(side.relief_sections[0].offset_m, 0)
        self.assertEqual(back.depth_donor_face, 0)
        self.assertTrue(all(e.source == "inferred" for e in stacks[2][0]))
        self.assertEqual(sum(e.category == "Balcony" for e in stacks[1][0]), 14)

    def test_corner_rails_meet_inside_slab_edge(self):
        stacks = self.fit()
        for index, face in enumerate(self.building.facades):
            items = stacks[index][0]
            rail = next(e for e in items if e.category == "Balcony" and e.u < 0.5)
            slab = next(e for e in items if e.u < 0.1 and e.depth > 0.9)
            self.assertAlmostEqual(slab.depth, 0.96)
            self.assertAlmostEqual(rail.surface_offset_m + rail.depth, slab.depth - 0.02)
            extension = rail.width / 2 - rail.u * face.length
            self.assertAlmostEqual(extension, rail.surface_offset_m + (rail.depth if index % 2 else 0))

    def test_occluded_cross_face_is_insufficient(self):
        self.samples[1][0][3][:] = False
        self.assertFalse(self.fit())
        self.assertFalse(self.building.facades[0].pieces)

    def test_no_corner_stack(self):
        self.samples[1][0][2][:, :60] = [200, 180, 123]
        self.assertFalse(self.fit())
