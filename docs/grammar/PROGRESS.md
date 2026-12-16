# Facade grammar: progress

| Milestone | State |
|---|---|
| M1 core engine | done: 29 tests |
| M2 v1 typologies as presets | done: 17 types, 70 of 70 buildings round-trip |
| M3 generic nodes, photo fallback, unexplained patches | done |
| M4 fitter and hold-out | done: better than v1 on openings, not clearly on edges or colour |
| M5 satellite cues | done: tilt, sun, shadow heights, terraced volumes for 5 buildings |
| M6 modifications and surroundings | done: 146 and 56, all placeable |
| M7 city-wide presets | done: 79 recipes (18-96) |
| M8 explorer page | done: `python -m backend.grammar.explorer` |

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

## M3 notes
- `fitter.py` marks what no part explains as a patch with the photo's own colours. `run.py` fits all saved buildings and
  keeps those patches; `unexplained.py` groups them. First run: 243 patches, 208 groups, only 3 of them on three or more
  buildings. So the leftovers are mostly one-offs and photo noise, not a missing part that keeps coming back.

## M4 notes
- Hold-out: one photo per wall is hidden, the wall is fitted from the rest, and the result is compared with the hidden photo
  (127 photos, 53 buildings). v1 was fitted with all photos, the hidden ones included, so the comparison favours v1.

  | | edges | openings | colour |
  |---|---|---|---|
  | random layout (lower bound) | 0.154 | 0.311 | 0.413 |
  | v1 | 0.187 | 0.329 | 0.505 |
  | new, read from the photos only | 0.209 | 0.370 | 0.482 |
  | new, library without the building's own area | 0.210 | 0.366 | 0.490 |
  | another photo of the same wall (upper bound) | 0.259 | 0.390 | 0.527 |

- Difference from v1 with 95% range: openings +0.041 (+0.007 to +0.073); edges +0.022 (-0.005 to +0.049);
  colour -0.023 (-0.058 to +0.011). Only the openings result is certain.
- Worse than v1 on edges in Karposh, Vlae and Ivana (staro maalo).
- About 87% of the seen wall is read from the photo, 12% comes from library strips, 1% stays a patch. The library adds
  almost nothing to the score so far; its use is in filling unseen walls and in edits.
- Storeys counted with the OSM value hidden: exact on 14 of 32, within one on 27.

## M5 notes
- `data/50_satellite.json`: the image tilts 16.8 degrees at the west edge and about 3 degrees in the east, mostly north. Only
  about 11 buildings support the far west, so that end is uncertain.
- Shadow heights against OSM storeys x 3 m: median error -2.6 m, 80% within 6 m. Good enough to find terraces, not to
  replace storey counts.
- Terraces are only accepted for five or more slabs that climb to one peak. That holds for the 5 Vlae buildings only.

## M6 and M7 notes
- Rates, sizes and colours in `25_designs`, `60_modifications`, `70_surroundings` and `80_city_presets` are starting
  estimates, not counts from Skopje photos.
- Sampled modifications never touch a cell that a camera saw.
- There is no terrain model in the app, so surroundings stand on flat ground unless a height function is passed.

## Final designs (`tidy.py`, `finish.py`, `mosaic.py`)
- The raw photo reading scores well but looks patchy, so it is not what is delivered. `finish.py` picks per building:
  terraces where the satellite shadow shows them, v1's own design where v1 recognised the building, else a new design.
- "Recognised" is judged by counting clearly different paints per wall. The limits (4.3 per building, 6.5 per wall) were
  set by looking at these 70 buildings, so they are tuned to them and not tested on others.
- Result for the 70 saved buildings: 61 keep v1's design, 4 are redesigned, 5 are terraced. In a kept building, a wall that
  v1 only guessed becomes a copy of its best wall of similar length. That copy is a guess too.
- Review sheet of 22 buildings: 16 are v1's design unchanged, 2 have repaired walls, 2 are redesigned, 2 are terraced.
- Still weak: the new Aerodrom design has a dark green base that comes from the hedge in the photo; Kenef 38004418 has the
  wrong window rhythm and a dark side wall; Vlae terraces have the right steps but walls that do not match the photos.
- Choosing a library type from a photo is not reliable. On 41 buildings outside the sheet the 96 types score close together;
  a new city type came first on 13, and a baroque palace came first on 2 ordinary blocks.

## Hold-out test of the final designs (127 photos, 53 buildings)
| | edges | openings | colour |
|---|---|---|---|
| v1 | 0.187 | 0.329 | 0.505 |
| raw photo reading (not delivered) | 0.209 | 0.370 | 0.482 |
| tidied design for every building (not delivered) | 0.174 | 0.289 | 0.478 |
| final choice | 0.172 | 0.319 | 0.479 |

- The final choice scores below v1. Difference with 95% range (buildings resampled): edges -0.015 (-0.028 to -0.005),
  openings -0.010 (-0.022 to 0.000), colour -0.026 (-0.049 to -0.009).
- All of it comes from 19 photos on 8 buildings whose walls changed; the other 108 photos score exactly as v1.
- v1 was fitted with the held-back photos included, and its patchy walls are painted from them, so part of the gap may be
  that advantage. The test cannot tell how much. The new walls look cleaner; they are not shown to be more accurate.
- The 4 Vlae buildings in the test (12 photos) were scored as a single block, not with the terraces that are delivered.
  The terraces themselves have no hold-out score.
- The exposed-wall ratio from the original brief was never built.
