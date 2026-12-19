import unittest
from itertools import product
from photogrammetry.surveys.jane_sandanski.gallery_blocks import build, PLANS


class GalleryBlocks(unittest.TestCase):
    def test_composition(self):
        for number in PLANS:
            rows=build(number)
            def tagged(tag):
                return [r for r in rows if r[7]==tag]
            self.assertEqual(len(tagged('gallery wing')),4)
            self.assertEqual(len(tagged('cross wing')),2)
            self.assertEqual(len(tagged('dormer')),4 if number==67 else 2)
            self.assertEqual(len(tagged('attic')),int(number==67))
            self.assertTrue(all(r[2]*(1 if number==67 else -1)>0 for r in tagged('sign')))
            mesh=tagged("roofMesh")[0][-1]
            self.assertEqual(len(mesh["xyz"]),9*len(mesh["colors"]))

    def test_module_count_and_balconies(self):
        for num,w,d,n,c in product(PLANS,[32,110],[16,36],[5,18],[0,4]):
            rows=build(num,w,d,n,c)
            self.assertEqual(sum(r[7]=="cross wing" for r in rows),round(w/28.5))
            self.assertTrue(all(r[5]<=1.7 for r in rows if r[7]=="slab"))
            self.assertTrue(all(min(r[3:6])>0 for r in rows))
