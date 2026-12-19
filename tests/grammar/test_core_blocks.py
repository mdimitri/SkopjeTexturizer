import unittest
from photogrammetry.surveys.jane_sandanski.core_blocks import PLANS, build


class CoreBlockTests(unittest.TestCase):
    def test_two_wings(self):
        for number in PLANS:
            rows=build(number)
            cores=[r for r in rows if r[7]=='shaft']
            self.assertEqual(len(cores),4)
            self.assertTrue(all(r[2]*(1 if number==74 else -1)>0 for r in cores))
            self.assertEqual(sum(r[7]=='attic grille' for r in rows),16)
            self.assertEqual(sum(r[7]=='head' for r in rows),4)
            self.assertEqual(sum(r[7]=='wing' for r in rows),2)
            self.assertEqual(rows[-1][7],'roofMesh')

    def test_adjustment(self):
        for number in PLANS:
            for w,count in ((42,2),(124,6)):
                rows=build(number,width=w,changes=0)
                self.assertEqual(sum(r[7]=='shaft' for r in rows),count)
                self.assertFalse(any(r[7] in ('blind','planter','compressor') for r in rows))
                self.assertTrue(all(r[5]<=1.55 for r in rows if r[7]=='slab'))

    def test_refined_junctions(self):
        for number in PLANS:
            rows=build(number)
            tags=[r[7] for r in rows]
            self.assertEqual(tags.count("head flashing"),4)
            self.assertEqual(tags.count("dormer ridge"),16)
            self.assertEqual(tags.count("portal"),8)
            self.assertEqual(tags.count("pull"),16)
            self.assertEqual(tags.count("light"),8)
            self.assertEqual(tags.count("projecting wall"),16)
            mesh=rows[-1][11]
            self.assertEqual(len(mesh["xyz"]),9*len(mesh["colors"]))
            self.assertEqual(mesh["colors"].count("#777571"),64)
            for x,y,z,a,b,c,_,tag,*rest in rows:
                if tag=="projecting wall":
                    self.assertLess(c,1.49)
                if tag=="slab":
                    self.assertLessEqual(c,1.55)
            self.assertFalse(any(r[7]=="infill" for r in build(number,changes=0)))
