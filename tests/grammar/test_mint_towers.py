import unittest
from itertools import product
from photogrammetry.surveys.jane_sandanski.mint_towers import PLANS, build


class MintTowers(unittest.TestCase):
    def test_native(self):
        for num in PLANS:
            rows=build(num)
            tags=[r[7] for r in rows]
            self.assertEqual(tags.count("orange shade"),int(num==29))
            self.assertEqual(tags.count("terrace roof"),6)
            self.assertEqual(tags.count("door"),2)
            self.assertEqual(tags.count("attic cap"),3)
            self.assertFalse({"logo","sign","letter"}.intersection(tags))

    def test_adjustment(self):
        for num,w,d,n,c in product(PLANS,[15,48],[15,40],[5,24],[0,4]):
            rows=build(num,w,d,n,c)
            self.assertEqual(sum(r[7]=="attic" for r in rows),round(w/19.6))
            self.assertTrue(all(min(r[3:6])>0 for r in rows))
            self.assertTrue(all(min(r[3],r[5])<=1.7 for r in rows if r[7]=="slab"))

    def test_refined_sections(self):
        for num in PLANS:
            rows=build(num,stage=3)
            def parts(tag):
                return [r for r in rows if r[7]==tag]
            self.assertEqual(len(parts("attic return")),2)
            self.assertEqual(len(parts("light")),2)
            self.assertEqual(len(parts("intercom")),2)
            self.assertEqual(len(parts("handrail")),4)
            self.assertEqual(len(parts("roof light")),int(num==29))
            self.assertEqual(len(parts("top awning")),2*int(num==29))
            self.assertGreater(len({r[5] for r in parts("terrace roof")}),2)
            self.assertGreater(len({r[5] for r in parts("slab") if r[3]>2.5}),2)
            for tag in ("attic cap","terrace roof"):
                for x in {r[0] for r in parts(tag)}:
                    group=sorted((r for r in parts(tag) if r[0]==x),key=lambda r:r[2])
                    self.assertEqual(len(group),3)
                    for left,right in zip(group,group[1:]):
                        self.assertAlmostEqual(left[2]+left[5]/2,right[2]-right[5]/2,places=4)
