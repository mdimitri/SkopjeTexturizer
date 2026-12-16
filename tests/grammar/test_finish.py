"""Tidying a photo reading and choosing the final design."""
import unittest

import numpy as np

from backend.grammar.evidence import Judge, View
from backend.grammar.finish import PATCHY, WORST, finish, paints
from backend.grammar.fitter import Floors, fuse, raster, read_wall
from backend.grammar.presets import painted
from backend.grammar.tidy import tidy
from backend.grammar.volumes import to_prisms
from tests.grammar.test_fitting import example


class TidyTest(unittest.TestCase):
    def test_speckle_goes_and_windows_stay(self):
        building, walls = example()
        wall, rng = walls[0].astype(np.float32), np.random.default_rng(2)
        spots = rng.normal(0, 28, (wall.shape[0] // 12 + 1, wall.shape[1] // 12 + 1, 1)).repeat(12, 0).repeat(12, 1)
        view = View("a", np.clip(wall + spots[:wall.shape[0], :wall.shape[1]], 0, 255).astype(np.float32), np.ones(wall.shape[:2], np.float32))
        length, height = building.facades[0].length, building.height
        read = read_wall(*fuse([view]), length, Floors([3.0 * k for k in range(7)]))
        clean = tidy(read)
        self.assertLess(clean.complexity(), read.complexity())
        colors = {tuple(c.palette["wall"]) for c in clean.walk() if c.level == "cell"}
        self.assertLessEqual(len(colors), 8)
        self.assertTrue(any(n.type == "element.window_parts.frame" for n in clean.walk()))
        judge = Judge([View("b", wall, np.ones(wall.shape[:2], np.float32))])
        drawn = raster(clean, length, height)[:wall.shape[0], :wall.shape[1]]
        self.assertGreater(judge.total(drawn), judge.total(np.full_like(drawn, 180)))


class FinishTest(unittest.TestCase):
    def test_recognised_design_is_kept_whole(self):
        building = painted("diagonal_brick_corner_twin")
        self.assertLessEqual(paints(building), PATCHY)
        tree, how = finish(building, {})
        self.assertEqual(how["source"], "recognised")
        prism = to_prisms(tree, building)[0]
        self.assertEqual(len(prism.facade_elements), len(building.facade_elements))

    def test_only_the_guessed_wall_of_a_good_building_is_replaced(self):
        building = painted("diagonal_brick_corner_twin")
        rng = np.random.default_rng(1)
        piece = building.facades[2].pieces[0]
        building.facades[2].pieces = [piece.model_copy(update={"u0": k / 9, "u1": (k + 1) / 9, "v0": 0.0, "v1": 1.0, "color_rgb": [int(v) for v in rng.integers(0, 255, 3)]}) for k in range(9)]
        self.assertGreater(paints(building, 2), WORST)
        tree, how = finish(building, {})
        self.assertEqual([i for i, w in how["walls"].items() if w.startswith("copy")], ["2"])
        prism = to_prisms(tree, building)[0]
        self.assertLessEqual(paints(prism, 2), PATCHY)
        self.assertEqual(len(prism.facades[0].pieces), len(building.facades[0].pieces))

    def test_patchy_building_gets_a_design(self):
        building, walls = example()
        rng = np.random.default_rng(1)
        guess = painted("diagonal_brick_corner_twin").facades[0].pieces[0]
        for face in building.facades:
            face.pieces = [guess.model_copy(update={"u0": k / 8, "u1": (k + 1) / 8, "v0": 0.0, "v1": 1.0, "color_rgb": [int(v) for v in rng.integers(20, 235, 3)]}) for k in range(8)]
        self.assertGreater(paints(building), PATCHY)
        views = {0: [View("a", walls[0].astype(np.float32), np.ones(walls[0].shape[:2], np.float32))]}
        tree, how = finish(building, views)
        self.assertEqual(how["source"], "redesigned")
        prism = to_prisms(tree, building)[0]
        self.assertLessEqual(paints(prism), PATCHY + 2)
        self.assertTrue(all(f.pieces for f in prism.facades))


if __name__ == "__main__":
    unittest.main()
