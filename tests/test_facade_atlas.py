"""Exercise job control and restart without loading CUDA or modifying real captures."""
import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from fastapi import HTTPException

from backend.facade_atlas import api, store, survey, worker, ownership


class AtlasTest(unittest.TestCase):
    def test_shared_geometry_does_not_move_second_camera(self):
        base=[[0,0],[6,0],[6,4],[0,4]]
        metadata=json.dumps({"buildings":{"A":{"base":base}}})
        with closing(store.connect()) as db:
            db.execute("insert into jobs(dataset) values('sample')")
            for i in [1,2]:
                db.execute("insert into scenes values(?,1,?,null,null,null)",(str(i),metadata))
                db.execute("insert into frames(job,idx,osm,result_key,mask_key) values(1,?,'A',?,?)",
                           (i,str(i),f'mask{i}'))
            edit=api.Adjustment(idx=1,osm="A",scope="building",height=18,storeys=6,
                                footprint=base,pose=api.Pose(yaw=1,pitch=0,x=0,z=.2))
            api.save_adjustment(db,1,2,edit)
            shared=db.execute("select * from shared_edits").fetchone()
            self.assertEqual(shared["mask_key"],"mask2")
            self.assertEqual(json.loads(shared["settings"])["storeys"],6)
            self.assertEqual([r[0] for r in db.execute("select idx from camera_edits")],[1])
            edit.reset=True
            api.save_adjustment(db,1,3,edit)
            self.assertIsNone(db.execute("select settings from shared_edits where job=3").fetchone()[0])

    def test_review_snapshot_is_explicit_and_versioned(self):
        import base64
        import zlib
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        app=FastAPI()
        app.include_router(api.router)
        client=TestClient(app,base_url="http://localhost",headers={"x-atlas":"local"})
        tree=dict(type="wall",level="face",size=[4,3],children=[
            dict(type="panel",level="cell",size=[4,3],paint="paint",palette={"paint":[16,32,48]})])
        recipe=base64.b64encode(zlib.compress(json.dumps(tree).encode())).decode()
        wall=dict(width=4,height=3)
        result=dict(geometry=dict(wall=wall),candidates=[dict(name="baseline",recipe=recipe)])
        with closing(store.connect()) as db, db:
            db.execute("insert into observations(key,label,description) values('wall',2,?)",(json.dumps(wall),))
            db.execute("insert into drafts values('v','wall',2,?)",(json.dumps(result),))
        path="/atlas/fit/v/wall/2/0"
        original=client.get(path).json()
        self.assertEqual(original["parts"][0]["color"],"#102030")
        body=dict(revision=0,edit=dict(parts=original["parts"],resume=6))
        self.assertEqual(client.post(path,json=body).json()["revision"],1)
        self.assertEqual(client.get("/atlas/fit-library").json(),[])
        self.assertEqual(client.get(path).json()["edit"]["resume"],6)
        self.assertEqual(client.post(path,json=body).status_code,409)
        self.assertEqual(client.get(path+"1").status_code,404)
        body.update(revision=1,publish=dict(kind="Bay",name="A",parts=original["parts"]))
        self.assertEqual(client.post(path,json=body).status_code,200)
        row=client.get("/atlas/fit-library").json()[0]
        self.assertEqual((row["parent"],row["revision"]),("baseline",2))
        frozen=client.get("/atlas/fit-library/"+str(row["id"])).json()
        self.assertEqual(frozen["parts"],original["parts"])
        self.assertEqual(frozen["geometry"]["wall"],wall)
        from backend.main import app as studio
        reader = TestClient(studio)
        self.assertEqual(reader.get("/atlas/fit-library").json(), [row])
        self.assertEqual(reader.get("/atlas/fit-library/"+str(row["id"])).json(), frozen)

        # The custom slot must never overwrite either photo hypothesis or the library.
        result["candidates"].extend(dict(name=n,recipe=recipe) for n in ("Free reading","Hybrid"))
        with closing(store.connect()) as db, db:
            db.execute("update drafts set result=? where key='wall'",(json.dumps(result),))
        custom="/atlas/fit/v/wall/2/3"
        self.assertEqual(client.get(custom).json()["revision"],0)
        edit=dict(parts=original["parts"],seed="1",resume=40,baseline=dict(id="0",loss=30))
        self.assertEqual(client.post(custom,json=dict(revision=0,edit=edit)).status_code,200)
        self.assertEqual(client.get(custom).json()["edit"],edit)
        for index in (1,2):
            self.assertIsNone(client.get("/atlas/fit/v/wall/2/"+str(index)).json()["edit"])
        self.assertEqual(client.get(path).json()["revision"],2)
        self.assertEqual(client.get("/atlas/fit/v/wall/2/5").status_code,404)

    def test_batch_respects_pins_exclusions_and_saved_walls(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        app=FastAPI()
        app.include_router(api.router)
        client=TestClient(app,base_url="http://localhost",headers={"x-atlas":"local"})
        with closing(store.connect()) as db, patch.object(api.search_api,"current",return_value="v"), \
                patch.object(api.search_api.subprocess,"Popen",return_value=SimpleNamespace(pid=123)):
            db.execute("insert into jobs(dataset) values('sample')")
            for i in [1,2,3]:
                db.execute("insert into scenes values(?,1,'{}',null,null,null)",(str(i),))
                db.execute("insert into frames(job,idx,osm,result_key) values(1,?,'A',?)",(i,str(i)))
                for label in [1,2]:
                    db.execute("insert into observations(key,label) values(?,?)",(str(i),label))
            db.execute("insert into decisions values(1,'sample',1,'1','pin',2,'',0)")
            db.execute("insert into decisions values(2,'sample',2,'2','exclude',null,'',0)")
            db.execute("insert into drafts values('v','3',1,'{}')")
            db.commit()
            response=client.post("/atlas/search/1/1/1?mode=batch")
            self.assertEqual(response.json(),{"queued":1})
            self.assertEqual(json.loads(db.execute("select queue from searches").fetchone()[0]),[[1,"1",2]])

    def test_pose_search_requires_evidence(self):
        from backend.facade_atlas.heights import align
        scene=ownership.Scene({"A":([[-5,15],[5,15],[5,20],[-5,20]],None,8,"OSM")},[],device="cpu")
        cam=dict(width=800,height=600,yaw=0,pitch=0,x=0,z=0,y=2.5,fov=90)
        walls,roofs=scene.nearby(cam,"A",{"building_height_m":8})
        ids,_=ownership.raster(cam,walls,roofs,"cpu")
        mask=np.zeros((600,800),np.uint8)
        self.assertFalse(align(cam,mask,ids,walls,"A","cpu")[0])
        mask[154:367,282:549]=255
        shift,diag=align(cam,mask,ids,walls,"A","cpu")
        self.assertTrue(shift)
        self.assertGreater(diag["trial"],diag["before"])

    def test_audit_sample_is_stable_across_job_order(self):
        frames = [dict(file=f"{i}.jpg",scene=True,stratum=i%6,status="candidate" if i%7 else "review",
                       association="planned" if i%7 else "alternatives") for i in range(500)]
        def chosen(rows):
            copies = [dict(row) for row in rows]
            api.audit_sample(copies)
            return {r["file"] for r in copies if r.get("audit")}
        self.assertEqual(len(chosen(frames)),100)
        self.assertEqual(chosen(frames),chosen(reversed(frames)))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.enterContext(patch.object(store, "HOME", home))
        self.enterContext(patch.object(store, "ROOT", home))
        self.enterContext(patch.object(store, "MODEL", home/"model"))
        store.MODEL.write_bytes(b"test")
        store.init()
        self.request = SimpleNamespace(headers={"host":"localhost", "x-atlas":"local"})
        self.opts = api.Options(dataset="test", scope=64, batch=2, workers=2)

    def test_control(self):
        with patch.object(store,"datasets",return_value=["test"]), patch.object(api.subprocess,"Popen") as start:
            start.return_value.pid = 123
            self.assertEqual(api.control("start",self.request,self.opts)["job"],1)
            with patch.object(api,"alive",return_value=True):
                with self.assertRaises(HTTPException):
                    api.control("start",self.request,self.opts,1)
                api.control("pause",self.request,self.opts,1)
                self.assertEqual(api.status()["command"],"pause")
            with patch.object(api,"alive",return_value=False):
                self.assertEqual(api.status()["state"],"interrupted")
                api.control("resume",self.request,self.opts,1)
                self.assertEqual(api.status(1)["state"],"interrupted")
            self.assertEqual(start.call_count,2)

    def test_reservation_and_repeatability(self):
        rows = [dict(idx=str(i),osm_building_id=str(i),pano_lat=str(i),pano_lng="0")
                for i in range(100)]
        points = {i:dict(facade_mid=dict(lat=42+i/100,lon=21.4)) for i in range(100)}
        _,excluded = survey.select(rows,points,{})
        self.assertTrue(excluded)
        rows[0]["pano_lat"] = excluded[0]
        first = survey.select(rows,points,{})
        self.assertIn("0",first[1])
        self.assertEqual(first,survey.select(rows,points,{}))
        self.assertFalse(any(r["osm_building_id"] in first[1] for r,_ in first[0]))

    def test_restart_after_mask_commit(self):
        # Reconstruct a real mask cache key and ensure no model is loaded.
        import importlib.metadata
        import cv2
        path = store.ROOT/"captures/test/frame.jpg"
        path.parent.mkdir(parents=True)
        raw = survey.encode(".jpg",np.full((20,40,3),120,np.uint8))
        path.write_bytes(raw)
        version = importlib.metadata.version("ultralytics")
        model = survey.digest(b"test")+f"/sem23-v1/{version}/{cv2.__version__}"
        key = survey.digest((survey.digest(raw)+model).encode())
        png = survey.encode(".png",np.ones((20,40),np.uint8))
        row = dict(idx="0",file=path.name,osm_building_id="osm_1")
        fixture = ([(row,"Random")],{0:{}},{},{},[])
        with closing(store.connect()) as db, patch.object(survey,"prepare",return_value=fixture), \
             patch("backend.facade_atlas.ownership.Scene.observe",return_value=(raw,raw,"test",None)) as project, \
             patch("torch.cuda.is_available",return_value=True), patch("torch.cuda.get_device_name",return_value="test"):
            db.execute("insert into masks values(?,?,?)",(key,png,raw))
            for n in (1,2):
                db.execute("""insert into jobs(dataset,scope,workers,batch,started,updated,state)
                            values('test',64,2,2,0,0,'starting')""")
                db.commit()
                worker.run(db,store.latest(db))
                result = api.status()
                self.assertEqual(result["counts"],{"candidate":1})
                self.assertEqual(result["info"]["reused"],n-1)
                self.assertEqual(api.image(n,0,"mask").body,png)
                self.assertEqual(api.image(n,0,"wall").body,raw)
                self.assertEqual(json.loads((store.HOME/str(n)/"inventory.json").read_text())["pilot"],[["0","Random"]])
            project.assert_called_once()

    def test_projected_wall(self):
        footprint = ([[-5,10],[5,10],[5,20],[-5,20]],"house")
        pose = dict(pano_lat=42,pano_lng=21.43,pano_heading=0,pano_pitch=0,pano_fov=65)
        lat,lon = survey.PROJ.to_latlon(0,10)
        point = dict(facade_index=0,facade_mid=dict(lat=lat,lon=lon),building_height_m=5)
        image = np.full((300,500,3),180,np.uint8)
        mask = np.full((300,500),255,np.uint8)
        with patch.object(survey,"resolved_capture_pose",return_value=pose), \
             patch.object(survey,"matches_image_pose",return_value=True):
            def project():
                return survey.rectify(None,image,mask,{"final_url":""},point,footprint)
            self.assertTrue(project()[1])
            mask.fill(0)
            self.assertIsNone(project()[1])
            point["facade_index"]=1
            self.assertIn("differs",project()[2])

    def test_depth_and_reserved_occluder(self):
        import torch
        import cv2
        from backend.facade_visibility import scene_depth
        def block(w,z):
            return ([[-w,z],[w,z],[w,z+2],[-w,z+2]],"house",6,"OSM")
        ways = {"front":block(1,5), "back":block(7,12)}
        camera = dict(width=320,height=200,x=0,y=2.5,z=0,fov=90,yaw=0,pitch=0,roll=0)
        index = ownership.Scene(ways,["front"],"cpu")
        point = dict(building_height_m=6,facade_index=0)
        walls,roofs = index.nearby(camera,"back",point)
        ids,z = ownership.raster(camera,walls,roofs,"cpu")
        self.assertAlmostEqual(z[50,80],5,places=4)
        self.assertAlmostEqual(z[50,110],12,places=4)
        self.assertEqual(walls[ids[50,80]-1][0],"front")
        reference = scene_depth(None,camera,[
            SimpleNamespace(id=n, footprint_local=v[0],facades=index.faces(n),height=v[2])
            for n,v in ways.items()],ownership=True)
        self.assertAlmostEqual(reference.inverse_depth[25,40],1/5,places=5)
        self.assertAlmostEqual(reference.inverse_depth[25,55],1/12,places=5)
        if torch.cuda.is_available():
            gpu_ids,gpu_z = ownership.raster(camera,walls,roofs,"cuda:0")
            np.testing.assert_array_equal(gpu_ids,ids)
            np.testing.assert_allclose(gpu_z,z,rtol=1e-5)
        img = np.full((200,320,3),200,np.uint8)
        mask = np.full((200,320),255,np.uint8)
        _,_,_,record = ownership.describe(img,mask,camera,ids,z,walls,"back",point,{"front"})
        self.assertEqual(len(record["observations"]),1)
        meta,_,raw = record["observations"][0]
        self.assertEqual(meta["osm"],"back")
        wall_mask = cv2.imdecode(np.frombuffer(raw,np.uint8),0)
        self.assertEqual(wall_mask[72,168],0)
        self.assertEqual(wall_mask[72,60],255)

    def test_roof_estimate_and_truncation(self):
        from backend.facade_atlas.heights import estimate
        # A ten-pixel-per-metre facade with a true 12 m eave at image row 50.
        plane = np.array([[10,0,20],[0,10,90],[0,0,1.]],float)
        walls = [("a",SimpleNamespace(index=0,length=12),8,"assumed",plane)]
        labels = np.zeros((100,80),np.uint16)
        labels[45:85,10:70] = 1
        mask = np.zeros((200,160),np.uint8)
        mask[50:170,20:140] = 255
        result = estimate(mask,labels,walls,"a")
        self.assertTrue(result["accepted"])
        self.assertAlmostEqual(result["metres"],12,delta=.26)
        mask[:50,20:140] = 255
        self.assertFalse(estimate(mask,labels,walls,"a")["accepted"])
        mask[:]=0
        self.assertFalse(estimate(mask,labels,walls,"a")["accepted"])

    def test_local_geometry_validation_and_reset(self):
        base = [[0,0],[10,0],[10,5],[0,5]]
        metadata = json.dumps({"buildings":{"osm_1":{"base":base}}})
        with closing(store.connect()) as db:
            db.execute("insert into scenes values('key',1,?,null,null,null)",(metadata,))
            db.execute("insert into jobs(dataset) values('sample')")
            db.execute("insert into frames(job,idx,result_key,mask_key) values(1,12,'key','mask')")
            def save(j,footprint,reset=False):
                edit = api.Adjustment(idx=12,osm="osm_1",height=19.5,footprint=footprint,reset=reset)
                api.save_adjustment(db,1,j,edit)
            with self.assertRaises(HTTPException):
                save(2,[base[0],base[2],base[1],base[3]])
            save(2,base)
            save(3,[],True)
            history = db.execute("select settings from adjustments order by job").fetchall()
            self.assertEqual(json.loads(history[0][0])["height"],19.5)
            self.assertIsNone(history[1][0])

    def test_decisions_are_reversible_versioned_and_scoped(self):
        with closing(store.connect()) as db:
            for key in ["a","b"]:
                db.execute("insert into scenes values(?,1,'{}',null,null,null)",(key,))
                for label in [1,2]:
                    meta = dict(osm="osm_1",face=label,label=label)
                    db.execute("insert into observations values(?,?,'osm_1',?,?,null,null)",
                               (key,label,label,json.dumps(meta)))
            def new_job(key):
                job = db.execute("insert into jobs(dataset) values('sample')").lastrowid
                db.execute("insert into frames(job,idx,result_key) values(?,12,?)",(job,key))
                db.commit()
                return job
            def edit(action,revision,label=None):
                return api.decide(job,12,api.Decision(action=action,revision=revision,label=label),self.request)
            job = new_job("a")
            with self.assertRaises(HTTPException):
                edit("pin",0,42)
            self.assertEqual(edit("pin",0,2)["effective"],2)
            with self.assertRaises(HTTPException):
                edit("exclude",0)
            job = new_job("a")
            self.assertEqual(api.scene(job,12)["effective"],2)
            self.assertIsNone(edit("exclude",1)["effective"])
            self.assertEqual(edit("auto",2)["effective"],1)
            edit("pin",3,2)
            job = new_job("b")
            result = api.scene(job,12)
            self.assertFalse(result["history"][0]["compatible"])
            self.assertEqual(result["effective"],1)
