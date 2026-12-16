"""Designs, building types, roofs, modifications and surroundings."""
import unittest

import numpy as np

from backend.grammar.compose import blend, compose, demo, outline, preset, recipes, stand
from backend.grammar.convert import to_v1
from backend.grammar.designs import source
from backend.grammar.layout import resolve
from backend.grammar.library import Context, load_library
from backend.grammar.modifications import catalogue, clash, modify, unroll
from backend.grammar.node import dumps
from backend.grammar.surroundings import Run, build, catalogue as around_catalogue, render, surround
from backend.grammar.validate import validate
from backend.grammar.volumes import to_prisms

LIBRARY = load_library()


def coverage(prism):
    """Share of every wall covered by wall panels."""
    return [sum((p.u1 - p.u0) * (p.v1 - p.v0) for p in f.pieces) for f in prism.facades]


def block(width=30, depth=12, levels=5):
    return stand(outline("bar", width, depth), levels * 3.0, levels, "block")


class DesignTest(unittest.TestCase):
    def test_every_bay_strip_row_and_roof_of_the_inventory_has_a_shape(self):
        shapes = source()
        for group, names in (("cells", ("window", "balcony", "solid", "door", "shop")), ("strips", ("strip",)), ("rows", ("row",)), ("roofs", ("roof",))):
            wanted = {n for n in LIBRARY.types if n.split(".")[0] in names}
            self.assertEqual(wanted - set(shapes[group]), set())


class PresetTest(unittest.TestCase):
    def test_all_city_types_are_valid_and_leave_no_holes(self):
        numbers = [r["number"] for r in recipes().values()]
        self.assertEqual(sorted(numbers), list(range(18, 2342)))
        for name in recipes():
            spec = preset(name)
            building = demo(spec)
            tree = compose(spec, building)
            with self.subTest(name):
                self.assertEqual(validate(tree, LIBRARY, Context(spec["era"], spec["class"])), [])
                for prism in to_prisms(tree, building):
                    self.assertGreater(min(coverage(prism)), 0.99)

    def test_a_type_adapts_to_awkward_footprints_and_heights(self):
        crooked = [[0, 0], [17, 1], [23, -2], [24, 9], [12, 11], [11, 18], [1, 16]]
        for name in ("long_slab_recessed_loggia_per_flat", "eclectic_townhouse_with_cornice_and_shuttered_windows", "glass_office_cube"):
            for levels in (1, 2, 14):
                building = stand(crooked, levels * 3.1, levels)
                with self.subTest(name=name, levels=levels):
                    prism = to_prisms(compose(preset(name), building), building)[0]
                    self.assertGreater(min(coverage(prism)), 0.99)

    def test_inheritance_and_blending(self):
        child, parent = preset("prefab_panel_point_tower"), preset("prefab_large_panel_slab_visible_joints")
        self.assertEqual(child["front"], parent["front"])
        self.assertNotEqual(child["levels"], parent["levels"])
        a, b = preset("point_tower_with_ochre_loggias"), preset("tower_with_chequerboard_balconies")
        mixed = blend(a, b, 0.3)
        self.assertEqual(mixed["front"], a["front"])
        self.assertEqual(mixed["colors"]["parapet"], [round(x + 0.3 * (y - x)) for x, y in zip(a["colors"]["parapet"], b["colors"]["parapet"])])
        building = demo(mixed)
        self.assertEqual(validate(compose(mixed, building), LIBRARY), [])


class ModificationTest(unittest.TestCase):
    def setUp(self):
        self.building = block()
        self.tree = compose(preset("long_slab_recessed_loggia_per_flat"), self.building)

    def test_catalogue_matches_the_inventory(self):
        wanted = {f"{m['section']}.{m['id']}" for m in LIBRARY.lists["modifications"]}
        self.assertEqual(set(catalogue()["modifications"]), wanted)

    def test_unrolled_wall_looks_the_same(self):
        for face in self.tree.children[0].children:
            if face.level != "face":
                continue
            def boxes(node):
                return sorted((p.node.type, round(p.x0, 3), round(p.y0, 3), round(p.x1, 3), round(p.y1, 3), str(p.color))
                              for p in resolve(node, *face.size) if p.node.level in ("cell", "element"))
            self.assertEqual(boxes(face), boxes(unroll(face, *face.size)))

    def test_changes_are_repeatable_and_leave_the_original_alone(self):
        before = dumps(self.tree)
        one, records = modify(self.tree, self.building, LIBRARY, era="late_socialist", intensity=4, seed=5)
        two, _ = modify(self.tree, self.building, LIBRARY, era="late_socialist", intensity=4, seed=5)
        self.assertEqual(dumps(self.tree), before)
        self.assertEqual(dumps(one), dumps(two))
        self.assertGreater(len(records), 10)
        self.assertNotEqual(dumps(one), dumps(modify(self.tree, self.building, LIBRARY, era="late_socialist", intensity=4, seed=6)[0]))
        self.assertEqual(modify(self.tree, self.building, LIBRARY, intensity=0)[1], [])

    def test_no_cell_gets_two_changes_that_exclude_each_other(self):
        for seed in range(4):
            _, records = modify(self.tree, self.building, LIBRARY, era="late_socialist", intensity=4, seed=seed)
            cells = {}
            for r in records:
                for c in r["cells"]:
                    cells.setdefault(tuple(c), set()).add(r["id"])
            for names in cells.values():
                self.assertFalse([(a, b) for a in names for b in names if clash(a, b)])

    def test_observed_cells_stay_as_photographed(self):
        for node in self.tree.walk():
            if node.level == "cell":
                node.provenance.source = "observed"
        _, records = modify(self.tree, self.building, LIBRARY, era="late_socialist", intensity=4, seed=1)
        self.assertEqual([r for r in records if r["cells"]], [])

    def test_every_modification_can_be_placed_by_hand(self):
        building = block(40, 14, 5)
        tree = compose({"front": {"pattern": "(window_wing cantilever_balcony_strip)*", "ground": "residential_entrance_windows"},
                        "side": {"pattern": "blind_wall_strip=4 stair_core_strip blind_wall_strip=4"}}, building)
        placed = set()
        for name, rule in catalogue()["modifications"].items():
            if rule["on"] == "roof" or rule.get("requires"):
                continue
            everywhere = [[f, s, k] for f in range(4) for s in range(30) for k in range(5)]
            changed, records = modify(tree, building, LIBRARY, only=[{"id": name, "cells": everywhere}])
            if records:
                placed.add(name)
                self.assertEqual(validate(changed, LIBRARY), validate(tree, LIBRARY), name)
        missing = {n for n, r in catalogue()["modifications"].items() if r["on"] != "roof" and not r.get("requires")} - placed
        self.assertEqual(missing, set())


class SurroundingsTest(unittest.TestCase):
    def test_every_item_builds_and_stretches(self):
        wanted = {n[len("around."):] for n in LIBRARY.types if n.startswith("around.")}
        self.assertEqual(set(around_catalogue()), wanted)
        for name, spec in around_catalogue().items():
            item = build(name, Run(0, 0.0, spec.get("length") or 12.0, gap=6.0, drop=1.2))
            self.assertEqual(validate(item, LIBRARY), [], name)
        short, long = (build("boundaries.metal_bar_fence", Run(0, 0.0, n)) for n in (5, 10))
        self.assertGreater(len(resolve(long)), 1.7 * len(resolve(short)))  # more posts, not wider ones

    def test_nothing_stands_inside_the_building_or_a_neighbour(self):
        from shapely.geometry import Polygon, box
        building = block()
        tree = compose(preset("detached_family_house"), building)
        neighbour = box(20, -10, 30, 10)
        for seed in range(8):
            changed, records = surround(tree, building, LIBRARY, "detached_house", seed, neighbours=[neighbour])
            self.assertTrue(records)
            for e in render(changed.children[-1], building):
                f = building.facades[e.facade_index]
                along = (np.array(f.p1) - f.p0) / f.length
                corner = np.array(f.p0) + along * (e.u * f.length - e.width / 2) + np.array(f.normal) * e.surface_offset_m
                spot = Polygon([corner, corner + along * e.width, corner + along * e.width + np.array(f.normal) * e.depth,
                                corner + np.array(f.normal) * e.depth]).buffer(-0.05)
                self.assertLess(spot.intersection(neighbour).area, 0.01, e.model_id)
                self.assertLess(spot.intersection(Polygon(building.footprint_local)).area, 0.6, e.model_id)

    def test_fence_follows_the_ground(self):
        building = block()
        tree = compose(preset("detached_family_house"), building)
        fence = build("boundaries.hedge", Run(0, 0.0, building.facades[0].length, 4.0))
        holder = tree.copy().children[0]
        holder.children = [fence]
        tops = [e.v * building.height + e.height / 2 for e in render(holder, building, ground=lambda x, z: 0.1 * x)]
        self.assertGreater(max(tops) - min(tops), 2.0)


class RoofTest(unittest.TestCase):
    def test_shapes_have_the_right_height(self):
        building = block(20, 10, 2)
        for name, top in (("symmetric_gable", 0.32 * 11), ("hip", 0.32 * 11), ("flat_parapet_coping", 0.6), ("dome", 4.9)):
            spec = {**preset("detached_family_house"), "roof": name}
            prism = to_v1(compose(spec, building), building)
            highest = max(v for e in prism.facade_elements if e.category == "Roof" for _, v in e.outline_uv) * building.height
            self.assertAlmostEqual(highest - building.height, top, delta=0.25, msg=name)


if __name__ == "__main__":
    unittest.main()
