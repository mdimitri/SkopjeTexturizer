import unittest
from photogrammetry.surveys.jane_sandanski.frame_blocks import PLANS, build

class FrameReview(unittest.TestCase):
    def test_runs_and_roofs(self):
        for number in PLANS:
            for width,depth in [(None,None),(45,19),(135,42)]:
                with self.subTest(number=number,width=width,depth=depth):
                    rows=build(number,width=width,depth=depth)
                    wings=[r for r in rows if r[7]=='wing']
                    for left,right in zip(wings,wings[1:]):
                        self.assertAlmostEqual(left[0]+left[3]/2,right[0]-right[3]/2,places=4)
                        self.assertLess(abs(left[2]-right[2]),(left[5]+right[5])/2)
                    mesh,=[r[-1] for r in rows if r[7]=='roofMesh']
                    self.assertEqual(len(mesh["colors"]),24*(len(wings)+2))
                    self.assertEqual(len(mesh["xyz"]),9*len(mesh["colors"]))
                    self.assertEqual(sum(r[7]=="projecting end" for r in rows),2)
                    self.assertEqual(sum(r[7]=="stair room" for r in rows),
                                     sum(r[7]=="stair tower" for r in rows))
                    self.assertTrue(all(r[5]<1.7 for r in rows if r[7]=='slab'))
