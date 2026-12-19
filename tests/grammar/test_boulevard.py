import unittest
from itertools import product
from photogrammetry.surveys.jane_sandanski.boulevard import PLANS, build


class Boulevard(unittest.TestCase):
    def test_address_details(self):
        for number in PLANS:
            rows=build(number)
            tags=[r[7] for r in rows]
            self.assertTrue("pane" in tags and "entrance" in tags)
            self.assertEqual("tower" in tags,number=="111")
            self.assertEqual("stair drum" in tags,number=="109A")
            self.assertEqual("rear porch" in tags,number=="113")
            self.assertEqual("lantern panel" in tags,number!="109A")
            self.assertGreater(tags.count("pane"),sum(r[7]=="pane" for r in build(number,stage=1)))

    def test_edit_range(self):
        for num,w,d,n,c in product(PLANS,[32,95],[16,36],[3,12],[0,4]):
            rows=build(num,w,d,n,c)
            self.assertTrue(all(min(r[3:6])>0 for r in rows))
            for r in rows:
                if r[7]=="roofMesh":
                    self.assertEqual(len(r[-1]["xyz"]),9*len(r[-1]["colors"]))
