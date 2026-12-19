import unittest
from unittest.mock import Mock

import numpy as np

from backend.facade_atlas import api, foreground


class ForegroundTests(unittest.TestCase):
    def setUp(self):
        self.mask = np.full((100,160),255,np.uint8)
        self.labels = np.ones_like(self.mask,np.uint16)
        self.z = np.full_like(self.labels,2200)
        self.prediction = np.full(self.mask.shape,3.,np.float32)

    def reject(self):
        return foreground.rejection(self.mask,self.labels,self.z,self.prediction)

    def test_default_and_original_mask(self):
        self.assertFalse(api.Options(dataset="test",scope=64,workers=2,batch=1).foreground)
        self.assertFalse(self.reject().any())
        self.prediction[60:90,50:100]=8
        self.mask[60:70]=0
        expected = np.zeros_like(self.mask)
        expected[70:90,50:100]=255
        np.testing.assert_array_equal(self.reject(),expected)
        self.assertEqual(self.mask[80,60],255)

    def test_slanted_wall_neighbour_and_small_detail(self):
        self.labels[:,100:]=2
        self.z[:,:100]=np.linspace(1600,3200,100).astype(np.uint16)
        self.prediction[:,:100]=1+6000/self.z[:,:100].astype(np.float32)
        self.prediction[:,100:]=9
        self.prediction[12:14,12:14]=10
        self.prediction[20:40,30:42]+=.25
        self.assertFalse(self.reject().any())

    def test_rejected_region_is_removed_before_observation(self):
        self.prediction[60:90,50:100]=8
        scene = Mock()
        scene.observe.return_value=(None,None,None,{"metadata":"{}"})
        ref = {"labels":foreground.encode(".png",self.labels),"depth":foreground.encode(".png",self.z)}
        result = foreground.observe(scene,("p",None,self.mask),self.prediction,ref)
        self.assertEqual(scene.observe.call_args.args[2][80,60],0)
        self.assertIn("1500",result[3]["metadata"])
        self.assertTrue(result[3]["rejected"])
