import unittest

import numpy as np

from backend.facade_atlas import vertical_assembly as va, element_check as ec


class VerticalTest(unittest.TestCase):
    def test_only_corroborated_gain(self):
        def row(s):
            return dict(window=(5,s),material=(6,.53))
        baseline={i:row(.3) for i in range(3)}
        def rank(values):
            return va.select(baseline,[("current",dict(kind="glazing"),baseline),
                ("projecting bay",{}, {i:row(s) for i,s in enumerate(values)})])
        self.assertFalse(rank([.65]))
        self.assertFalse(rank([.6,.6,.1]))
        self.assertTrue(rank([.4,.4,.31]))

    def test_deck_needs_visible_slabs(self):
        old={"window":(7,.32)}
        for count in (0,1,3):
            new={"window":(7,.45),"balcony":(count,.6)}
            self.assertEqual(va.vote("deep loggia",old,new,False)>0,count>=2)

    def test_solid_pier_kept(self):
        c=dict(kind="pier",solid=True)
        self.assertEqual(list(va.alternatives(c,4,{})),[("current",c)])

    def test_projection_matches_world(self):
        v=dict(face=0,ring=[[0,0],[12,0],[12,9],[0,9]],camera=dict(y=2),eye=4,distance=11)
        b=[4.2,6,.83,2,1.3,.15,"#aaaaaa","window",0,0,0]
        np.testing.assert_allclose(va.project([b],v,dict(ring=v["ring"],widths=[12])),ec.rectangles(dict(angle=0,center=[0,0]),[b],v))

    def test_projection_with_calibration_and_angled_wall(self):
        v=dict(face=0,ring=[[2,-1],[14,-1],[14,9],[2,9]],camera=dict(y=2),eye=4,distance=11)
        m=dict(ring=[[0,0],[12,5],[12,9],[0,9]],widths=[13],angle=0,center=[0,0])
        b=[4.2,6,.83,2,1.3,.15,"#aaaaaa","window",0,0,0]
        world=list(b)
        world[0]=(12*b[0]+5*b[2])/13
        world[2]=(12*b[2]-5*b[0])/13
        world[10]=np.arctan2(5,12)
        np.testing.assert_allclose(va.project([b],v,m),ec.rectangles(m,[world],v))

    def test_reject_inconsistent_paint(self):
        cell=dict(color="#999999")
        va.finish(cell,[[.5,.9,1.1],[.5,1.1,.9]])
        self.assertNotIn("paint",cell)
        va.finish(cell,[[.5,.98,1.12],[.7,.98,1.11]])
        self.assertEqual(cell["assemblyPaintViews"],2)

    def test_open_canopy_has_posts_but_no_apartment_windows(self):
        from backend.facade_atlas.wall_runs import canopy
        core=[0,3,0,14,6,9,"#aaaaaa","structure",-1,0,0]
        boxes=canopy([core,core[:7]+["window",0,0,0],core[:7]+["wall",0,0,0]],6,0)
        self.assertNotIn("window",[b[7] for b in boxes])
        posts=[b for b in boxes if b[4]>1]
        self.assertEqual(len(posts),4)
        self.assertTrue(all(b[3]<.5 and b[5]<.5 for b in posts))

    def test_center_scoring_consistent(self):
        a=np.random.default_rng(42).random((6,34,41),dtype=np.float32)
        a[0]=1
        args=([[4,4,2,2,1]],a,dict(width=8,height=9),"cpu")
        np.testing.assert_allclose(ec.score(*args)[:,0,:6],ec.score(*args,central=True)[:,:6],atol=1e-5)
