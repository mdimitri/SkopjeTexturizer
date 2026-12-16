"""Reading walls from pictures, terraced volumes and grouping of unexplained patches."""
import unittest

import cv2
import numpy as np

from backend.grammar.compose import compose, outline, preset, stand
from backend.grammar.convert import to_v1
from backend.grammar.draw import draw_wall
from backend.grammar.evidence import SCALE, Judge, View, gradients, register
from backend.grammar.fitter import fit_building, raster
from backend.grammar.library import load_library
from backend.grammar.unexplained import group
from backend.grammar.volumes import fit_stepped, split, to_prisms


def photo(image, camera="a", shift=0.0):
    move = np.float32([[1, 0, shift], [0, 1, 0]])
    h, w = image.shape[:2]
    moved = cv2.warpAffine(image.astype(np.float32), move, (w, h), borderMode=cv2.BORDER_REPLICATE)
    return View(camera, moved, np.ones((h, w), np.float32))


def example(width=26, depth=12, levels=6, name="long_slab_recessed_loggia_per_flat"):
    building = stand(outline("bar", width, depth), levels * 3.0, levels, "example")
    prism = to_v1(compose(preset(name), building), building)
    return building, {f.index: draw_wall(prism, f, SCALE)[0] for f in prism.facades}


class EvidenceTest(unittest.TestCase):
    def test_shifted_photos_are_brought_together(self):
        _, walls = example()
        views = [photo(walls[0], "a"), photo(walls[0], "b", 5.0)]
        before = np.abs(gradients(views[0].rgb) - gradients(views[1].rgb)).mean()
        lined = register(views)
        self.assertEqual(len(lined), 2)
        self.assertLess(np.abs(gradients(lined[0].rgb) - gradients(lined[1].rgb)).mean(), 0.6 * before)

    def test_judge_prefers_the_right_wall(self):
        _, walls = example()
        judge = Judge([photo(walls[0])])
        moved = np.roll(walls[0], 14, axis=1)
        self.assertGreater(judge.total(walls[0]), judge.total(moved))
        self.assertGreater(judge.total(moved), judge.total(np.full_like(walls[0], 180)))


class FitterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.building, cls.walls = example()
        noise = np.random.default_rng(0)
        cls.views = {0: [photo(np.clip(cls.walls[0] + noise.normal(0, 6, cls.walls[0].shape), 0, 255), c) for c in "ab"]}
        cls.tree, cls.fits = fit_building(cls.building, cls.views, load_library())

    def test_storeys_and_openings_are_read(self):
        self.assertEqual(self.tree.params["levels"], 6)
        face = self.fits[0].face
        judge = Judge(self.views[0])
        height = self.tree.params["height"]
        fitted = raster(face, self.building.facades[0].length, height)
        size = self.walls[0].shape[1::-1]
        self.assertGreater(judge.total(cv2.resize(fitted, size)), 1.5 * judge.total(np.full_like(self.walls[0], 180)))
        self.assertTrue(any(str(n.type).startswith(("element.window", "element.door")) or n.params.get("family") == "window" for n in face.walk()))

    def test_unseen_walls_say_that_they_are_borrowed(self):
        for index, fit in self.fits.items():
            sources = {n.provenance.source for n in fit.face.walk()}
            self.assertEqual("observed" in sources, index == 0)

    def test_tree_can_be_shown(self):
        prism = to_prisms(self.tree, self.building)[0]
        self.assertTrue(all(f.pieces for f in prism.facades))


class VolumeTest(unittest.TestCase):
    SLABS = [{"from": -20, "to": -7, "height": 9.0}, {"from": -7, "to": 7, "height": 18.0}, {"from": 7, "to": 20, "height": 9.0}]

    def test_slabs_cover_the_footprint_once(self):
        from shapely.geometry import Polygon
        building = stand(outline("bar", 34, 34), 18.0, 6)
        parts = split(building, self.SLABS)
        whole = Polygon(building.footprint_local)
        pieces = [Polygon(p.footprint_local) for p, _ in parts]
        self.assertAlmostEqual(sum(p.area for p in pieces), whole.area, delta=0.1)
        self.assertEqual([round(p.height) for p, _ in parts], [9, 18, 9])
        for part, source in parts:
            for index, (parent, u0, u1) in source.items():
                self.assertAlmostEqual((u1 - u0) * building.facades[parent].length, part.facades[index].length, delta=0.1)

    def test_long_buildings_step_square_to_their_walls(self):
        points = np.array(outline("bar", 70, 18), float)
        turn = np.radians(20)
        points = points @ np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
        building = stand(points.tolist(), 18.0, 6)
        for part, _ in split(building, self.SLABS):
            self.assertEqual(len(part.facades), 4)
            edges = [np.array(f.p1) - f.p0 for f in part.facades]
            self.assertAlmostEqual(float(edges[0] @ edges[1]), 0.0, delta=0.5)

    def test_terraced_building_becomes_one_block_per_slab(self):
        building, walls = example(34, 34, 6)
        tree, decided = fit_stepped(building, {0: [photo(walls[0])]}, self.SLABS)
        blocks = to_prisms(tree, building)
        self.assertEqual(len(blocks), 3)
        self.assertLess(blocks[0].height, 0.6 * blocks[1].height)
        self.assertTrue(all(f.pieces for b in blocks for f in b.facades))


class PatchTest(unittest.TestCase):
    def test_similar_patches_from_several_buildings_form_the_first_group(self):
        dark, light = np.zeros((12, 12, 3), int) + 60, np.zeros((12, 12, 3), int) + 220
        striped = light.copy()
        striped[::2] = 30
        patches = [dict(building=f"b{k}", width=2.0, height=1.0, above_ground=5.0, picture=(striped + k).reshape(-1, 3).tolist()) for k in range(4)]
        patches.append(dict(building="x", width=9.0, height=6.0, above_ground=0.0, picture=dark.reshape(-1, 3).tolist()))
        groups = group(patches)
        self.assertEqual(sorted(groups[0]), [0, 1, 2, 3])
        self.assertEqual(len(groups), 2)


if __name__ == "__main__":
    unittest.main()
