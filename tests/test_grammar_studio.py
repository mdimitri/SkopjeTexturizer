import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.facade_atlas import api, rules, store, grammar_api
from backend.facade_atlas.fit_review import pack


def example():
    scene=dict(wall=dict(width=18,height=24,face=0),footprint=[[0,0],[18,0],[18,10],[0,10]])
    parts=[]
    for i in range(6):
        for j in range(8):
            balcony=i%2==0
            parts.append(dict(bay=str(i),x=i*3+.4,y=j*3+.4,w=2.2,h=2.2,z=-.3,d=.8,
                              angle=[10,10,-10,-10][j%4] if balcony else 0,
                              type="balcony.angled" if balcony else "window.recessed",
                              frame="#cccccc",panes=2,style="panel",color="#52657a",
                              infill="#234567",railHeight=.94))
    profile=[0]*48
    profile[15]=profile[32]=30
    graph=rules.infer(dict(parts=parts,pitch=3,wallColor="#dddddd"),scene,[(profile,[0]*22)]*len(parts))
    return graph,scene


class GrammarTest(unittest.TestCase):
    def test_reflection_and_exception(self):
        for word in ("ABCCBAABCCBA","AABBAABBAABB","ABABABADABAB"):
            r=rules.rhythm(word)
            self.assertLess(len(r["word"]),len(word))
            self.assertEqual("".join(rules.token(r,i) for i in range(len(word))),word)

    def test_discovery_and_synthesis(self):
        graph,scene=example()
        self.assertEqual(len(graph["assemblies"]),2)
        self.assertEqual(len(graph["design"]["sequence"]["word"]),2)
        result=rules.synthesize(graph,scene)
        self.assertEqual(len(result["parts"]),49)
        self.assertEqual([p["angle"] for p in result["parts"][1:9]],[10,10,-10,-10]*2)
        self.assertEqual(len(result["parts"][1]["bars"]),2)
        graph["elements"]["E1"]["bars"]=[.2,.7]
        graph["assemblies"]["A1"]["depth"]=1.4
        graph["rhythms"]["R1"].update(word=["+","-"],mirror=False,exceptions={})
        graph["design"]["mirror"]=True
        graph["family"].update(width=36,depthScale=2)
        result=rules.synthesize(graph,scene)
        self.assertEqual(result["geometry"]["footprint"][2],[36,20])
        self.assertEqual(result["parts"][1]["angle"],-10)
        self.assertEqual(result["parts"][2]["angle"],10)
        self.assertAlmostEqual(result["parts"][2]["bars"][0],.3)
        self.assertEqual(result["parts"][2]["d"],1.4)
        self.assertEqual(scene["wall"]["width"],18)

    def test_hidden_floors_are_opt_in(self):
        graph,scene=example()
        graph["design"]["stations"][0]["unknown"]=[3]
        self.assertEqual(len(rules.synthesize(graph,scene)["parts"]),48)
        graph["design"]["complete"]=True
        self.assertEqual(sum(bool(p.get("inferred")) for p in rules.synthesize(graph,scene)["parts"]),1)

    def test_checkpoint_and_publication(self):
        graph,scene=example()
        with tempfile.TemporaryDirectory() as home,patch.object(store,"HOME",Path(home)):
            store.init()
            ver=grammar_api.current()
            with closing(store.connect()) as db,db:
                db.execute("insert into jobs(id,dataset) values(1,'sample')")
                db.execute("insert into frames(job,idx,result_key) values(1,5,'scene')")
                db.execute("insert into scenes(key,auto_label) values('scene',3)")
                db.execute("insert into observations(key,label,description) values('scene',3,?)",(json.dumps(dict(usable=True)),))
                self.assertEqual(grammar_api.queue(db,1,5,3,True),[[5,"scene",3]])
                db.execute("""insert into discoveries(id,version,scene,label,result,family,job,idx)
                            values(1,?,'scene',3,?,'family',1,5)""",(ver,pack(dict(graph=graph,geometry=scene))))
                self.assertEqual(grammar_api.queue(db,1,5,3,True),[])
            app=FastAPI()
            app.include_router(api.router)
            client=TestClient(app,base_url="http://localhost",headers={"x-atlas":"local"})
            body=dict(graph=graph,revision=0)
            path="/atlas/discovery/1"
            self.assertEqual(client.post(path,json=body).status_code,200)
            self.assertEqual(client.get("/atlas/fit-library").json(),[])
            self.assertEqual(client.post(path+"?mode=publish",json=body).status_code,200)
            self.assertEqual(client.get("/atlas/fit-library/1").json()["graph"],graph)
            self.assertEqual(client.post(path+"?mode=save",json=body).status_code,409)
            graph["design"]["sequence"]["word"]=["A0/R0"]
            self.assertEqual(client.post(path,json=body).status_code,422)
