import unittest

from backend.facade_neighbors import complete_neighbors
from backend.models import BuildingPrism, FacadeInfo, FacadeElementPlacement, RoofSpan


def block(name, x, floors):
    points = [[0, 0], [30, 0], [30, 12], [0, 12]]
    faces = [FacadeInfo(index=i, p0=points[i], p1=points[(i+1)%4],
                        length=12 if i%2 else 30, normal=normal)
             for i, normal in enumerate([[0,-1],[1,0],[0,1],[-1,0]])]
    return BuildingPrism(id=name, centroid_local=[x,0], footprint_local=points,
                         footprint_latlon=[], height=3*floors, levels=floors,
                         facades=faces, tags={"building": "apartments"})


class NeighborTest(unittest.TestCase):
    def setUp(self):
        self.a = block("source", 0, 8)
        self.b = block("target", 80, 4)
        self.a.facades[0].coverage = .6
        self.a.facades[0].roof_spans = [RoofSpan(
            u0=0, u1=1, left_m=24, right_m=26, offset_m=1, canopy_m=1,
            color_rgb=[140,140,130], source_camera_id="cam")]
        self.a.facade_elements = [FacadeElementPlacement(
            id=str(i), model_id="window", category="Window", family="window",
            v=(i+.5)/8, u=.25) for i in range(8)]

    def test_shorter_block_and_roof(self):
        c = block("far", 420, 4)
        blocks = [self.a,self.b,c]
        self.assertEqual(complete_neighbors(blocks, {"target","far"}), [self.b])
        self.assertEqual(len(self.b.facade_elements), 8)
        self.assertEqual({e.v for e in self.b.facade_elements}, {.125,.375,.625,.875})
        self.assertTrue(all(e.source == "inferred" and not e.source_camera_ids
                            for e in self.b.facade_elements))
        self.assertEqual(self.b.facades[0].roof_spans[0].right_m, 13)
        self.assertEqual(self.b.facades[2].roof_spans[0].left_m, 13)
        self.assertEqual(self.b.facades[2].depth_donor_face, 0)
        self.assertFalse(complete_neighbors(blocks, {"target","far"}))

    def test_protect_observations_and_manual_edits(self):
        self.b.facades[2].coverage = .7
        manual = self.a.facade_elements[0].model_copy(update=dict(source="manual", v=.125))
        self.b.facade_elements = [manual]
        complete_neighbors([self.a,self.b], {"target"})
        self.assertEqual(len(self.b.facade_elements), 4)
        self.assertEqual(self.b.facade_elements[0], manual)
        self.assertFalse(self.b.facades[0].roof_spans)

    def test_different_use(self):
        self.b.tags["building"] = "industrial"
        self.assertFalse(complete_neighbors([self.a,self.b], {"target"}))

    def test_partially_obstructed_face_borrows_unobserved_pieces_only(self):
        from backend.models import FacadePiece

        # Target face 0 has 22% coverage (one observed strip at u=[0, 0.5], unobstructed elsewhere)
        # and no fitted openings yet; neighbor should fill u=0.75 without touching u=0.25.
        self.a.facade_elements.extend(
            FacadeElementPlacement(
                id=f"r-{i}", model_id="window", category="Window", family="window",
                v=(i + 0.5) / 8, u=0.75,
            )
            for i in range(8)
        )
        self.b.facades[0].coverage = 0.22
        self.b.facades[0].pieces = [
            FacadePiece(u0=0.0, u1=0.5, v0=0.0, v1=1.0, color_rgb=[180, 180, 180], coverage=0.44),
            FacadePiece(u0=0.5, u1=1.0, v0=0.0, v1=1.0, color_rgb=[180, 180, 180], coverage=0.0),
        ]
        self.b.facades[2].coverage = 0.7
        self.assertEqual(complete_neighbors([self.a, self.b], {"target"}), [self.b])
        us = {round(e.u, 2) for e in self.b.facade_elements if e.facade_index == 0}
        self.assertEqual(us, {0.75})

    def test_context_approximated_block_fills_empty_center_bay_and_prefers_complete_donor(self):
        from backend.models import FacadeReliefSection

        # Donor has symmetric projecting wings and a recessed center with NO openings (e.g. tree-blocked).
        donor = block("donor_hole", 0, 8)
        donor.facades[0].coverage = 0.7
        donor.facades[0].relief_sections = [
            FacadeReliefSection(u0=0.0, u1=0.30, v0=0.0, v1=1.0, offset_m=3.0),
            FacadeReliefSection(u0=0.30, u1=0.70, v0=0.0, v1=1.0, offset_m=-2.5),
            FacadeReliefSection(u0=0.70, u1=1.0, v0=0.0, v1=1.0, offset_m=3.0),
        ]
        for col_u in (0.10, 0.22, 0.78, 0.90):
            for i in range(8):
                donor.facade_elements.append(
                    FacadeElementPlacement(
                        id=f"w-{col_u}-{i}", model_id="window", category="Window", family="window",
                        facade_index=0, u=col_u, v=(i + 0.5) / 8, width=1.6, height=1.5, surface_offset_m=3.0,
                    )
                )

        target = block("approx_10_130", 60, 8)
        self.assertEqual(complete_neighbors([donor, target], {"approx_10_130"}), [target])
        ctr_us = sorted({round(e.u, 2) for e in target.facade_elements if e.facade_index == 0 and 0.30 < e.u < 0.70})
        # Central recessed bay is populated symmetrically with at least 2 verticals on the recessed plane.
        self.assertGreaterEqual(len(ctr_us), 2)
        self.assertAlmostEqual(ctr_us[0] + ctr_us[-1], 1.0, delta=0.04)
        ctr_elems = [e for e in target.facade_elements if e.facade_index == 0 and 0.30 < e.u < 0.70]
        self.assertTrue(all(e.surface_offset_m is not None and e.surface_offset_m < -1.5 for e in ctr_elems))

    def test_shorter_side_wall_aligns_windows_to_shared_floors_and_keeps_trims_atomic(self):
        # 8-story donor side face (index 1, length 12m) with staggered column heights and attached trim
        # near the story-collapse boundary (v=0.25) plus an above-eave gable window (v=1.05).
        donor = block("tall_donor", 0, 8)
        donor.facades[1].coverage = 0.65
        for col_u, offset in ((0.25, -0.025), (0.75, 0.03)):
            for i in range(8):
                v = (i + 0.5) / 8 + offset
                donor.facade_elements.append(
                    FacadeElementPlacement(
                        id=f"w-{col_u}-{i}", model_id="grid-Window", category="Window", family="window",
                        facade_index=1, u=col_u, v=v, width=1.4, height=1.3,
                    )
                )
                donor.facade_elements.append(
                    FacadeElementPlacement(
                        id=f"t-{col_u}-{i}", model_id="grid-Trim", category="Trim", family="trim",
                        facade_index=1, u=col_u, v=v + 0.02, width=1.5, height=0.2,
                    )
                )
        # Gable window above nominal roof height on donor
        donor.facade_elements.append(
            FacadeElementPlacement(
                id="gable", model_id="grid-Window", category="Window", family="window",
                facade_index=1, u=0.5, v=1.04, width=1.4, height=1.3,
            )
        )

        small = block("small_approx", 50, 4)
        self.assertEqual(complete_neighbors([donor, small], {"small_approx"}), [small])
        side_wins = [e for e in small.facade_elements if e.facade_index == 1 and e.family == "window"]
        side_trims = [e for e in small.facade_elements if e.facade_index == 1 and e.family == "trim"]
        self.assertEqual(len(side_wins), 8)  # 2 columns x 4 floors
        # Every window on the same floor shares the exact same v coordinate across columns.
        unique_vs = sorted({round(e.v, 4) for e in side_wins})
        self.assertEqual(len(unique_vs), 4)
        # Every kept window has its trim aligned with it (no orphan trims from collapsed middle floors).
        self.assertEqual(len(side_trims), len(side_wins))
        self.assertTrue(all(0.0 < e.v < 1.0 for e in side_wins))

    def test_stepped_neighbor_updates_fitted_footprint(self):
        from backend.models import FacadePiece

        donor = block("stepped_donor", 0, 8)
        donor.facades[0].coverage = 0.7
        donor.facades[0].pieces = [
            FacadePiece(u0=0.0, u1=0.3, v0=0.0, v1=1.0, offset_m=2.0, color_rgb=[200, 200, 200]),
            FacadePiece(u0=0.3, u1=0.7, v0=0.0, v1=1.0, offset_m=-1.5, color_rgb=[140, 155, 175]),
            FacadePiece(u0=0.7, u1=1.0, v0=0.0, v1=1.0, offset_m=2.0, color_rgb=[200, 200, 200]),
        ]
        for i in range(8):
            donor.facade_elements.append(
                FacadeElementPlacement(
                    id=f"sw-{i}", model_id="window", category="Window", family="window",
                    facade_index=0, u=0.15, v=(i + 0.5) / 8, width=1.4, height=1.3,
                )
            )
        target = block("stepped_target", 50, 4)
        self.assertEqual(complete_neighbors([donor, target], {"stepped_target"}), [target])
        self.assertGreater(len(target.fitted_footprint_local), len(target.footprint_local))

    def test_same_building_rich_face_replaces_flat_generic_opposite_face(self):
        from backend.models import FacadePiece, FacadeReliefSection

        b = block("twin_sides", 0, 6)
        b.facades[0].coverage = 0.65
        b.facades[0].main_color_rgb = [180, 175, 165]
        b.facades[0].relief_sections = [FacadeReliefSection(u0=0.0, u1=1.0, v0=0.0, v1=1.0, offset_m=1.2)]
        b.facades[0].pieces = [FacadePiece(u0=0.0, u1=1.0, v0=0.0, v1=1.0, offset_m=1.2, color_rgb=[180, 175, 165])]
        for i in range(6):
            b.facade_elements.append(
                FacadeElementPlacement(
                    id=f"fit-w-{i}", model_id="window", category="Window", family="window",
                    facade_index=0, u=0.25, v=(i + 0.5) / 6, width=1.5, height=1.4, source="fitted",
                )
            )
            b.facade_elements.append(
                FacadeElementPlacement(
                    id=f"fit-p-{i}", model_id="balcony", category="Balcony", family="projection",
                    facade_index=0, u=0.25, v=(i + 0.5) / 6, width=2.4, height=1.6, source="fitted",
                )
            )
        # Opposite face 2 has only flat generic inferred repeating windows and low coverage.
        b.facades[2].coverage = 0.08
        b.facades[2].pieces = [FacadePiece(u0=0.0, u1=1.0, v0=0.0, v1=1.0, color_rgb=[45, 40, 35], coverage=0.08)]
        b.facade_elements.append(
            FacadeElementPlacement(
                id="gen-0", model_id="window", category="Window", family="window",
                facade_index=2, u=0.5, v=0.5, width=1.2, height=1.2, source="inferred",
            )
        )
        self.assertEqual(complete_neighbors([b], {"twin_sides"}), [b])
        face2_elems = [e for e in b.facade_elements if e.facade_index == 2]
        self.assertTrue(any(e.family == "projection" for e in face2_elems))
        self.assertTrue(any(e.family == "window" for e in face2_elems))
        self.assertTrue(b.facades[2].relief_sections)
        self.assertEqual(b.facades[2].main_color_rgb, [180, 175, 165])

    def test_flat_empty_reconstructed_face_and_shape_beats_proximity(self):
        from backend.models import FacadePiece, FacadeReliefSection

        def rect_block(name, x, w, d, fl):
            pts = [[0, 0], [w, 0], [w, d], [0, d]]
            faces = [FacadeInfo(index=i, p0=pts[i], p1=pts[(i + 1) % 4],
                                length=d if i % 2 else w, normal=n)
                     for i, n in enumerate([[0, -1], [1, 0], [0, 1], [-1, 0]])]
            return BuildingPrism(id=name, centroid_local=[x, 0], footprint_local=pts,
                                 footprint_latlon=[], height=3 * fl, levels=fl,
                                 facades=faces, tags={"building": "apartments"})

        # Closer donor has a very different shape (80x20, 8 floors); farther donor matches shape (50x17, 4 floors).
        close_diff = rect_block("close_diff", 30, 80, 20, 8)
        far_match = rect_block("far_match", 110, 50, 17, 4)
        for donor, col in ((close_diff, [110, 110, 110]), (far_match, [195, 190, 180])):
            donor.facades[0].coverage = 0.65
            donor.facades[0].main_color_rgb = col
            donor.facades[0].relief_sections = [FacadeReliefSection(u0=0.0, u1=1.0, v0=0.0, v1=1.0, offset_m=0.8)]
            for i in range(int(donor.levels)):
                donor.facade_elements.append(
                    FacadeElementPlacement(
                        id=f"{donor.id}-w-{i}", model_id="window", category="Window", family="window",
                        facade_index=0, u=0.25, v=(i + 0.5) / donor.levels, width=1.5, height=1.4, source="fitted",
                    )
                )
                donor.facade_elements.append(
                    FacadeElementPlacement(
                        id=f"{donor.id}-p-{i}", model_id="balcony", category="Balcony", family="projection",
                        facade_index=0, u=0.25, v=(i + 0.5) / donor.levels, width=2.4, height=1.6, source="fitted",
                    )
                )

        # Target (50x17, 5 floors -> taller than far_match!) has a high-coverage flat empty shadowed face 0.
        target = rect_block("target_6_128", 0, 50, 17, 5)
        target.facades[0].coverage = 0.90
        target.facades[0].main_color_rgb = [35, 32, 26]
        target.facades[0].pieces = [FacadePiece(u0=0.0, u1=1.0, v0=0.0, v1=1.0, color_rgb=[35, 32, 26], coverage=0.90)]
        self.assertEqual(complete_neighbors([close_diff, far_match, target], {"target_6_128"}), [target])
        self.assertEqual(target.facades[0].main_color_rgb, [195, 190, 180])
        face0_wins = [e for e in target.facade_elements if e.facade_index == 0 and e.family == "window"]
        face0_projs = [e for e in target.facade_elements if e.facade_index == 0 and e.family == "projection"]
        self.assertEqual(len(face0_wins), 5)
        self.assertEqual(len(face0_projs), 5)
        self.assertTrue(all((e.source_observation_id or "").startswith("neighbor:far_match:") for e in face0_wins))

    def test_cross_roof_inheritance_and_same_donor_coherence(self):
        donor = block("donor_wing", 0, 8)
        donor.facades[0].coverage = 0.7
        donor.facades[0].main_color_rgb = [210, 208, 200]
        donor.facades[0].roof_spans = [RoofSpan(
            u0=0, u1=1, left_m=24, right_m=26, offset_m=1.2, canopy_m=1.2,
            color_rgb=[180, 175, 165], source_camera_id="cam",
        )]
        donor.facades[0].cross_roof = [[0.0, 0.0], [0.5, 2.2], [1.0, 0.0]]
        donor.facades[1].coverage = 0.6
        donor.facades[1].main_color_rgb = [210, 208, 200]
        for i in range(8):
            donor.facade_elements.append(FacadeElementPlacement(
                id=f"dw-{i}", model_id="grid-Window", category="Window", family="window",
                facade_index=0, u=0.3, v=(i + 0.5) / 8, width=1.6, height=1.4, source="fitted",
            ))
            donor.facade_elements.append(FacadeElementPlacement(
                id=f"de-{i}", model_id="grid-Window", category="Window", family="window",
                facade_index=1, u=0.5, v=(i + 0.5) / 8, width=1.4, height=1.4, source="fitted",
            ))

        # Wing block with roof_spans but missing cross_roof should inherit cross_roof from donor_wing.
        target = block("missing_cross", 200, 8)
        target.facades[0].coverage = 0.65
        target.facades[0].roof_spans = [RoofSpan(
            u0=0, u1=1, left_m=24, right_m=26, offset_m=1.0, canopy_m=1.0,
            color_rgb=[180, 175, 165], source_camera_id="cam",
        )]
        for i in range(8):
            target.facade_elements.append(FacadeElementPlacement(
                id=f"tw-{i}", model_id="grid-Window", category="Window", family="window",
                facade_index=0, u=0.3, v=(i + 0.5) / 8, width=1.6, height=1.4, source="fitted",
            ))

        changed = complete_neighbors([donor, target], {"missing_cross"})
        self.assertIn(target, changed)
        self.assertTrue(target.facades[0].cross_roof)
        self.assertGreater(max(pt[1] for pt in target.facades[0].cross_roof), 1.5)
