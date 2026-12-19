import unittest

import numpy as np

from backend.facade_atlas import facade_detail, roof_projection, discovery
from backend.facade_atlas.wing_geometry import facade


class FacadeDetailTest(unittest.TestCase):
    def test_paint_is_one_cluster(self):
        colors=np.array([[197,110,93]]*120+[[90,170,202]]*70+[[20,29,25]]*70)
        self.assertIn(facade_detail.paint(colors),[[197,110,93],[90,170,202]])
        self.assertIsNone(facade_detail.paint(colors[:8]))

    def test_shifted_roof(self):
        import torch
        camera=dict(x=0,z=0,y=0,yaw=0,pitch=0,roll=0,fov=90)
        box=[0,5,-11,6,10,2,"#aaaaaa","structure",0,0,0]
        edges=roof_projection.roof_edges([box],10)
        points=np.array([[630,640,650],[40,40,40]])
        result=roof_projection.errors(edges,[0,0],[(dict(camera=camera),points)],
            torch.tensor([-5.,-4.,-3.]),"cpu")
        self.assertEqual(int(result.argmin()),0)

    def test_entry_not_transferred(self):
        cell=dict(kind="glazing",plane=.4,roof=0,slope=0,support={},fraction=1.,slabs={},counts=1,
                  color="#807867",paint="#d6b783",entry=dict(center=.5,width=1.6))
        face=dict(brick=False,recess=1.1,span=.54,program=[cell])
        boxes=[]
        facade(lambda *x:boxes.append(x),face,4,3.2,4,0)
        self.assertEqual(sum(r[7]=="entry" for r in boxes),1)
        self.assertTrue(any(r[6]=="#d6b783" for r in boxes))
        r=dict(program=[cell],width=4,dataset="past",winner="flat",competition={})
        discovery.transfer(face,r,4,False)
        self.assertNotIn("entry",face["program"][0])
        self.assertIn("entry",cell)
