import unittest
import numpy as np
from backend.facade_atlas import volumes as vol


class TestStructuralVolumes(unittest.TestCase):
    def setUp(self):
        self.m=dict(ring=[[0,0],[12,0],[12,8],[0,8]],angle=0,center=[6,4])
        self.v=dict(face=0,ring=self.m["ring"],distance=10,eye=6,
                    camera=dict(x=6,z=-10,y=2),width=12,height=12)

    def test_inverse_projection(self):
        for depth in (.2,1.1,2.4):
            point=vol.intersections(self.m,self.v,depth)
            x,y=point(3.,7.)
            self.assertAlmostEqual(6+(x-6)*10/(10-depth),3.)
            self.assertAlmostEqual(2+(y-2)*10/(10-depth),7.)

    def test_preserve_balconies(self):
        old=[[0,2,0,1.3,1,.08,"#888888","window",0],
             [0,1,0,3,.18,1.2,"#888888","slab",0]]
        program=dict(height=9,cells=[dict(kind="glass",y=1.5,h=1.4)])
        self.assertFalse(vol.complete(program,old))
        program["cells"].append(dict(kind="deck",y=1.,h=2.2))
        self.assertTrue(vol.complete(program,old))

    def test_closed_projection(self):
        seg=dict(l=0.,r=12.,top=12.,depth=1.2,color="#998877",finish=[])
        p=dict(face=0,segments=[seg],cells=[],bands=[],height=12)
        boxes=vol.parts(self.m,p,0)
        self.assertTrue(all(min(b[3:6])>0 for b in boxes))
        rect=vol.project(self.m,boxes,self.v)[0]
        self.assertLess(rect[0],0)
        self.assertGreater(rect[2],112)

    def test_never_replace_data_with_unknowns(self):
        self.assertIs(vol.solve(self.m,[],None,None),self.m)
        self.assertIs(vol.finish(self.m,[],None),self.m)
        self.assertIs(vol.solve(dict(self.m,manual=True),[self.v],None,None)["ring"],self.m["ring"])

    def test_blank_storey(self):
        old=[[0,y,0,1.3,1,.08,"#888888","window",0] for y in [2,2,5,5,8,8]]
        program=dict(height=9,cells=[dict(kind="glass",y=4.,h=1.4)]*6)
        self.assertFalse(vol.complete(program,old))

    def test_small_view_protected(self):
        q=dict(support=[[2,6]])
        m=dict(self.m,grid=dict(pitch=3,levels=4))
        self.assertIsNone(vol.propose(m,self.v,q,{},"flat"))
