"""Exercise accepted results, including the geometry filters after random choice."""

import unittest
from collections import Counter
from shapely.geometry import Polygon
from shapely.ops import unary_union

from backend.grammar.assemblies import KITS, PROFILES, panels
from backend.grammar.compose import outline, stand, recipes, demo, preset, compose
from backend.grammar.constellations import FORMS
from backend.grammar.districts import PLANS
from backend.grammar.estates import ROUTES
from backend.grammar.library import load_library, Context
from backend.grammar.massing import MODES, PATTERNS, revise
from backend.grammar.presets import apply_preset
from backend.grammar.studio import generate
from backend.grammar.validate import validate


class ExpansionTests(unittest.TestCase):
    def test_mixed_emits_every_registered_style(self):
        base = stand(outline("bar", 30, 15), 24, 8)
        seen = Counter()
        for revision in range(400):
            _, log = revise(base, "mixed", 3, revision)
            self.assertEqual(len(log), len(set(log)))
            seen.update(log)
        self.assertEqual(set(seen), set(MODES) - {"mixed"})

    def test_assembly_sections_are_distinct_and_inside_the_bay(self):
        for kit in KITS:
            shapes = {panels(kit, p) for p in PROFILES}
            self.assertEqual(len(shapes), len(PROFILES))
            for shape in shapes:
                for x, y, w, h, d in shape:
                    self.assertGreater(min(w, h, d), 0)
                    self.assertGreaterEqual(min(x, y), 0)
                    self.assertLessEqual(max(x + w, y + h), 1.00001)

    def test_studies_have_distinct_structural_signatures(self):
        forms = set()
        for item in recipes().values():
            if item["number"] >= 317:
                forms.add(
                    (
                        item["plan"],
                        item["front"]["pattern"],
                        item["side"]["pattern"],
                        item["back"]["pattern"],
                        item["front"]["ground"],
                        item["roof"],
                    )
                )
        self.assertEqual(len(forms), 2025)
        spec = preset("riverside_winter_garden_light")
        self.assertFalse(
            validate(
                compose(spec, demo(spec)),
                load_library(),
                Context(spec["era"], spec["class"]),
            )
        )

    def test_photo_returns_use_donor_elements(self):
        building = stand(outline("bar", 4, 5), 12, 4)
        from backend.grammar.node import Node

        for key, p in load_library().presets.items():
            donors = {
                n.type
                for face in p["faces"].values()
                for n in Node.from_dict(face).walk()
                if n.level == "element"
            }
            copied = {
                n.type
                for face in apply_preset(p, building, [1, 0]).children[0].children
                if face.level == "face"
                for n in face.walk()
                if n.level == "element"
            }
            if donors:
                self.assertTrue(copied and copied <= donors, key)

    def test_street_clearance(self):
        self.assertGreaterEqual(len(FORMS), 50)
        self.assertGreaterEqual(len(PLANS), 400)
        self.assertGreaterEqual(len(PATTERNS), 1600)
        self.assertGreaterEqual(len(ROUTES), 50)
        for key, access in [("market_fingers", ""), ("river_ring", "loop_park")]:
            tree, buildings, _ = generate(
                "garden_kindergarten",
                2,
                13,
                11,
                0,
                False,
                4,
                district=key,
                access=access,
                parking=16,
                garage=2,
                plaza=14,
                simplified=True,
                street_detail=3,
            )
            site = tree.params["site"]
            roads = unary_union([Polygon(r[0]) for r in site["road"]])
            for b in buildings:
                self.assertTrue(roads.disjoint(Polygon(b.footprint_local)))
            self.assertEqual(len(site["parts"]), len(site["furniture"]))
            self.assertTrue(any(name == "parking pad" for name, _ in site["parts"]))
