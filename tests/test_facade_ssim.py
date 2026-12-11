import unittest

import numpy as np

from backend.facade_completion import complete_wall
from backend.facade_metrics import masked_ssim
from backend.facade_reconstructor import _evaluate_wall, _paint_inferred
from backend.facade_wall_tones import extend_wall_tones, fit_wall_tones
from backend.models import BuildingPrism, FacadeElementPlacement, FacadeInfo, FacadePiece


class FacadeStructuralSimilarityTest(unittest.TestCase):
    def test_local_wall_tones_preserve_the_base_outside_photo_support(self):
        base = np.full((60, 80, 3), 130, dtype=np.float32)
        reflected = np.broadcast_to(np.linspace(80, 195, 80, dtype=np.float32)[None, :, None], base.shape)
        weights = np.zeros((1, 60, 80), dtype=np.float32)
        weights[:, :, :55] = 1
        fitted = fit_wall_tones(base, reflected[None], weights, reflected)
        self.assertGreater(float(fitted[30, 45, 0] - fitted[30, 5, 0]), 12)
        np.testing.assert_array_equal(fitted[:, 55:], base[:, 55:])

    def test_wall_tones_extend_across_a_gap_from_nearby_samples(self):
        base = np.full((60, 110, 3), 140, dtype=np.float32)
        base[:, :40] = 100
        support = np.zeros(base.shape[:2], dtype=bool)
        support[:, :40] = True
        fitted = extend_wall_tones(base, support)
        np.testing.assert_array_equal(fitted[:, :40], base[:, :40])
        self.assertLess(float(fitted[30, 43, 0]), 125)
        self.assertEqual(float(fitted[30, 106, 0]), 140)

    def test_an_inferred_atlas_opening_paints_only_the_unseen_part(self):
        face = FacadeInfo(index=0, p0=[0, 0], p1=[9, 0], length=9, normal=[0, 1])
        guessed = FacadeElementPlacement(id="repeat", model_id="window", category="Window", family="window",
                                         facade_index=0, u=0.5, v=0.5, width=3, height=2, color_rgb=[30, 40, 50])
        base = np.full((60, 90, 3), 180, dtype=np.uint8)
        visible = np.zeros(base.shape[:2], dtype=bool)
        visible[:, :45] = True
        painted = _paint_inferred(base, [guessed], face, 6, visible)
        np.testing.assert_array_equal(painted[:, :45], base[:, :45])
        self.assertTrue(np.all(painted[30, 52] == [30, 40, 50]))

    def test_comparison_uses_the_same_visible_windows_for_every_prediction(self):
        source = np.full((48, 48, 3), 180, dtype=np.uint8)
        source[15:30, 13:21] = 50
        visible = np.ones(source.shape[:2], dtype=bool)
        visible[:, 27:] = False
        hidden_change = source.copy()
        hidden_change[:, 27:] = 0
        shifted = np.roll(source, 7, axis=1)
        scores, count = masked_ssim(source, [source, hidden_change, shifted], visible)
        self.assertGreater(count, 500)
        self.assertAlmostEqual(scores[0] / count, 1)
        self.assertAlmostEqual(scores[1] / count, 1)
        self.assertLess(scores[2] / count, 0.9)
        _, empty = masked_ssim(source, [source], np.zeros_like(visible))
        self.assertEqual(empty, 0)

    def test_disjoint_camera_views_score_revealed_wall_separately(self):
        face = FacadeInfo(index=0, p0=[0, 0], p1=[9, 0], length=9, normal=[0, 1])
        building = BuildingPrism(
            id="disjoint", footprint_latlon=[], footprint_local=[], centroid_local=[0, 0],
            height=3, tags={"building": "garage"}, facades=[face],
        )
        colors = np.full((1, 2, 48, 48, 3), 140, dtype=np.float32)
        weights = np.zeros((1, 2, 48, 48), dtype=np.float32)
        weights[0, 0, :, :24] = 1
        weights[0, 1, :, 24:] = 1
        _, shared, revealed = _evaluate_wall(building, face, ([None, None], colors, weights), 1, 3, (48, 48), False)
        self.assertEqual(shared[-1], 0)
        self.assertGreater(revealed[-1], 1000)

    def test_row_evidence_fills_a_textured_gap_and_keeps_a_blank_bay_clear(self):
        face = FacadeInfo(
            index=0, p0=[0, 0], p1=[9, 0], length=9, normal=[0, 1],
            pieces=[FacadePiece(u0=0, u1=1, v0=0, v1=1, color_rgb=[185, 183, 180])],
        )
        b = BuildingPrism(
            id="row", footprint_latlon=[], footprint_local=[], centroid_local=[0, 0],
            height=3, tags={"building": "apartments"}, facades=[face],
        )
        neighbors = [
            FacadeElementPlacement(id=str(i), model_id="window", category="Window", family="window",
                                   facade_index=0, u=u, v=0.53, width=1.35, height=1.25)
            for i, u in enumerate((1 / 6, 5 / 6))
        ]
        mask = np.ones((70, 120), dtype=bool)
        image = np.full((70, 120, 3), 186, dtype=np.uint8)
        image[19:48, 51:69] = [62, 70, 76]
        _, old = complete_wall(b, face, mask, image, neighbors, neighbors, expanded=False)
        elements, new = complete_wall(b, face, mask, image, neighbors, neighbors)
        self.assertEqual(old.unresolved, 1)
        self.assertEqual(new.unresolved, 0)
        self.assertEqual(len(elements), 1)
        self.assertAlmostEqual(elements[0].u, 0.5, places=1)
        self.assertEqual(elements[0].source, "inferred")
        _, blank = complete_wall(b, face, mask, np.full_like(image, 186), neighbors, neighbors)
        self.assertEqual(blank.observed_blank, 1)
