import random
import unittest

from backend.grammar import Node, Provenance, load_library, resolve, validate
from backend.grammar.layout import LayoutError, split
from backend.grammar.library import Context, Library
from backend.grammar.node import dumps, loads
from backend.grammar.operations import OPERATIONS, EditError, edit

LIB = load_library()
WING, FIN, PIER = "strip.window_wing", "strip.divider_fin", "strip.corner_pier"


def window(width=1.2):
    return Node("window.single", "cell", size=[3.0, 3.0], stretch=["scale", "scale"], children=[
        Node("element.window_parts.frame", "element", size=[width, 1.4], inset=[0.0, 0.1], paint="frame"),
    ])


def strip(kind, width, rule="fixed", **kw):
    """A vertical band of repeating floors."""
    floor = window()
    floor.stretch = ["scale", "repeat"]
    return Node(kind, "strip", size=[width, 15.0], stretch=[rule, "scale"], layout="column", children=[floor], **kw)


def fin():
    return Node(FIN, "strip", size=[0.3, 15.0], stretch=["fixed", "scale"], layout="column", children=[LIB.make("generic_wall")])


def facade():
    """Pier, repeating wings, pier: 12 x 15 m."""
    return Node("generic_face", "face", size=[12.0, 15.0], layout="row", palette={"wall": [200, 190, 180], "frame": [240] * 3},
                children=[strip(PIER, 0.6), strip(WING, 3.6, "repeat"), strip(PIER, 0.6)])


def spans(root, level="strip", **size):
    return [(p.node.type, round(p.x0, 4), round(p.x1, 4)) for p in resolve(root, **size) if p.node.level == level]


class LayoutTest(unittest.TestCase):
    def test_stretch_keeps_fixed_parts_and_adds_repeats(self):
        for width, wings in ((12.0, 3), (19.2, 5), (4.8, 1)):
            got = spans(OPERATIONS["stretch"](facade(), width=width))
            self.assertEqual(len(got), wings + 2)
            self.assertEqual(got[0], (PIER, 0.0, 0.6))
            self.assertEqual(got[-1], (PIER, round(width - 0.6, 4), width))
            self.assertTrue(all(a[2] == b[1] for a, b in zip(got, got[1:])))  # no gaps, no overlap

    def test_floors_repeat_and_openings_keep_their_size(self):
        for height, floors in ((15.0, 5), (30.0, 10)):
            frames = [p for p in resolve(facade(), height=height) if p.node.level == "element" and p.x0 < 0.6]
            self.assertEqual(len(frames), floors)
            self.assertTrue(all(abs(p.height - 1.4) < 1e-9 for p in frames))

    def test_optional_parts_drop_in_order_then_it_fails(self):
        parts = [Node("generic_strip", "strip", size=[2.0, 1], required=False, drop_priority=2),
                 Node("generic_strip", "strip", size=[2.0, 1]),
                 Node("generic_strip", "strip", size=[2.0, 1], required=False, drop_priority=1)]
        self.assertEqual([i for i, _, _ in split(parts, 0, 6.0)], [0, 1, 2])
        self.assertEqual([i for i, _, _ in split(parts, 0, 4.5)], [1, 2])
        self.assertEqual([i for i, _, _ in split(parts, 0, 2.0)], [1])
        with self.assertRaises(LayoutError):
            split(parts, 0, 1.9)

    def test_random_rows_always_tile_or_report(self):
        rng = random.Random(4)
        for _ in range(500):
            parts = [Node("generic_strip", "strip", size=[rng.uniform(0.2, 4), 1], count=rng.choice([1, 1, 2]),
                          stretch=[rng.choice(["fixed", "scale", "repeat"]), "fixed"], required=rng.random() < 0.7)
                     for _ in range(rng.randint(1, 6))]
            total = rng.uniform(1, 25)
            try:
                got = split(parts, 0, total)
            except LayoutError:
                continue
            used = sum(n * size for _, n, size in got)
            self.assertLessEqual(used, total + 1e-4)
            for i, _, size in got:
                low, high = parts[i].limits(0)
                self.assertTrue(low - 1e-6 <= size <= high + 1e-6)
            if any(parts[i].stretch[0] == "scale" for i, _, _ in got):
                self.assertAlmostEqual(used, total, places=4)

    def test_anchors_hold_when_the_wall_grows(self):
        sign = Node("generic_element", "element", size=[1.0, 0.5], anchor=["end", "start"], inset=[0.2, 0.3])
        cell = Node("generic_cell", "cell", size=[4.0, 3.0], children=[sign])
        for width in (4.0, 9.0):
            part = resolve(cell, width=width)[1]
            self.assertAlmostEqual(width - part.x1, 0.2)
            self.assertAlmostEqual(part.y0, 0.3)

    def test_palette_is_inherited_and_overridden(self):
        root = facade()
        root.children[1].palette = {"frame": "accent", "accent": [10, 20, 30]}
        colors = {p.path[0][0]: p.color for p in resolve(root) if p.node.level == "element"}
        self.assertEqual(colors, {0: [240] * 3, 1: [10, 20, 30], 2: [240] * 3})


class OperationTest(unittest.TestCase):
    def test_there_are_thirty_and_each_matches_the_inventory(self):
        self.assertEqual(len(OPERATIONS), 30)
        self.assertEqual(len(LIB.lists["operations"]), 30)

    def test_none_of_them_changes_its_input(self):
        root, before = facade(), dumps(facade())
        for name, path, args in (
            ("repeat", (1,), {"count": 2}), ("stretch", (), {"width": 20.0}), ("mirror", (), {}), ("cut", (), {"at": 4.2}),
            ("distribute", (), {}), ("offset", (1,), {"depth": 0.4}), ("stagger", (1,), {"by": 0.5}),
            ("splice", (), {"part": fin(), "index": 1}), ("degrade", (1, 0), {"part": window()}),
        ):
            OPERATIONS[name](root, path, **args)
            self.assertEqual(dumps(root), before, name)

    def test_mirror_and_flip_are_their_own_inverse(self):
        root = facade()
        root.children.insert(1, fin())
        once = OPERATIONS["mirror"](root)
        reflected = sorted((round(12 - b, 4), round(12 - a, 4), kind) for kind, a, b in spans(once))
        self.assertEqual(reflected, sorted((a, b, kind) for kind, a, b in spans(root)))
        self.assertEqual(dumps(OPERATIONS["mirror"](once)), dumps(root))
        self.assertEqual(validate(once, LIB), [])
        flipped = [p for p in resolve(OPERATIONS["flip"](root)) if p.node.level == "element"]
        self.assertAlmostEqual(min(p.y0 for p in flipped), 3.0 - 0.9 - 1.4)

    def test_nested_mirror_cancels(self):
        root = facade()
        root.children[1].children[0].children[0].inset[0] = 0.5
        twice = OPERATIONS["mirror"](root)
        twice = OPERATIONS["mirror"](twice, (1,))
        first = [p for p in resolve(twice) if p.node.level == "element" and p.path[0][0] == 1][0]
        self.assertAlmostEqual((first.x0 + first.x1) / 2 % 3.6, (12 - 0.6 - 1.8 + 0.5) % 3.6, places=3)

    def test_cut_uses_seams_only(self):
        left = edit(facade(), "cut", at=4.3, library=LIB)
        right = edit(facade(), "cut", at=4.3, keep="end", library=LIB)
        self.assertAlmostEqual(left.size[0] + right.size[0], 12.0)
        self.assertEqual(len(spans(left)) + len(spans(right)), 5)
        with self.assertRaises(EditError):
            edit(facade(), "cut", at=2.4, library=LIB)

    def test_clip_under_a_gable(self):
        root = edit(facade(), "clip", left=9.0, right=15.0, library=LIB)
        for part in resolve(root):
            for x, y, _ in part.outline():
                self.assertLessEqual(y, 9.0 + x / 2 + 1e-6)
        self.assertLess(len(resolve(root)), len(resolve(facade())))

    def test_merge_widens_the_opening(self):
        row = Node("generic_row", "row", size=[6.0, 3.0], layout="row", children=[window(), window()])
        wide = edit(row, "merge", first=0, last=1, into="window.twin", library=LIB)
        self.assertEqual([c.type for c in wide.children], ["window.twin"])
        self.assertAlmostEqual(resolve(wide)[2].width, 4.2)
        row.children[1].type = "solid.niche"
        with self.assertRaises(EditError):
            OPERATIONS["merge"](row, library=LIB)

    def test_splice_respects_the_graph(self):
        good = edit(facade(), "splice", part=fin(), index=1, library=LIB)
        self.assertEqual(len(good.children), 4)
        with self.assertRaises(EditError) as caught:
            edit(good, "splice", part=fin(), index=1, library=LIB)
        self.assertEqual(caught.exception.issues[0].rule, "excludes")

    def test_rotate_four_times_is_identity(self):
        root = facade()
        for _ in range(4):
            root = OPERATIONS["rotate"](root)
        self.assertEqual(dumps(root), dumps(facade()))
        turned = resolve(OPERATIONS["rotate"](facade()))
        self.assertEqual((turned[0].width, turned[0].height), (15.0, 12.0))

    def test_snap_to_edges_never_crosses_a_neighbour(self):
        root = OPERATIONS["snap_to_edges"](facade(), edges=[0.8, 4.0, 11.5])
        self.assertEqual([b for _, _, b in spans(root)], [0.8, 4.0, 7.8, 11.5, 12.0])

    def test_align_floor_lines_around_a_corner(self):
        def wall(heights):
            return Node("generic_face", "face", size=[5.0, sum(heights)], layout="column",
                        children=[Node("generic_row", "row", size=[5.0, h]) for h in heights])
        root = Node("generic_volume", "volume", size=[10.0, 12.0], children=[wall([4.0, 3.1, 2.9]), wall([3.7, 3.0, 3.0])])
        done = OPERATIONS["align"](root, (1,), to=(0,))
        self.assertEqual([r.size[1] for r in done.children[1].children], [4.0, 3.1, 2.9])
        root.children[1].children.pop()
        with self.assertRaises(EditError):
            OPERATIONS["align"](root, (1,), to=(0,))

    def test_rhythms(self):
        root = OPERATIONS["alternate"](facade(), (1,), kind="depth", values=[0.0, 0.5])
        root = OPERATIONS["alternate"](root, (1,), kind="color", values=[[1, 1, 1], [2, 2, 2]], slot="frame")
        wings = [p for p in resolve(root) if p.node.type == WING]
        self.assertEqual([p.depth for p in wings], [0.0, 0.5, 0.0])
        # Splitting the copies apart keeps each one's place in the rhythm.
        cut = OPERATIONS["cut"](root, at=4.2, keep="end")
        self.assertEqual([p.depth for p in resolve(cut) if p.node.type == WING], [0.5, 0.0])

    def test_hidden_parts_borrow_but_never_overwrite(self):
        root = facade()
        root.children[0].provenance = Provenance("observed", ["cam1"], 0.8)
        done = OPERATIONS["fill_hidden"](root, (2,), donor=(0,))
        self.assertEqual((done.children[2].provenance.source, done.children[2].provenance.confidence), ("borrowed", 0.4))
        with self.assertRaises(EditError):
            OPERATIONS["fill_hidden"](root, (0,), donor=(2,))

    def test_bound_values_follow_and_loops_are_refused(self):
        root = facade()
        root.children[0].label, root.children[2].label = "left", "right"
        root = OPERATIONS["bind"](root, (2,), field="size.0", to="left.size.0")
        root.children[0].size[0] = 0.9
        root = edit(root, "offset", (1,), depth=0.1, library=LIB)
        self.assertEqual(root.children[2].size[0], 0.9)
        with self.assertRaises(EditError):
            OPERATIONS["bind"](root, (1,), field="depth", to="left.missing")
        with self.assertRaises(EditError):
            OPERATIONS["bind"](root, (1,), field="depth", to="nobody.depth")
        loop = facade()
        loop.children[0].label, loop.children[2].label = "a", "b"
        loop.children[0].bind["size.0"], loop.children[2].size[0] = "b.size.0", 0.7
        with self.assertRaises(EditError):  # each side keeps taking the other's value
            OPERATIONS["bind"](loop, (2,), field="size.0", to="a.size.0")

    def test_randomise_is_repeatable_and_bounded(self):
        library = Library()
        library.add({"types": {"generic_cell": {"level": "cell"}, "t": {"level": "cell", "params": {
            "w": {"mean": 1.0, "min": 0.8, "max": 1.2, "spread": 0.5}}}}})
        root = Node("generic_cell", "cell", children=[library.make("t") for _ in range(40)])
        one = OPERATIONS["randomise"](root, library=library, seed=3)
        self.assertEqual(dumps(one), dumps(OPERATIONS["randomise"](root, library=library, seed=3)))
        self.assertNotEqual(dumps(one), dumps(OPERATIONS["randomise"](root, library=library, seed=4)))
        values = {c.params["w"] for c in one.children}
        self.assertTrue(len(values) > 3 and min(values) >= 0.8 and max(values) <= 1.2)


class RulesTest(unittest.TestCase):
    def test_example_is_valid(self):
        self.assertEqual(validate(facade(), LIB), [])

    def test_graph_rejects_bad_neighbours(self):
        root = facade()
        root.children = [strip("strip.curtain_wall_strip", 6.0), strip("strip.rusticated_strip", 6.0)]
        self.assertIn("excludes", {i.rule for i in validate(root, LIB)})

    def test_era_gates(self):
        root = facade()
        root.children[1] = strip("strip.curtain_wall_strip", 3.6, "repeat")
        self.assertEqual(validate(root, LIB, Context("contemporary")), [])
        self.assertIn("gate", {i.rule for i in validate(root, LIB, Context("ottoman_old_bazaar"))})
        names = dict(LIB.options("balcony", Context("ottoman_old_bazaar")))
        self.assertIn("balcony.doksat", names)
        self.assertNotIn("balcony.glass_balcony", names)
        self.assertAlmostEqual(sum(names.values()), 1.0)

    def test_human_scale(self):
        cell = Node("generic_cell", "cell", size=[3, 3], children=[LIB.make("element.door_parts.leaf")])
        self.assertEqual(validate(cell, LIB), [])
        cell.children[0].size[1] = 3.6
        self.assertEqual([i.rule for i in validate(cell, LIB)], ["size"])

    def test_requires(self):
        mullion, frame = LIB.make("element.window_parts.mullion"), LIB.make("element.window_parts.frame")
        self.assertEqual([i.rule for i in validate(Node("generic_cell", "cell", children=[mullion]), LIB)], ["requires"])
        self.assertEqual(validate(Node("generic_cell", "cell", children=[mullion, frame]), LIB), [])

    def test_wrong_level(self):
        root = Node("generic_cell", "cell", children=[facade()])
        root.children[0].children[0].children.append(Node("generic_volume", "volume"))
        self.assertIn("parent", {i.rule for i in validate(root, LIB)})

    def test_every_type_builds_and_round_trips(self):
        for name in LIB.types:
            node = LIB.make(name)
            self.assertEqual(loads(dumps(node)), node, name)
            LIB.make(name, random.Random(1))

    def test_round_trip_of_a_full_tree(self):
        root = OPERATIONS["alternate"](facade(), (1,), kind="depth", values=[0, 1])
        root.children[0].provenance = Provenance("observed", ["c"], 0.5)
        self.assertEqual(loads(dumps(root)), root)


if __name__ == "__main__":
    unittest.main()
