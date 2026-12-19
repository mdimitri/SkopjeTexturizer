import unittest
from photogrammetry.surveys.jane_sandanski.brick_towers import build, plans

class TowerReview(unittest.TestCase):
    def test_native(self):
        for number in plans:
            with self.subTest(number=number):
                rows=build(number,stage=3)
                tags=[r[7] for r in rows]
                self.assertEqual(tags.count("ramp"),int(number==72))
                self.assertEqual(tags.count("upper terrace"),0 if number==72 else 4)
                self.assertEqual(tags.count("door stile"),4)
                self.assertIn("rail",tags)
                self.assertIn("infill",tags)
                roof=rows[tags.index("roofMesh")][11]
                self.assertEqual(len(roof["xyz"]),9*len(roof["colors"]))
                self.assertEqual(roof["colors"].count("#93585c"),4 if number==68 else 0)
                for r in rows:
                    if r[7]=="spine":
                        self.assertGreater(r[1]-r[4]/2,3)
                    if r[7]=="balcony slab":
                        self.assertLessEqual(r[5],2.4)
                self.assertNotEqual(rows,build(number,stage=2))
