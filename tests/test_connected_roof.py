import tempfile
import unittest
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from backend.facade_atlas import connected_roof as roof, tower_asset


class ConnectedRoofTests(unittest.TestCase):
    def assert_closed(self, poly, tris, slope):
        xyz, colors=roof.skin(poly,tris,12.,slope,.14,"#aaaabb","#555566")
        faces=np.asarray(xyz).reshape(-1,3,3)
        self.assertTrue(roof.watertight(faces))
        self.assertEqual(len(faces),len(colors))
        up=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])[:,1]
        self.assertAlmostEqual(up[up>0].sum()/2,poly.area,places=4)
        self.assertGreater(faces[:,:,1].max(),12.14 if slope else 12.)
        return roof.surface_row(xyz,colors)

    def test_concave_hip(self):
        shape=orient(Polygon([(0,0),(12,0),(12,6),(4,6),(4,9),(0,9)]))
        tris=roof.topology(shape)
        self.assertGreater(len(tris),6)
        row=self.assert_closed(shape,tris,.45)
        with tempfile.TemporaryDirectory() as d:
            asset=tower_asset.export(Path(d)/"shape.glb",[[2,6,2,4,12,4,"#aaaaaa","structure",-1],row])
            self.assertEqual(asset["triangles"],12+len(row[11]["colors"]))

    def test_courtyard(self):
        shape=orient(Polygon([(0,0),(12,0),(12,9),(0,9)],[[(3,2),(4,2),(4,4),(3,4)]]))
        self.assert_closed(shape,roof.flat(shape),0.)

    def test_reject_broken_surface(self):
        shape=orient(Polygon([(0,0),(12,0),(12,9),(0,9)]))
        with self.assertRaises(ValueError):
            roof.skin(shape,roof.flat(shape)[:-1],12.,0.,.14,"#aaaaaa","#ffffff")

    def test_manual_bypass(self):
        self.assertEqual(roof.candidates(dict(manual=True)),[])

    def test_single_worse_camera_vetoes_gain(self):
        class Fake:
            def compare(self,models,obs):
                return np.array([[10.,7.],[1.,8.],[9.,7.]])
        options=[dict(pitch=p,measured=0.,seatOffset=0.,equipment=[]) for p in (12.,5.)]
        m=roof.pick({"family":"wall-runs"},options,[1,2],Fake())
        self.assertEqual(m["connected"]["pitch"],5.)

    def test_partial_ridge_shares_its_edges_with_deck(self):
        shape=orient(Polygon([(-8,-5),(8,-5),(8,5),(-8,5)]))
        triangles,lines=roof.ridge_field(shape,[dict(axis=[1.,0.],mid=[0.,0.],pitch=26.,length=7.,radius=2.)])
        self.assertEqual(len(lines),1)
        self.assert_closed(shape,triangles,1.)

    def test_stepped_wing_covers_lower_storey(self):
        rows=[[0,4,0,9,8,7,"#777777","structure",-1],[7,2,0,6,4,6,"#777777","structure",-1]]
        upper,lower=roof.tiers(rows)
        self.assertEqual((upper[0],lower[0]),(8,4))
        self.assertGreater(lower[1].area,29)
        self.assertAlmostEqual(lower[1].intersection(upper[1]).area,0.)

    def test_deck_leaves_existing_angled_slab_in_place(self):
        rows=[[1.,12.,0.,4.,.2,3.,"#777777","roof",0,.22,0.]]
        spec=dict(source="deck",xyz=[],colors=[])
        result=roof.assemble(dict(connected=spec),rows,0)
        self.assertEqual(result[:-1],rows)
        self.assertEqual(result[-1][7],"roofMesh")

    def test_deck_can_carry_rooms_without_losing_slabs(self):
        rows=[[1.,12.,0.,4.,.2,3.,"#777777","roof",0,.22,0.]]
        room=[0.,12.5,0.,3.,1.,2.,"#999999","roof",-1,0.,0.]
        spec=dict(source="deck",xyz=[],colors=[],equipment=[room])
        result=roof.assemble(dict(connected=spec),rows,0)
        self.assertEqual(result[0],rows[0])
        self.assertEqual(result[1],room)
        self.assertEqual(result[-1][7],"roofMesh")

    def test_local_parapet_preserves_openings(self):
        m=dict(grid=dict(levels=4,pitch=3.),edgeCorrection=dict(face=0,delta=.22))
        rows=[[1.,12.1,0.,4.,.2,3.,"#777777",tag,face,0.,0.] for tag,face in
              [("roof",0),("roof",1),("window",0)]]
        roof.adjust_edge(m,rows)
        self.assertAlmostEqual(rows[0][4],.42)
        self.assertAlmostEqual(rows[0][1]-.5*rows[0][4],12.)
        self.assertEqual([r[4] for r in rows[1:]],[.2,.2])

    def test_primary_view_with_small_wall_area_is_checked(self):
        from unittest.mock import patch
        from backend.facade_atlas import roof_review
        v=dict(idx=10,pixels=9500,incidence=.95,pitch=3.,scene="view",label=4)
        with patch("backend.facade_atlas.multiview.read",return_value={}), \
             patch("backend.facade_atlas.roof_projection.landmarks",return_value=np.zeros((2,9))):
            choices=roof_review.review_views([v],{"view-4.json":"file"})
        self.assertEqual(len(choices),1)
        self.assertEqual(choices[0][0]["idx"],10)

    def test_material_skyline_error(self):
        from backend.facade_atlas import roof_review
        image=np.full((720,1280,3),[237,230,220],dtype=np.uint8)
        image[160:]=[22,33,44]
        points=np.array([[12,15,20],[181,180,172]])
        self.assertEqual(roof_review.measure(image,points),20.)
