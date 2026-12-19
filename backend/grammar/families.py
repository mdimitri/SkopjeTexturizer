"""Compact design hierarchy. Legacy IDs identify configurations, never extra families."""
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from itertools import product

from .atlas import BRIEFS, READINGS, extensions
from .ensembles import PLANS, BAYS, SECTIONS, ensembles
from .programmes import programmes


AXES = {
    "reading": tuple(READINGS),
    "bay": tuple(BAYS),
    "section": tuple(SECTIONS),
}


@dataclass(frozen=True)
class Family:
    key: str
    axes: tuple[str, ...]

    @property
    def title(self):
        return self.key.replace("_", " ").title()

    @property
    def group(self):
        return "Residential plans" if "bay" in self.axes else "Building briefs"

    def variants(self):
        for choices in product(*(AXES[a] for a in self.axes)):
            yield "_".join((self.key, *choices))

    @property
    def default(self):
        return next(self.variants())


FAMILIES = {f.key: f for f in [
    *(Family(line.split()[0], ("reading",)) for line in BRIEFS.strip().splitlines()),
    *(Family(plan, ("bay", "section")) for plan in PLANS),
]}


def parse_variant(name):
    """Match declared suffixes intact, including names with several underscores."""
    if not isinstance(name, str):
        return None
    for axis in ("reading", "section"):
        for value in AXES[axis]:
            suffix = "_" + value
            if not name.endswith(suffix):
                continue
            prefix = name[:-len(suffix)]
            if axis == "reading":
                if prefix in FAMILIES and axis in FAMILIES[prefix].axes:
                    return prefix, value
            else:
                for bay in BAYS:
                    if prefix.endswith("_" + bay):
                        plan = prefix[:-len(bay)-1]
                        if plan in PLANS:
                            return plan, bay, value
    return None


def family_of(name):
    if name in FAMILIES:
        return FAMILIES[name]
    parts = parse_variant(name)
    return FAMILIES[parts[0]] if parts else None


def family_id(name):
    family = family_of(name)
    return family.key if family else name


def default_id(name):
    return FAMILIES[name].default if name in FAMILIES else name


class RecipeCatalogue(Mapping):
    """Retain exhaustive iteration for legacy validation. Generate only requested specs."""
    def __init__(self, base):
        self.base = base
        self.programmes = programmes(base)
        self.variant = lru_cache(maxsize=128)(self._make)

    def __iter__(self):
        yield from self.base
        for family in FAMILIES.values():
            if "reading" in family.axes:
                yield from family.variants()
        yield from self.programmes
        for family in FAMILIES.values():
            if "bay" in family.axes:
                yield from family.variants()

    def __len__(self):
        return len(self.base) + len(self.programmes) + len(READINGS)*sum(
            "reading" in f.axes for f in FAMILIES.values()
        ) + len(PLANS)*len(BAYS)*len(SECTIONS)

    def __getitem__(self, name):
        if name in self.base:
            return self.base[name]
        if name in self.programmes:
            return self.programmes[name]
        return self.variant(name)

    def __contains__(self, name):
        return name in self.base or name in self.programmes or bool(parse_variant(name))

    def _make(self, name):
        parts = parse_variant(name)
        if not parts:
            raise KeyError(name)
        generate = extensions if len(parts)==2 else ensembles
        return generate(self.base, parts)[name]


def representatives():
    """One generator ID per family, excluding the separately learned v1 presets."""
    from .compose import recipes
    catalogue = recipes()
    yield from catalogue.base
    yield from (f.default for f in FAMILIES.values() if "reading" in f.axes)
    yield from catalogue.programmes
    yield from (f.default for f in FAMILIES.values() if "bay" in f.axes)


def scale_range(name, spec):
    """Include the full floor range of the plan before selecting bay/section settings."""
    plan = PLANS.get(family_id(name))
    if plan:
        _, width, depth, levels, _ = plan
        # See the five bay offsets and four section offsets in ensembles().
        return (max(3, levels-2)-1, levels+6), (width,depth)
    return spec["levels"], spec["size"]


def refine_candidates(designs, scores, evaluate, limit=3):
    """Try one axis at a time for shortlisted families. Keep one result per family.

    evaluate(id) returns (score, faces) or None for an incompatible layout.
    Holding the other axis fixed avoids a Cartesian search.
    """
    for initial in sorted(scores, key=scores.get, reverse=True)[:limit]:
        selection = parse_variant(initial)
        if not selection:
            continue
        best = initial
        chosen = list(selection)
        for index, axis in enumerate(FAMILIES[selection[0]].axes, 1):
            anchor = chosen.copy()
            for value in AXES[axis]:
                if value == anchor[index]:
                    continue
                trial = anchor.copy()
                trial[index] = value
                key = "_".join(trial)
                result = evaluate(key)
                if result and result[0] > scores[best]:
                    del scores[best], designs[best]
                    scores[key], designs[key] = result
                    best, chosen = key, trial
