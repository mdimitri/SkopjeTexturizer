"""Paired towers share a coordinate system, but have independent recipes."""
import unittest
from tools.check_jane_attachments import isolated
from photogrammetry.surveys.jane_sandanski.paired_towers import build, PLANS


class PairedTowerTests(unittest.TestCase):
    def test_rounds_change_model(self):
        for number in PLANS:
            with self.subTest(number=number):
                prior=build(number,stage=1)
                for stage in (2,3,4,5):
                    model=build(number,stage=stage)
                    self.assertTrue(model!=prior)
                    self.assertTrue(any(r[7]=="pane" for r in model))
                    surfaces=[r[11] for r in model if r[7]=="roofMesh"]
                    self.assertTrue(surfaces)
                    for surface in surfaces:
                        self.assertEqual(len(surface['xyz']),len(surface['colors'])*9)
                    prior=model
                self.assertTrue(prior==build(number))
                self.assertEqual(isolated(prior), [])

    def test_adjustment_contract(self):
        for number in PLANS:
            with self.subTest(number=number):
                for invalid in [dict(width=15),dict(depth=41),dict(levels=26),dict(changes=5),dict(stage=6)]:
                    with self.assertRaises(ValueError):
                        build(number,**invalid)
                by_width=[build(number,width=w,levels=7) for w in [16,48]]
                self.assertGreater(len(by_width[1]),len(by_width[0]))
                for model in by_width:
                    self.assertTrue(all(min(row[3:6])>0 for row in model))
                self.assertTrue(build(number,changes=0)!=build(number,changes=4))
