import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from backend.facade_generalization_v2 import (LiteralTarget, height_class, literal_overrides,
                                              scale_function_literals, stratified_session_splits, summarize)


class SplitTests(unittest.TestCase):
    def setUp(self):
        self.strata = {f"s{i}": ("low" if i < 4 else "mid" if i < 8 else "high") for i in range(11)}

    def test_partition_and_determinism(self):
        a = stratified_session_splits(self.strata, 10, 0.3, seed=3)
        b = stratified_session_splits(self.strata, 10, 0.3, seed=3)
        self.assertEqual(a, b)
        for train, test in a:
            self.assertFalse(set(train) & set(test))
            self.assertEqual(set(train) | set(test), set(self.strata))

    def test_every_stratum_in_test_and_train(self):
        for train, test in stratified_session_splits(self.strata, 15, 0.3, seed=1):
            for label in ("low", "mid", "high"):
                self.assertTrue(any(self.strata[k] == label for k in test))
                self.assertTrue(any(self.strata[k] == label for k in train))

    def test_singleton_stratum_stays_in_train(self):
        splits = stratified_session_splits({"a": "x", "b": "y", "c": "y"}, 5, 0.5, seed=0)
        for train, test in splits:
            self.assertIn("a", train)
            self.assertEqual(len(test), 1)

    def test_height_class(self):
        self.assertEqual([height_class(h) for h in (5, 15, 40)], ["low", "mid", "high"])


class SummaryTests(unittest.TestCase):
    def test_summary_ignores_nan(self):
        s = summarize([1.0, 3.0, float("nan")])
        self.assertEqual(s["n"], 2)
        self.assertAlmostEqual(s["mean"], 2.0)
        self.assertAlmostEqual(s["std"], 2 ** 0.5)

    def test_empty(self):
        self.assertEqual(summarize([])["n"], 0)


class LiteralOverrideTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        Path(tmp.name, "fake_v2_mod.py").write_text(
            "def f(x):\n    return x * 3.1 + 0.5\n\n\ndef g(x):\n    return f(x) + 3.1\n")
        sys.path.insert(0, tmp.name)
        self.addCleanup(sys.path.remove, tmp.name)
        self.addCleanup(sys.modules.pop, "fake_v2_mod", None)
        self.mod = importlib.import_module("fake_v2_mod")

    def test_scale_source(self):
        src, hits = scale_function_literals("def f(x):\n    return x * 3.1 + 0.5\n", {3.1: 2.0})
        self.assertEqual(hits, 1)
        ns = {}
        exec(src, ns)
        self.assertAlmostEqual(ns["f"](1.0), 6.7)

    def test_override_applies_and_restores(self):
        original = self.mod.f
        with literal_overrides({LiteralTarget("fake_v2_mod", "f", 3.1): 2.0}):
            self.assertAlmostEqual(self.mod.f(1.0), 6.7)
            self.assertAlmostEqual(self.mod.g(1.0), 6.7 + 3.1)  # only f is scaled, g reaches it via globals
        self.assertIs(self.mod.f, original)
        self.assertAlmostEqual(self.mod.f(1.0), 3.6)

    def test_missing_literal_raises_and_restores(self):
        original = self.mod.f
        with self.assertRaises(KeyError):
            with literal_overrides({LiteralTarget("fake_v2_mod", "f", 9.9): 1.2}):
                pass
        self.assertIs(self.mod.f, original)


if __name__ == "__main__":
    unittest.main()
