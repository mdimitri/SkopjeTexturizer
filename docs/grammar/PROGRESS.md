# Facade grammar: progress

| Milestone | State |
|---|---|
| M1 core engine | done: 29 tests |
| M2 v1 typologies as presets | next |
| M3 generic nodes, photo fallback, unexplained patches | |
| M4 fitter and hold-out | |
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
