import unittest
from types import SimpleNamespace

import numpy as np

from backend.facade_reference import (
    _Donor, FacadeReference, align_reference_sections, fit_reference_elements, fit_wall_panel_colors,
    sample_reference_wall,
)
from backend.facade_reconstructor import _wall_points, reconstruct_building_facades
from backend.facade_relief import apply_relief_sections
from backend.geometry import effective_camera_params, project_facade_elements
from backend.models import BuildingPrism, CameraCapture, FacadeInfo, FacadePiece, FacadeReliefSection


class FacadeReferenceTest(unittest.TestCase):
    def setUp(self):
        self.face = FacadeInfo(index=0, p0=[4, 10], p1=[-4, 10], length=8, normal=[0, -1])
        self.building = BuildingPrism(
            id="survey", height=6, facades=[self.face], footprint_latlon=[], footprint_local=[],
            centroid_local=[0, 10],
        )
        self.cam = CameraCapture(
            id="reference", filename="reference.jpg", image_path="reference.jpg",
            lat=0, lon=0, x=0, y=3, z=0, yaw=0, pitch=0, roll=0, fov=90, width=120, height=100,
        )
        pixels = np.full((100, 120, 3), [150, 73, 61], dtype=np.uint8)
        view = SimpleNamespace(
            id=self.cam.id, params=effective_camera_params(self.cam), max_distance=100, rgb=pixels,
        )
        self.polygon = [[45, 37], [66, 36], [66, 47], [44, 49]]
        self.survey = FacadeReference(
            view=view, labels=[dict(id="ac-1", kind="ac", points=self.polygon)],
            mask=np.ones((100, 120), dtype=np.uint8),
            ownership=np.full((100, 120), 4, dtype=np.float32), face_labels={0: 4},
        )

    def test_outlines_reproject_to_the_source_after_extrusion(self):
        self.building.facade_elements = fit_reference_elements(self.building, self.survey)
        self.assertEqual(len(self.building.facade_elements), 1)
        self.assertEqual(self.building.facade_elements[0].source_observation_id, "ac-1")
        rendered = project_facade_elements(self.building, self.cam)[0]["polygon"]
        self.assertEqual(sorted(rendered), sorted(self.polygon))

    def test_material_fit_excludes_foreground_and_reviewed_openings(self):
        self.survey.mask[:, 60:] = 0
        colors, source, wall = sample_reference_wall(self.face, 6, self.survey, _wall_points, (64, 64))
        self.assertEqual(source[32, 10], 0)
        self.assertTrue(wall[52, 54])
        self.assertTrue(np.all(colors[52, 54] == [150, 73, 61]))
        self.assertTrue(np.any((source > 0) & ~wall))

    def test_registered_donor_only_fills_primary_photo_gaps(self):
        self.survey.mask[:, 60:] = 0
        donor_region = np.ones_like(self.survey.mask)
        donor_region[:, :60] = 0
        view = SimpleNamespace(
            params=self.survey.view.params, max_distance=100,
            support=np.full(donor_region.shape, 7, dtype=np.float32),
            rgb=np.full(self.survey.view.rgb.shape, [175, 140, 80], dtype=np.uint8),
        )
        self.survey.donors = [_Donor(view, donor_region, np.eye(3))]
        _, source, _ = sample_reference_wall(self.face, 6, self.survey, _wall_points, (64, 64))
        self.assertEqual(source[32, 54], 1)
        self.assertEqual(source[32, 10], 2)

    def test_relief_section_spans_floor_boundaries_on_a_conforming_grid(self):
        parts = [
            FacadePiece(u0=0, u1=1, v0=a, v1=b, color_rgb=[170, 100, 92])
            for a, b in ((0, .33), (.33, .66), (.66, 1))
        ]
        section = FacadeReliefSection(u0=.2, u1=.5, v0=.1, v1=.9, offset_m=-1.2)
        pieces = apply_relief_sections(parts, [section])
        cut = [part for part in pieces if part.offset_m == -1.2]
        self.assertEqual([(p.u0, p.u1, p.v0, p.v1) for p in cut],
                         [(.2, .5, .1, .33), (.2, .5, .33, .66), (.2, .5, .66, .9)])
        self.assertAlmostEqual(sum((p.u1-p.u0)*(p.v1-p.v0) for p in pieces), 1.0)

    def test_alignment_moves_the_edge_without_changing_the_depth(self):
        section = FacadeReliefSection(u0=.2, u1=.5, v0=.1, v1=.9, offset_m=-1.2)
        self.survey.sections = {0: [(section, {"u0": [[68, 35], [68, 52]]})]}
        aligned, = align_reference_sections(self.face, 6, self.survey)
        self.assertNotEqual(aligned.u0, section.u0)
        self.assertEqual(aligned.offset_m, section.offset_m)

    def test_unseen_panels_inherit_solid_colors_from_observed_panels(self):
        self.face.pieces = [
            FacadePiece(u0=0, u1=1, v0=v0, v1=v1, color_rgb=[140, 140, 140])
            for v0, v1 in ((0, .33), (.33, .67), (.67, 1))
        ]
        colors = np.full((96, 64, 3), [150, 83, 62], dtype=np.float32)
        mask = np.zeros((96, 64), dtype=bool)
        mask[:32] = True
        counts = fit_wall_panel_colors(self.face, colors, mask, [], 6, 2)
        self.assertEqual(counts["observed_panels"], 1)
        self.assertEqual(counts["inferred_panels"], 2)
        self.assertEqual(self.face.pieces[2].color_rgb, [150, 83, 62])
        self.assertGreater(self.face.pieces[0].color_rgb[0] - self.face.pieces[0].color_rgb[1], 40)

    def test_refit_clears_legacy_photo_atlas_references(self):
        self.building.atlas_url = "/old-atlas.jpg"
        self.building.facades[0].texture_url = "/old-facade.jpg"
        self.building.facades[0].completion_texture_url = "/old-completed.jpg"
        self.building.facades[0].return_texture_url = "/old-returns.jpg"
        fitted = reconstruct_building_facades(self.building, {})
        self.assertIsNone(fitted.atlas_url)
        self.assertIsNone(fitted.facades[0].texture_url)
        self.assertIsNone(fitted.facades[0].completion_texture_url)
        self.assertIsNone(fitted.facades[0].return_texture_url)
        self.assertTrue(fitted.facades[0].pieces)
