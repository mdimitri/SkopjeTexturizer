import unittest
from backend.facade_atlas import apartment_structure as st


def cell(d=0.,sky=0.,ledge=.5):
    return dict(width=4.,depth=d,roof=sky,slope=0.,blue=.2,ledge=ledge,support=dict(depth=4,ledge=4))


class StructureTest(unittest.TestCase):
    def test_parallax(self):
        views = []
        profiles = {}
        for i,eye in enumerate([-3.,8.,19.,25.]):
            v = dict(idx=i,face=0,osm="a",eye=eye,distance=20.)
            views.append(v)
            u = eye+(10-eye)*20/23
            profiles[i,"a",0] = dict(verticals=[[u,1.]])
        tracks = st.boundary_tracks(20.,views,profiles)
        self.assertTrue(any(abs(t["x"]-10)<.25 and abs(t["z"]+3)<.25 for t in tracks))
        self.assertFalse(st.boundary_tracks(20.,views[:1],profiles))

    def test_stable_recess(self):
        cells = [cell(),cell(),cell(-3,-2),cell(-3,-2),cell(),cell()]
        chain = st.plane_chain(cells,[])
        self.assertGreater(chain[0]-chain[3],2)
        self.assertEqual([i for i,c in enumerate(cells) if c["joint"]],[2,4])

    def test_roof_meetings(self):
        stacks = [dict(tilt=a,eave=y) for a,y in [(.14,0),(-.14,0),(.14,0),(.14,2)]]
        self.assertEqual([j["kind"] for j in st.roof_joints(stacks,[4]*4)],["ridge","valley","step"])

    def test_glazing_requires_independent_votes(self):
        vs = [dict(idx=i,face=0,osm="a",eye=5.,distance=20.,pitch=3.) for i in range(2)]
        profiles = {(i,"a",0):dict(slabs=[dict(x0=0.,x1=4.,y=.55+3*j,strength=1.,
                    repeats=3,bars=1.2 if j==2 else 0.) for j in range(4)]) for i in range(2)}
        c = dict(cell(),plane=0.)
        st.slab_evidence([c],vs[:1],profiles,5)
        self.assertEqual(c["slabs"]["2"]["state"],"unknown")
        st.slab_evidence([c],vs,profiles,5)
        self.assertEqual(c["slabs"]["2"]["state"],"enclosed")
        self.assertEqual(c["slabs"]["3"]["state"],"open")

    def test_symmetry_preserves_exception(self):
        cells = [cell(1),cell(-2),cell(.5),cell(.5),cell(-2),cell(1)]
        matches = st.repeat_groups(cells)
        self.assertTrue(any(m["mirror"] for m in matches))
        cells[3].update(ledge=1.,depth=4.)
        st.repeat_groups(cells)
        self.assertEqual(cells[3]["depth"],4.)


    def test_depth_zero_independent_of_camera(self):
        cells = [cell() for _ in range(6)]
        views = [dict(idx=i,face=0,osm="x",distance=25.) for i in range(3)]
        data = {(i,"x",0):dict(ranges=[[(j+.5)/24,scale/(1.16 if 8<=j<16 else 1)]
                                     for j in range(24)]) for i,scale in enumerate([20.,40.,200.])}
        st.solve_relief(cells,views,data)
        result = st.plane_chain(cells,[])
        self.assertGreater(result[0]-result[2],2.)
        self.assertAlmostEqual(result[1],result[4])

