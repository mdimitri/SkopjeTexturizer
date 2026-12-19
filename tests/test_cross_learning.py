import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from shapely import Point,Polygon,STRtree

from backend.facade_atlas import api, consolidate, cross, learning_api, learning_worker, origins, refit, rules, store
from backend.facade_atlas.fit_review import pack
from tests.test_grammar_studio import example


def sample(i):
    g,geom=example()
    geom.update(camera={"x":9,"y":1.5,"z":-26})
    geom["wall"]["osm"]="osm_"+str(i)
    return dict(graph=g,geometry=geom,idx=i,scene=str(i),label=1,osm="osm_"+str(i),
                cam=str(i),id=i,context=cross.context(geom,g),quality=.8,conflict=False,cropped=False)


class LearningTests(unittest.TestCase):
    def test_vote_once_and_retrieve_without_self(self):
        rows=[sample(i) for i in range(6)]
        rows[1]["osm"]=rows[0]["osm"]
        rows[2]["cam"]=rows[0]["cam"]
        rows[5]["holdout"]=True
        groups=cross.freeze(rows)
        self.assertEqual(groups,cross.freeze(rows[::-1]))
        self.assertTrue(all(len(g["members"])==3 for g in groups))
        lib=cross.Library(groups,rows,"cpu")
        for r in rows:
            refs=lib.shortlist(r)
            self.assertEqual(set(range(5)),{v["level"] for v in refs})
            for ref in refs:
                other=lib.records[ref["id"]]
                self.assertNotEqual(other["osm"],r["osm"])
                self.assertNotEqual(other["cam"],r["cam"])
                self.assertGreaterEqual(ref["support"],2)
                self.assertFalse(other.get("holdout"))
        self.assertFalse(cross.Library(cross.freeze(rows[:4]),rows,"cpu").shortlist(rows[0]))

    def test_reject_derived_conflicted_and_uncertain_heights(self):
        rows=[sample(i) for i in range(4)]
        rows[0]["cropped"]=True
        rows[1]["graph"]["derivedFrom"]=42
        rows[2]["conflict"]=True
        rows[3]["uncertainHeight"]=True
        groups=cross.freeze(rows)
        self.assertEqual({0,1,2,3},{g["level"] for g in groups})
        self.assertTrue(all(set(m[0] for m in g["members"])=={0,3} for g in groups))

    def test_holdout_complete_buildings_and_camera(self):
        rows=[sample(i) for i in range(70)]
        consolidate.split(rows)
        ids={r["osm"] for r in rows if r["holdout"]}
        self.assertTrue(ids)
        rows+= [deepcopy(next(r for r in rows if r["holdout"]))]
        rows[-1]["osm"]="different"
        consolidate.split(rows)
        self.assertTrue(rows[-1]["holdout"])
        self.assertTrue(all(not rows[i]["holdout"] for g in cross.freeze(rows) for i,_ in g["members"]))

    def test_family_height_gate(self):
        rows=[sample(i) for i in range(3)]
        rows[0]["geometry"]["wall"]["height"]=6
        refs=cross.Library(cross.freeze(rows),rows,"cpu").shortlist(rows[0])
        self.assertTrue(refs)
        self.assertNotIn(4,[ref["level"] for ref in refs])

    def test_synthesis_non_mutating(self):
        rows=[sample(i) for i in range(4)]
        t=rows[0]
        lib=cross.Library(cross.freeze(rows),rows,"cpu")
        snapshot=deepcopy(rows)
        for ref in lib.shortlist(t):
            out=cross.transfer(t["graph"],lib.records[ref["id"]]["graph"],ref,t["geometry"],("#aaaaaa","#222222"))
            self.assertGreater(len(rules.synthesize(out,t["geometry"])["parts"]),1)
        self.assertEqual(rows,snapshot)

    def test_rare_and_duplicate_merge(self):
        rows=[sample(i) for i in range(3)]
        records={r["id"]:r for r in rows}
        a=dict(level=1,key="small",members=[[0,"A1"],[1,"A1"]])
        b=dict(level=1,key="medium",members=[[1,"A1"],[2,"A1"]])
        merged=consolidate.union(a,b,records)
        self.assertEqual(len(merged["members"]),3)
        self.assertEqual(consolidate.proposals([a,b],records,"cpu"),[(1.,0,1)])
        self.assertFalse(consolidate.verify(a,a,b,records,None,"cpu",None)["accepted"])
        b["members"]=[[2,"A2"]]
        self.assertEqual(consolidate.proposals([a,b],records,"cpu"),[])

    def test_gpu_proxy_and_mask(self):
        r=sample(1)
        im=np.full((160,120,3),200,np.uint8)
        mask=np.zeros(im.shape[:2],np.uint8)
        geo=r["geometry"]
        self.assertFalse(refit.Judge(geo,im,mask,"cpu").usable)
        mask[10:-10]=255
        plans=[refit.primitives(r["graph"],geo),([],0,0,200)]
        scores=refit.Judge(geo,im,mask,"cpu").scores(plans)
        self.assertGreater(scores[0][2],scores[1][2])
        self.assertEqual(scores[1][2],0)
        if torch.cuda.is_available():
            np.testing.assert_allclose(scores,refit.Judge(geo,im,mask,"cuda").scores(plans),atol=.001)

    def test_structural_limits(self):
        def layout(n,rails):
            return [],n,0,180,[(i*3.,1.,2.,2.,int(i<rails)) for i in range(n)]
        self.assertFalse(refit.compatible(layout(4,0),layout(98,0)))
        self.assertFalse(refit.compatible(layout(15,9),layout(15,1)))
        self.assertTrue(refit.compatible(layout(15,9),layout(15,9)))
        rows=[sample(i) for i in range(3)]
        rows[0]["geometry"]["wall"]["support"]=.25
        rows[1]["graph"]["observed"]=3
        self.assertTrue(all(g["members"][0][0]==2 and len(g["members"])==1 for g in cross.freeze(rows)))

    def test_reserved_pixels_veto(self):
        rows=[sample(i) for i in range(3)]
        rows[1]["graph"]["design"]["pitch"]=3.1
        lib=cross.Library(cross.freeze(rows),rows,"cpu")
        im=np.full((160,120,3),150,np.uint8)
        mask=np.full(im.shape[:2],255,np.uint8)
        refs=[dict(id=1,part="pitch",level=2,idx=1)]
        with patch.object(refit.Judge,"scores",side_effect=[[[20,18,20]],[[10,19,12]]]), ThreadPoolExecutor(2) as pool:
            result=refit.fit(rows[0],lib,refs,rows[0]["geometry"],im,mask,"cpu",pool)
        self.assertEqual(result["outcome"],"retained")
        self.assertFalse(result["path"])

    def test_address_never_guesses_number(self):
        poly=Polygon([(0,0),(2,0),(2,2),(0,2)])
        places=[(dict(name="Area",id="node/1",point=[1,1],kind="quarter"),Point(10,10))]
        nodes=[[1,1,"Street","11",2],[1,1,"Street","12",3]]
        addr=origins.locate(poly,{},places,(STRtree([Point(1,1),Point(1,1)]),nodes))
        self.assertIsNone(addr["number"])
        self.assertEqual(addr["areaSource"],"nearby label")
        addr=origins.locate(poly,{"addr:housenumber":"4"},places,None)
        self.assertEqual(addr["number"],"4")
        self.assertIsNone(addr["street"])

    def test_api_edit_separation_and_pause(self):
        app=FastAPI()
        app.include_router(api.router)
        client=TestClient(app,base_url="http://localhost",headers={"x-atlas":"local"})
        with tempfile.TemporaryDirectory() as folder,patch.object(store,"HOME",Path(folder)):
            store.init()
            r=sample(1)
            g=r["graph"]
            geo=r["geometry"]
            meta=dict(camera=geo["camera"],buildings={"osm_1":dict(footprint=geo["footprint"])})
            with closing(store.connect()) as db,db:
                db.execute("insert into scenes(key,metadata) values('abc',?)",(json.dumps(meta),))
                db.execute("insert into observations(key,label,description) values('abc',1,?)",(json.dumps(geo["wall"]),))
                db.execute("insert into discoveries(id,osm,scene,label,result) values(1,'osm_1','abc',1,?)",(pack(dict(graph=g,geometry=geo)),))
                db.execute("insert into learning_runs(id,job,state) values(1,1,'pausing')")
                with self.assertRaises(learning_worker.Paused):
                    learning_worker.checkpoint(db,1)
                db.execute("insert into refits(id,scene,label,summary,payload) values(1,'abc',1,?,?)",
                           (json.dumps(dict(discovery=1,path=[],osm="osm_1")),pack(dict(graph=g))))
                db.execute("insert into learning_results values(1,1,1)")
            url="/atlas/discovery/-1"
            feedback=client.post("/atlas/learning-feedback/1",json={"verdict":"reject","blocked":True,"note":"incomplete"})
            self.assertEqual(feedback.status_code,200)
            self.assertTrue(client.get("/atlas/learning-run/1/walls").json()[0]["blocked"])
            self.assertEqual(client.post("/atlas/learning-feedback/1",json={"verdict":"invalid"}).status_code,422)
            data=client.get(url).json()
            g["design"]["pitch"]=3.3
            self.assertEqual(client.post(url+"?mode=save",json=dict(revision=0,graph=g)).status_code,200)
            self.assertEqual(client.post(url+"?mode=save",json=dict(revision=0,graph=g)).status_code,409)
            self.assertIsNone(client.get("/atlas/discovery/1").json()["edit"])
            self.assertEqual(client.get(url).json()["edit"]["design"]["pitch"],3.3)
            self.assertEqual(client.post("/atlas/origin/osm_1",json={"street":"Test"}).json()["street"],"Test")
            self.assertFalse(client.post("/atlas/origin/osm_1",json={"reset":True}).json().get("manual"))
