import unittest
import numpy as np
from backend.facade_atlas import volume_parts as vp, surface_refit as sr, volumes

def model():
    return dict(angle=0,center=[6,4],ring=[[0,0],[12,0],[12,8],[0,8]],
                family="wall-runs",use="church",grid=dict(pitch=3,levels=3))


class SurfaceTest(unittest.TestCase):
    def test_tiled_masks(self):
        image=np.zeros((220,924,3),np.uint8)
        valid=np.ones(image.shape[:2],bool)
        valid[20:40,150:200]=False
        job=vp.tiles(None,image,valid)
        self.assertGreater(len(job[-1]),2)
        field=np.zeros((128,128,13),np.float32)
        field[:,:,7]=.23
        field[:,:,3]=.77
        result=vp.combine(job,[field]*len(job[-1]))
        self.assertTrue((result[~valid]==0).all())
        self.assertTrue((result[:,:,0][valid]==3).all())
        self.assertTrue((result[:,:,2][valid]>=57).all())
        self.assertEqual(image.max(),0)

    def test_manual(self):
        m=dict(model(),manual=True,canopy=True,volumes=[{}])
        self.assertIs(sr.solve(m,[{}],None),m)
        self.assertIs(volumes.solve(m,[{}],None,None),m)

    def test_open_canopy(self):
        m=dict(model(),use="roof",volumes=[{}])
        self.assertNotIn("volumes",sr.solve(m,[{}],None))
        self.assertIn("volumes",m)
        self.assertIs(volumes.solve(m,[{}],None,None),m)

    def test_chapel_evidence(self):
        m=model()
        self.assertIs(sr.chapel(m,[]),m)
        v=dict(face=1,incidence=.72,pixels=12100,idx=25)
        self.assertIs(sr.chapel(m,[dict(v,face=0)]),m)
        accepted=sr.chapel(m,[v])
        self.assertEqual(accepted["surfaceRefit"]["chapel"]["reference"],25)
        for lod in (0,1):
            rows=sr.assemble(accepted,[],lod)
            self.assertTrue(all(min(b[3:6])>0 for b in rows))
            self.assertIn("entry",{b[7] for b in rows})
            for row in rows:
                if row[7]=="roofMesh":
                    self.assertEqual(len(row[11]["xyz"]),len(row[11]["colors"])*9)

    def test_split_views(self):
        self.assertIsNone(sr.wall_program(model(),1,[dict(split=True)],[]))

    def test_isolated_deck_is_not_a_stack(self):
        test = dict(x=3.,y=3.,z=.2,w=2.,h=1.,kind="deck")
        window = [0.,4.,0.,1.,1.,.04,"#909090","window",0]
        from unittest.mock import patch
        import numpy as np
        records = [dict(split=False, v={}, fields=np.zeros((8,80,112)))]
        with patch.object(volumes,"loss",return_value=np.zeros(4)) as loss:
            self.assertEqual(sr.confirm_decks(model(),0,records,[window],[test,dict(test,x=6.,y=6.)]),[])
            self.assertEqual(loss.call_count,1)
            self.assertEqual(sr.confirm_decks(model(),0,records,[window],[test,dict(test,y=6.)]),[])
            self.assertEqual(loss.call_count,4)

    def test_conflicting_projection_blocks_rails(self):
        from unittest.mock import patch
        test = dict(x=3.,y=3.,z=.2,w=2.,h=1.,kind="deck")
        window = [0.,4.,0.,1.,1.,.04,"#909090","window",0]
        records = [dict(split=False, v={"sign":sign},fields=np.zeros((8,80,112))) for sign in (1,1,-1)]
        def loss(m,rows,v,f):
            return [0,0,.4 if len(rows)==1 else .4-.2*v["sign"],0]
        with patch.object(volumes,"loss",side_effect=loss):
            stack=[test,dict(test,y=6.)]
            self.assertEqual(sr.confirm_decks(model(),0,records,[window],stack),[])
            self.assertEqual(len(sr.confirm_decks(model(),0,records[:2],[window],stack)),2)

    def test_lod(self):
        m=dict(model(),surfaceRefit=dict(inserts=[dict(row=["frame"])],panels=[],decks=[]))
        self.assertEqual(sr.assemble(m,[],0),[["frame"]])
        self.assertEqual(sr.assemble(m,[],1),[])

    def test_completion_cannot_run_past_corners(self):
        panes=[dict(kind="glass",x=x,y=3.,w=1.5,h=1.4) for x in (4.,6.,8.,10.)]
        p=dict(width=13.,height=7.,mode="mullioned",cells=panes)
        options=sr.continuations(p)
        self.assertEqual([(k,len(items)) for k,items in options],[("row",2)])
        self.assertEqual([a["x"] for a in options[0][1]],[2.,12.])
        self.assertTrue(all(a["inferred"] for a in options[0][1]))
        self.assertEqual(len(panes),4)
        self.assertEqual(sr.continuations(dict(p,mode="service")),[])
        self.assertEqual(sr.continuations(dict(p,cells=panes[:3])),[])
