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
