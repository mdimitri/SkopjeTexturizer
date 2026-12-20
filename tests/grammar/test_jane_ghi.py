"""One initial study and five revisions per site. No local captures required."""
from importlib import import_module
import math
import unittest
from tools.check_jane_attachments import isolated


class JaneNextTwelve(unittest.TestCase):
    def test_revision_history(self):
        seen=set()
        for fid in (20,21,22):
            model=import_module(f'photogrammetry.surveys.jane_sandanski.family{fid}')
            self.assertEqual(len(model.PLANS),4)
            for num,(osm,w,d,n,deg) in model.PLANS.items():
                with self.subTest(osm=osm):
                    self.assertNotIn(osm,seen)
                    seen.add(osm)
                    self.assertEqual(len(set(model.VIEWS[num])),3)
                    previous=None
                    for stage in range(1,7):
                        current=model.build(num,stage=stage)
                        self.assertTrue(current and current!=previous,stage)
                        previous=current
                    self.assertTrue(current==model.build(num))
                    self.assertTrue(current==model.build(num,width=w,depth=d,levels=n,changes=2,stage=6))
                    self.assertEqual(isolated(current,details=True),[])
                    self.assertTrue(any(row[7]=='pane' for row in current))
                    for row in current:
                        self.assertTrue(min(row[3:6])>0 and all(map(math.isfinite,row[:6])))
                        if row[7]=='roofMesh':
                            self.assertEqual(len(row[11]['xyz']),9*len(row[11]['colors']))
                            self.assertTrue(all(map(math.isfinite,row[11]['xyz'])))
                    for option in (dict(levels=2.5),dict(width=-1),dict(depth=-1),dict(changes=6)):
                        with self.assertRaises(ValueError):
                            model.build(num,**option)
        self.assertEqual(len(seen),12)
