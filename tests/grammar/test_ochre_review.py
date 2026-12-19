import unittest
from shapely.geometry import box
from shapely.ops import unary_union
from photogrammetry.surveys.jane_sandanski.ochre import PLANS, build


class OchreReview(unittest.TestCase):
    def test_roof_support(self):
        for number in PLANS:
            for width, depth in [(None,None),(20,19),(48,40)]:
                with self.subTest(number=number,width=width,depth=depth):
                    rows=build(number,width=width,depth=depth,stage=3)
                    volumes=[b for b in rows if b[7]=='structural volume']
                    rects=[box(*(round(v,5) for v in (x-w/2,z-d/2,x+w/2,z+d/2)))
                           for x,y,z,w,h,d,*_ in volumes]
                    footprint=unary_union(rects)
                    self.assertEqual(footprint.geom_type,"Polygon")
                    self.assertAlmostEqual(sum(r.area for r in rects),footprint.area,places=3)
                    self.assertLess(footprint.area,footprint.envelope.area*.97)
                    mesh,=[b[11] for b in rows if b[7]=='roofMesh']
                    self.assertEqual(len(mesh["colors"]),12*len(volumes))
                    self.assertEqual(len(mesh["xyz"]),9*len(mesh["colors"]))
                    for i,b in enumerate(volumes):
                        cap=mesh["xyz"][108*i:108*(i+1)]
                        self.assertAlmostEqual(min(cap[1::3]),b[1]+b[4]/2,places=4)
                    self.assertEqual(sum(r[7]=="step" for r in rows),{61:3,63:4,65:6}[number])
                    self.assertEqual(sum(r[7]=="service bridge" for r in rows),1)
