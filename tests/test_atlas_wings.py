import unittest
from types import SimpleNamespace
import numpy as np
from backend.facade_atlas.rebuild import wing_fields, vertical_witness


def wall(scale,exposure,factor):
    # Three bands with a four metre central setback, partly screened along the ground.
    w,h=12*scale,9*scale
    x=np.arange(w)/scale
    luminance=80+3*x+60*((x>=4)&(x<8))
    gray=np.tile(luminance*exposure,(h,1)).astype("uint8")
    valid=np.ones_like(gray,dtype=bool)
    valid[h*4//5:]=False
    depth=[.03]*12+[-.08]*12+[.03]*12
    e=SimpleNamespace(gray=gray,h=h,w=w,sx=scale,sy=scale,distance=14,eye=6,alt=1.6,
        valid=valid,wall=dict(width=12,evidence=dict(depth=depth),warp=[[factor,0,0],[0,factor,0],[0,0,1]]))
    g=dict(design=dict(relief=dict(strips=[dict(x=x,w=4,projection=0.) for x in (0,4,8)]),stations=[]))
    return e,g


class WingRecovery(unittest.TestCase):
    def test_projected_rays_and_lighting(self):
        for scale,exposure,factor in [(8,.45,.6),(20,1.,1.),(32,1.3,1.8)]:
            e,g=wall(scale,exposure,factor)
            candidates=list(wing_fields(e,g))
            self.assertEqual(len(candidates),1)
            strips=candidates[0][1]["design"]["relief"]["strips"]
            self.assertAlmostEqual(strips[1]["projection"],-1.54)
            self.assertEqual(g["design"]["relief"]["strips"][1]["projection"],0)

    def test_unknown_depth_and_occlusion(self):
        e,g=wall(16,.7,.5)
        e.wall["evidence"]["depth"]=[None]*36
        self.assertFalse(list(wing_fields(e,g)))
        e,g=wall(16,.7,.5)
        e.valid[:]=False
        self.assertFalse(vertical_witness(e).any())
        self.assertFalse(list(wing_fields(e,g)))
