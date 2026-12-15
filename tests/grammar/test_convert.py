import unittest

from backend.grammar import load_library, resolve
from backend.grammar.convert import from_v1, to_v1
from backend.grammar.equivalence import compare, passes
from backend.grammar.node import Node, dumps, loads
from backend.grammar.presets import TYPES, apply_preset, painted, set_floors
from backend.models import BuildingPrism, FacadeInfo


def blank(width, depth, levels):
    corners = [(0, 0), (width, 0), (width, depth), (0, depth)]
    normals = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    return BuildingPrism(
        id="blank", footprint_latlon=[], footprint_local=corners, centroid_local=[0, 0], height=3.0 * levels, levels=levels,
        facades=[FacadeInfo(index=i, p0=p, p1=corners[(i + 1) % 4], normal=normals[i], length=(width, depth)[i % 2])
                 for i, p in enumerate(corners)])


class ConvertTest(unittest.TestCase):
    def test_v1_building_survives_the_round_trip(self):
        for name in ("diagonal_brick_corner_twin", "compact_paired_bays_ribbed_cross_face"):
            building = painted(name)
            tree = from_v1(building)
            result = compare(building, to_v1(loads(dumps(tree)), building))
            self.assertTrue(passes(result), result)
            parts = len(building.facade_elements) + sum(len(f.pieces) for f in building.facades)
            self.assertLess(tree.complexity(), parts)

    def test_panels_wider_than_the_wall_keep_the_other_parts_in_place(self):
        building = painted("diagonal_brick_corner_twin")
        building.facades[0].pieces[-1].u1 = 1.3
        self.assertLess(compare(building, to_v1(from_v1(building), building))["edge_cm"], 2)

    def test_comparison_notices_a_moved_part(self):
        building = painted("diagonal_brick_corner_twin")
        moved = building.model_copy(deep=True)
        moved.facade_elements[10].u += 0.1 / 22
        result = compare(building, moved)
        self.assertAlmostEqual(result["edge_cm"], 10, places=1)
        self.assertFalse(passes(result))

    def test_every_v1_type_is_stored_and_fits_other_buildings(self):
        presets = load_library().presets
        self.assertLessEqual(set(TYPES), set(presets))
        for name in TYPES:
            for size in ((18.0, 15.0, 6), (26.0, 22.0, 13)):
                building = blank(*size)
                result = to_v1(apply_preset(presets[name], building), building)
                for facade in result.facades:
                    self.assertAlmostEqual(sum((p.u1 - p.u0) * (p.v1 - p.v0) for p in facade.pieces), 1.0, places=2, msg=name)

    def test_floor_count_is_followed(self):
        cell = Node("generic_wall", "cell", size=[3, 3], stretch=["scale", "scale"])
        strip = Node("generic_strip", "strip", size=[3, 24], layout="column", stretch=["scale", "scale"],
                     children=[cell.copy() for _ in range(8)])
        for floors in (1, 5, 8, 11):
            face = Node("generic_face", "face", size=[3, 24], layout="row", children=[strip.copy()])
            set_floors(face, floors)
            self.assertEqual(sum(p.node.level == "cell" for p in resolve(face)), floors)


if __name__ == "__main__":
    unittest.main()
