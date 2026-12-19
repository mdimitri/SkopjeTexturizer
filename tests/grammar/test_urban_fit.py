"""Cross-check exported geometry, not just the requested parameters."""
import math
import unittest

from shapely.geometry import Polygon
from shapely.ops import unary_union

from backend.grammar.studio import generate
from backend.grammar.parking import demand
from backend.grammar.compose import stand


def make(**options):
    return generate("blue_metal_crown_tower", 9, 23, 15, 0, False, 4,
                    simplified=True, **options)[:2]


def layer(site,key):
    return unary_union([Polygon(r[0],r[1:]) for r in site[key]])


class UrbanFitTest(unittest.TestCase):
    def test_ground_surfaces_have_disjoint_interiors(self):
        from itertools import combinations
        from shapely.geometry import box
        cases = [
            dict(pattern="shared_green_parallel", walk=5, road=2),
            dict(single_access=True, access="court_east", edge="river", walk=5, amenity="futsal"),
            dict(pattern="garden_plots_courts", edge="rectangle", plaza=20, amenity="basketball"),
            dict(district="lisice_green_axis", edge="river", walk=4, yard_scale=1.5),
            dict(district="schools_square", access="spine_east", amenity="basketball"),
        ]
        for config in cases:
            with self.subTest(config=config):
                tree, blocks = make(parking_ratio=.35, **config)
                site = tree.params["site"]
                surfaces = {key:layer(site,key) for key in ("road","parking","walk","plazas")}
                surfaces["buildings"] = unary_union([Polygon(b.footprint_local) for b in blocks])
                surfaces["courts"] = unary_union([
                    box(x-w/2,y-d/2,x+w/2,y+d/2)
                    for (x,y,_,w,d,*_), (kind,_) in zip(site["furniture"],site["parts"])
                    if kind=="apron"
                ])
                for a,b in combinations(surfaces,2):
                    self.assertLess(surfaces[a].intersection(surfaces[b]).area,1e-5,(a,b))

    def test_courts_follow_frontages_and_keep_crossings_clear(self):
        from shapely.geometry import LineString, Point
        for options in [dict(pattern="shared_green_parallel"),dict(district="lisice_green_axis",parking_ratio=.2)]:
            tree,buildings=make(**options)
            site=tree.params["site"]
            courts=layer(site,"plazas")
            self.assertGreater(courts.area,200)
            self.assertGreater(len(site["plazas"]),1)
            self.assertGreater(courts.minimum_rotated_rectangle.area,courts.area*1.1)
            seats=[Point(p[:2]) for (tag,_),p in zip(site["parts"],site["furniture"]) if tag=="plaza seat"]
            self.assertGreaterEqual(len(seats),2)
            for pt in seats:
                self.assertTrue(courts.covers(pt.buffer(1)))
                self.assertTrue(all(pt.distance(LineString(line))>1 for line in site["pedestrian_links"]))
            for rings in site["plazas"]:
                courtyard=Polygon(rings[0],rings[1:])
                self.assertTrue(courtyard.is_valid)
                # Allow the .9 m facade clearance plus a 1.5 m inward fillet.
                self.assertTrue(any(courtyard.distance(Polygon(b.footprint_local))<=2.41 for b in buildings))
                self.assertTrue(any(LineString(path).intersects(courtyard) for path in site["pedestrian_links"]))
                self.assertLess(courtyard.area,courtyard.minimum_rotated_rectangle.area*.96)

    def test_plaza_returns_are_curved_including_holes(self):
        from shapely.geometry import Point,box
        from backend.grammar.pedestrian import rounded_court
        from shapely.geometry.polygon import orient
        def check(court):
            poly=orient(court,1)
            for ring in [poly.exterior,*poly.interiors]:
                points=list(ring.coords)[:-1]
                for i,(x,y) in enumerate(points):
                    a,b=points[i-1]
                    c,d=points[(i+1)%len(points)]
                    turn=math.atan2((x-a)*(d-y)-(y-b)*(c-x),(x-a)*(c-x)+(y-b)*(d-y))
                    self.assertGreaterEqual(math.degrees(turn),-12.001)
        free=box(0,0,45,36).difference(box(12,10,19,18)).difference(box(28,20,45,36))
        court=rounded_court(box(0,0,45,36),free,Point(8,8),2.5)
        self.assertTrue(free.covers(court))
        self.assertEqual(len(court.interiors),1)
        check(court)
        for config in [dict(pattern="garden_plots_courts"),dict(district="lisice_green_axis")]:
            tree,_=make(parking_ratio=.2,**config)
            for rings in tree.params["site"]["plazas"]:
                check(Polygon(rings[0],rings[1:]))

    def test_population_and_shared_podium(self):
        base=stand([[0,0],[20,0],[20,10],[0,10]],6,2)
        top=stand([[0,0],[10,0],[10,10],[0,10]],15,5)
        p=demand([base,top],dict(parking_ratio=.3))
        self.assertEqual(p["residents"],round(700*.8*526502/14005920))
        self.assertEqual(p["requested"],math.ceil(.3*p["residents"]))
        self.assertEqual(demand([base],dict(parking_ratio=.5,housing=[]))["requested"],0)

    def test_parking_capacity_and_access(self):
        for config in [dict(pattern="shared_green_parallel"),dict(district="lisice_green_axis")]:
            tree,buildings=make(parking_ratio=.2,**config)
            site=tree.params["site"]
            p=site["parking_summary"]
            self.assertEqual(p["requested"],math.ceil(.2*p["residents"]))
            self.assertGreater(p["lots"],0)
            self.assertGreater(p["lanes"],0)
            self.assertLessEqual(p["provided"],p["requested"])
            self.assertEqual(sum(r["spaces"] for r in site["parking_groups"]),p["provided"])
            self.assertEqual(sum(name=="parking pad" for name,_ in site["parts"]),p["provided"])
            self.assertEqual(sum(name=="bay stripe" for name,_ in site["parts"]),2*p["provided"])
            self.assertEqual(len(site["parts"]),len(site["furniture"]))
            ground=unary_union([Polygon(b.footprint_local) for b in buildings])
            road=layer(site,"road")
            parking=layer(site,"parking")
            plazas=layer(site,"plazas")
            self.assertTrue(site["pedestrian_links"] and site["plazas"])
            self.assertTrue(ground.disjoint(parking.union(plazas).union(road)))
            self.assertTrue(parking.disjoint(plazas))
            self.assertLess(parking.intersection(layer(site,"walk")).area,1e-5)
            for zone in site["parking"]:
                self.assertTrue(Polygon(zone[0],zone[1:]).intersects(road))
            off,_=make(parking_ratio=0,**config)
            self.assertEqual(off.params["site"]["parking"],[])
            self.assertAlmostEqual(layer(site,"grass").area,layer(off.params["site"],"grass").area,places=3)

    def test_diagonal_and_central_parking(self):
        tree,_=make(district="lisice_green_axis",parking_ratio=.3)
        site=tree.params["site"]
        info=site["parking_summary"]
        self.assertGreater(info["diagonal"],0)
        self.assertGreater(info["central"],0)
        for group in site["parking_groups"]:
            if group["kind"] in ("diagonal","central"):
                self.assertEqual(group["angle"],45)
                self.assertGreater(group["band"],(5+2.6)/math.sqrt(2))
                self.assertGreaterEqual(group["width"],group["band"]+
                                        (9 if group["kind"]=="central" else 6))
        stats=site["building_stats"]
        for key in ["residents","requested","provided"]:
            self.assertEqual(sum(r[key] for r in stats),info[key])
        self.assertTrue(all(r["provided"]<=r["requested"] for r in stats))
        self.assertTrue(any(not r["residential"] and not r["residents"] for r in stats))

    def test_single_building_access_and_combined_volumes(self):
        tree,_=make(single_access=True,parking_ratio=.3)
        site=tree.params["site"]
        self.assertTrue(site["road"] and site["parking"])
        self.assertEqual(len(site["building_stats"]),1)
        self.assertEqual(site["building_stats"][0]["gross_m2"],23*15*9)
        from backend.grammar.parking import selection_stats
        base=stand([[0,0],[20,0],[20,10],[0,10]],6,2,"A#1")
        top=stand([[0,0],[10,0],[10,10],[0,10]],15,5,"A#2")
        stats=selection_stats([base,top],dict(parking_ratio=.3),{})
        self.assertEqual(len(stats),1)
        self.assertEqual(stats[0]["gross_m2"],700)
        self.assertEqual(stats[0]["provided"],0)

    def test_rotated_mall_keeps_clearance_from_mixed_housing(self):
        tree,blocks,_ = generate("blue_metal_crown_tower",11,45,17,0,False,4,
            district="forum_crescent_gate", secondary="detached_family_house",
            pattern="shared_green_parallel", plot_types="211", simplified=True,
            margin=7, walk=1.8, green=0, street_detail=0)
        self.assertEqual(tree.params["layout"][1]["zone"],"m")
        for i,b in enumerate(blocks):
            for other in blocks[:i]:
                if b.id.split("-",2)[:2] != other.id.split("-",2)[:2]:
                    distance=Polygon(b.footprint_local).distance(Polygon(other.footprint_local))
                    self.assertGreaterEqual(distance,7*.74,(b.id,other.id))

    def test_boulevard_survives_rounding_in_mixed_low_rise_district(self):
        def profile(skyline):
            _,blocks,_ = generate("detached_family_house",3,12,9,0,False,4,
                district="orchard_woven",secondary="blue_metal_crown_tower",mix=.33,
                placement="edge",district_fit="paired",skyline=skyline,simplified=True)
            return {b.id:(b.footprint_local,b.levels) for b in blocks}
        original,avenue = profile("original"),profile("avenue")
        self.assertEqual(original.keys(),avenue.keys())
        self.assertTrue(all(original[k][0]==avenue[k][0] for k in original))
        self.assertTrue(any(original[k][1]!=avenue[k][1] for k in original))

    def test_ring_centres_and_crest(self):
        from backend.grammar.districts import OUTLINES
        plan="schools_ring"
        tree,blocks=make(district=plan,skyline="crest",height_mix=0,pattern="shared_green_enclave")
        scale=math.hypot(*tree.params["centres"][0])/math.hypot(*OUTLINES[plan][0][:2])
        for (x,y,*_), (u,v) in zip(OUTLINES[plan],tree.params["centres"]):
            self.assertAlmostEqual(u,x*scale)
            self.assertAlmostEqual(v,y*scale)
        homes=[b for b in blocks if b.id.startswith("0-0-")]
        self.assertGreater(min(homes,key=lambda b:b.centroid_local[0]).levels,
                           max(homes,key=lambda b:b.centroid_local[0]).levels)

    def test_terraces_include_second_family(self):
        opts=dict(district="lisice_green_axis",pattern="tower_park_paired",
                  secondary="detached_family_house",plot_types="12",height_mix=0)
        original,base=make(**opts,skyline="original")
        terraces,stepped=make(**opts,skyline="terraces")
        self.assertEqual(original.params["centres"],terraces.params["centres"])
        for index in ("0","1"):
            def storeys(blocks,row):
                return next(b.levels for b in blocks if b.id.startswith(f"0-{row}-") and b.id.endswith("plot-"+index))
            self.assertEqual(storeys(base,0),storeys(base,2))
            self.assertLess(storeys(stepped,0),storeys(stepped,2))

    def test_stacked_rows_and_normals(self):
        t,blocks=make(district="aerodrom_pairs",district_rows=2,district_fit="paired")
        self.assertTrue(any(c["mirrored"] for c in t.params["layout"]))
        self.assertGreater(len(blocks),30)
        for b in blocks:
            poly=Polygon(b.footprint_local)
            self.assertTrue(poly.is_valid)
            for face in b.facades:
                dx,dy=[b-a for a,b in zip(face.p0,face.p1)]
                self.assertAlmostEqual(dx*face.normal[0]+dy*face.normal[1],0,places=5)
        for i,b in enumerate(blocks):
            for other in blocks[:i]:
                if other.id.split("-",2)[:2]!=b.id.split("-",2)[:2]:
                    self.assertGreater(Polygon(b.footprint_local).distance(Polygon(other.footprint_local)),5)
