import copy
import unittest

from backend.grammar.novo import MEMBERS, build, recipe
from backend.grammar.novo.segments import conflicts, dimensions, order, validate
from backend.grammar.massing import stand


class SurveySectionsTest(unittest.TestCase):
    def test_section_count_carries_the_two_penthouse_rows(self):
        key="nl_attic"
        rule=recipe(key)["layout"]["segments"]
        self.assertEqual(MEMBERS[key]["address"],"Bato 65")
        for width,expected in [(25,1),(48,2),(73,3),(98,4),(122,5),(140,6)]:
            indices=order(rule,width)
            with self.subTest(width=width):
                boxes=build(key,7,indices)
                self.assertEqual(sum(r[7]=="setback" for r in boxes),expected*2)
                self.assertEqual(sum(r[7]=="stair bridge" for r in boxes),expected)
                self.assertEqual(sum(r[7]=="deck" for r in boxes)%expected,0)

    def test_no_repetition_at_source_dimensions(self):
        for key,s in MEMBERS.items():
            rule=recipe(key)["layout"]["segments"]
            self.assertEqual(order(rule,s["size"][0]),(),key)
            self.assertEqual(dimensions(rule,*s["size"]),tuple(s["size"]),key)

    def test_clearance_is_between_facing_exterior_walls(self):
        def rect(x):
            return stand([(x,0),(x+8,0),(x+8,7),(x,7)],12,4,"test")
        self.assertFalse(conflicts(rect(0),[],8))
        self.assertFalse(conflicts(rect(0),[rect(17)],8))
        self.assertEqual(list(conflicts(rect(0),[rect(9)],8).values()),[1])
        notch=stand([(0,0),(17,0),(17,15),(9,15),(9,6),(8,6),(8,15),(0,15)],12,4,"court")
        self.assertEqual(sorted(conflicts(notch,[],8).values()),[1,1])

    def test_reject_incomplete_recipe(self):
        model=copy.deepcopy(recipe("nl_attic"))
        model["layout"]["segments"]["repeat"]=[]
        with self.assertRaises(ValueError):
            validate(model)
