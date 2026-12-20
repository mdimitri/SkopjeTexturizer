"""Lightweight offline checks. No capture files or rasterizer required."""
import math
import unittest
from tools.check_jane_attachments import isolated
from photogrammetry.surveys.jane_sandanski import family11, family12, family13


class JaneFamilies(unittest.TestCase):
    def test_sites(self):
        keys = set()
        for recipe in (family11, family12, family13):
            self.assertEqual(recipe.PLANS.keys(), recipe.VIEWS.keys())
            for num, (key, w, d, n, bearing) in recipe.PLANS.items():
                with self.subTest(key=key):
                    self.assertNotIn(key, keys)
                    keys.add(key)
                    self.assertEqual(len(set(recipe.VIEWS[num])), 3)
                    model = recipe.build(num)
                    self.assertEqual(isolated(model), [])
                    self.assertTrue(recipe.build(num, width=w, depth=d, levels=n, stage=4)==model)
                    self.assertTrue(recipe.build(num, changes=0)!=recipe.build(num, changes=4))
                    self.assertTrue(recipe.build(num, stage=3)!=model)
                    self.assertTrue(any(r[7]=='pane' for r in model))
                    self.assertTrue(all(min(r[3:6])>0 and all(map(math.isfinite,r[:6])) for r in model))
                    roofs = [r[11] for r in model if r[7]=='roofMesh']
                    self.assertTrue(roofs)
                    for roof in roofs:
                        self.assertEqual(len(roof['xyz']), len(roof['colors'])*9)
                        self.assertTrue(all(map(math.isfinite,roof['xyz'])))
                    revised=recipe.build(num,stage=5)
                    self.assertTrue(revised!=model)
                    self.assertEqual(isolated(revised,details=True),[])
                    for invalid in [dict(width=0),dict(depth=0),dict(levels=0),dict(width=1),dict(depth=2),dict(levels=1),dict(changes=5),dict(stage=6)]:
                        with self.assertRaises(ValueError):
                            recipe.build(num,**invalid)
