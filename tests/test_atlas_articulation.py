"""Facade articulation on invented targets, independent of street frame IDs."""
import base64
import unittest
from copy import deepcopy

import cv2
import numpy as np

from backend.facade_atlas import articulation, facade_regions, massing, roof_skin, rules
from tests.test_atlas_massing import sample
from tests.test_grammar_studio import example


def facade(h=160,w=360):
    geo,raw=sample()
    wall=geo["wall"]
    wall.update(height=h/20,width=w/20)
    classes=np.full((h,w),2,np.uint8)
    photo=np.full((h,w,3),185,np.uint8)
    for x in (20,104,188,272):
        for y in (22,98):
            classes[y:y+40,x:x+59]=3
            photo[y:y+40,x:x+59]=62
    wall["evidence"]["regions"]=base64.b64encode(cv2.imencode(".png",classes)[1]).decode()
    raw.update(parts=[dict(type="window.recessed")],pitch=3.5)
    raw["relief"]=dict(base=0.,strips=[dict(x=0.,w=w/20,projection=0.,color="#aaaaaa",
                                               roof=dict(top=8.,band=.22,lip=.17,color="#aaaaaa"))])
    return photo,classes>0,geo,raw


class ArticulationTest(unittest.TestCase):
    def test_slabs_follow_wing_phase_and_exclude_occlusions(self):
        image,valid,geo,raw=facade(h=520)
        raw["parts"]=[]
        image[:]=180
        for x,period in [(36,55),(180,72)]:
            image[:,x-20:x]=40
            image[:,x:x+52]=70
            for y in range(period,500,period):
                image[y:y+5,x:x+52]=162
        valid[242:294,180:232]=False
        survey=articulation.Survey(image,valid,geo,raw)
        survey.tracks=[(38,85),(183,229)]
        survey.local_slabs()
        profiles=[([0.]*24,[0.]*24)]*len(raw["parts"])
        graph=rules.infer(raw,geo,profiles)
        built=rules.synthesize(graph,geo)["parts"]
        self.assertEqual(len([p for p in built if p.get("rail")]),len(raw["parts"]))
        for x,step in [(36,55),(180,72)]:
            bottoms=[520-round(p["y"]*20) for p in survey.parts if abs(p["x"]*20-x)<3]
            self.assertGreaterEqual(len(bottoms),4)
            for y in bottoms:
                self.assertLess(abs(y-round(y/step)*step),9)
                self.assertFalse(x==180 and 240<y<300)
        # Repeated windows with symmetric, bright flanks lack a return.
        image[:,16:36]=image[:,160:180]=180
        raw["parts"]=[]
        survey=articulation.Survey(image,valid,geo,raw)
        survey.tracks=[(38,85),(183,229)]
        survey.local_slabs()
        self.assertFalse(survey.parts)

    def test_segmentation_cannot_claim_occluded_pixels(self):
        image,valid,geo,raw=facade()
        valid[:,130:]=False
        labels=facade_regions.labels(geo["wall"],valid)
        self.assertEqual(labels[35,45],3)
        self.assertFalse(labels[:,130:].any())
        self.assertFalse(articulation.Survey(image,valid,geo,raw).aperture(188,247,22,62))

    def test_local_storefront_and_split_roof_independence(self):
        image,valid,geo,raw=facade()
        snapshot=deepcopy(raw)
        found=articulation.enhance(raw,geo,image,valid)
        self.assertEqual(raw,snapshot)
        self.assertEqual(len(found["parts"]),8)
        self.assertEqual(sum(p["type"].startswith("ground") for p in found["parts"]),4)
        strips=found["relief"]["strips"]
        self.assertGreater(len(strips),1)
        strips[0]["roof"]["top"]=11
        self.assertEqual(strips[1]["roof"]["top"],8)
        self.assertNotIn("wrap",strips[0]["roof"])

    def test_no_checkpoint_preserves_original(self):
        image,valid,geo,raw=facade()
        geo["wall"]["evidence"].pop("regions")
        self.assertIs(articulation.enhance(raw,geo,image,valid),raw)

    def test_distinct_side_flares_and_flat_control(self):
        w=300
        mask=np.zeros((180,w),np.uint8)
        mask[10:,50:250]=255
        visible=mask[15]>0
        warp=np.eye(3)
        top=np.full(w,10)
        self.assertFalse(roof_skin.edge_profiles(mask,warp,top,visible,0,20,20))
        for y in range(40,100):
            delta=round(max(0,20-abs(y-79)*.8))
            mask[y,50-delta:250+delta]=255
        ends=roof_skin.edge_profiles(mask,warp,top,visible,0,20,20)
        self.assertEqual([p["side"] for p in ends],[-1,1])
        self.assertFalse(roof_skin.edge_profiles(mask,warp,top,~np.ones(w,bool),0,20,20))

    def test_side_support_needs_repetition(self):
        mask=np.zeros((310,390),np.uint8)
        mask[:,85:305]=255
        warp=np.eye(3)
        warp[0,2]=85
        mask[20:29,36:85]=255
        self.assertFalse(massing.lateral(mask,warp,220,310,20))
        for y in (80,140,200):
            mask[y:y+9,36:85]=255
        observed=massing.lateral(mask,warp,220,310,20)
        self.assertEqual(len(observed),4)
        self.assertTrue(all(p["side"]==-1 for p in observed))

    def test_mirror_accessories_and_return(self):
        graph,scene=example()
        cover=dict(drop=1.,outset=.3,wrap=dict(side=-1,drop=3.,flare=.8,length=2.5))
        graph["design"].update(mirror=True,relief=dict(
            base=0.,strips=[dict(x=0,w=18,projection=0,
                                  roof=dict(top=24,band=.2,lip=.1,cover=cover))],
            details=[dict(kind="awning",x=2,w=3,y=4,h=1,d=.7,color="#787878")]))
        out=rules.synthesize(graph,scene)["parts"][0]["relief"]
        self.assertEqual(out["details"][0]["x"],13)
        self.assertEqual(out["strips"][0]["roof"]["cover"]["wrap"]["side"],1)
        self.assertEqual(cover["wrap"]["side"],-1)
