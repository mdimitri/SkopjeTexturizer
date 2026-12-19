import unittest
from types import SimpleNamespace
import numpy as np
from backend.facade_atlas.rebuild import frontage, pitched_envelope


def retail(scale,light):
    h,w=6*scale,9*scale
    image=np.full((h,w,3),185,dtype=np.uint8)
    semantic=np.full((h,w),2,np.uint8)
    for x in (1,5):
        a,b=x*scale,(x+3)*scale
        image[3*scale:,a:b]=50
        semantic[3*scale:,a:b]=12
        image[3*scale:,a+scale:a+scale+2]=185
    image=(image*light).astype('uint8')
    return SimpleNamespace(image=image,gray=image[:,:,0],valid=np.ones_like(semantic,bool),
            sx=scale,sy=scale,h=h,w=w,distance=11,semantic=semantic)


class TestStreetRegister(unittest.TestCase):
    def test_inferred_volume_preserves_drip_and_rejects_cropped_or_manual(self):
        for scale in (10,24,40):
            e=retail(scale,1.)
            e.wall=dict(height_source="assumed",height=6.)
            e.valid[:2*scale]=False
            e.valid[int(1.5*scale):2*scale,3*scale:5*scale]=True
            roof=dict(top=4.,cover=dict(drop=.85))
            relief=dict(strips=[dict(roof=roof)],rearEaves=[dict(h=4.),dict(h=4.)])
            self.assertTrue(pitched_envelope(e,relief))
            self.assertGreaterEqual(relief["proxyHeight"],4.5)
            self.assertAlmostEqual(roof["top"]-roof["cover"]["drop"],3.15)
            self.assertEqual(relief["rearEaves"][0]["h"],roof["top"])
            self.assertGreater(relief["pitchRise"],0)
            e.wall["height_source"]="manual"
            self.assertFalse(pitched_envelope(e,relief))
            e.wall["height_source"]="assumed"
            e.valid[:]=True
            self.assertFalse(pitched_envelope(e,relief))

    def test_scale_and_lighting(self):
        for scale,exposure in [(9,.4),(17,1.),(28,.7)]:
            candidates=frontage(retail(scale,exposure))
            self.assertEqual(len(candidates),2)
            self.assertAlmostEqual(candidates[0]['h'],2.91,delta=.26)
            self.assertEqual(candidates[0]['h'],candidates[1]['h'])

    def test_floating_signs_and_lost_ownership(self):
        e=retail(20,1.)
        e.semantic[-30:]=2
        self.assertEqual(frontage(e),[])
        e=retail(20,1.)
        e.valid[-60:]=False
        self.assertEqual(frontage(e),[])

    def test_no_photographic_jambs(self):
        e=retail(20,1.)
        e.image[:]=100
        self.assertEqual(frontage(e),[])
