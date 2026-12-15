import unittest

import numpy as np

from backend.facade_fitter_v2 import (
    _align_and_fuse_views,
    _compute_wall_cue_maps,
    _discover_vertical_bays,
    _estimate_shift_uv,
    _instantiate_bay_openings,
    _solve_floor_bounds_v2,
    complete_neighbors_v2,
)
from backend.facade_reconstructor import reconstruct_building_facades
from backend.models import BuildingPrism, FacadeElementPlacement, FacadeInfo, PipelineRunRequest


def _synthetic_facade_image(
    shape=(180, 240),
    wall_rgb=(205, 198, 188),
    openings=(),
    wall_right_rgb=None,
):
    """Build a crisp rectified facade image with optional split material & openings."""
    h, w = shape
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[:] = wall_rgb
    if wall_right_rgb is not None:
        rgb[:, w // 2 :] = wall_right_rgb
    for x0, y0, x1, y1, col in openings:
        rgb[y0:y1, x0:x1] = (232, 230, 224)
        rgb[y0 + 2 : y1 - 2, x0 + 2 : x1 - 2] = col
    return rgb


def _run_bay_parser(rgb, mask, wall_width_m, wall_height_m, levels):
    h, w = mask.shape
    bounds = _solve_floor_bounds_v2(rgb, mask.astype(np.float32), levels=levels)
    gray, _, _, activity, abs_gx, signed_gy = _compute_wall_cue_maps(rgb, mask, wall_width_m)
    bays = _discover_vertical_bays(
        rgb, gray, activity, abs_gx, signed_gy, mask,
        bounds, [0, w], [0], wall_width_m, wall_height_m, levels,
    )
    openings, blank_cnt, inf_cnt = _instantiate_bay_openings(
        bays, rgb, gray, activity, mask, bounds,
        wall_width_m, wall_height_m, levels, ["cam0"],
    )
    return bays, openings, blank_cnt, inf_cnt


class FacadeFitterV2Test(unittest.TestCase):
    def test_shift_alignment_recovers_pose_drift(self):
        openings = [
            (24 + c * 70, 14 + r * 58, 50 + c * 70, 44 + r * 58, (55, 68, 82))
            for r in range(3)
            for c in range(3)
        ]
        img1 = _synthetic_facade_image((180, 240), openings=openings)
        img2 = np.zeros_like(img1)
        img2[:-3, :-4] = img1[3:, 4:]
        w1 = np.ones((180, 240), dtype=np.float32)
        w2 = np.zeros((180, 240), dtype=np.float32)
        w2[:-3, :-4] = 1.0

        dx, dy = _estimate_shift_uv(
            img1.mean(axis=2).astype(np.float32),
            w1 > 0,
            img2.mean(axis=2).astype(np.float32),
            w2 > 0,
            max_dx=6,
            max_dy=5,
        )
        self.assertEqual((dx, dy), (4, 3))

        _, _, fused, _, _ = _align_and_fuse_views(
            np.stack([img1, img2]), np.stack([w1, w2]), wall_width_m=18.0, wall_height_m=10.0,
        )
        self.assertLess(float(fused[28, 36].mean()), 85.0)

    def test_single_view_vertical_bays_have_zero_column_jitter(self):
        # 4-storey unseen building observed by ONE camera; verify crisp aligned columns.
        openings = [
            (24 + c * 62, 12 + r * 48, 50 + c * 62, 38 + r * 48, (52, 62, 74))
            for r in range(4)
            for c in range(3)
        ]
        rgb = _synthetic_facade_image((192, 216), openings=openings).astype(np.float32)
        mask = np.ones((192, 216), dtype=bool)
        bays, placed, _, _ = _run_bay_parser(rgb, mask, wall_width_m=18.0, wall_height_m=12.8, levels=4)
        self.assertEqual(len(bays), 3)
        self.assertEqual(len(placed), 12)
        # Upper-floor stacks must have zero horizontal jitter and zero width jitter.
        for b in bays:
            col_ops = [o for o in placed if o.floor_idx < 3 and abs(o.cx - b.cx) < 1.0]
            self.assertEqual(len(col_ops), 3)
            self.assertAlmostEqual(float(np.std([o.cx for o in col_ops])), 0.0, places=5)
            self.assertAlmostEqual(float(np.std([o.w for o in col_ops])), 0.0, places=5)
            self.assertEqual(len({o.kind for o in col_ops}), 1)

    def test_blank_wall_emits_no_hallucinated_openings(self):
        rng = np.random.default_rng(42)
        rgb = np.clip(200.0 + rng.normal(0, 2.5, size=(160, 180, 3)), 0, 255).astype(np.float32)
        mask = np.ones((160, 180), dtype=bool)
        bays, placed, _, _ = _run_bay_parser(rgb, mask, wall_width_m=15.0, wall_height_m=12.0, levels=4)
        self.assertEqual(len(bays), 0)
        self.assertEqual(len(placed), 0)

    def test_multi_material_facade_detects_bays_on_both_halves(self):
        openings = [
            (22 + c * 46, 12 + r * 48, 46 + c * 46, 38 + r * 48, (42, 48, 54))
            for r in range(3)
            for c in (0, 1)
        ] + [
            (138 + c * 46, 12 + r * 48, 162 + c * 46, 38 + r * 48, (54, 68, 82))
            for r in range(3)
            for c in (0, 1)
        ]
        rgb = _synthetic_facade_image(
            (144, 240),
            wall_rgb=(156, 86, 68),
            wall_right_rgb=(214, 212, 206),
            openings=openings,
        ).astype(np.float32)
        mask = np.ones((144, 240), dtype=bool)
        bays, _, _, _ = _run_bay_parser(rgb, mask, wall_width_m=20.0, wall_height_m=9.6, levels=3)
        left_bays = [b for b in bays if b.cx < 120]
        right_bays = [b for b in bays if b.cx >= 120]
        self.assertEqual(len(left_bays), 2)
        self.assertEqual(len(right_bays), 2)

    def test_occlusion_completion_infers_hidden_bay_and_occluded_ground_floor(self):
        # 4 floors x 3 columns; floor 1 col 0 & entire ground floor occluded by trees; floor 1 col 2 genuinely blank.
        openings = [
            (24 + c * 62, 12 + r * 48, 50 + c * 62, 38 + r * 48, (48, 58, 70))
            for r in (0, 2)
            for c in range(3)
        ] + [
            (24 + 1 * 62, 12 + 1 * 48, 50 + 1 * 62, 38 + 1 * 48, (48, 58, 70)),  # f1 c1 present
        ]
        rgb = _synthetic_facade_image((192, 216), openings=openings).astype(np.float32)
        mask = np.ones((192, 216), dtype=bool)
        mask[48:96, 10:64] = False   # Tree occluding f1 c0
        mask[144:192, :] = False     # Trees/cars occluding entire ground floor (f3)

        bays, placed, blank_cnt, inf_cnt = _run_bay_parser(rgb, mask, wall_width_m=18.0, wall_height_m=12.8, levels=4)
        self.assertEqual(len(bays), 3)
        self.assertGreaterEqual(inf_cnt, 4)   # f1 c0 + 3 ground-floor openings
        self.assertGreaterEqual(blank_cnt, 1) # f1 c2 visible blank wall respected
        # Verify visible blank cell (f1, right column) was NOT hallucinated.
        self.assertFalse(any(o.floor_idx == 1 and o.cx > 130 for o in placed))
        # Verify occluded ground floor got a central Door + flanking windows.
        gf_ops = [o for o in placed if o.floor_idx == 3]
        self.assertEqual(len(gf_ops), 3)
        self.assertTrue(any(o.kind == "Door" for o in gf_ops))

    def test_pipeline_request_and_neighbor_fallback(self):
        self.assertEqual(PipelineRunRequest().fitter_version, "v1")
        self.assertEqual(PipelineRunRequest(fitter_version="v2").fitter_version, "v2")

        def make_box(bid, x0, levels, fitted=False):
            h = levels * 3.1
            b = BuildingPrism(
                id=bid,
                footprint_latlon=[[42.0, 21.4], [42.0, 21.4002], [42.0002, 21.4002], [42.0002, 21.4]],
                footprint_local=[[x0, 0], [x0 + 12, 0], [x0 + 12, 10], [x0, 10]],
                centroid_local=[x0 + 6, 5],
                height=h,
                levels=levels,
                tags={"building": "yes"},
                facades=[
                    FacadeInfo(index=0, p0=[x0, 0], p1=[x0 + 12, 0], length=12.0, normal=[0, -1],
                               main_color_rgb=[210, 204, 196] if fitted else None),
                    FacadeInfo(index=1, p0=[x0 + 12, 0], p1=[x0 + 12, 10], length=10.0, normal=[1, 0]),
                    FacadeInfo(index=2, p0=[x0 + 12, 10], p1=[x0, 10], length=12.0, normal=[0, 1]),
                    FacadeInfo(index=3, p0=[x0, 10], p1=[x0, 0], length=10.0, normal=[-1, 0]),
                ],
            )
            if fitted:
                b.facade_elements = [
                    FacadeElementPlacement(
                        id=f"{bid}-w-{i}", model_id="grid-Window", category="Window", family="window",
                        facade_index=0, u=0.25 + 0.25 * i, v=0.6, width=1.4, height=1.5, depth=0.05,
                        color_rgb=[60, 70, 80], source="fitted", rectangular=True,
                    )
                    for i in range(3)
                ]
            return b

        tall_donor = make_box("tall_tower", 0.0, 14, fitted=True)
        small_target = make_box("small_house", 25.0, 2, fitted=False)
        out = reconstruct_building_facades(small_target, {}, scene=[small_target], fitter_version="v2")
        self.assertEqual(len(out.facades), 4)
        self.assertEqual(len(complete_neighbors_v2([tall_donor, small_target], {"small_house"})), 0)

        mid_donor = make_box("mid_house", 30.0, 3, fitted=True)
        updated = complete_neighbors_v2([tall_donor, mid_donor, small_target], {"small_house"})
        self.assertEqual(len(updated), 1)
        self.assertTrue(any(e.family == "door" for e in small_target.facade_elements))


if __name__ == "__main__":
    unittest.main()
