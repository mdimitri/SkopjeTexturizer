"""Known orthographic targets and controlled changes to the massing geometry."""
import json
import unittest
from contextlib import closing
from copy import deepcopy
from unittest.mock import Mock
import sqlite3

import numpy as np

from backend.facade_atlas import massing, camera_check, rules
from tests.test_grammar_studio import example


def sample(sky=True, inset=0):
    # A full frame contains 24 rows above the rectified survey edge.
    image=np.full((204,360,3),217,np.uint8)
    mask=np.zeros(image.shape[:2],np.uint8)
    top=24 if sky else 0
    mask[top:]=255
    if sky:
        mask[10:24,96:168]=255
    image[mask>0]=76
    valid=np.ones((180,360),np.uint8)*255
    inverse=np.ones(mask.shape,np.float32)
    inverse[:,100:170]+=inset
    wall=dict(face=0,width=18,height=9,warp=[[1,0,0],[0,1,24],[0,0,1]])
    geo=dict(wall=wall,camera=dict(x=8.,y=1.6,z=-15),footprint=[[0,0],[18,0],[18,8],[0,8]])
    wall["evidence"]=massing.measure(image,mask,inverse,wall,valid)
    raw=massing.preview(image[24:],valid,geo)
    return geo,raw


class MassingTest(unittest.TestCase):
    def test_cladding_needs_texture_both_sides_of_openings(self):
        from backend.facade_atlas import roof_skin
        for scale in (18,25):
            image=np.full((200,300),165,np.float32)
            top=np.full(300,20)
            visible=np.ones(300,bool)
            for x in range(50,170):
                image[20:20+round(2.8*scale),x]=95+20*np.cos((x-50)*2*np.pi/(.23*scale))
                if (x-50)%round(1.45*scale)<scale*1.22:
                    image[20+scale:20+round(1.75*scale),x]=42
            found=roof_skin.measure(image,top,scale,scale,visible)
            self.assertEqual(len(found),1)
            self.assertAlmostEqual(found[0]["drop"],2.8,delta=.2)
            self.assertFalse(roof_skin.measure(image,top,scale,scale,~visible))
            image[20+round(1.76*scale):]=155
            self.assertFalse(roof_skin.measure(image,top,scale,scale,visible))

    def test_roof_band_across_terrace_and_inset(self):
        from backend.facade_atlas import roof_skin
        scale=24
        top=np.full(288,12)
        image=np.full((100,288),168,np.float32)
        image[12:38]=104+16*np.cos(np.arange(len(top))*2*np.pi/5)
        colors=np.repeat(image[:,:,None],3,axis=2)
        visible=np.ones(len(top),bool)
        observed=roof_skin.covering(image,colors,top,visible,scale,scale)
        self.assertEqual(len(observed),1)
        self.assertAlmostEqual(observed[0]["drop"],1.08,delta=.1)
        self.assertFalse(roof_skin.covering(image,colors,top,~visible,scale,scale))
        strips=[dict(x=x,w=3,projection=-2 if x==3 else 0,roof={ "top":22 })
                for x in (0,3,6,16)]
        panels=[dict(x=1,w=1.5),dict(x=6,w=2)]
        signals=[dict(observed[0],r=2.7),dict(observed[0],l=6.3,r=9,color="#878593")]
        roof_skin.link(strips,signals,panels,4,22)
        shared=roof_skin.finishes(strips,panels)
        self.assertEqual(len(shared),1)
        self.assertTrue(strips[1]["roof"]["cover"]["inferred"])
        self.assertEqual({s["roof"]["cover"]["finish"] for s in strips[:3]}, {0})
        self.assertEqual([p["finish"] for p in panels],[0,0])
        self.assertNotIn("cover",strips[3]["roof"])
        image.fill(110)
        self.assertFalse(roof_skin.covering(image,colors,top,visible,scale,scale))

    def test_unrelated_roof_finishes_stay_independent(self):
        from backend.facade_atlas import roof_skin
        sections=[dict(x=x,w=2,roof=dict(cover=dict(color=color,inferred=False)))
                  for x,color in [(0,"#62696c"),(2,"#cc6633"),(8,"#62696c")]]
        self.assertEqual(len(roof_skin.finishes(sections,[])),3)

    def test_skyline_above_crop(self):
        geo,raw=sample()
        tops=[s["roof"]["top"] for s in raw["relief"]["strips"] if s.get("roof")]
        self.assertGreater(max(tops)-min(tops),.55)
        self.assertFalse(any(s.get("estimated") for s in raw["relief"]["strips"]))
        json.dumps(geo,allow_nan=False)
        json.dumps(raw,allow_nan=False)

    def test_cropped_roof_and_no_depth_relief(self):
        geo,raw=sample(False)
        self.assertFalse(raw)
        self.assertTrue(all(y is None for y in geo["wall"]["evidence"]["sky"]))

    def test_depth_order_for_projecting_and_recessed_sections(self):
        for delta in [-.12,.12]:
            geo,raw=sample(True,delta)
            changed=[s for s in raw["relief"]["strips"] if s.get("estimated")]
            self.assertTrue(changed)
            self.assertTrue(all(s["projection"]*delta>0 for s in changed))
            self.assertAlmostEqual(sum(s["w"] for s in raw["relief"]["strips"]),18)
            self.assertTrue(raw["envelopeOnly"])

    def test_mirror_and_vertical_scale_preserve_source(self):
        g,scene=example()
        roof=dict(top=25.,lip=.1,band=.6,color="#bbbbbb",cover=dict(drop=1.12,outset=.2))
        g["design"]["relief"]=dict(base=0.,strips=[dict(x=1.,w=5.,projection=-2.,roof=roof)])
        g["design"]["mirror"]=True
        g["family"]["height"]=36.
        out=rules.synthesize(g,scene)["parts"][0]["relief"]["strips"][0]
        self.assertAlmostEqual(out["x"],12.)
        self.assertAlmostEqual(out["roof"]["top"],37.5)
        self.assertAlmostEqual(out["roof"]["band"],.9)
        self.assertAlmostEqual(out["roof"]["cover"]["drop"],1.68)
        self.assertEqual(roof["top"],25.)

    def test_alternate_depth_comparison_leaves_proposal_intact(self):
        geo,raw=sample(True,-.12)
        original=deepcopy(raw)
        renderer=Mock()
        renderer.compare.return_value=[31,36,37,29,39]
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
              create table jobs(id,dataset);
              create table frames(job,file,result_key);
              create table observations(key,label,valid);
              insert into jobs values(1,'source');
              insert into frames values(1,'test.jpg','scene');
              insert into observations values('scene',1,1);
            """)
            fit,info=camera_check.refine(db,"scene",1,geo,raw,renderer,lambda v:v)
        self.assertEqual(raw,original)
        self.assertEqual(info["choice"],"shallow")
        before=min(s["projection"] for s in original["relief"]["strips"])
        after=min(s["projection"] for s in fit["relief"]["strips"])
        self.assertAlmostEqual(after,before*.72)
