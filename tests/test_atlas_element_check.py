import unittest

import numpy as np

from backend.facade_atlas import split_roof as roofs,element_check as ec


class ElementCheckTest(unittest.TestCase):
    def test_shadow_edge_cannot_displace_supported_openings(self):
        from unittest.mock import patch
        from backend.facade_atlas import multiview
        def review(material,window):
            return {"items":{kind:dict(kind=kind,support=s)
                              for kind,s in (("material",material),("window",window))}}
        for trial,accept in [(review(.3,.5),False),(review(.8,.3),False),(review(.8,.5),True)]:
            original=[dict(fraction=.5)]
            proposal=[dict(fraction=.6)]
            model={"faces":[dict(program=proposal)]}
            with patch.object(multiview,"geometry",return_value=[]), patch.object(
                    ec,"verify",side_effect=[review(.5,.5),trial]):
                ec.protect_joints(model,0,original,[],None)
            self.assertEqual(model["faces"][0]["program"],proposal if accept else original)

    def test_asymmetric_stepped_roof(self):
        x=(np.arange(60)+.5)/60
        y=np.where(x<.55,18+6*x,19-4*(x-.55))
        y[[5,17,26,38,53]]=np.nan
        r=roofs.detect(y,15.)
        self.assertAlmostEqual(r["split"],.55,places=2)
        np.testing.assert_allclose(r["ends"],[18,21.3,19,17.2],atol=.1)
        self.assertIsNone(roofs.detect(15+3*x,15))
        self.assertIsNone(roofs.detect(np.full_like(x,20),15))

    def test_insufficient_evidence_is_censored(self):
        a=np.zeros((len(ec.OFFSETS),9))
        self.assertIsNone(ec.decide("window",[(1,a),(2,a)]))
        a[:,0]=a[:,7]=1.
        self.assertEqual(ec.decide("window",[(1,a)])["action"],"keep")
        self.assertEqual(ec.decide("window",[(1,a),(2,a)])["action"],"blank")
        a[1,1]=.9
        self.assertEqual(ec.decide("window",[(1,a),(2,a)])["action"],"move")
        self.assertIsNone(ec.decide("material",[(1,a)]))

    def test_ray_intersection(self):
        v=dict(face=0,ring=[[0,0],[10,0],[10,10]],distance=10,eye=0,camera={"y":2})
        rect=ec.rectangles(dict(center=[0,0],angle=0),[[4.,6.,1.5,2.,2.,1.]],v)
        np.testing.assert_allclose(rect,[[5,7,2.5,2.5,1.25]])

    def test_removed_window_does_not_leave_a_frame(self):
        a=[3.,4.,1.,2.,2.,.1,"#000000","window",0]
        boxes=[a,a[:7]+["frame",0],a[:7]+["wall",0]]
        model={"elementReview":{"items":{ec.key(a):dict(action="blank")}}}
        self.assertEqual(ec.apply(model,boxes),boxes[2:])
        self.assertEqual(ec.apply(dict(model,manual=True),boxes),boxes)

    def test_masked_pixels_cannot_supply_a_vote(self):
        v=dict(width=10,height=10)
        channels=np.ones((6,60,60),np.float32)
        channels[0]=0
        scores=ec.score([[5,5,3,3,1]],channels,v,"cpu")
        self.assertIsNone(ec.decide("entry",[(1,scores[0])]))
