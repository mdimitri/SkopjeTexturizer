import unittest
from types import SimpleNamespace
import numpy as np
from backend.facade_semantics import foliage_mask
from backend import facade_fitter_v2 as fit


class Features(unittest.TestCase):
    def test_paint(self):
        im = np.full((32,32,3), [145,163,138], np.uint8)
        self.assertFalse(foliage_mask(im).any())
        im[:] = [60,130,45]
        self.assertTrue(foliage_mask(im).all())
        self.assertFalse(foliage_mask(im, SimpleNamespace(bg_prob=np.zeros((32,32)), wall_prob=np.ones((32,32)))).any())

    def test_terracotta(self):
        col = fit._sample_vivid_parapet_color(np.float32([[200]*3]*80 + [[165,85,58]]*20))
        self.assertGreater(col[0]-col[2], 90)

    def relief(self, depth):
        from unittest.mock import patch
        from backend import facade_volumetrics_v2 as vol
        h,w = depth.shape
        with patch.object(vol._DEPTH_ESTIMATOR,"predict",return_value=depth):
            return vol.estimate_volumetric_relief_v2(SimpleNamespace(length=24), [], [],
                np.full((h,w,3),170), np.ones((h,w),bool), list(range(0,h+1,30)),
                np.zeros(w),np.zeros(h),18,6)

    def test_depth(self):
        depth = np.zeros((180,240),np.float32)
        self.assertFalse(self.relief(depth))
        depth[:,80:160] = .8
        self.assertTrue(any(r.offset_m >= 1.5 for r in self.relief(depth)))

    def test_skyline(self):
        from unittest.mock import patch
        face = SimpleNamespace(pieces=[],relief_sections=[])
        mask = np.zeros((378,280), bool)
        mask[90:] = True
        mask[:125,90:190] = False
        rgb = np.repeat(np.where(mask,100,230)[:,:,None],3,axis=2)
        with patch("backend.facade_reconstructor._extended_walls",return_value=[(1,SimpleNamespace(id="cam"),rgb,mask)]):
            spans = fit._skyline_spans(face,[],20,None,[180]*3)
            self.assertGreaterEqual(len(spans),3)
            self.assertGreater(spans[0].left_m,spans[1].left_m)

    def test_terraces(self):
        depth = np.repeat(np.float32([.1,.45,.8]),60)[:,None]*np.ones((1,240),np.float32)
        tiers = self.relief(depth)
        self.assertEqual(len(tiers),2)
        self.assertLess(tiers[0].offset_m,tiers[1].offset_m)
        self.assertEqual(tiers[0].v0,tiers[1].v1)

    def test_arch(self):
        y,x = np.indices((50,80))
        im = np.where(y<28*(1-np.sqrt(1-(x/39.5-1)**2)),220,45)
        self.assertGreater(fit._arch_rise(im,im>0),.4)
        self.assertFalse(fit._arch_rise(np.where(y<10,220,45),im>0))

    def test_hidden(self):
        from backend.facade_context_v2 import _hidden
        f = SimpleNamespace(_visibility_v2=np.indices((40,40))[0]<24)
        self.assertTrue(_hidden(f,.5,.15,.1,.1))
        self.assertFalse(_hidden(f,.5,.8,.1,.1))

    def test_module(self):
        from backend.facade_context_v2 import _fill_gaps
        from backend.models import FacadeElementPlacement
        e = FacadeElementPlacement(id="a",model_id="grid-Window",category="Window",family="window",
            facade_index=0,u=.25,v=.6,width=2,height=2,depth=.1,color_rgb=[120]*3,source="fitted")
        b = SimpleNamespace(id="b",facade_elements=[],height=10)
        f = SimpleNamespace(length=40,index=0,pieces=[])
        donor = SimpleNamespace(facade_elements=[e],height=10)
        df = SimpleNamespace(length=20,index=0)
        self.assertEqual(_fill_gaps(b,f,donor,df,True),2)
        self.assertEqual(_fill_gaps(b,f,donor,df,True),0)
        self.assertEqual([x.width for x in b.facade_elements],[2,2])

    def test_palette(self):
        from backend.facade_context_v2 import _consensus
        voters = [SimpleNamespace(rgb=[v]*3,mean_coverage=.8) for v in (190,200,40)]
        self.assertEqual(_consensus(voters,"rgb").tolist(),[195]*3)
