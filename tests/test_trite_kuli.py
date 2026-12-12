"""Integration checks with the local calibrated camera snapshot and original photos."""

import unittest
from pathlib import Path

from backend.config import SESSIONS_DIR
from backend.facade_reconstructor import _load_views, _wall_samples
from backend.facade_stacks import compatible_grid, detect_stacks
from backend.state_store import WorkspaceState


@unittest.skipUnless((SESSIONS_DIR / "Trite_Kuli_before.json").exists(), "local Trite Kuli session required")
class TowerCaptureTest(unittest.TestCase):
    def test_central_stair_and_equipment(self):
        from backend.facade_reconstructor import reconstruct_building_facades
        from shapely.geometry import Polygon
        state = WorkspaceState()
        state.restore_session("Trite_Kuli_before")
        if not Path(state.cameras["0010_osm_38004601"].image_path).exists():
            self.skipTest("local photos missing")
        b = reconstruct_building_facades(state.buildings["osm_38004601"], state.cameras,
                                         list(state.buildings.values()), {})
        front = [e for e in b.facade_elements if e.facade_index == 0]
        self.assertEqual(len({e.u for e in front if e.model_id == "stack-Balcony"}), 2)
        self.assertTrue(any(e.model_id.startswith("stack-Mullion") for e in front))
        self.assertTrue(any(e.model_id == "outdoor-unit" for e in front))
        self.assertEqual(len(b.facades[0].relief_sections), 3)
        self.assertGreater(b.facades[2].depth_inliers, 20)
        self.assertEqual(b.facades[0].depth_donor_face, 2)
        for i in (0, 2):
            face = b.facades[i]
            self.assertGreater(face.relief_sections[0].offset_m - face.wing_offset_m, 1.5)
        self.assertTrue(all(face.joined_corners for face in b.facades))
        self.assertTrue(Polygon(b.fitted_footprint_local).is_valid)
        mirrored = [e for e in b.facade_elements if "-mirror-" in e.id]
        self.assertTrue(mirrored)
        self.assertTrue(all(e.source == "inferred" and e.facade_index == 3 for e in mirrored))

    def test_paired_stacks_and_view_agreement(self):
        state = WorkspaceState()
        state.restore_session("Trite_Kuli_before")
        scene = list(state.buildings.values())
        cache = {}
        for bid, index, primary, other, expected in [
            ("osm_38004599", 2, "0000", None, (.29, .73)),
            ("osm_38004600", 2, "0005", "0009", (.31, .73)),
            ("osm_38004601", 1, "0013", None, (.29, .77)),
            ("osm_38004601", 2, "0007", "0011", (.27, .70)),
        ]:
            with self.subTest(building=bid, face=index):
                b = state.buildings[bid]
                face = b.facades[index]
                cams = {key: c for key, c in state.cameras.items() if key[:4] in (primary, other, "0008")}
                if any(not Path(cam.image_path).exists() for cam in cams.values()):
                    self.skipTest("local photos missing")
                views = _load_views(b, cams, scene, cache, 100)
                shape = (round(240*b.height/face.length), 240)
                grids = {v.id[:4]: detect_stacks(rgb, weight, face.length, round(b.levels))
                         for _, v, rgb, weight in _wall_samples(face, views, b.height, shape)}
                grid = grids[primary]
                self.assertIsNotNone(grid)
                centers = [(s.left+s.right)/480 for s in grid[0] if s.right-s.left > 40]
                self.assertEqual(len(centers), 2)
                for x, target in zip(centers, expected):
                    self.assertAlmostEqual(x, target, delta=.04)
                if other:
                    self.assertTrue(compatible_grid(grid, grids[other], 240))
                if primary == "0005":
                    self.assertFalse(compatible_grid(grid, grids["0008"], 240))
