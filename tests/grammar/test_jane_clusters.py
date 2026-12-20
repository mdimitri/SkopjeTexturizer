"""Source-only regression tests for Jane Sandanski review groups."""
import unittest
from photogrammetry.surveys.jane_sandanski import family14, family15, family16
from photogrammetry.surveys.jane_sandanski import family17, family18, family19
from tools.check_jane_attachments import isolated


class JaneClusters(unittest.TestCase):
    def test_sites_under_review(self):
        seen={row[0] for recipe in (family14,family15,family16) for row in recipe.PLANS.values()}
        for recipe in (family17,family18,family19):
            for number,(key,w,d,n,deg) in recipe.PLANS.items():
                with self.subTest(key=key):
                    self.assertNotIn(key,seen)
                    seen.add(key)
                    self.assertEqual(len(set(recipe.VIEWS[number])),3)
                    model=recipe.build(number)
                    self.assertTrue(model==recipe.build(number,w,d,n,2,4))
                    second=recipe.build(number,stage=2)
                    third=recipe.build(number,stage=3)
                    self.assertTrue(model!=third)
                    self.assertTrue(third!=second)
                    self.assertTrue(second!=recipe.build(number,stage=1))
                    self.assertTrue(any(row[7]=='pane' for row in model))
                    self.assertTrue(all(min(row[3:6])>0 for row in model))
                    self.assertEqual(isolated(model,details=True),[])
        self.assertEqual(len(seen),22)

    def test_native(self):
        seen=set()
        for recipe in (family14,family15,family16):
            for number,(key,w,d,n,deg) in recipe.PLANS.items():
                with self.subTest(key=key):
                    self.assertNotIn(key,seen)
                    seen.add(key)
                    self.assertEqual(len(set(recipe.VIEWS[number])),3)
                    model=recipe.build(number)
                    self.assertTrue(model==recipe.build(number,w,d,n,2,4))
                    self.assertTrue(model!=recipe.build(number,stage=3))
                    self.assertTrue(any(row[7]=='pane' for row in model))
                    self.assertTrue(all(min(row[3:6])>0 for row in model))
                    self.assertEqual(isolated(model,details=True),[])
                    for bad in (dict(width=0),dict(depth=0),dict(levels=2.5),dict(changes=6)):
                        with self.assertRaises(ValueError):
                            recipe.build(number,**bad)
        self.assertEqual(len(seen),10)

    def test_site_constraints(self):
        self.assertEqual(len({record[4] for record in family14.PLANS.values()}),1)
        self.assertLess(family16.PLANS[110][3],family16.PLANS[112][3])
        self.assertGreater(family15.PLANS[36][1],family15.PLANS[34][1])
