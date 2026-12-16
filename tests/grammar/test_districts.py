"""Cross-scale design checks for the studio and district compiler."""

import unittest

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from backend.grammar.commons import YARDS, sitekit, yard
from backend.grammar.compose import outline, stand
from backend.grammar.districts import CIVIC, LOCAL, OPEN, PLANS
from backend.grammar.massing import MODES, revise
from backend.grammar.programmes import REGISTERS
from backend.grammar.skyline import SECTIONS
from backend.grammar.studio import generate


class DistrictTests(unittest.TestCase):
    def test_plot_override_export_and_validation(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from backend.grammar.api import router

        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)
        query = {
            "type": "garden_kindergarten",
            "district": "lisice_green_axis",
            "zones": "Tgp/gbg/xfs",
            "lift": 3.6,
            "roof": "lisice_folded_hood",
            "spine": 3,
            "cross_axis": 2,
            "around": True,
        }
        url = "/api/grammar/preview"
        result = client.get(url, params=query)
        self.assertEqual(result.status_code, 200)
        data = result.json()
        self.assertEqual(data["summary"]["plan"], query["zones"].split("/"))
        self.assertEqual(data["summary"]["site"]["base_m"], 3.6)
        self.assertIn("folded_metal", data["material_intent"]["by_model_id"].values())
        self.assertTrue(
            all(f["pieces"] for b in data["buildings"] for f in b["facades"])
        )
        self.assertEqual(
            client.get(url, params={**query, "zones": "Z/?"}).status_code, 422
        )

    def test_party_wall_bisects_window(self):
        from backend.grammar.studio import contacts
        from backend.models import FacadeElementPlacement

        left = stand([[0, 0], [10, 0], [10, 10], [0, 10]], 6, 2)
        right = stand([[5, -4], [10, -4], [10, -0.00004], [5, -0.00004]], 3, 1)
        left.facade_elements = [
            FacadeElementPlacement(
                id=str(i),
                model_id="window",
                category="Window",
                family="window",
                facade_index=0,
                u=0.46,
                v=v,
                width=1.5,
                height=1,
            )
            for i, v in enumerate([0.25, 0.75])
        ]
        contacts([left, right])
        self.assertEqual([e.id for e in left.facade_elements], ["1"])

    def test_plans(self):
        self.assertGreaterEqual(len(set(PLANS.values())), 40)
        for key, plan in PLANS.items():
            with self.subTest(key=key):
                rows = plan.split("/")
                self.assertEqual(len(set(map(len, rows))), 1)
                self.assertFalse(set("".join(rows)) - set(LOCAL | OPEN | CIVIC))
                t, blocks, _ = generate(
                    "garden_kindergarten",
                    2,
                    13,
                    11,
                    0,
                    False,
                    4,
                    district=key,
                    simplified=True,
                    street_detail=3,
                )
                self.assertEqual(t.level, "district")
                self.assertEqual(len(blocks), len({b.id for b in blocks}))
                site = t.params["site"]
                roads = unary_union([Polygon(r[0]) for r in site["road"]])
                for b in blocks:
                    self.assertTrue(roads.disjoint(Polygon(b.footprint_local)))
                    for face in b.facades:
                        for p in (face.p0, face.p1):
                            self.assertLess(
                                Polygon(b.footprint_local).boundary.distance(Point(p)),
                                0.00008,
                            )
                self.assertEqual(len(site["parts"]), len(site["furniture"]))
                self.assertTrue(site["walk"] and site["trees"])

    def test_edit_modes(self):
        base = stand(outline("bar", 30, 20), 15, 5)
        for key in MODES:
            with self.subTest(key=key):
                parts, log = revise(base, key, 3, 7)
                self.assertTrue(log)
                for part in parts:
                    self.assertTrue(Polygon(part.footprint_local).is_valid)

    def test_ground_kits(self):
        for key in YARDS:
            s = sitekit()
            yard(s, key, 0, 0, 1, 5)
            self.assertEqual(len(s["parts"]), len(s["furniture"]))
            self.assertTrue(all(min(item[3:6]) > 0 for item in s["furniture"]))
            self.assertTrue(all(m in s["materials"] for _, m in s["parts"]))

    def test_roof_and_face_edits(self):
        for i, key in enumerate(SECTIONS):
            with self.subTest(key=key):
                _, parts, edits = generate(
                    "blue_metal_crown_tower",
                    3,
                    16,
                    12,
                    2,
                    True,
                    7,
                    side="strip.inner_pier",
                    register=list(REGISTERS)[i % len(REGISTERS)],
                    revision=3,
                    mode="lantern",
                    roof=key,
                )
                self.assertTrue(all(f.pieces for b in parts for f in b.facades))
                self.assertTrue(
                    any(
                        e.model_id.endswith(".rib")
                        for b in parts
                        for e in b.facade_elements
                    )
                )
                self.assertFalse(any(r.get("roof") for r in edits))

    def test_two_storey_mega_slab(self):
        _, blocks, _ = generate(
            "curved_city_wall_mega_slab_with_podium_shops",
            2,
            8,
            12,
            2,
            True,
            7,
            revision=3,
            mode="wing",
            intensity=4,
            roof="continental_end_frame",
            side="strip.oriel_doksat_strip_screened",
        )
        self.assertTrue(all(f.pieces for b in blocks for f in b.facades))
