import copy
import unittest

from backend.grammar.novo import MEMBERS, build, recipe
from backend.grammar.novo.segments import conflicts, dimensions, order, validate
from backend.grammar.massing import stand


class SurveySectionsTest(unittest.TestCase):
    def test_section_count_carries_the_two_penthouse_rows(self):
        key="nl_attic"
        rule=recipe(key)["layout"]["segments"]
        self.assertEqual(MEMBERS[key]["address"],"Bato 65")
        for width,expected in [(25,1),(48,2),(73,3),(98,4),(122,5),(140,6)]:
            indices=order(rule,width)
            with self.subTest(width=width):
                boxes=build(key,7,indices)
                self.assertEqual(sum(r[7]=="setback" for r in boxes),expected*2)
                self.assertEqual(sum(r[7]=="stair bridge" for r in boxes),expected)
                self.assertEqual(sum(r[7]=="deck" for r in boxes)%expected,0)

    def test_no_repetition_at_source_dimensions(self):
        for key,s in MEMBERS.items():
            rule=recipe(key)["layout"]["segments"]
            self.assertEqual(order(rule,s["size"][0]),(),key)
            self.assertEqual(dimensions(rule,*s["size"]),tuple(s["size"]),key)

    def test_clearance_is_between_facing_exterior_walls(self):
        def rect(x):
            return stand([(x,0),(x+8,0),(x+8,7),(x,7)],12,4,"test")
        self.assertFalse(conflicts(rect(0),[],8))
        self.assertFalse(conflicts(rect(0),[rect(17)],8))
        self.assertEqual(list(conflicts(rect(0),[rect(9)],8).values()),[1])
        notch=stand([(0,0),(17,0),(17,15),(9,15),(9,6),(8,6),(8,15),(0,15)],12,4,"court")
        self.assertEqual(sorted(conflicts(notch,[],8).values()),[1,1])

    def test_structural_court_and_existing_voids(self):
        from backend.grammar.studio import generate
        from backend.grammar.novo.court import plan
        for key,depth,expected in [("nl_offset_long",21,False),("nl_offset_long",46,True),
                                   ("nl_attic",52,False)]:
            s=MEMBERS[key]
            block=generate(key,s["levels"],s["size"][0],depth,0,False,1)[1][0]
            court=plan(block,key,s["levels"])
            self.assertEqual(bool(court),expected,key)
            if court:
                self.assertGreaterEqual(min(court["size"]),court["clear"])
                self.assertEqual(len(court["cut"]),2)

    def test_parent_sections_and_shorter_commercial_frames(self):
        from backend.grammar.studio import generate
        from backend.grammar.novo.wings import payload
        key="nl_offset_long"
        blocks=generate(key,9,107,21,0,False,1,revision=1,mode="wing,annex_bow")[1]
        self.assertEqual(len(blocks),2)
        for i,b in enumerate(blocks):
            data=payload(b._wings)
            self.assertEqual(data["separate"],bool(i))
            item=data["items"][0]
            self.assertEqual(item["key"],key)
            tags={r[7] for r in data["models"][item["source"]]["boxes"]}
            self.assertTrue({"wall","pane","rail"}<=tags)
        rows=build("nl_portal_1174836238",1)
        self.assertTrue(all(r[1]>=0 for r in rows if r[7]=="shadow gap"))
        self.assertTrue(all(r[1]+r[4]/2<6 for r in rows if r[7] in ("mullion","portal")))

    def test_small_wings_stay_guarded_and_special_roofs_remain_distinct(self):
        from backend.grammar.studio import generate
        from backend.grammar.novo.wings import payload
        for key in ("nl_core","nl_compact","nl_fuel","nl_chapel"):
            s=MEMBERS[key]
            w,d=s["size"]
            blocks=generate(key,s["levels"],round(w*1.37),d,0,False,1,
                            revision=1,mode="wing,annex_bow")[1]
            items=[item for b in blocks for item in payload(b._wings)["items"]]
            self.assertEqual(len(items),2,key)
            self.assertTrue(all(i["faceted"] for i in items))
            if s["residential"]:
                self.assertTrue(any(i["closed"] for i in items))
            self.assertFalse(blocks[0]._splice["add"])

    def test_slender_lot_still_respects_native_storeys(self):
        from backend.grammar.studio import generate
        for key in ("nl_offset_long","nl_core","nl_portal"):
            b=generate(key,50,9,10,0,False,1)[1][0]
            self.assertLess(b.levels,50)
            self.assertGreaterEqual(b.levels,MEMBERS[key]["levels"])

    def test_linked_courts_leave_occupied_bridges(self):
        from backend.grammar.studio import generate
        from backend.grammar.novo.court import plan
        from shapely.geometry import Polygon
        key="nl_asnom_wings"
        block=generate(key,3,140,80,0,False,1)[1][0]
        court=plan(block,key,3)
        openings=[court,*court["others"]]
        self.assertEqual(len(openings),3)
        self.assertEqual(len(court["links"]),2)
        for opening in openings:
            self.assertGreaterEqual(min(opening["size"])-2*opening["step"],opening["clear"])
        for link in court["links"]:
            self.assertGreaterEqual(link["height"],2.3)
            self.assertGreater(Polygon(link["frame"]).area,20)
            self.assertEqual(len(link["footprint"]),2)

    def test_open_plans_and_shared_podium(self):
        from backend.grammar.novo.massing import compose
        from shapely.geometry import Polygon
        for key,form in [("nl_core","towers"),("nl_offset_long","H"),("nl_brick","U")]:
            plan=compose(key,25,140,80,lambda x,y:[x,y])
            self.assertEqual(plan["kind"],form)
            deck=Polygon(plan["bands"][-1]["outline"])
            self.assertTrue(all(deck.covers(Polygon(u["frame"])) for u in plan["upper"]))
            self.assertEqual(plan["base"]+max(u["levels"] for u in plan["upper"]),25)
            self.assertGreater(len({u["levels"] for u in plan["upper"]}),1)
            for court in plan["gardens"]:
                self.assertFalse(Polygon(court["frame"]).intersects(deck))

    def test_reject_incomplete_recipe(self):
        model=copy.deepcopy(recipe("nl_attic"))
        model["layout"]["segments"]["repeat"]=[]
        with self.assertRaises(ValueError):
            validate(model)
