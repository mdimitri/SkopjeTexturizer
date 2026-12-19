import unittest

import numpy as np
from backend.facade_atlas import roof_tiles as rt,wall_partition as wp


class PartitionTests(unittest.TestCase):
    def test_vertical_lattice(self):
        cells=[dict(fraction=.5,counts=2,plane=0,kind="glazing") for _ in range(2)]
        arcs=list(wp.intervals(cells,10))
        self.assertTrue(any(a==0 and b==2.5 for i,j,a,b,c,k in arcs))
        self.assertTrue(any(a<5<b for i,j,a,b,c,k in arcs))
        values=np.array([.56 if a==0 and b==2.5 or a==2.5 and b==5 else .33 for i,j,a,b,c,k in arcs])
        rows=[(idx,values,np.ones_like(values,bool),values,values,values) for idx in (1,2)]
        self.assertFalse(wp.paths(arcs,rows[:1],10))
        path=wp.paths(arcs,rows,10)[0]["path"]
        self.assertEqual(len(path),3)
        self.assertAlmostEqual(sum(arcs[n][4]["fraction"] for n in path),1)
        self.assertTrue(all(arcs[x][1]==arcs[y][0] for x,y in zip(path,path[1:])))

    def test_roof_shift_is_rigid_and_bounded(self):
        scores=np.zeros((63,63))
        scores[55,3]=200
        xy=np.array([5.6,-1.23])
        corrected,_=rt.registration(scores,xy)
        self.assertLessEqual(np.linalg.norm(xy-corrected),1.35)

    def test_light_angle_and_ambiguity(self):
        # Synthetic Lambertian pair under direct sunlight plus diffuse illumination.
        ratio=np.tan(np.deg2rad(22))/1.22
        y=np.array([1-ratio,1+ratio])*.36
        rgb=np.tile(((1.055*y**(1/2.4)-.055)*255)[None,:,None],(14,1,3))
        angle=rt.photometric_slope(rgb,[1,0],[-1,0])
        self.assertAlmostEqual(angle["pitch"],22,places=1)
        self.assertLess(angle["range"][0],22)
        self.assertGreater(angle["range"][1],22)
        self.assertIsNone(rt.photometric_slope(rgb,[0,1],[-1,0]))
        self.assertIsNone(rt.photometric_slope(rgb[:,::-1],[1,0],[-1,0]))
        rgb[:,1,0]*=.48
        self.assertIsNone(rt.photometric_slope(rgb,[1,0],[-1,0]))

    def test_inferred_roof_is_exportable(self):
        m=dict(grid=dict(levels=6,pitch=3),roofBreaks=[
            dict(radius=2,length=6,pitch=25,mid=[0,0],axis=[1,0])])
        boxes=rt.skins(m,[],0)
        self.assertTrue(all(min(b[3:6])>0 for b in boxes))
        self.assertEqual(set(round(np.rad2deg(b[9])) for b in boxes),{-25,0,25})

    def test_ridge_continuity(self):
        def section(x):
            return dict(axis=[1.,0.],mid=[x,0.],length=8.,radius=2.,pitch=20.,bounds=[15,25])
        m=dict(center=[0,0],ring=[[-20,-10],[20,-10],[20,10],[-20,10]],roofBreaks=[section(-5),section(5)])
        self.assertAlmostEqual(rt.join_ridges(m)[0]["length"],18.)
        m["roofBreaks"][1]["pitch"]=35
        self.assertEqual(len(rt.join_ridges(m)),2)

    def test_portal_core_does_not_cover_glass(self):
        from backend.facade_atlas.wing_geometry import facade
        cell=dict(kind="glazing",plane=2.7,fraction=1.,portal=.68,color="#998866",
                  counts=1,roof=0.,slope=0.,support={},slabs={})
        boxes=[]
        facade(lambda *a:boxes.append(a),dict(program=[cell],span=.58,brick=False),3.,3.,5,0)
        base=max(z+d/2 for x,y,z,w,h,d,c,tag,*_ in boxes if tag=="structure" and y-h/2<1.)
        glass=min(z for x,y,z,w,h,d,c,tag,*_ in boxes if tag=="window" and y<3.)
        self.assertLess(base,glass)
