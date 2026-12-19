import unittest
from types import SimpleNamespace
import numpy as np
from backend.facade_atlas.rebuild import podium_break


def split_wall(scale,light):
    h,w=12*scale,9*scale
    gray=np.full((h,w),int(206*light),np.uint8)
    gray[-4*scale:]=int(85*light)
    return SimpleNamespace(image=np.repeat(gray[:,:,None],3,axis=2),gray=gray,
        valid=np.ones_like(gray,bool),sx=scale,sy=scale,h=h,w=w,distance=11,
        wall=dict(height=12.),semantic=np.full_like(gray,2))


class TestPodium(unittest.TestCase):
    def test_scale_and_lighting(self):
        for scale,exposure in [(6,.32),(18,1.),(37,.62)]:
            e=split_wall(scale,exposure)
            y,base,upper,support=podium_break(e,[dict(y=5,h=1.5)])
            self.assertAlmostEqual(y,4.,delta=.26)
            self.assertNotEqual(base,upper)
            self.assertGreater(support,.9)

    def test_missing_support_and_conflicting_apertures(self):
        e=split_wall(14,1.)
        self.assertIsNone(podium_break(e,[dict(y=3,h=2)]))
        self.assertIsNone(podium_break(e,[dict(y=.2,h=2)]))
        e.valid[:,:-20]=False
        self.assertIsNone(podium_break(e,[dict(y=5,h=1.5)]))

    def test_reprojection_and_sparse_relief(self):
        from tests.test_grammar_studio import example
        from backend.facade_atlas import rules
        from backend.facade_atlas.rebuild import podium_fields
        graph,scene=example()
        design=graph["design"]
        design["stations"]=design["stations"][:2]
        design["sequence"]=dict(word=[design["sequence"]["word"][1]],exceptions={},mirror=False)
        design["relief"]=dict(base=0.,strips=[dict(x=0.,w=18.,projection=-.35,color="#eeeeee")])
        for station in design["stations"]:station["plane"]=-.35
        e=split_wall(12,1.)
        e.eye,e.alt,e.geo=9.,2.,scene
        e.wall=scene["wall"]
        e.gray[:]=185
        e.gray[-18:]=50
        e.sy=6
        e.sx=6
        e.h,e.w=e.gray.shape
        old=rules.synthesize(graph,scene)["parts"][1:]
        proposals=list(podium_fields(e,graph))
        self.assertTrue(proposals)
        self.assertNotIn("podium",design["relief"])
        for _,g in proposals:
            result=rules.synthesize(g,scene)["parts"][1:]
            self.assertEqual(len(result),len(old))
            for a,b in zip(old,result):
                for axis,anchor in (("x",e.eye),("y",e.alt)):
                    self.assertAlmostEqual((a[axis]-anchor)/(e.distance-a["plane"]),
                                           (b[axis]-anchor)/(e.distance-b["plane"]))

    def test_isolated_patch_is_not_a_podium(self):
        e=split_wall(14,1.)
        e.gray[:,:-20]=185
        self.assertIsNone(podium_break(e,[dict(y=5,h=1.5)]))
