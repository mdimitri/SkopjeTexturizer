import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from backend.facade_atlas import api, envelope, heights, ownership, store, worker


class HeightBounds(unittest.TestCase):
    def setUp(self):
        # 10 px/m, 8 m prior. The top of the photograph is 17 m above street.
        plane=np.array([[10,0,20],[0,10,90],[0,0,1.]],float)
        self.walls=[("a",SimpleNamespace(index=0,length=12),8,"assumed",plane)]
        self.ids=np.zeros((100,80),np.uint16)
        self.ids[45:85,10:70]=1
        self.z=np.full(self.ids.shape,np.inf)
        self.z[self.ids>0]=1
        self.mask=np.zeros((200,160),np.uint8)
        self.mask[:170,20:140]=255

    def resolve(self,prior=8):
        return heights.resolve_height(self.mask,self.ids,self.z,self.walls,"a",prior,False)

    def test_crop_extends_without_claiming_roof_or_shortening_taller_prior(self):
        self.mask[:,79:81]=0
        result=self.resolve()
        self.assertEqual(result["kind"],"minimum")
        self.assertEqual(result["minimum"],17)
        self.assertTrue(result["accepted"])
        self.assertFalse(self.resolve(23)["accepted"])

    def test_reject_detached_strip_and_nearer_wall(self):
        self.mask[35:90]=0
        self.assertFalse(self.resolve()["accepted"])
        self.mask[:90,20:140]=255
        self.ids[:45]=2
        self.z[:45]=.45
        self.assertFalse(self.resolve()["accepted"])

    def test_narrow_spire_cannot_extend_facade(self):
        self.mask[:90]=0
        self.mask[:90,70:78]=255
        self.assertFalse(self.resolve()["accepted"])

    def test_partial_facade_can_supply_a_lower_bound(self):
        for x in range(20,140):
            self.mask[:10+(x-20)//2,x]=0
        result=self.resolve()
        self.assertEqual(result["boundary"],"partial")
        self.assertGreater(result["minimum"],10)
        self.assertLess(result["minimum"],16)


class GeometrySearch(unittest.TestCase):
    def setUp(self):
        import torch
        old=torch.get_num_threads()
        torch.set_num_threads(1)
        self.addCleanup(torch.set_num_threads,old)
        self.cam=dict(width=480,height=300,x=0,y=2.5,z=0,fov=90,yaw=0,pitch=0,roll=0)
        self.base=[[-7,18],[7,18],[7,26],[-7,26]]
        scene=ownership.Scene({"building":(self.base,"house",10,"assumed")},[],"cpu")
        self.walls,roofs=scene.nearby(self.cam,"building",dict(building_height_m=10))
        self.ids,self.depth=ownership.raster(self.cam,self.walls,roofs,"cpu")
        self.mask=np.zeros((300,480),np.uint8)
        self.mask[50:184,157:324]=255

    def solve(self):
        image=np.repeat(self.mask[:,:,None],3,2)
        return envelope.solve(image,self.mask,self.ids,self.depth,self.walls,"building",self.base,
                              self.cam,10,True,True,"cpu")

    def test_locked_camera_and_visible_width(self):
        result=self.solve()
        json.dumps(result,allow_nan=False)
        self.assertTrue(result["accepted"])
        self.assertFalse(result["depth_visible"])
        best=result["alternatives"][0]
        self.assertGreater(best["score"],result["before"])
        self.assertAlmostEqual(np.ptp(np.array(best["footprint"])[:,0]),12.5,delta=.45)
        for k,v in best["camera"].items():
            self.assertEqual(v,self.cam[k])
        self.assertEqual(self.base[0],[-7,18])

    def test_no_evidence_retains_prior(self):
        self.mask.fill(0)
        self.assertFalse(self.solve()["accepted"])

    def test_repetition_is_masked(self):
        import torch
        y,x=torch.meshgrid(torch.arange(144),torch.arange(120),indexing="ij")
        image=((y%15<7)&(x%9<4)).float()[None]*150
        evidence=envelope._architectural(image,image>=0,torch)[0].tolist()
        self.assertAlmostEqual(evidence[1],3)
        self.assertAlmostEqual(evidence[3],1.8,places=5)
        self.assertEqual(envelope._architectural(image,image<0,torch)[0,0].item(),0)


class SurveyScale(unittest.TestCase):
    def test_manifest_extension_preserves_prefix_and_holdout(self):
        rows=[dict(idx=str(i),osm_building_id=str(i%4)) for i in range(18)]
        pilot=[(rows[3],"Random")]
        queue=worker.extend_pilot(pilot,rows,["2"],15)
        self.assertEqual(queue[0],pilot[0])
        self.assertEqual(len(queue),14)
        self.assertEqual(len({r["idx"] for r,_ in queue}),14)
        self.assertFalse(any(r["osm_building_id"]=="2" for r,_ in queue))

    def test_changed_rows_and_final_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(store,"HOME",Path(tmp)),patch.object(api,"alive",return_value=True):
            store.init()
            with closing(store.connect()) as db:
                db.execute("insert into jobs(dataset,state,updated) values('sample','running',1)")
                db.executemany("insert into frames(job,idx,status,file) values(1,?,'queued','file')",[(0,),(1,)])
                db.commit()
                before=api.status()
                self.assertEqual(len(before["frames"]),2)
                for state in ("masked","failed"):
                    db.execute("update frames set status=? where idx=1",(state,))
                    db.commit()
                    after=api.status(cursor=before["cursor"])
                    self.assertTrue(after["patch"])
                    self.assertEqual([r["status"] for r in after["frames"]],[state])
                    before=after
                self.assertEqual(api.status(cursor=before["cursor"])["frames"],[])
                db.execute("update jobs set state='complete'")
                db.commit()
                self.assertEqual(len(api.status(cursor=before["cursor"])["frames"]),2)
