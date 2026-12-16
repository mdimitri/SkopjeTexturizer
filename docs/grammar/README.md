# Skopje facade grammar

A library of building parts that can be combined, stretched, mirrored, cut, recoloured and snapped to any outline, plus a
fitter that chooses and adapts them from street photos. The old reconstruction (v1) is unchanged; its output can be turned
into a grammar tree and back without loss.

## Try it

```powershell
.venv\Scripts\python.exe -m backend.grammar.explorer
```

Open http://127.0.0.1:8011/static/grammar/explorer.html. It shows all 96 building types in 3D with sliders for storeys, width,
depth, residents' changes and surroundings, the part tree, how parts combine, and the choices per period.

| Command (`.venv\Scripts\python.exe -m …`) | Result |
|---|---|
| `backend.grammar.run [area …]` | final design of every saved building, in `cache/grammar/fit` |
| `backend.grammar.run --reading` | close photo reading, in `cache/grammar/reading` |
| `backend.grammar.holdout` | test on photos the fitter did not see |
| `backend.grammar.unexplained` | groups wall patches that no part explains; needs `--reading` first |
| `backend.grammar.recognise` | which type looks most like each building outside the review set |
| `backend.grammar.mosaic` | sheet of the 22 review buildings |
| `backend.grammar.satellite` | tilt, sun and shadow measurements |

## How it works

**Tree.** Building → volume → face → row → strip → cell → element. Every node has a size, limits, a rule for each direction
(fixed, scale or repeat), colours by name, and a note of where it came from (`observed`, `inferred`, `borrowed`, `generated`).
Anything without a name of its own is a `generic_*` node with any shape, so an unknown situation never stops a build.

**Layout.** On a wider wall repeating parts repeat first, then stretch within their limits. On a narrower one optional parts go
first. `operations.py` has the 30 edits, each usable on any part of a tree.

**Final design.** `finish.py` picks one of three sources per building:
1. terraced blocks, where the satellite shadow shows slabs of different height;
2. v1's design, where v1 recognised the building; walls that it only guessed become a copy of its best wall;
3. a library type or the tidied photo reading, where v1 only produced patchy panels (more than 4.3 different paints per wall).

**Changes and surroundings.** `modify(...)` adds what residents do to buildings, per flat, with an intensity from 0 to 4. Cells seen
in a photo are left alone unless asked. `surround(...)` adds fences, steps, parking and so on outside the walls.

## Add to the library

Everything in the inventory is data in `backend/grammar/data`; no Python is needed.

| File | Holds |
|---|---|
| `00_generic`, `10_inventory`, `20_details` | part names, levels, sizes, limits, periods |
| `25_designs` | the shape of bays, strips, rows and roofs |
| `30_relations`, `35_more_relations` | what goes next to, replaces, needs or excludes what; choice weights |
| `40_v1_presets` | 17 types learned from v1's buildings |
| `50_satellite` | measured image tilt and sun |
| `60_modifications`, `70_surroundings` | residents' changes, things around buildings |
| `80_city_presets` | 79 city-wide building types |

A wall is written as a pattern, for example `corner_pier (window_wing recessed_terrace_loggia_strip)* corner_pier`.
`( )*` repeats, `:slot` picks a wall colour, `=3.2` fixes a width, `a/b` alternates floors, `~` mirrors. A building type can start from
another with `like` and change only what differs.

## Limits

See `PROGRESS.md` for numbers and known gaps.
