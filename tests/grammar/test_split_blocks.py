import unittest
from photogrammetry.surveys.jane_sandanski.split_blocks import PLANS, build


class SplitBlockTests(unittest.TestCase):
    def test_roof_and_slot(self):
        palettes=[]
        for number in PLANS:
            rows=build(number)
            bars=[r for r in rows if r[7]=='bar']
            self.assertEqual(len(bars),8)
            self.assertTrue(all(abs(r[2])-r[5]/2>=1.089 for r in bars))
            self.assertEqual(sum(r[7]=='gable' for r in rows),2)
            self.assertEqual(sum(r[7]=='portal' for r in rows),2)
            self.assertEqual(rows[-1][7],'roofMesh')
            mesh=rows[-1][11]
            self.assertEqual(len(mesh['xyz']),9*len(mesh['colors']))
            palettes.append(tuple(mesh['colors']))
        self.assertEqual(len(set(palettes)),3)

    def test_semantic_width(self):
        for number in PLANS:
            low=build(number,width=34)
            high=build(number,width=80)
            self.assertGreater(sum(r[7]=='bar' for r in high),sum(r[7]=='bar' for r in low))
            for rows in (low,high):
                self.assertTrue(all(max(r[3],r[5])<=3.28 for r in rows if r[7]=='slab'))
                self.assertTrue(all(min(r[3:6])>0 for r in rows))

    def test_refined_sections(self):
        front=[]
        for number in PLANS:
            rows=build(number)
            tags=[r[7] for r in rows]
            for tag in ('valley','flashing','gable apron','picket','stair panel','infill'):
                self.assertIn(tag,tags)
            self.assertEqual(tags.count('light'),2)
            self.assertEqual(tags.count('step'),6)
            self.assertTrue(all(r[1]-r[4]/2>=2.94 for r in rows if r[7]=='stair core'))
            front.append(next(r[0] for r in rows if r[7]=='portal' and r[2]>0))
            self.assertFalse(any(r[7] in ('infill','awning','planter') for r in build(number,changes=0)))
        self.assertEqual(len(set(front)),3)
