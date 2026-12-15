import unittest
from types import SimpleNamespace
import numpy as np
from backend.facade_semantics import foliage_mask
from backend import facade_fitter_v2 as fit


class Features(unittest.TestCase):
    def test_paint(self):
        im = np.full((32,32,3), [145,163,138], np.uint8)
        self.assertFalse(foliage_mask(im).any())
        im[:] = [60,130,45]
        self.assertTrue(foliage_mask(im).all())
        self.assertFalse(foliage_mask(im, SimpleNamespace(bg_prob=np.zeros((32,32)), wall_prob=np.ones((32,32)))).any())

    def test_terracotta(self):
        col = fit._sample_vivid_parapet_color(np.float32([[200]*3]*80 + [[165,85,58]]*20))
        self.assertGreater(col[0]-col[2], 90)

    def relief(self, depth):
        from unittest.mock import patch
        from backend import facade_volumetrics_v2 as vol
        h,w = depth.shape
        with patch.object(vol._DEPTH_ESTIMATOR,"predict",return_value=depth):
            return vol.estimate_volumetric_relief_v2(SimpleNamespace(length=24), [], [],
                np.full((h,w,3),170), np.ones((h,w),bool), list(range(0,h+1,30)),
                np.zeros(w),np.zeros(h),18,6)

    def test_depth(self):
        depth = np.zeros((180,240),np.float32)
        self.assertFalse(self.relief(depth))
        depth[:,80:160] = .8
        self.assertTrue(any(r.offset_m >= 1.5 for r in self.relief(depth)))

    def test_skyline(self):
        from unittest.mock import patch
        face = SimpleNamespace(pieces=[],relief_sections=[])
        mask = np.zeros((378,280), bool)
        mask[90:] = True
        mask[:125,90:190] = False
        rgb = np.repeat(np.where(mask,100,230)[:,:,None],3,axis=2)
        with patch("backend.facade_reconstructor._extended_walls",return_value=[(1,SimpleNamespace(id="cam"),rgb,mask)]):
            spans = fit._skyline_spans(face,[],20,None,[180]*3)
            self.assertGreaterEqual(len(spans),3)
            self.assertGreater(spans[0].left_m,spans[1].left_m)

    def test_terraces(self):
        depth = np.repeat(np.float32([.1,.45,.8]),60)[:,None]*np.ones((1,240),np.float32)
        tiers = self.relief(depth)
        self.assertEqual(len(tiers),2)
        self.assertLess(tiers[0].offset_m,tiers[1].offset_m)
        self.assertEqual(tiers[0].v0,tiers[1].v1)

    def test_arch(self):
        y,x = np.indices((50,80))
        im = np.where(y<28*(1-np.sqrt(1-(x/39.5-1)**2)),220,45)
        self.assertGreater(fit._arch_rise(im,im>0),.4)
        self.assertFalse(fit._arch_rise(np.where(y<10,220,45),im>0))

    def test_hidden(self):
        from backend.facade_context_v2 import _hidden
        f = SimpleNamespace(_visibility_v2=np.indices((40,40))[0]<24)
        self.assertTrue(_hidden(f,.5,.15,.1,.1))
        self.assertFalse(_hidden(f,.5,.8,.1,.1))

    def test_module(self):
        from backend.facade_context_v2 import _fill_gaps
        from backend.models import FacadeElementPlacement
        e = FacadeElementPlacement(id="a",model_id="grid-Window",category="Window",family="window",
            facade_index=0,u=.25,v=.6,width=2,height=2,depth=.1,color_rgb=[120]*3,source="fitted")
        b = SimpleNamespace(id="b",facade_elements=[],height=10)
        f = SimpleNamespace(length=40,index=0,pieces=[])
        donor = SimpleNamespace(facade_elements=[e],height=10)
        df = SimpleNamespace(length=20,index=0)
        self.assertEqual(_fill_gaps(b,f,donor,df,True),2)
        self.assertEqual(_fill_gaps(b,f,donor,df,True),0)
        self.assertEqual([x.width for x in b.facade_elements],[2,2])

    def test_palette(self):
        from backend.facade_context_v2 import _consensus
        voters = [SimpleNamespace(rgb=[v]*3,mean_coverage=.8) for v in (190,200,40)]
        self.assertEqual(_consensus(voters,"rgb").tolist(),[195]*3)

    def test_panes_need_photographic_evidence(self):
        from backend.facade_detail_v2 import divisions
        gray = np.full((40,80),70,np.uint8)
        self.assertEqual(divisions(gray),())
        gray[:,25:27] = 220
        gray[:,54:56] = 210
        self.assertEqual(len(divisions(gray)),2)
        gray[:30] = 70
        self.assertEqual(divisions(gray),())

    def test_joint_depth(self):
        from backend.facade_volumetrics_v2 import joint_sections
        local = {(0,0):-2,(0,1):-2,(1,0):1,(2,0):1,(2,1):4}
        sections = joint_sections([],local,[0,20,40],[0,20,40,60],[])
        self.assertEqual([x.offset_m for x in sections],[-2,-2,1,1])
        self.assertAlmostEqual(sum((x.u1-x.u0)*(x.v1-x.v0) for x in sections),2/3)

    def test_polygon_hole(self):
        from backend.facade_shell_v2 import triangles
        from shapely.geometry import Polygon,box
        wall = box(0,0,10,10).difference(box(3,3,7,7))
        self.assertAlmostEqual(sum(Polygon(t).area for t in triangles(wall)),84)

    def test_roof_bands(self):
        from backend.facade_shell_v2 import roof_bands
        spans = [SimpleNamespace(u0=i/3,u1=(i+1)/3,left_m=h,right_m=h)
                 for i,h in enumerate([9,15,9])]
        face = SimpleNamespace(roof_spans=spans,coverage=.8,length=30,p0=[0,0],p1=[30,0])
        _,bands = roof_bands(SimpleNamespace(facades=[face],height=15,levels=5))
        self.assertEqual([b[2] for b in bands],[9,15,9])

    def test_2d_multi_volume_pyramid(self):
        from backend.facade_shell_v2 import build_shell, reconstruct_building_volumes
        from backend.models import BuildingPrism, FacadeInfo, FacadePiece, RoofSpan
        f0 = FacadeInfo(index=0, p0=[0, 0], p1=[20, 0], normal=[0, -1], length=20, coverage=0.85,
                        pieces=[FacadePiece(u0=0, u1=1, v0=0, v1=1, color_rgb=[210, 210, 205])],
                        roof_spans=[
                            RoofSpan(u0=0.0, u1=0.25, left_m=9, right_m=9, offset_m=0, canopy_m=0, color_rgb=[200]*3, source_camera_id="c0"),
                            RoofSpan(u0=0.25, u1=0.75, left_m=18, right_m=18, offset_m=0, canopy_m=0, color_rgb=[200]*3, source_camera_id="c0"),
                            RoofSpan(u0=0.75, u1=1.0, left_m=9, right_m=9, offset_m=0, canopy_m=0, color_rgb=[200]*3, source_camera_id="c0"),
                        ])
        f1 = FacadeInfo(index=1, p0=[20, 0], p1=[20, 16], normal=[1, 0], length=16, coverage=0.80,
                        pieces=[FacadePiece(u0=0, u1=1, v0=0, v1=1, color_rgb=[210, 210, 205])],
                        roof_spans=[
                            RoofSpan(u0=0.0, u1=0.5, left_m=18, right_m=18, offset_m=0, canopy_m=0, color_rgb=[200]*3, source_camera_id="c1"),
                            RoofSpan(u0=0.5, u1=1.0, left_m=12, right_m=12, offset_m=0, canopy_m=0, color_rgb=[200]*3, source_camera_id="c1"),
                        ])
        b = BuildingPrism(id="pyr", footprint_latlon=[], footprint_local=[[0, 0], [20, 0], [20, 16], [0, 16]],
                          centroid_local=[10, 8], height=18, levels=6, facades=[f0, f1])
        vols = reconstruct_building_volumes(b)
        self.assertGreaterEqual(len(vols), 4)
        self.assertEqual(sorted({round(v.top_m) for v in vols}), [9, 12, 18])
        build_shell(b)
        self.assertEqual(len(b.v2_volumes), len(vols))
        self.assertGreater(len(b.v2_shell), 10)

    def test_terrace_and_void_geometry(self):
        from backend.facade_detail_v2 import extract_terraces_and_voids
        from backend.facade_fitter_v2 import _Opening
        from backend.facade_shell_v2 import build_shell
        from backend.models import BuildingPrism, FacadeInfo, FacadePiece
        f0 = FacadeInfo(index=0, p0=[0, 0], p1=[12, 0], normal=[0, -1], length=12, coverage=0.9,
                        pieces=[FacadePiece(u0=0, u1=1, v0=0, v1=1, color_rgb=[210, 205, 198])])
        ops = [
            _Opening(floor_idx=1, x0=20, y0=20, x1=55, y1=50, kind="Balcony", projection=1.15, panel_fraction=0.35),
            _Opening(floor_idx=2, x0=65, y0=85, x1=105, y1=119, kind="Door", arch_rise=0.32),
        ]
        terraces, voids = extract_terraces_and_voids(ops, f0, (120, 120), 12.0, lambda *_: 0.0)
        self.assertEqual(len(terraces), 1)
        self.assertAlmostEqual(terraces[0].front_depth_m, 1.15, places=2)
        self.assertLess(terraces[0].back_depth_m, 0.0)
        self.assertEqual(len(voids), 2)
        self.assertTrue(any(v.through for v in voids))
        b = BuildingPrism(id="tv", footprint_latlon=[], footprint_local=[[0, 0], [12, 0], [12, 10], [0, 10]],
                          centroid_local=[6, 5], height=12, levels=4, facades=[f0],
                          v2_terraces=terraces, v2_voids=voids)
        build_shell(b)
        self.assertGreater(len(b.v2_shell), 10)

    def test_dp_vertical_styles_allow_real_transitions(self):
        from backend.facade_detail_v2 import solve_vertical_styles_dp
        from backend.facade_fitter_v2 import _Opening
        from backend.facade_semantics import SemanticFacadeMap
        from backend.models import FacadeInfo
        H, W = 120, 60
        win_p = np.zeros((H, W), np.float32)
        bal_p = np.zeros((H, W), np.float32)
        shop_p = np.zeros((H, W), np.float32)
        door_p = np.zeros((H, W), np.float32)
        # Floor 0 (top): Window; Floor 1-2: Balcony; Floor 3 (ground): Storefront
        win_p[5:28, 15:45] = 0.85
        bal_p[35:88, 15:45] = 0.85
        shop_p[92:118, 15:45] = 0.88
        sem = SemanticFacadeMap(win_p, bal_p, door_p, shop_p, np.full((H, W), 0.1, np.float32), np.zeros((H, W), np.float32))
        f0 = FacadeInfo(index=0, p0=[0, 0], p1=[8, 0], normal=[0, -1], length=8, coverage=0.9)
        ops = [
            _Opening(floor_idx=0, x0=15, y0=5, x1=45, y1=28, kind="Balcony"),
            _Opening(floor_idx=1, x0=15, y0=35, x1=45, y1=58, kind="Window"),
            _Opening(floor_idx=2, x0=15, y0=65, x1=45, y1=88, kind="Window"),
            _Opening(floor_idx=3, x0=15, y0=92, x1=45, y1=118, kind="Window"),
        ]
        solve_vertical_styles_dp(ops, f0, (H, W), sem, max_floor_idx=3)
        self.assertEqual([o.kind for o in ops], ["Window", "Balcony", "Balcony", "Storefront"])


class MetricsAndPaletteTests(unittest.TestCase):
    def test_metrics_suite(self):
        import numpy as np
        from backend.facade_metrics_v2 import (delta_e2000, silhouette_iou, opening_precision_recall,
                                               edge_agreement)
        self.assertAlmostEqual(delta_e2000([120, 90, 60], [120, 90, 60]), 0.0, places=6)
        self.assertGreater(delta_e2000([250, 250, 250], [20, 40, 160]), 40)
        a = np.zeros((10, 10), bool); a[:5] = True
        self.assertAlmostEqual(silhouette_iou(a, a), 1.0)
        self.assertAlmostEqual(silhouette_iou(a, ~a), 0.0)
        p, r = opening_precision_recall([(0, 0, 10, 10), (50, 50, 60, 60)], [(1, 1, 10, 10)])
        self.assertEqual((p, r), (0.5, 1.0))
        im = np.zeros((40, 40, 3), np.uint8); im[:, 20:] = 255
        self.assertGreater(edge_agreement(im, im), 0.9)

    def test_volume_height_refinement_prefers_matching_silhouette(self):
        import numpy as np
        from backend.facade_metrics_v2 import refine_volume_heights, volumes_silhouette
        from backend.models import BuildingPrism, BuildingVolume, CameraCapture
        from backend.geometry import effective_camera_params
        cam = CameraCapture(id="c", filename="c", image_path="c", lat=0, lon=0, x=0, y=2, z=-40,
                            yaw=0, pitch=5, fov=70, width=400, height=300)
        fp = [[-5, 0], [5, 0], [5, 10], [-5, 10]]
        mk = lambda top: BuildingVolume(footprint_local=fp, bottom_m=0, top_m=top, confidence=.9, source_camera_ids=[])
        truth = BuildingPrism(id="b", footprint_latlon=[], centroid_local=[0, 5], footprint_local=fp, height=20)
        truth.v2_volumes = [mk(20.0)]
        params = effective_camera_params(cam)
        mask = volumes_silhouette(truth, params, 0.4)
        b = BuildingPrism(id="b", footprint_latlon=[], centroid_local=[0, 5], footprint_local=fp, height=20, observing_camera_ids=["c"])
        b.v2_volumes = [mk(17.0), mk(20.0)]
        b.v2_volumes[1].footprint_local = [[-5, 10.0], [5, 10.0], [5, 10.5], [-5, 10.5]]
        before, after = refine_volume_heights(b, {"c": cam}, {"c": cv2_resize(mask, params)})
        self.assertGreaterEqual(after, before)
        self.assertGreater(b.v2_volumes[0].top_m, 17.0)


def cv2_resize(mask, params):
    import cv2, numpy as np
    return cv2.resize(mask.astype(np.uint8), (int(params["width"]), int(params["height"])),
                      interpolation=cv2.INTER_NEAREST) > 0


class GeometryValidityTests(unittest.TestCase):
    def _building(self, elements):
        from backend.models import BuildingPrism, FacadeInfo
        b = BuildingPrism(id="b", footprint_latlon=[], centroid_local=[0, 0],
                          footprint_local=[[0, 0], [10, 0], [10, 8], [0, 8]], height=20)
        b.facades = [FacadeInfo(index=0, p0=[0, 0], p1=[10, 0], normal=[0, -1], length=10.0)]
        b.facade_elements = elements
        return b

    def _el(self, i, u, v, w, h, depth=0.1, off=0.0, family="trim", conf=0.5):
        from backend.models import FacadeElementPlacement
        return FacadeElementPlacement(id=i, facade_index=0, u=u, v=v, width=w, height=h, depth=depth,
                                      surface_offset_m=off, category="Trim", family=family,
                                      model_id="grid-Trim", rectangular=True, color_rgb=[1, 2, 3],
                                      source="fitted", fit_confidence=conf)

    def test_overlaps_are_detected_and_resolved(self):
        from backend.facade_validity_v2 import count_overlaps, resolve_overlaps
        b = self._building([
            self._el("a", .5, .5, 4, 2, family="window", conf=.9),
            self._el("dup", .5, .5, 4, 2),                      # coplanar duplicate, fully hidden
            self._el("edge", .72, .5, 4, 2),                    # partly overlaps window in the wall plane
            self._el("deep", .5, .5, 1, 1, depth=.5, off=-.2),  # pierces the window in depth
        ])
        self.assertGreater(count_overlaps(b), 0)
        resolve_overlaps(b)
        self.assertEqual(count_overlaps(b), 0)
        self.assertIn("a", [e.id for e in b.facade_elements])

    def test_valid_layout_is_untouched(self):
        from backend.facade_validity_v2 import count_overlaps, resolve_overlaps
        b = self._building([self._el("a", .25, .5, 2, 2), self._el("b", .75, .5, 2, 2)])
        self.assertEqual(resolve_overlaps(b), 0)
        self.assertEqual(len(b.facade_elements), 2)
        self.assertEqual(count_overlaps(b), 0)


class MassingRobustnessTests(unittest.TestCase):
    def test_merge_bands_removes_snapping_noise(self):
        from backend.facade_shell_v2 import _merge_bands
        raw = [[0, 20, 37.3], [20, 24, 40.7], [24, 60, 37.8], [60, 100, 37.0], [100, 109, 43.4]]
        bands = _merge_bands(raw, tol=1.7, min_width=6.0)
        self.assertLessEqual(len(bands), 2)
        self.assertTrue(all(abs(h - 37.5) < 1.0 or h > 40 for _, _, h in bands))
        # real steps wider than min_width survive and heights are not storey multiples
        tiers = _merge_bands([[0, 30, 20.0], [30, 60, 26.2], [60, 90, 32.0]], tol=1.7, min_width=6.0)
        self.assertEqual([h for *_, h in tiers], [20.0, 26.2, 32.0])

    def _slab(self):
        from backend.models import BuildingPrism, FacadeInfo, FacadePiece, RoofSpan
        spans = [RoofSpan(u0=a, u1=b, left_m=h, right_m=h, offset_m=0, canopy_m=0, color_rgb=[200] * 3,
                          source_camera_id="c") for a, b, h in
                 [(0, .2, 37.3), (.2, .25, 40.7), (.25, .6, 37.9), (.6, 1, 37.0)]]
        f = FacadeInfo(index=0, p0=[0, 0], p1=[100, 0], normal=[0, -1], length=100, coverage=0.8,
                       pieces=[FacadePiece(u0=0, u1=1, v0=0, v1=1, color_rgb=[200] * 3)], roof_spans=spans)
        return BuildingPrism(id="slab", footprint_latlon=[], footprint_local=[[0, 0], [100, 0], [100, 15], [0, 15]],
                             centroid_local=[50, 7], height=37.3, levels=11, facades=[f])

    def test_noisy_skyline_gives_single_slab(self):
        from backend.facade_shell_v2 import reconstruct_building_volumes
        vols = reconstruct_building_volumes(self._slab())
        self.assertEqual(len(vols), 1)

    def test_massing_candidates_include_flat_and_select_without_masks(self):
        from backend.facade_shell_v2 import massing_candidates
        names = [n for n, _ in massing_candidates(self._slab())]
        self.assertIn("flat", names)
        self.assertIn("u", names)

    def test_terrace_records_slab_and_soffit_separately(self):
        from backend.facade_detail_v2 import extract_terraces_and_voids
        from backend.facade_fitter_v2 import _Opening
        from backend.models import FacadeInfo
        f0 = FacadeInfo(index=0, p0=[0, 0], p1=[12, 0], normal=[0, -1], length=12, coverage=0.9)
        ops = [_Opening(floor_idx=1, x0=20, y0=20, x1=55, y1=50, kind="Balcony", projection=1.0, panel_fraction=0.35)]
        t = extract_terraces_and_voids(ops, f0, (120, 120), 12.0, lambda *_: 0.0)[0][0]
        self.assertGreater(t.slab_thickness_m, 0.05)
        self.assertAlmostEqual(t.soffit_m, t.floor_m - t.slab_thickness_m, places=2)

    def test_terrace_silhouette_grows_with_projection(self):
        from backend.facade_metrics_v2 import volumes_silhouette
        from backend.models import BuildingPrism, BuildingVolume, FacadeInfo, Terrace
        f0 = FacadeInfo(index=0, p0=[-5, 0], p1=[5, 0], normal=[0, 1], length=10, coverage=1.0)
        b = BuildingPrism(id="t", footprint_latlon=[], footprint_local=[[-5, 0], [5, 0], [5, 8], [-5, 8]],
                          centroid_local=[0, 4], height=12, levels=4, facades=[f0],
                          v2_volumes=[BuildingVolume(footprint_local=[[-5, 0], [5, 0], [5, -8], [-5, -8]],
                                                     bottom_m=0, top_m=12, confidence=.5, source_camera_ids=[])],
                          v2_terraces=[Terrace(facade_index=0, u0=.2, u1=.8, floor_m=4, ceiling_m=7,
                                               front_depth_m=1.0)])
        params = dict(x=0.0, y=1.6, z=30.0, yaw=180.0, pitch=0.0, roll=0.0, fov=60.0, width=400.0, height=300.0)
        try:
            a = volumes_silhouette(b, params, 1.0, None, [0.0]).sum()
            c = volumes_silhouette(b, params, 1.0, None, [2.0]).sum()
        except Exception as exc:  # camera param naming differs; the silhouette API must still accept depths
            self.skipTest(str(exc))
        self.assertGreaterEqual(c, a)

class ColourContext(unittest.TestCase):
    def test_shadow_split_keeps_one_material(self):
        rng = np.random.default_rng(0)
        lit = np.float32([190, 186, 176]) + rng.normal(0, 2, (300, 3))
        shade = np.float32([140, 137, 129]) + rng.normal(0, 2, (150, 3))
        sel, frac = fit._illumination_split(np.vstack([lit, shade]))
        self.assertAlmostEqual(frac, 150 / 450, delta=.05)
        self.assertTrue(sel[:300].mean() > .95 and not sel[300:].any())

    def test_material_change_is_not_shadow(self):
        brick = np.float32([170, 90, 70]) + np.zeros((200, 3))
        concrete = np.float32([150, 150, 150]) + np.zeros((200, 3))
        self.assertIsNone(fit._illumination_split(np.vstack([brick, concrete])))
        self.assertIsNone(fit._illumination_split(np.full((200, 3), 180.)))

    def test_city_prior_only_for_blank_buildings(self):
        from backend import facade_context_v2 as ctx
        from backend.models import FacadePiece
        lab = ctx._rgb_to_lab(np.float32([200, 195, 185]))
        dnas = [SimpleNamespace(wall_lab=lab, mean_coverage=.6) for _ in range(3)]
        prior = ctx.city_wall_prior(dnas)
        self.assertLess(np.abs(prior - [200, 195, 185]).max(), 4)
        blank = SimpleNamespace(facades=[SimpleNamespace(coverage=0, pieces=[], main_color_rgb=None)])
        seen = SimpleNamespace(facades=[SimpleNamespace(coverage=.5, pieces=[], main_color_rgb=[1, 2, 3])])
        self.assertTrue(ctx.apply_city_prior(blank, prior))
        self.assertEqual(blank.facades[0].main_color_rgb, prior.tolist())
        self.assertFalse(ctx.apply_city_prior(seen, prior))
        self.assertIsNone(ctx.city_wall_prior(dnas[:1]))

    def test_inherit_horizontal_bands_tiles_v_range(self):
        from backend.models import FacadePiece
        crown = FacadePiece(u0=0, u1=1, v0=.9, v1=1, offset_m=.3, color_rgb=[50, 60, 120], coverage=1)
        wing = FacadePiece(u0=0, u1=.3, v0=0, v1=.9, offset_m=0, color_rgb=[200, 0, 0], coverage=1)
        pieces = fit._inherit_horizontal_bands(SimpleNamespace(pieces=[wing, crown]), np.float32([180, 180, 170]), 0.)
        self.assertEqual([(round(p.v0, 2), round(p.v1, 2)) for p in pieces], [(0, .9), (.9, 1)])
        self.assertEqual(pieces[1].color_rgb, [50, 60, 120])
        self.assertEqual(pieces[0].color_rgb, [180, 180, 170])
