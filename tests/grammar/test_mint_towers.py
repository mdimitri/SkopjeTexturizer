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
