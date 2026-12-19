import unittest
from unittest.mock import patch
import numpy as np
from backend.facade_atlas import apartment_family as af, block_context as bc


class TransferTest(unittest.TestCase):
    def setUp(self):
        ring = [[0,0],[40,0],[40,20],[0,20]]
        self.b = bc.outline((ring,"apartments",17.5,"levels"))
        self.plan = [dict(width=4.,depth=-1.*(i%2),slope=.15*(-1)**i,blue=.3,
                          ledge=float(i%2),roof=-4. if i in (4,5) else .3,
                          support={"ledge":2}) for i in range(10)]

    def test_isolation(self):
        def view(k,x):
            return dict(camera=dict(x=x,z=1),idx=x,osm=k,pitch=3,face=0,pixels=50000,
                        ring=self.b["ring"],strips=[{}]*32,correlation=.4,incidence=.9)
        groups = {"target":[view("target",0)],"donor":[view("donor",x) for x in (0,5,10)]}
        blocks = dict.fromkeys(groups,self.b)
        with patch.object(af,"layout",return_value=(self.plan,0)) as fit:
            f = af.blind("target",blocks,groups,sum(groups.values(),[]),{})
            self.assertEqual(f["training"],{"donor":[5,10]})
            self.assertEqual([v["idx"] for v in fit.call_args.args[1]],[5,10])
        self.assertAlmostEqual(sum(s["width"] for s in f["sections"]),40)
        boxes = af.geometry(f)
        self.assertTrue(any(b[7]=="roof" and b[9] for b in boxes))
        self.assertTrue(all(min(b[3:6])>0 and np.isfinite(b[:6]).all() for b in boxes))
        self.assertLess(len(af.geometry(f,1)),len(boxes))

    def test_unknown_does_not_count_as_repetition(self):
        unknown = [dict(s,support={}) for s in self.plan]
        self.assertEqual(af.discover({"a":unknown}),([],{}))
        self.assertIsNone(af.transfer(self.b,["a"],{"a":unknown},{"a":self.b}))

    def test_physical_distance_and_width(self):
        far = dict(self.b,center=[900,0])
        self.assertIsNone(af.transfer(self.b,["far"],{"far":self.plan},{"far":far}))
        for width in (31,60,92):
            f = af.transfer(dict(self.b,widths=[width,20]*2),["a"],{"a":self.plan},{"a":self.b})
            self.assertAlmostEqual(sum(s["width"] for s in f["sections"]),width)
            self.assertTrue(all(2<s["width"]<6 for s in f["sections"]))


    def test_connected_competing_wings(self):
        from backend.facade_atlas import apartment_hierarchy as hierarchy
        f = dict(self.b,grid=dict(levels=5,pitch=3.),sections=self.plan,
                 inferred=True,front=0,faces=[dict(span=.65,core=.2,brick=False,recess=1.6)]*4)
        hierarchy.solve(f,peers=[self.plan])
        options = f["hierarchy"]["hypotheses"]
        self.assertEqual(len(options),3)
        self.assertEqual([o["error"] for o in options],sorted(o["error"] for o in options))
        results = []
        for i,proposal in enumerate(options):
            stacks = [t for w in proposal["wings"] for t in w["stacks"]]
            self.assertEqual([s["section"] for s in stacks],list(range(10)))
            self.assertTrue(any(s["role"]=="core" for s in stacks))
            for w in proposal["wings"]:
                cores = [t["section"] for t in w["stacks"] if t["role"]=="core"]
                self.assertEqual(cores,[] if w["core"] is None else [w["core"]])
            boxes = af.geometry(dict(f,alternative=i))
            self.assertTrue(all(min(b[3:6])>0 and np.isfinite(b[:6]).all() for b in boxes))
            results.append(boxes)
        self.assertTrue(any(result!=results[0] for result in results[1:]))

