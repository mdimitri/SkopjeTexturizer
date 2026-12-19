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

    def test_unbranded_materials_and_light_ids(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from backend.facade_atlas.tower_asset import export
        from tools.novo_lighting import unpack, verify
        with TemporaryDirectory() as tmp:
            for number in PLANS:
                rows=build(number,stage=3)
                banned={"sign","letter","roof badge","roof sign","sign support","logo"}
                self.assertFalse(banned.intersection(r[7] for r in rows))
                path=Path(tmp)/(number+".glb")
                meta=export(path,rows)
                raw=path.read_bytes()
                info=verify(raw,dict(boxes=rows,asset=meta))
                self.assertEqual(info["windows"],sum(r[7]=="pane" for r in rows))
                doc,_=unpack(raw)
                parts=doc["meshes"][0]["primitives"]
                self.assertEqual(len(parts),3)
                offset=0
                for part in parts:
                    a=doc["accessors"][part["indices"]]
                    self.assertEqual(a["byteOffset"],offset)
                    offset+=4*a["count"]
                self.assertEqual(offset,meta["triangles"]*12)
                self.assertTrue(any(m["pbrMetallicRoughness"]["roughnessFactor"]<.3
                                    for m in doc["materials"]))
