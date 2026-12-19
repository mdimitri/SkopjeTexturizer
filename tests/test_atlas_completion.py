import unittest
from copy import deepcopy
import numpy as np
from backend.facade_atlas.completion import complete,overlaps
from backend.facade_atlas.structure import Field


def fixture():
    geometry=dict(camera=dict(x=10,y=7,z=-18),wall=dict(width=20,height=18,face=0),
                  footprint=[[0,0],[20,0],[20,5],[0,5]])
    mask=np.full((360,400),255,np.uint8)
    parts=[dict(x=0,y=0,w=20,h=18,role="masonry")]
    for x in (2,6,10,14,18):
        for floor in range(1,6):
            parts.append(dict(x=x-1,y=floor*3+.4,w=2,h=2,role="opening",type="window.local",
                              rail=False,color="#394150",bay=str(x),cell=f"{x}-{floor}",plane=0,d=.1))
    return geometry,parts,mask


class CompletionTests(unittest.TestCase):
    def test_commercial_header_needs_two_agreeing_nearby_glazed_bays(self):
        from backend.facade_atlas.completion import commercial_line
        a=dict(x=0,y=.4,h=4.,w=3.,type="ground.glazing")
        b=dict(a,x=5.)
        self.assertTrue(commercial_line([a,b],14.,3.))
        self.assertFalse(commercial_line([a,b],20.,3.))
        self.assertFalse(commercial_line([a,dict(b,h=5.)],14.,3.))
        self.assertFalse(commercial_line([a,dict(b,type="ground.entry")],14.,3.))
        self.assertFalse(commercial_line([a],4.,3.))

    def test_podium_needs_independent_wide_panels_ending_together(self):
        from backend.facade_atlas.completion import panel_base
        rows=[dict(x=x,y=y,w=4,h=2.9,bay=x,assembly="grid",bars=[.2,.4,.6,.8],transoms=[.5])
              for x in (2,9) for y in (8,11,14)]
        self.assertIsNone(panel_base(rows[:3],3))
        self.assertEqual(panel_base(rows,3),8)
        self.assertIsNone(panel_base(rows[1:],3))
        self.assertIsNone(panel_base([dict(p,rail=True) for p in rows],3))

    def test_base_missing_but_no_new_observation(self):
        g,parts,mask=fixture()
        mask[180:]=0
        kept=[p for p in parts if p["y"]>9 or p["role"]=="masonry"]
        original=deepcopy(kept)
        result=complete(kept,g,3,mask)
        self.assertEqual(kept,original)
        new=result[len(kept):]
        self.assertEqual(sum(p["completion"]=="stack" for p in new),10)
        self.assertEqual(sum(p["type"]=="ground.entry" for p in new),1)
        self.assertTrue(all(p["inferred"] and p["coverage"]==0 for p in new))
        self.assertFalse(any(overlaps(p,q) for p in new for q in result[1:] if p!=q))
        self.assertEqual(result,complete(result,g,3,mask))
        self.assertEqual(kept,complete(kept,g,3,np.ones_like(mask)))

    def test_vertical_hidden_and_visible_blank(self):
        g,parts,mask=fixture()
        kept=[p for p in parts if p.get("bay")!="10"]
        self.assertEqual(kept,complete(kept,g,3,mask))
        mask[:,175:225]=0
        new=complete(kept,g,3,mask)[len(kept):]
        self.assertEqual(sum(p["completion"]=="bay" for p in new),5)
        self.assertTrue(all(p["x"]>=8 and p["x"]<12 for p in new))

    def test_ground_glazing_requires_local_examples(self):
        g,parts,mask=fixture()
        mask[300:,175:]=0
        for x in [2,6]:
            parts.append(dict(parts[1],x=x-1.6,y=.1,h=2.5,w=3.2,type="ground.glazing"))
        new=complete(parts,g,3,mask)[len(parts):]
        self.assertTrue(any(p["completion"]=="display" for p in new))
        self.assertFalse(any(p["x"]<8 for p in new))

    def test_bridge_individual_hole_only_in_supported_wing(self):
        g,parts,mask=fixture()
        parts[0]["relief"]=dict(strips=[],uncertainFrom=12)
        kept=[p for p in parts if p.get("cell") not in ("6-3","18-3")]
        mask[128:178]=0
        new=complete(kept,g,3,mask)[len(kept):]
        self.assertEqual(len(new),1)
        self.assertEqual(new[0]["completion"],"gap")
        self.assertAlmostEqual(new[0]["y"],9.4)

    def test_occluder_cannot_supply_a_structural_edge(self):
        g,_,mask=fixture()
        mask[:,200:]=0
        image=mask.copy()
        field=Field(image,mask,g)
        self.assertEqual(len(field.lines),0)
        self.assertGreater(field.boundary.sum(),0)
        self.assertEqual(field.ridges.max(),0)

    def test_signed_step_requires_seam_and_depth(self):
        g,_,mask=fixture()
        img=mask.copy()
        img[:,200:]=45
        self.assertFalse(Field(img,mask,g).profiles)
        g["wall"]["evidence"]=dict(depth=[0.]*20+[-.12]*20)
        field=Field(img,mask,g)
        def model(z):
            return [dict(relief=dict(strips=[dict(x=0,w=10,projection=0),dict(x=10,w=10,projection=z)]))]
        self.assertTrue(field.plane_checks(model(-2))[0]["matched"])
        self.assertFalse(field.plane_checks(model(2))[0]["matched"])

    def test_independent_slab_offsets_and_hidden_floor(self):
        g,parts,mask=fixture()
        img=np.zeros_like(mask)
        rails=[dict(p,rail=True,d=.1,railHeight=.95,y=p["y"]-.24) for p in parts[1:] if p["bay"]=="10"]
        for p in rails:
            y=round((18-p["y"]-.24+.2)*20)
            img[y-6:y,178:222]=230
        mask[265:]=0
        field=Field(img,mask,g)
        values=field.slabs(rails,(0.,.24))
        self.assertTrue(any(q["fit"][0] is None for q in values))
        result=field.align({"parts":rails},rails)
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result[1]["10"],.24,delta=.12)
