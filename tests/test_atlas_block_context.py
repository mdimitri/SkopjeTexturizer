import math
import unittest

from backend.facade_atlas import block_context as blocks


class SlabTest(unittest.TestCase):
    def setUp(self):
        self.ring = [[0,0],[60,0],[60,20],[0,20]]
        self.b = blocks.outline((self.ring,"apartments",17.5,"levels"))

    def test_require_shape_and_floor_count(self):
        self.assertEqual(self.b["levels"],5)
        for tag in ("assumed","OSM"):
            self.assertIsNone(blocks.outline((self.ring,"apartments",17.5,tag)))
        self.assertIsNone(blocks.outline(([[0,0],[24,0],[24,20],[0,20]],"apartments",17.5,"levels")))

    def test_repeat_and_occlusion(self):
        def shot(x,pixels=50000,face=0):
            return dict(ring=self.ring,face=face,pitch=3,pixels=pixels,correlation=.3,
                        strips=[{}]*60,incidence=.8,camera=dict(x=x,z=-20))
        obs = blocks.independent(self.b,[shot(0),shot(.2),shot(8),shot(18,900),shot(22,face=1)])
        self.assertEqual(len(obs),2)

    def test_only_direct_compatible_donors(self):
        group = dict(target=self.b, inferred=self.b, far=dict(self.b,center=[900,0]),
                     cross=dict(self.b,angle=math.pi/2), parallel=dict(self.b,angle=math.pi))
        choices = blocks.nearby("target", group, {"target","cross","parallel","far"})
        self.assertEqual([x["osm"] for x in choices],["parallel"])

    def test_keep_human_dimensions(self):
        def make(n):
            return blocks.geometry(dict(self.b,grid=dict(count=4,levels=n,pitch=3),
                faces=[dict(span=.6,core=.25,brick=False,recess=1.6)]*4,descriptor=dict(cool=.4)))
        short,tall = make(4),make(9)
        self.assertEqual([b[3:6] for b in short if b[7]=="entry"],
                         [b[3:6] for b in tall if b[7]=="entry"])
        self.assertEqual(len([b for b in short if b[7]=="rail"])*9,
                         len([b for b in tall if b[7]=="rail"])*4)
