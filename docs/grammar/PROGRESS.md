# Facade grammar: progress

| Milestone | State |
|---|---|
| M1 core engine | done: 29 tests |
| M2 v1 typologies as presets | done: 17 types, 70 of 70 buildings round-trip |
| M3 generic nodes, photo fallback, unexplained patches | in progress |
| M4 fitter and hold-out | in progress |
| M5 satellite cues | |
| M6 modifications and surroundings | listed as data only |
| M7 city-wide presets | listed by name only |
| M8 explorer page | |

## M1 notes
- `data/10_inventory.json` is generated from `skopje_grammar_inventory.md` by `python -m backend.grammar.import_inventory`.
  Every list matches the number in its heading except balcony enclosures (37 stated, 36 present), so
  modifications total 146, not 147.
- `data/20_details.json` (sizes, limits, era gates) and `data/30_relations.json` (edges, choice weights) are
  hand-written starting values, not measurements from Skopje photos.
- Most of the 438 part types have a name, level and section but no specific size limits yet.

## M2 notes
- `v1_run.py` reruns v1 unchanged on the 11 saved areas (70 buildings) and records which fitter fired.
  Some element counts differ from the saved sessions; the rerun is the baseline.
- `equivalence.py --all`: v1 output -> tree -> v1 output gives back every part of all 70 buildings (largest
  difference 0.01 cm, no colour change). This shows the tree loses nothing. It does not show that presets generalise.
- `transfer.py` tests that: a preset learned without a building, laid out on that building, against v1's result.
  Window overlap is 18-56% for most towers and under 13% for the wing blocks, estate rows and Bato towers.
  Those presets are starting points for the fitter, not finished answers.
- Two v1 types (`diagonal_brick_corner_twin`, `compact_paired_bays_ribbed_cross_face`) never fire on the saved
  areas, so their presets come from v1's painter on a blank 22 m square.
