"""Camera tests on an analytically projected scene, without survey data."""
import base64
import unittest
from copy import deepcopy

import cv2
import numpy as np
from backend.facade_atlas.camera_check import Camera, balcony_trials


def png(image):
    return base64.b64encode(cv2.imencode(".png",image)[1]).decode()


def scene(depth=-2,balconies=True,sky=True):
    # Independent pinhole projection, 200 px focal length. No renderer
    # outputs, detector classes or fitted assemblies are used as ground truth.
    wall=dict(face=0,width=20,height=12,warp=[[1,0,100],[0,1,90],[0,0,1]])
    geo=dict(wall=wall,footprint=[[0,0],[20,0],[20,8],[0,8]],
             camera=dict(x=10,y=6,z=-20,fov=90,yaw=0,pitch=0,roll=0,width=400,height=300))
    photo=np.full((300,400,3),235,np.uint8)
    mask=np.full((120,200),255,np.uint8)
    if not sky:
        mask[:20]=0  # Mask both candidate eaves outside the scored crop.
    labels=np.full((120,200),2,np.uint8)
    photo[90:210,100:300]=170
    model=[dict(role="masonry",x=0,y=0,z=0,d=.35,w=20,h=12,color="#aaaaaa",
                relief=dict(base=0,strips=[]))]
    profile=[]
    contour=[]
    for j in range(50):
        mid=17<=j<33
        profile.append(depth/20 if mid else 0.)
        contour.append((6-7.5*20/(20-depth) if mid else 0.) if sky else None)
    for x,w,z,t in [(0,6.8,0,12),(6.8,6.4,depth,13.5),(13.2,6.8,0,12)]:
        model[0]["relief"]["strips"].append(dict(x=x,w=w,projection=z,color="#aaaaaa",
                              roof=dict(top=t,band=.15,color="#888888",lip=.1)))
    def rect(x,y,z,w,h,color,role):
        scale=200/(20-z)
        a,b=[round(200+(u-10)*scale) for u in (x,x+w)]
        t,u=[round(150-(v-6)*scale) for v in (y+h,y)]
        photo[t:u,a:b]=color
        if role:
            labels[max(0,t-90):u-90,a-100:b-100]=role
    rect(6.8,0,depth,6.4,13.5,140,0)
    for x in (2,8.5,15):
        for y in (1,4.6,8.2):
            z=depth if x==8.5 else 0
            rect(x,y,z-.3,3,2.4,54,3)
            model.append(dict(role="opening",x=x,y=y,w=3,h=2.4,plane=z,z=-.3,d=1,
                type="balcony.open" if balconies else "window.local",rail=balconies,
                frame="#dadada",color="#363636",infill="#805544",panes=2,railHeight=1))
            if balconies:
                rect(x,y-.2,z+1,3,1.26,90,7)
                rect(x,y-.2,z+1,3,.26,210,7)
    wall["evidence"]=dict(depth=profile,sky=contour,distance=20,shape=[200,120],regions=png(labels))
    uri="data:image/png;base64,"
    return dict(source=uri+png(photo),mask=uri+png(mask),geometry=geo),model


def change_plane(model,z):
    result=deepcopy(model)
    result[0]["relief"]["strips"][1]["projection"]=z
    for p in result[1:]:
        if p["x"]==8.5:p["plane"]=z
    return result


class StackTest(unittest.TestCase):
    def test_move_stack_preserves_input_and_avoids_ground_floor(self):
        data,parts=scene()
        for p in parts[1:]:
            p["bay"]=str(p["x"])
        parts.append(dict(role="opening",x=2,y=0,w=3,h=.98,bay="shop"))
        raw=dict(parts=parts[1:],pitch=3.,relief=parts[0]["relief"])
        original=deepcopy(raw)
        tests=list(balcony_trials(raw,parts,data["geometry"]))
        self.assertEqual(len(tests),4)
        self.assertEqual(original,raw)
        for dy,trial in tests:
            for p,q in zip(original["parts"],trial["parts"],strict=True):
                shift=0 if p["bay"]=="shop" or (p["x"]==2 and dy<0) else dy
                self.assertAlmostEqual(q["y"],p["y"]+shift)


class ScoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cam=Camera()
        cls.addClassCleanup(cls.cam.close)
        cls.cam.start()
        cls.errors=[]
        cls.cam.page.on("pageerror",lambda e:cls.errors.append(str(e)))
        cls.cam.page.on("console",lambda m:cls.errors.append(m.text) if m.type=="error" else None)

    def check_scores(self,data,*models):
        scores=self.cam.page.evaluate("v=>window.check(v)",dict(**data,models=models))
        self.assertFalse(self.errors)
        self.assertTrue(np.isfinite(scores).all())
        self.assertLess(scores[0]+.2,min(scores[1:]),scores)
        return scores

    def test_signed_recess_and_projection(self):
        for z in (-2,2):
            data,model=scene(z)
            self.check_scores(data,model,change_plane(model,0),change_plane(model,-z))

    def test_flat_control_and_no_label_fallback(self):
        data,model=scene(0,False)
        data["geometry"]["wall"]["evidence"].pop("regions")
        self.check_scores(data,model,change_plane(model,2),change_plane(model,-2))

    def test_balcony_placement_vs_glass(self):
        data,model=scene()
        shifts=[[model[0]]+[dict(q,y=q["y"]+dy) for q in model[1:]] for dy in (-.8,.8)]
        self.check_scores(data,model,*shifts,scene(balconies=False)[1])

    def test_skyline_and_cropped_roof(self):
        data,model=scene()
        flat=deepcopy(model)
        flat[0]["relief"]["strips"][1]["roof"]["top"]=12
        self.check_scores(data,model,flat)
        data,model=scene(sky=False)
        scores=self.cam.page.evaluate("v=>window.check(v)",dict(**data,models=[model,flat]))
        self.assertAlmostEqual(*scores,delta=.1)

    def test_missing_rail_evidence_does_not_invent_guards(self):
        data,model=scene(balconies=False)
        self.check_scores(data,model,scene()[1])
