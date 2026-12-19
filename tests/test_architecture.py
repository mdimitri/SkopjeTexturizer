"""Architectural recovery from synthetic wall samples without requiring an RTX device."""
import json
import unittest

import numpy as np
from backend.facade_atlas.architecture import detect


class ArchitectureTest(unittest.TestCase):
    def setUp(self):
        self.pic=np.full((420,320,3),235,np.uint8)
        self.mask=np.full(self.pic.shape[:2],255,np.uint8)
        self.geo=dict(wall=dict(width=16,height=21,face=0),
                      footprint=[[0,0],[16,0],[16,8],[0,8]],camera=dict(x=8,y=1.8,z=-18))

    def test_repeat_tracks_follow_horizontal_translation_and_mask(self):
        from backend.facade_atlas.relief import tracks
        centers=np.arange(35,370,60)
        for shift in (-40,35):
            image=np.full(self.mask.shape,202,np.float32)
            x=120+shift
            for y in centers:
                image[y-22:y+17,x:x+52]=55
                image[y-2:y+2,x:x+52]=211
                image[y+14:y+26,x:x+52]=178
                image[y-18:y+18,18:53]=70
            valid=self.mask>0
            _,rails=tracks(image,valid,60,centers,20,"cpu")
            self.assertEqual(len(rails),1)
            self.assertAlmostEqual(sum(rails[0])/2,x+26,delta=4)
            valid[:,x:x+52]=False
            self.assertFalse(tracks(image,valid,60,centers,20,"cpu")[1])

    def test_recessed_runs_require_separate_bays_and_compressed_pitch(self):
        from backend.facade_atlas.setbacks import deepen,project
        for period,hidden in ((48,False),(48,True),(60,False)):
            image=np.full(self.mask.shape,170,np.float32)
            valid=self.mask>0
            for x in (94,134):
                for y in range(60,350,period):
                    image[y-18:y+14,x:x+20]=43
                    image[y-1:y+2,x:x+20]=218
            if hidden:
                valid[:,134:154]=False
            features=[]
            panel=dict(base=0,strips=[dict(x=0,w=16,projection=0)])
            deepen(features,panel,image,valid,self.geo,60,30,355,"cpu",
                   lambda *args:None,lambda *args:"#888888","#efefef")
            if hidden or period==60:
                self.assertFalse(features)
                continue
            self.assertEqual(len({p["bay"] for p in features}),2)
            self.assertAlmostEqual(sum(s["w"] for s in panel["strips"]),16)
            self.assertTrue(all(p["plane"]<-3 and p["rail"] for p in features))
            projected=project(features,self.geo)
            self.assertAlmostEqual((projected[0]["x"]+projected[0]["w"]/2)*20,104,delta=4)

    def test_blank_or_hidden(self):
        for value in (255,0):
            self.mask.fill(value)
            self.assertFalse(detect(self.pic,self.mask,self.geo,7,"cpu")["parts"])

    def test_apertures_and_alternating_slab_edges(self):
        for i in range(6):
            y=30+60*i
            for a in (15,60,106,237,281):
                self.pic[y-16:y+16,a:a+29]=85
            for x in range(151,215):
                self.pic[y-27:y+19+round((x-183)*.17*(-1)**i),x]=65
        self.mask[:,280:]=0
        result=detect(self.pic,self.mask,self.geo,7,"cpu")
        json.dumps(result,allow_nan=False)
        windows=[p for p in result["parts"] if p["type"]=="window.recessed"]
        decks=[p for p in result["parts"] if p["rail"]]
        self.assertEqual(len(windows),24)
        self.assertTrue(all(p["z"]<0 and p["x"]<14 for p in windows))
        self.assertEqual(len(decks),6)
        for i,p in enumerate(decks[:4]):
            self.assertGreater(p["angle"]*(-1)**i,4)
            self.assertGreater(p["d"],0)
        self.assertEqual(decks[-1]["angle"],0)
        self.assertAlmostEqual(result["pitch"],3,places=1)

    def test_narrow_repeated_dark_windows_do_not_become_decks(self):
        for i in range(6):
            y=30+60*i
            for x in (20,65,215,266):
                self.pic[y-17:y+17,x:x+30]=95
            self.pic[y-25:y+21,130:162]=50
        result=detect(self.pic,self.mask,self.geo,7,"cpu")
        self.assertFalse(any(p["rail"] for p in result["parts"]))

    def test_horizontal_guard_lines(self):
        for i in range(6):
            y=30+60*i
            for x in (20,65,215,266):
                self.pic[y-17:y+17,x:x+30]=95
            self.pic[y-25:y+21,120:178]=50
            self.pic[y:y+1,120:178]=205
        result=detect(self.pic,self.mask,self.geo,7,"cpu")
        self.assertGreaterEqual(sum(p.get("style")=="horizontal" for p in result["parts"]),4)

    def test_dark_vertical_seam_is_not_a_balcony(self):
        for i in range(6):
            y=30+i*60
            for x in (20,65,215,266):
                self.pic[y-17:y+17,x:x+30]=95
        self.pic[:,120:170]=55
        result=detect(self.pic,self.mask,self.geo,7,"cpu")
        self.assertGreater(len(result["parts"]),10)
        self.assertFalse(any(p["rail"] for p in result["parts"]))
