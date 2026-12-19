import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from backend.facade_atlas import multiview as mv
from backend.facade_atlas.tower_asset import export


def view(idx,x,face=0):
    return dict(idx=idx,camera=dict(x=x,z=1),osm="osm_42",face=face,incidence=1.,
                coverage=.9,correlation=.5,pitch=2.9,pixels=90000,
                bays=dict(confidence=1.),ring=[[0,0],[20,0],[20,24],[0,24]])


class BuildingTest(unittest.TestCase):
    def test_repeat_without_paired_ledge_evidence(self):
        v=view(1,0)
        v["pitch"]=3.
        marks=[dict(y=j*3.,support=.72,contrast=55) for j in range(3)]
        v["bays"]["spans"]=[dict(ledges=marks),dict(ledges=[]),dict(ledges=[])]
        self.assertFalse(mv.paired_support(v))
        v["bays"]["spans"][2]["ledges"]=marks
        self.assertTrue(mv.paired_support(v))
        for m in marks:m["contrast"]=4
        self.assertFalse(mv.paired_support(v))

    def test_duplicates_and_other_faces(self):
        items=[view(1,0),view(2,.5),view(3,0,1),view(4,4)]
        self.assertEqual([v["idx"] for v in mv.distinct(items)],[1,3,4])

    def test_physical_edges_follow_edited_outline(self):
        a,b=view(1,0),view(2,5,3)
        b["ring"]=(np.roll(np.array(b["ring"]),-1,axis=0)*1.3+3).tolist()
        mv.align_faces([a,b])
        self.assertEqual(b["face"],0)
        self.assertEqual(b["originalFace"],3)
        self.assertEqual(b["ring"][0],[3.,3.])

    def test_nearby_geometry_required(self):
        a=mv.descriptor(view(1,0)["ring"])
        neighbors=mv.peers({"a":a,"b":dict(a,center=[42,30]),"c":dict(a,center=[601,12]),
                           "d":dict(a,widths=[42,36,42,36])},"a")
        self.assertEqual([r["osm"] for r in neighbors],["b"])
        self.assertIsNone(mv.descriptor([[0,0],[21,0],[21,3],[0,3]]))

    def test_draft_geometry_and_export(self):
        m=dict(widths=[25,22,25,22],grid=dict(levels=12,step=1,base=.1,pitch=3.),
               faces=[dict(levels=12-i%2,panels={},span=.63,core=.22,brick=True,source="single") for i in range(4)])
        mv.patches(m,dict(levels=13,pitch=2.95,faces={"1":dict(recess=1.2)}))
        self.assertEqual([f["levels"] for f in m["faces"]],[13,12,13,12])
        self.assertTrue(m["faces"][1]["manual"])
        boxes=mv.geometry(m)
        self.assertLess(len(mv.geometry(m,1)),len(boxes))
        self.assertEqual({q[8] for q in boxes if q[7]=="slab"},{0,1,2,3})
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"test.glb"
            result=export(path,boxes)
            self.assertEqual(path.read_bytes()[:4],b"glTF")
            self.assertEqual(result["triangles"],12*len(boxes))
            self.assertFalse(path.with_suffix(".tmp").exists())
