"""Cross-scale design checks independent of Street View and map services."""

import math
import unittest

from shapely.geometry import Polygon

from backend.grammar.compose import outline, preset, recipes, stand
from backend.grammar.holdout import explained
from backend.grammar.massing import PATTERNS, plots, revise
from backend.grammar.node import Node
from backend.grammar.skyline import CROWNS, crown
from backend.grammar.studio import generate


def preview(name="plaza_attic_tower_axial", **options):
    return generate(name, 5, 21, 15, 0, False, 4, **options)


class StudioTest(unittest.TestCase):
    def setUp(self):
        self.b = stand(outline("bar", 24, 15), 30, 10)

    def test_patterns(self):
        self.assertGreaterEqual(len(PATTERNS), 150)
        signatures = set()
        for name in PATTERNS:
            lots = plots(self.b, name, repeat=2)
            rings = [Polygon(l.footprint_local) for l in lots]
            self.assertTrue(all(a.disjoint(b) for i, a in enumerate(rings) for b in rings[:i]), name)
            signatures.add(tuple((round(x, 3), round(y, 3), l.height) for l in lots for x, y in l.footprint_local))
        self.assertEqual(len(signatures), len(PATTERNS))

    def test_massing(self):
        for mode in ("mixed", "wing", "recess", "chamfer", "block"):
            with self.subTest(mode):
                result, features = revise(self.b, mode, 4, 2)
                self.assertEqual(len(features), 4)
                self.assertTrue(all(Polygon(p.footprint_local).is_valid for p in result))
                _, parts, edits = preview(mode=mode, revision=1, intensity=3)
                self.assertTrue(all(f.pieces for b in parts for f in b.facades))
                self.assertGreater(sum(len(b.facades) for b in parts), 4)
                self.assertEqual(len(edits), 3)

    def test_all_plans_accept_structural_edits(self):
        for plan in {preset(k).get("plan", "bar") for k in recipes()}:
            building = stand(outline(plan, 28, 17), 30, 10)
            for mode in ("wing", "recess", "block", "mixed"):
                with self.subTest(plan=plan, mode=mode):
                    revised, features = revise(building, mode, 3, 7)
                    self.assertTrue(features)
                    self.assertTrue(all(Polygon(p.footprint_local).is_valid for p in revised))

    def test_crowns(self):
        b = revise(self.b, "recess", 3, 1)[0][0]
        for name in CROWNS:
            parts = crown(b, name, 1, "graphite", 45)
            self.assertTrue(parts, name)
            self.assertTrue(all(min(p.width, p.height, p.depth) > 0 and math.isfinite(p.v) for p in parts), name)
            self.assertEqual(len(parts), len({p.id for p in parts}))

    def test_neighbourhood_lods(self):
        options = {
            "pattern": "shared_green_plaza",
            "mix": 1,
            "secondary": "detached_family_house",
            "rotation": 27,
            "roof": "paired_lift_cores",
            "angle_mix": 6,
            "scale_mix": 0.2,
            "revision": 1,
        }
        tree, full, _ = preview(**options, detail=2)
        other, simple, _ = preview(**options, simplified=True)
        self.assertEqual(tree.params, other.params)
        self.assertEqual([(b.height, b.footprint_local) for b in full], [(b.height, b.footprint_local) for b in simple])
        self.assertTrue(any(n.level == "detail" for n in tree.walk()))
        self.assertTrue(any(p.model_id.startswith("detail.") for b in full for p in b.facade_elements))
        self.assertLess(sum(len(b.facade_elements) for b in simple), sum(len(b.facade_elements) for b in full))
        self.assertTrue(tree.params["site"]["road"])

    def test_observed_studies(self):
        from backend.grammar.observations import MOTIFS

        for key in MOTIFS:
            with self.subTest(key):
                _, blocks, _ = preview(motif=key)
                entries = [e for e in blocks[0].facade_elements if e.model_id.startswith("study.")]
                self.assertTrue(entries)
                self.assertTrue(all(e.depth > 0 and len(e.outline_uv) >= 3 for e in entries))

    def test_treatments_and_construction(self):
        for style in ("reveal", "projecting", "screened"):
            for treatment in ("lightweight", "weathered", "retrofit"):
                _, blocks, changes = generate(
                    "detached_family_house",
                    3,
                    16,
                    11,
                    3,
                    True,
                    8,
                    construction=style,
                    treatment=treatment,
                    site=treatment,
                )
                self.assertTrue(changes)
                self.assertTrue(blocks[0].facade_elements)

    def test_borrowing_is_counted(self):
        root = Node("generic_building", "building")
        for i in range(2):
            volume = Node("volume.core", "volume")
            root.children.append(volume)
            cell = Node("generic_cell", "cell", size=[4, 5])
            cell.provenance.source = "borrowed" if i else "observed"
            volume.children.append(
                Node("generic_face", "face", size=[4, 5], children=[cell], params={"from_preset": "example"})
            )
        self.assertEqual(explained(root)["borrowed"], 0.5)
        self.assertEqual(explained(root)["library"], 0.5)
