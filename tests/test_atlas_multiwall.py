"""Cross-wall checkpoint and independent image evidence regression tests."""
import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import numpy as np
from backend.facade_atlas import store, grammar_api, local_bays, framing


class WallBatch(unittest.TestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        home=patch.object(store,"HOME",Path(root.name))
        home.start()
        self.addCleanup(home.stop)
        store.init()
        with closing(store.connect()) as db,db:
            db.execute("insert into jobs(id,dataset) values(1,'sample')")
            for i in [1,2,3]:
                db.execute("insert into scenes(key,auto_label) values(?,?)",(str(i),1 if i!=2 else None))
                db.execute("insert into frames(job,idx,result_key) values(1,?,?)",(i,str(i)))
                for k in [1,2,3]:
                    db.execute("insert into observations(key,label,description) values(?,?,?)",
                               (str(i),k,json.dumps(dict(usable=k!=3))))
            db.execute("insert into decisions values(1,'sample',1,'1','pin',2,'',0)")
            db.execute("insert into decisions values(2,'sample',3,'3','exclude',null,'',0)")

    def test_selects_all_faces_with_pin_first_even_without_automatic(self):
        with closing(store.connect()) as db:
            self.assertEqual(list(grammar_api.eligible(db,1,1,1,'batch')),
                             [[1,'1',2],[1,'1',1],[2,'2',1],[2,'2',2]])
            self.assertEqual(list(grammar_api.eligible(db,1,1,1,'frame')),[[1,'1',2],[1,'1',1]])
            self.assertEqual(list(grammar_api.eligible(db,1,1,1,'wall')),[[1,'1',1]])

    def test_only_one_completed_face_skipped(self):
        with closing(store.connect()) as db,patch.object(grammar_api,"current",return_value="v"):
            db.execute("insert into discoveries(version,scene,label) values('v','1',2)")
            self.assertEqual(grammar_api.queue(db,1,1,1,"frame"),[[1,'1',1]])

    def test_old_and_new_checkpoints_survive_updates(self):
        with closing(store.connect()) as db:
            db.execute("insert into learning_results values(1,1,7)")
            db.executemany("insert or replace into learning_wall_results values(?,?,?,?)",
                           [(2,1,1,8),(2,1,2,9),(2,1,1,10)])
            self.assertEqual(list(map(tuple,db.execute("select * from all_learning_results order by run,refit"))),
                             [(1,1,7),(2,1,9),(2,1,10)])

    def test_stale_geometry_needs_review(self):
        with closing(store.connect()) as db:
            db.execute("update decisions set result_key='old' where idx=1")
            self.assertFalse(list(grammar_api.eligible(db,1,1,1,'frame')))


class LocalEvidence(unittest.TestCase):
    def test_period_handles_missing_floor_but_rejects_noise(self):
        self.assertAlmostEqual(local_bays.period([15,55,135,175],42),40)
        self.assertIsNone(local_bays.period([5,12,164,168],42))

    def test_mask_contour_cannot_be_a_course(self):
        from types import SimpleNamespace
        g=np.full((320,160),80.,np.float32)
        v=np.ones_like(g,bool)
        for i in range(25,300,50):
            g[i:i+5]=190.
        s=SimpleNamespace(g=g,v=v,h=320,pitch=50,wall={"evidence":{}})
        self.assertGreaterEqual(len(framing.course_rows(s,30,90,v[:,0])),5)
        v[g>100]=False
        self.assertEqual(framing.course_rows(s,30,90,v[:,0]),[])

    def test_courses_converge_on_a_turn_but_not_on_a_flat_pier(self):
        from types import SimpleNamespace
        g=np.full((420,60),85.,np.float32)
        v=np.ones_like(g,bool)
        s=SimpleNamespace(g=g,v=v,h=420,pitch=50,wall={"evidence":{"distance":14.}},
                          camera={"y":2.},sy=16)
        for x,z in enumerate(np.linspace(2.,0,60)):
            for row in range(75,380,50):
                t=round(388+(row-388)*14/(14-z))
                g[t:t+4,x]=190.
        flat=framing.course_rows(s,0,60,v[:,0])
        tilted=framing.course_rows(s,0,60,v[:,0],2.,0.)
        self.assertGreaterEqual(len(tilted),6)
        self.assertGreaterEqual(len(tilted)-len(flat),2)

    def test_dark_glazing_needs_frame_continuity_and_valid_pixels(self):
        from backend.facade_atlas import rules,window_edges
        geo=dict(footprint=[[0,0],[8,0],[8,5],[0,5]],
                 wall=dict(width=8,height=16,face=0,evidence={"regions":True}))
        sample=dict(x=2,w=2,h=2.8,z=-.2,d=.7,type="balcony",angle=0,panes=2,
                    frame="#cccccc",color="#444444",railHeight=1,style="panel",
                    infill="#444444",bay="one",rail=True)
        layout=dict(parts=[dict(sample,y=i*3+.6) for i in range(5)],pitch=3.,wallColor="#dddddd")
        graph=rules.infer(layout,geo,[([0]*50,[0]*24)]*5)
        image=np.full((320,160,3),195,np.uint8)
        valid=np.ones(image.shape[:2],np.uint8)
        for i in range(5):
            image[262-60*i:298-60*i,40:80]=48
        def proposal():
            with patch.object(window_edges,"labels",return_value=np.full(valid.shape,3)):
                return window_edges.glazing(graph,geo,image,valid)
        self.assertIsNone(proposal())
        image[:,59:62]=128
        candidate,count=proposal()
        self.assertEqual(count,5)
        self.assertTrue(all(not q["rail"] for q in rules.synthesize(candidate,geo)["parts"][1:]))
        self.assertFalse(any(e["kind"]=="guard" for e in candidate["elements"].values()))
        self.assertTrue(rules.synthesize(graph,geo)["parts"][1]["rail"])
        valid[:,45:75]=0
        self.assertIsNone(proposal())

    def test_registration_search_and_new_overlap_guard(self):
        from backend.facade_atlas import registration
        moves=registration.proposals()
        self.assertEqual(moves.shape,(101,5))
        self.assertFalse(moves[0].any())
        self.assertEqual(len(np.unique(moves,axis=0)),101)
        p=dict(assembly="A",x=0,y=0,w=2,h=2)
        self.assertFalse(registration.collisions([p,dict(p,x=2)]))
        self.assertEqual(registration.collisions([p,dict(p,x=1)]),{(0,1)})

    def test_arc_evidence_needs_repetition_and_unmasked_edges(self):
        from types import SimpleNamespace
        from backend.facade_atlas import reconstruction
        gray=np.full((420,200),40,np.uint8)
        valid=np.ones_like(gray,dtype=bool)
        for y in (70,130,190,250):
            gray[y:y+24,80:120]=180
        evidence=SimpleNamespace(gray=gray,valid=valid,sx=20,sy=20,h=420,alt=1,distance=14)
        arcs=[(100,y,40,9) for y in (70,130,190,250)]
        with patch.object(reconstruction,"curves",return_value=arcs[:1]):
            self.assertFalse(reconstruction.arc_stacks(evidence,60))
        with patch.object(reconstruction,"curves",return_value=arcs):
            self.assertEqual(len(reconstruction.arc_stacks(evidence,60)),1)
            valid[:,80:120]=False
            self.assertFalse(reconstruction.arc_stacks(evidence,60))

    def test_local_only_models_cannot_supply_votes(self):
        from backend.facade_atlas import cross
        rec=dict(graph=dict(localOnly=True,observed=30),geometry=dict(wall={}),quality=1.,
                 label=1,scene="s",osm="A",cam="c",cropped=False,holdout=False,conflict=False)
        self.assertEqual(cross.freeze([rec]),[])

    def test_local_component_needs_independent_edges(self):
        from backend.facade_atlas.articulation import Survey
        meta=dict(camera=dict(x=5,z=-20,y=1),footprint=[[0,0],[10,0],[10,4],[0,4]],
                  wall=dict(width=10,height=10,face=0))
        v=np.ones((240,240),bool)
        im=np.ones((240,240,3),np.uint8)*125
        s=Survey(im,v,meta,dict(parts=[],pitch=3.,relief={'base':0}))
        for t in (40,110,180):
            s.label[t:t+32,100:133]=3
        local_bays.islands(s)
        self.assertEqual(s.parts,[])

    def test_local_fascia_track_requires_visible_repetition(self):
        from types import SimpleNamespace
        from backend.facade_atlas import reconstruction
        gray=np.full((300,160),45,np.uint8)
        valid=np.ones_like(gray,dtype=bool)
        e=SimpleNamespace(gray=gray,valid=valid,sx=20,sy=20,h=300,w=160)
        for y in (70,130):
            gray[y:y+12,50:110]=180
        self.assertFalse(list(reconstruction.fascia_tracks(e,60)))
        gray[190:202,50:110]=180
        runs=list(reconstruction.fascia_tracks(e,60))
        self.assertEqual(list(map(len,runs)),[3])
        valid[205:220,:]=False
        self.assertFalse(list(reconstruction.fascia_tracks(e,60)))

    def test_slab_gap_rejects_occlusion_and_preserves_input(self):
        from types import SimpleNamespace
        from backend.facade_atlas import reconstruction as rec
        gray=np.full((320,160),40,np.uint8)
        gray[158:166,60:100]=200
        e=SimpleNamespace(gray=gray,valid=np.ones_like(gray,dtype=bool),
            image=np.repeat(gray[:,:,None],3,axis=2),sx=20,sy=20,h=320,w=160,
            eye=4,alt=2,distance=30)
        station=dict(x=4,start=0,count=4,unknown=[1],colors=["#111111"]*4)
        g=dict(observed=3,design=dict(stations=[station],pitch=3,origin=6,
               sequence=rec.rules.rhythm(["A/R"])),rhythms={"R":rec.rules.rhythm(["0","?","0","0"])})
        parts=[dict(assembly="A",role="opening",rail=True,angle=0,bay="0",
                    cell=f"0-{i}",plane=0,d=.1,x=3,y=5+3*i,w=2,h=2) for i in (0,2,3)]
        candidate=next(rec.slab_bridges(e,g,parts))[1]
        self.assertEqual(candidate["observed"],4)
        self.assertEqual(station["unknown"],[1])
        e.valid[157:161,:]=False
        self.assertFalse(list(rec.slab_bridges(e,g,parts)))

    def test_intersection_identity_survives_insertions(self):
        from backend.facade_atlas.reconstruction import collision_areas
        a=dict(cell="2-5",assembly="A",x=2,y=4,w=2,h=2)
        b=dict(a,cell="2-6",y=5.8)
        prior=collision_areas([a,b])
        self.assertAlmostEqual(prior[("2-5","2-6")],.4)
        self.assertEqual(prior,collision_areas([dict(a,cell="0-2",x=6),b,a]))
        self.assertNotEqual(prior,collision_areas([a,dict(b,cell="2-7")]))

    def test_storey_repair_keeps_original_and_clears_slab(self):
        from backend.facade_atlas.reconstruction import storey_clearance
        a=dict(cell="0-0",bay="0",assembly="A",x=2,y=4,w=2,h=2,rail=True,angle=0)
        b=dict(a,cell="0-1",y=5.8)
        g=dict(design=dict(stations=[{}]))
        trials=list(storey_clearance(None,g,[a,b]))
        self.assertEqual(len(trials),3)
        self.assertEqual(g["design"]["stations"],[{}])
        for _,draft in trials:
            s=draft["design"]["stations"][0]
            below=5+s["offsets"]["0"]+.5*s["heights"]["0"]
            above=6.8+s["offsets"]["1"]-.5*s["heights"]["1"]
            self.assertAlmostEqual(above-below,.22)

    def test_alternation_requires_two_distinct_phases(self):
        from backend.facade_atlas.reconstruction import alternating_runs
        faces=[(40+j*60,20+60*(j%2),90+60*(j%2),20) for j in range(6)]
        self.assertTrue(list(alternating_runs(faces,60,20)))
        self.assertFalse(list(alternating_runs(faces[:3],60,20)))
        grid=[(40+j*60,l,l+70,20) for j in range(6) for l in (20,80)]
        self.assertFalse(list(alternating_runs(grid,60,20)))

    def test_solid_panel_obscures_rear_glazing(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import exposed_glazing
        gray=np.zeros((100,100),np.uint8)
        labels=gray.copy()
        labels[41:57,30:71]=3
        e=SimpleNamespace(gray=gray,semantic=labels,valid=np.ones_like(gray,dtype=bool),
                          eye=5,alt=2,distance=30,sx=10,sy=10,h=100)
        frame=dict(role="opening",x=3,y=3,w=4,h=3)
        panel=dict(frame,rail=True,style="panel",railHeight=1.4,d=.5)
        self.assertGreater(exposed_glazing(e,[panel]),exposed_glazing(e,[frame]))
        self.assertEqual(exposed_glazing(e,[dict(panel,style="pickets")]),exposed_glazing(e,[frame]))

    def test_partial_panel_needs_independent_visible_edges(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import split_fascia_support
        gray=np.full((120,160),45,np.uint8)
        gray[45:70,15:145]=180
        valid=np.ones_like(gray,dtype=bool)
        e=SimpleNamespace(gray=gray,valid=valid,w=160,h=120)
        valid[:,70:90]=False
        self.assertIsNotNone(split_fascia_support(e,80,45,130,25))
        valid[:,25:135]=False
        self.assertIsNone(split_fascia_support(e,80,45,130,25))

    def test_slab_projection_hides_rays_only_inside_underside(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import slab_visibility
        gray=np.zeros((140,160),np.uint8)
        valid=np.ones_like(gray,dtype=bool)
        valid[:,0]=False
        e=SimpleNamespace(gray=gray,valid=valid,w=160,h=140,sx=10,sy=10,
                          eye=1,alt=1,distance=10)
        q=dict(kind="terrace",x=5,y=6,z=0,w=4,h=1.1,d=2)
        visible=slab_visibility(e,[q])
        self.assertFalse(visible[73,75])
        self.assertTrue(visible[60,75])
        self.assertTrue(visible[84,75])
        self.assertFalse(visible[:,0].any())
        self.assertTrue(valid[73,75])

    def test_assignment_keeps_separate_window_tracks(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import aperture_tracks
        gray=np.full((500,240),160,np.uint8)
        target=np.zeros_like(gray,dtype=bool)
        for j in range(8):
            for x in (50,83):
                target[20+j*60:50+j*60,x+j:x+24+j]=True
        gray[target]=45
        valid=np.ones_like(target)
        e=SimpleNamespace(gray=gray,image=np.repeat(gray[:,:,None],3,axis=2),target=target,valid=valid,w=240,h=500,sx=20,sy=20)
        tracks=aperture_tracks(e,60)
        self.assertEqual(sorted(map(len,tracks)),[8,8])
        self.assertTrue(all(max(p[0] for p in t)-min(p[0] for p in t)<9 for t in tracks))
        valid[:,82:]=False
        self.assertEqual(list(map(len,aperture_tracks(e,60))),[8])

    def test_raised_border_rejects_filled_paint(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import raised_boxes
        gray=np.full((180,180),80,np.uint8)
        gray[45:105,25:65]=220
        gray[52:98,32:58]=45
        gray[45:105,100:140]=220
        e=SimpleNamespace(gray=gray,image=np.repeat(gray[:,:,None],3,axis=2),
            w=180,h=180,valid=np.ones_like(gray,dtype=bool),sx=20,sy=20)
        boxes=list(raised_boxes(e,60))
        self.assertEqual(len(boxes),1)
        self.assertLess(boxes[0][0],70)

    def test_aperture_sides_end_at_corners(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import bounded_light,perimeter_contrast
        gray=np.full((120,120),165,np.uint8)
        gray[40:80,40:80]=54
        e=SimpleNamespace(gray=gray,valid=np.ones_like(gray,dtype=bool),target=gray<100,
            sx=20,sy=20,w=120,h=120,distance=20,eye=0,alt=0)
        p=dict(plane=0,x=2,y=2,w=2,h=2)
        self.assertTrue(bounded_light(e,p))
        self.assertGreater(perimeter_contrast(e,p),20)
        gray[:,40:80]=54
        self.assertFalse(bounded_light(e,p))
        self.assertEqual(perimeter_contrast(e,p),0)
        gray[:40]=gray[80:]=165
        e.valid[50,50]=False
        self.assertFalse(bounded_light(e,p))

    def test_shadow_match_respects_mask_and_solid_wall(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import sibling_light
        b=dict(x=3.,y=2.,w=1.,h=2.,trim=.2,z=0.,front=0.)
        for dark,visible,expected in [(False,True,False),(True,True,True),(True,False,False)]:
            gray=np.full((120,160),170,np.uint8)
            if dark:gray[40:80,87:112]=50
            valid=np.ones_like(gray,dtype=bool)
            valid[:,82:]=visible
            e=SimpleNamespace(gray=gray,valid=valid,sx=20,sy=20,w=160,h=120,
                distance=15,eye=0,alt=0,wall=dict(width=8.))
            self.assertEqual(bool(sibling_light(e,b)),expected)

    def test_return_rectification_needs_visible_courses(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import return_rows
        gray=np.full((640,260),60,np.uint8)
        e=SimpleNamespace(gray=gray,sx=20,sy=20,w=260,h=640,distance=14,eye=26,alt=2,
                         valid=np.ones_like(gray,dtype=bool))
        x=6
        for u in range(118,178):
            k=(x-e.eye)/(u/e.sx-e.eye)
            for y in range(5,27,3):
                v=round(e.h-(e.alt+(y-e.alt)/k)*e.sy)
                gray[v-2:v+3,u]=175
        e.image=np.repeat(gray[:,:,None],3,axis=2)
        rows=return_rows(e,x,0,-2,3)
        self.assertEqual(len(rows),8)
        self.assertTrue(all(abs(h-y)<.1 for (h,_,_),y in zip(rows,range(5,27,3))))
        e.valid[:,135:145]=False
        self.assertEqual(return_rows(e,x,0,-2,3),[])

    def test_terminal_roof_preserves_visible_upper_wall(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import terminal_roofs
        valid=np.zeros((200,160),bool)
        valid[40:,:140]=True
        e=SimpleNamespace(sx=20,sy=20,w=160,h=200,distance=20,eye=0,alt=2,
                          valid=valid,wall=dict(height=10,width=8))
        g=dict(design=dict(relief=dict(strips=[
            dict(x=0,w=7,projection=0,roof=dict(top=8,band=.2,lip=.1,color="#112233")),
            dict(x=7,w=1,projection=0)])))
        _,c=next(terminal_roofs(e,g,[]))
        self.assertTrue(c["design"]["relief"]["strips"][1]["roof"]["inferred"])
        self.assertNotIn("roof",g["design"]["relief"]["strips"][1])
        valid[10:40,140:]=True
        self.assertFalse(list(terminal_roofs(e,g,[])))

    def test_return_roof_mirror_and_order(self):
        from tests.test_grammar_studio import example
        from backend.facade_atlas import rules
        graph,scene=example()
        line=[dict(x=0,h=19),dict(x=4,h=19),dict(x=18,h=24)]
        graph["design"]["relief"]=dict(base=0,strips=[],rearEaves=line)
        graph["design"]["mirror"]=True
        data=rules.synthesize(graph,scene)["parts"][0]["relief"]
        self.assertEqual([q["x"] for q in data["rearEaves"]],[0,14,18])
        self.assertEqual([q["h"] for q in data["rearEaves"]],[24,19,19])
        line[1]["x"]=0
        with self.assertRaises(ValueError):
            rules.synthesize(graph,scene)

    def test_corner_needs_multiple_visible_horizontal_lips(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import corner_rays
        e=SimpleNamespace(gray=np.full((420,240),100,np.uint8),eye=22,sx=20,sy=20,
                          distance=14,w=240,h=420,valid=np.ones((420,240),bool))
        rays=[(232,y+20,180,y,2.4) for y in range(60,301,60)]
        with patch("backend.facade_atlas.reconstruction.sloping_rays",return_value=rays):
            self.assertFalse(list(corner_rays(e,60)))
            for _,_,_,y,_ in rays:e.gray[y-3:y,155:180]=210
            sign,matched=next(corner_rays(e,60))
            self.assertEqual((sign,len(matched)),(1,5))
            e.valid[:150]=False
            self.assertFalse(list(corner_rays(e,60)))

    def test_sky_trace_stops_on_other_owners(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import upper_edge
        support=np.zeros((160,80),bool)
        support[40:]=True
        sky=~support
        support[70:73,20:30]=False
        valid=np.ones((40,80),bool)
        valid[:,45:]=False
        e=SimpleNamespace(upper=(None,support,sky,120),sy=10,valid=valid)
        x,h=upper_edge(e)
        self.assertEqual(list(x),list(range(20))+list(range(30,45)))
        self.assertTrue(np.all(h==8))

    def test_upper_repetition_ignores_masked_bands(self):
        from types import SimpleNamespace
        from backend.facade_atlas.reconstruction import vertical_period
        img=np.full((180,90,3),130,np.uint8)
        mask=np.ones((180,90),bool)
        for i in range(6):img[i*30:i*30+13]=60
        e=SimpleNamespace(upper=(img,mask,None,180),sy=10)
        strength,pitch=vertical_period(e,np.arange(90),18)
        self.assertEqual(pitch,3)
        self.assertGreater(strength,.95)
        mask[:]=False
        self.assertIsNone(vertical_period(e,np.arange(90),18))

    def test_upper_openings_require_survey_and_flag(self):
        from tests.test_grammar_studio import example
        from backend.facade_atlas import rules
        graph,scene=example()
        d=graph["design"]
        d["relief"]=dict(base=0,strips=[],upperSurvey=dict(top=31))
        d["origin"]+=3
        base=rules.synthesize(graph,scene)
        d["stations"][0]["upper"]=True
        extra=rules.synthesize(graph,scene)
        self.assertEqual(len(extra["parts"]),1+len(base["parts"]))
        del d["relief"]["upperSurvey"]
        self.assertEqual(len(rules.synthesize(graph,scene)["parts"]),len(base["parts"]))

    def test_jamb_consensus_requires_independent_floors(self):
        from backend.facade_atlas.reconstruction import jamb_consensus
        left=[6,25,5,0,9]
        right=[4,2,6,18,3]
        self.assertEqual(jamb_consensus([left]*4,2),(-1,20.0))
        self.assertEqual(jamb_consensus([right]*4,2),(1,12.0))
        self.assertIsNone(jamb_consensus([left,right,left,right],2))
        self.assertIsNone(jamb_consensus([left,left,left,right],2))
        self.assertIsNone(jamb_consensus([left]*3,2))
        self.assertIsNone(jamb_consensus([[3,4,5,4,3]]*6,2))
        self.assertIsNone(jamb_consensus([[0,1,2,3,np.nan]]*4,2))
