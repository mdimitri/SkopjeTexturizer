"""Helpers for measuring how the v2 fitter generalises to sessions it was not tuned on.

Pure functions, no pipeline imports: stratified random splits by session, summary statistics across
splits, and a source-level constant override mechanism (`literal_overrides`) that lets a tool scale
selected numeric literals inside named functions of the v2 modules without editing those files.
"""
from __future__ import annotations

import ast
import contextlib
import importlib
import inspect
import math
import random
import sys
import textwrap
from dataclasses import dataclass


def height_class(height_m: float, low: float = 12.0, high: float = 24.0) -> str:
    """Coarse building height class used to stratify splits."""
    return "low" if height_m < low else ("mid" if height_m < high else "high")


def stratified_session_splits(strata: dict[str, str], n_splits: int = 20, test_frac: float = 0.3, seed: int = 0):
    """Random train/test splits of session keys, stratified by `strata[key]`.

    Every stratum with at least two members contributes at least one test session so each split
    exercises every height class that can be split; sizes follow `test_frac` per stratum (rounded,
    never emptying a stratum's train side). Returns a list of (train, test) sorted key lists.
    """
    rng = random.Random(seed)
    groups: dict[str, list[str]] = {}
    for key in sorted(strata):
        groups.setdefault(strata[key], []).append(key)
    splits = []
    for _ in range(n_splits):
        train, test = [], []
        for label in sorted(groups):
            members = list(groups[label])
            rng.shuffle(members)
            n_test = int(round(test_frac * len(members)))
            if len(members) >= 2:
                n_test = min(max(1, n_test), len(members) - 1)
            else:
                n_test = 0
            test += members[:n_test]
            train += members[n_test:]
        splits.append((sorted(train), sorted(test)))
    return splits


def summarize(values) -> dict:
    """Mean, sample standard deviation, min, max and count of finite values."""
    vals = [float(v) for v in values if v is not None and math.isfinite(float(v))]
    if not vals:
        return dict(n=0, mean=float("nan"), std=float("nan"), min=float("nan"), max=float("nan"))
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / (len(vals) - 1) if len(vals) > 1 else 0.0
    return dict(n=len(vals), mean=mean, std=math.sqrt(var), min=min(vals), max=max(vals))


@dataclass(frozen=True)
class LiteralTarget:
    """Scale every float literal equal to `value` inside function `function` of module `module`."""
    module: str
    function: str
    value: float


class _Scaler(ast.NodeTransformer):
    def __init__(self, targets: dict[float, float]):
        self.targets, self.hits = targets, 0

    def visit_Constant(self, node):
        if isinstance(node.value, float) and not isinstance(node.value, bool):
            for value, factor in self.targets.items():
                if math.isclose(node.value, value, rel_tol=1e-9, abs_tol=1e-12):
                    self.hits += 1
                    return ast.copy_location(ast.Constant(node.value * factor), node)
        return node


def scale_function_literals(source: str, factors: dict[float, float]):
    """Return (new_source, hits) for a function's source with the given float literals scaled."""
    tree = ast.parse(textwrap.dedent(source))
    scaler = _Scaler(factors)
    tree = ast.fix_missing_locations(scaler.visit(tree))
    return ast.unparse(tree), scaler.hits


@contextlib.contextmanager
def literal_overrides(overrides: dict[LiteralTarget, float]):
    """Temporarily scale literals: {LiteralTarget: factor}. Restores the originals on exit.

    Only the named functions are re-executed inside their module namespace (never whole modules),
    so classes and module state stay identical. Raises KeyError if a target literal is not found,
    which catches stale targets after the logic files change.
    """
    saved: list[tuple[object, str, object]] = []
    by_func: dict[tuple[str, str], dict[float, float]] = {}
    for target, factor in overrides.items():
        by_func.setdefault((target.module, target.function), {})[target.value] = factor
    try:
        for (modname, fname), factors in by_func.items():
            module = importlib.import_module(modname)
            original = getattr(module, fname)
            src, hits = scale_function_literals(inspect.getsource(original), factors)
            if not hits:
                raise KeyError(f"no literal {sorted(factors)} in {modname}.{fname}")
            namespace = module.__dict__
            saved.append((module, fname, original))
            exec(compile(src, f"<override {modname}.{fname}>", "exec"), namespace)
            patched = getattr(module, fname)
            # modules that did `from x import f` keep a reference to the original: repoint them too
            for other in list(sys.modules.values()):
                if getattr(other, "__name__", "").startswith(modname.split(".")[0]) and \
                        getattr(other, fname, None) is original:
                    setattr(other, fname, patched)
                    saved.append((other, fname, original))
        yield
    finally:
        for module, fname, original in reversed(saved):
            setattr(module, fname, original)
