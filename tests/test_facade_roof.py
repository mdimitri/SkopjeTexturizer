import unittest

from backend.facade_roof import reconstruct_roof_details
from backend.models import BuildingPrism, FacadeElementPlacement, FacadeInfo, RoofSpan


def _rect_building(bid: str, length: float, width: float, levels: int) -> BuildingPrism:
    pts = [[0.0, 0.0], [length, 0.0], [length, width], [0.0, width]]
    faces = [
        FacadeInfo(index=0, p0=pts[0], p1=pts[1], length=length, normal=[0.0, -1.0], main_color_rgb=[205, 200, 192]),
        FacadeInfo(index=1, p0=pts[1], p1=pts[2], length=width, normal=[1.0, 0.0], main_color_rgb=[205, 200, 192]),
        FacadeInfo(index=2, p0=pts[2], p1=pts[3], length=length, normal=[0.0, 1.0], main_color_rgb=[205, 200, 192]),
        FacadeInfo(index=3, p0=pts[3], p1=pts[0], length=width, normal=[-1.0, 0.0], main_color_rgb=[205, 200, 192]),
    ]
    return BuildingPrism(
        id=bid,
        centroid_local=[length / 2.0, width / 2.0],
        footprint_local=pts,
        footprint_latlon=[],
        height=levels * 3.1,
        levels=levels,
        facades=faces,
        tags={"building": "apartments"},
    )


class FacadeRoofDetailsTest(unittest.TestCase):
    def test_flat_tower_gets_parapet_penthouse_chimneys_and_preserves_manual(self):
        b = _rect_building("tower_43", 28.0, 24.0, 11)
        manual = FacadeElementPlacement(
            id="manual-dish",
            model_id="dish",
            category="Dish",
            family="fixture",
            mount="roof",
            u=0.2,
            v=0.2,
            source="manual",
        )
        b.facade_elements = [manual]

        added = reconstruct_roof_details(b)
        self.assertGreaterEqual(added, 8)
        roof_items = [e for e in b.facade_elements if e.mount == "roof"]
        self.assertIn(manual, roof_items)
        models = {e.model_id for e in roof_items}
        self.assertFalse(any("parapet" in m or "coping" in m for m in models))
        self.assertIn("roof-penthouse", models)
        self.assertIn("roof-chimney-l", models)
        self.assertIn("roof-chimney-r", models)
        self.assertIn("roof-mast", models)

        # Idempotent rerun does not duplicate auto-generated roof items.
        count_first = len(b.facade_elements)
        reconstruct_roof_details(b)
        self.assertEqual(len(b.facade_elements), count_first)

    def test_wing_roof_seats_chimneys_on_local_stepped_ridge(self):
        b = _rect_building("wing_75", 90.0, 18.0, 10)
        b.facades[0].roof_spans = [
            RoofSpan(u0=0.0, u1=0.5, left_m=28.0, right_m=28.0, offset_m=1.0, canopy_m=1.0, color_rgb=[180, 175, 170], source_camera_id=""),
            RoofSpan(u0=0.5, u1=1.0, left_m=32.0, right_m=32.0, offset_m=1.0, canopy_m=1.0, color_rgb=[180, 175, 170], source_camera_id=""),
        ]
        b.facades[0].cross_roof = [[0.0, 0.0], [0.5, 2.0], [1.0, 0.0]]

        added = reconstruct_roof_details(b)
        self.assertGreaterEqual(added, 6)
        chimneys = sorted(
            [e for e in b.facade_elements if e.mount == "roof" and e.model_id.startswith("roof-chimney-") and "cap" not in e.model_id],
            key=lambda e: e.u,
        )
        self.assertGreaterEqual(len(chimneys), 4)
        # Chimney on the taller right wing (32m) must sit higher than the left wing (28m).
        self.assertGreater(chimneys[-1].surface_offset_m, chimneys[0].surface_offset_m + 3.0)

    def test_nonconvex_u_roof_never_hangs_penthouse_over_courtyard(self):
        from shapely.geometry import Polygon
        import numpy as np
        # U-shaped footprint where (u=0.5, v=0.5) sits over empty courtyard air!
        pts = [
            [0.0, 0.0], [36.0, 0.0], [36.0, 26.0], [25.0, 26.0],
            [25.0, 9.0], [11.0, 9.0], [11.0, 26.0], [0.0, 26.0],
        ]
        faces = []
        for i in range(len(pts)):
            p0, p1 = pts[i], pts[(i + 1) % len(pts)]
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            L = (dx * dx + dz * dz) ** 0.5
            faces.append(FacadeInfo(index=i, p0=p0, p1=p1, length=L, normal=[dz / L, -dx / L], main_color_rgb=[200, 196, 190]))
        b = BuildingPrism(
            id="u_block",
            centroid_local=[18.0, 13.0],
            footprint_local=pts,
            footprint_latlon=[],
            height=22.0,
            levels=7,
            facades=faces,
            tags={"building": "apartments"},
        )
        added = reconstruct_roof_details(b)
        self.assertGreaterEqual(added, 3)
        poly = Polygon(pts)
        penthouses = [e for e in b.facade_elements if e.mount == "roof" and e.model_id.startswith("roof-penthouse") and "cap" not in e.model_id and "band" not in e.model_id]
        self.assertGreaterEqual(len(penthouses), 1)
        # Every single roof box must be strictly contained inside the U-shaped roof polygon!
        longest = max(b.facades, key=lambda f: f.length)
        du = np.array([longest.p1[0] - longest.p0[0], longest.p1[1] - longest.p0[1]])
        au = du / np.linalg.norm(du)
        av = np.array([-au[1], au[0]])
        arr = np.asarray(pts)
        us, vs = arr @ au, arr @ av
        for el in b.facade_elements:
            if el.mount != "roof":
                continue
            pu = float(us.min() + el.u * (us.max() - us.min()))
            pv = float(vs.min() + el.v * (vs.max() - vs.min()))
            rx, rz = pu * au[0] + pv * av[0], pu * au[1] + pv * av[1]
            hw, hd = el.width * 0.5, el.depth * 0.5
            box = Polygon([
                (rx + sx * hw * au[0] + sz * hd * av[0], rz + sx * hw * au[1] + sz * hd * av[1])
                for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ])
            self.assertTrue(poly.buffer(0.05).contains(box), f"Roof element {el.id} hangs outside U-roof!")

    def test_long_slab_gets_multiple_elevator_penthouses(self):
        b = _rect_building("long_slab", 76.0, 15.0, 6)
        reconstruct_roof_details(b)
        penthouses = [
            e for e in b.facade_elements
            if e.mount == "roof" and e.model_id.startswith("roof-penthouse")
            and "cap" not in e.model_id and "band" not in e.model_id
        ]
        self.assertGreaterEqual(len(penthouses), 2)


if __name__ == "__main__":
    unittest.main()
