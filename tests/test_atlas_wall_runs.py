import math
import unittest
from backend.facade_atlas import wall_runs as walls


class WallRuns(unittest.TestCase):
    def setUp(self):
        points = [[0,0],[12,0],[12,5],[6,5],[6,12],[0,12]]
        self.shapes = {k:walls.shape((points,"apartments",14.2,"levels")) for k in ("a","b")}
        self.record = dict(osm="a",face=0,width=12,views=[1,2],step=3,pitch=3.1,
                           strength=.6,phase=.5,count=4,stacks=[1],blank=[2],color="#ccbb99")

    def test_partial_and_blind(self):
        bank = {("a",0):self.record}
        direct = walls.draft("a",self.shapes,bank,[self.record])
        self.assertEqual(direct["support"],"partial")
        self.assertEqual(direct["faces"][0]["source"],"corroborated")
        hidden = walls.draft("b",self.shapes,bank,[self.record])
        self.assertEqual(hidden["support"],"borrowed")
        self.assertEqual(hidden["train"],[])
        self.assertEqual(hidden["faces"][0]["donor"],"a")
        self.assertEqual(hidden["faces"][0]["stacks"],[1])
        self.shapes["b"]["use"]="school"
        self.assertEqual(walls.draft("b",self.shapes,bank,[self.record])["support"],"prior")

    def test_concavity_and_rotated_faces(self):
        p = walls.draft("a",self.shapes,{},[])
        boxes = walls.geometry(p)
        self.assertAlmostEqual(sum(b[3]*b[5] for b in boxes if b[7]=="structure"),102)
        self.assertTrue(any(abs(b[10]-math.pi/2)<.001 for b in boxes))
        self.assertTrue(all(min(b[3:6])>0 for b in boxes))

    def test_nearby_crops_are_one_camera(self):
        v=dict(pixels=10000,incidence=1,correlation=.5,pitch=3,strips=[{}]*12)
        self.assertEqual(len(walls.independent([dict(v,camera=dict(x=x,z=1)) for x in (0,1,6)])),2)


    def test_external_program_is_adapted_without_copying_observation_ids(self):
        from backend.facade_atlas import discovery
        r = dict(self.record,dataset="external",shape=self.shapes["a"],winner="wings",
                 competition={"flat":1.2,"wings":.4},program=[
                     dict(fraction=.5,color="#888888",kind=kind,plane=z,roof=.35,
                          slope=.08,slabs={"1":{"state":"enclosed"}},counts=2,support={"slope":2})
                     for kind,z in [("balcony",1.3),("glazing",0.)]])
        self.assertTrue(discovery.eligible(r))
        self.assertFalse(discovery.eligible(dict(r,views=[1])))
        self.assertEqual(discovery.catalogue([r])["eligible"],1)
        p = walls.draft("b",{"b":self.shapes["b"]},{},[r])
        self.assertEqual(p["faces"][0]["survey"],"external")
        self.assertEqual(p["faces"][0]["program"][0]["slabs"],{})
        self.assertIn("1",r["program"][0]["slabs"])
        self.assertFalse(p["train"])
        boxes = walls.geometry(p)
        self.assertTrue(any(b[7]=="slab" for b in boxes))
        self.assertTrue(any(b[7]=="roof" and b[9] for b in boxes))
        self.assertTrue(all(min(b[3:6])>0 for b in boxes))

    def test_select_latest_complete_run_per_other_survey(self):
        import sqlite3
        from backend.facade_atlas import discovery
        with sqlite3.connect(":memory:") as db:
            db.execute("create table jobs(id integer,dataset text,state text)")
            db.executemany("insert into jobs values (?,?,?)",[(1,"a","complete"),(2,"a","complete"),
                (3,"b","complete"),(4,"c","partial"),(5,"b","complete"),(6,"d","complete")])
            self.assertEqual(discovery.sources(db,5),[(2,"a")])

