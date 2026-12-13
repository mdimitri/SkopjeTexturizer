import unittest

from backend.facade_neighbors import complete_neighbors
from backend.models import BuildingPrism, FacadeInfo, FacadeElementPlacement, RoofSpan


def block(name, x, floors):
    points = [[0, 0], [30, 0], [30, 12], [0, 12]]
    faces = [FacadeInfo(index=i, p0=points[i], p1=points[(i+1)%4],
                        length=12 if i%2 else 30, normal=normal)
             for i, normal in enumerate([[0,-1],[1,0],[0,1],[-1,0]])]
    return BuildingPrism(id=name, centroid_local=[x,0], footprint_local=points,
                         footprint_latlon=[], height=3*floors, levels=floors,
                         facades=faces, tags={"building": "apartments"})


class NeighborTest(unittest.TestCase):
    def setUp(self):
        self.a = block("source", 0, 8)
        self.b = block("target", 80, 4)
        self.a.facades[0].coverage = .6
        self.a.facades[0].roof_spans = [RoofSpan(
            u0=0, u1=1, left_m=24, right_m=26, offset_m=1, canopy_m=1,
            color_rgb=[140,140,130], source_camera_id="cam")]
        self.a.facade_elements = [FacadeElementPlacement(
            id=str(i), model_id="window", category="Window", family="window",
            v=(i+.5)/8, u=.25) for i in range(8)]

    def test_shorter_block_and_roof(self):
        c = block("far", 170, 4)
        blocks = [self.a,self.b,c]
        self.assertEqual(complete_neighbors(blocks, {"target","far"}), [self.b])
        self.assertEqual(len(self.b.facade_elements), 8)
        self.assertEqual({e.v for e in self.b.facade_elements}, {.125,.375,.625,.875})
        self.assertTrue(all(e.source == "inferred" and not e.source_camera_ids
                            for e in self.b.facade_elements))
        self.assertEqual(self.b.facades[0].roof_spans[0].right_m, 13)
        self.assertEqual(self.b.facades[2].roof_spans[0].left_m, 13)
        self.assertEqual(self.b.facades[2].depth_donor_face, 0)
        self.assertFalse(complete_neighbors(blocks, {"target","far"}))

    def test_protect_observations_and_manual_edits(self):
        self.b.facades[2].coverage = .7
        manual = self.a.facade_elements[0].model_copy(update=dict(source="manual", v=.125))
        self.b.facade_elements = [manual]
        complete_neighbors([self.a,self.b], {"target"})
        self.assertEqual(len(self.b.facade_elements), 4)
        self.assertEqual(self.b.facade_elements[0], manual)
        self.assertFalse(self.b.facades[0].roof_spans)

    def test_different_use(self):
        self.b.tags["building"] = "industrial"
        self.assertFalse(complete_neighbors([self.a,self.b], {"target"}))

    def test_partially_obstructed_face_borrows_unobserved_pieces_only(self):
        from backend.models import FacadePiece

        # Target face 0 has 22% coverage (one observed strip at u=[0, 0.5], unobstructed elsewhere)
        # and no fitted openings yet; neighbor should fill u=0.75 without touching u=0.25.
        self.a.facade_elements.extend(
            FacadeElementPlacement(
                id=f"r-{i}", model_id="window", category="Window", family="window",
                v=(i + 0.5) / 8, u=0.75,
            )
            for i in range(8)
        )
        self.b.facades[0].coverage = 0.22
        self.b.facades[0].pieces = [
            FacadePiece(u0=0.0, u1=0.5, v0=0.0, v1=1.0, color_rgb=[180, 180, 180], coverage=0.44),
            FacadePiece(u0=0.5, u1=1.0, v0=0.0, v1=1.0, color_rgb=[180, 180, 180], coverage=0.0),
        ]
        self.b.facades[2].coverage = 0.7
        self.assertEqual(complete_neighbors([self.a, self.b], {"target"}), [self.b])
        us = {round(e.u, 2) for e in self.b.facade_elements if e.facade_index == 0}
        self.assertEqual(us, {0.75})

