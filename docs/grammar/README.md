# Skopje facade grammar

See [District layouts and parking](DISTRICT_LAYOUT.md) for placement controls, census inputs and the parking calculation.

A library of building parts that can be combined, stretched, mirrored, cut, recoloured and snapped to any outline, plus a
fitter that chooses and adapts them from street photos. The old reconstruction (v1) is unchanged; its output can be turned
into a grammar tree and back without loss.

## Try it

```powershell
.venv\Scripts\python.exe run.py
```

Open http://localhost:8000 and press **Building Library** in the top bar, or launch `start_library_rtx.bat`. The library groups 2,341 configurations into 171 entries. The [external image register](photo-findings.md) distinguishes visible details, experimental approximations and open gaps.

### Explorer workflow

1. Select **Building families**. The catalogue retains 17 learned types, 79 city recipes and 20 programme studies. Under **Building briefs**, 40 briefs each offer five plan treatments. Under **Residential plans**, 15 plans each offer 15 bay rhythms and nine building sections. Select Beacon once, then choose Oriel and Crest or Buttress and Vault in Adjustments. The first setting on each axis supplies the initial configuration. Changes within a family preserve the current dimensions. **Usual size** applies the selected configuration's nominal dimensions. Existing links and saved configurations retain their original recipe IDs.
2. Select wings, recesses, splayed bays, sub-blocks or mixed changes. **Apply structural variation** rolls a separate deterministic revision. Adjust count, bay width, projection, annex height and preferred starting edge. **Original plan** clears it. Intersecting proposals can be shortened or rejected. Wings, cuts and mixed changes rebuild the outer envelope as a single core plus any annexes. That can replace original multi-volume setbacks. Pure sub-block mode retains the base recipe.
3. Choose a roof or crown. The 34 profile bases have three additional finish and pitch variants each, plus 25 separate roof assemblies. Try the Novo Lisiče wrap with blue metal or the MRTV lantern with graphite. The reference links open MARH. Profile height is a multiplier. Crown metal applies to the assemblies. Some inherited roof surfaces use discretized sections, including clips around recesses.
4. Open **Neighbourhood generator**. The 16 layouts combine with 10 plot spacing and height schemes. Generate starts with a shared plaza when no pattern is selected. Simplified geometry omits façade detail, resident edits and individual surroundings. Full uses the same plots and builds all details. Set the secondary type and increase its share. It reuses the anchor lot geometry and floor count. Each additional group repeats the layout. Roads currently surround the site. Paths, curbs, markings, street furniture and trees are illustrative local geometry. No map data is modified.
5. Under **Photo studies**, choose one of 20 source-linked overlays. Select a wall index or use −1 for the longest wall on each volume. Some overlays deliberately add solid material above existing openings. Visually check intersections. These approximations do not cut physical openings or generate game collision.
6. Wall roles, construction section, hardware, resident coordination, alteration treatment, surroundings density and site finish are independent. Hardware spans four cumulative levels with 24 small part definitions across windows, doors and projections. Select the four joinery finishes separately. Treatments vary the 146 underlying rules. They do not represent 584 unrelated behaviours. Full detail on many high-rises can be expensive.
7. Save and restore one design in browser storage, or download the preview as JSON with input parameters, prisms and site geometry. This is an interchange file, not a packaged game scene. Lighting settings affect the viewer.

### Catalogue accounting

| Inventory | Base | Expanded |
|---|---:|---:|
| Building choices | 96 | 296 |
| Cell shapes including helpers | 105 | 420 |
| Strip designs | 49 | 196 |
| Row designs | 49 | 196 |
| Roof profiles | 34 | 136 |
| Surroundings | 56 | 224 |
| Resident rules | 146 | 146 × 4 treatments |
| Structural operations in the original grammar | 30 | 30 |

The dimensional variants inherit a parent. The catalogue should not be read as a count of empirically verified distinct types. Construction section changes depth, gauge and child designs. The 25 crowns and 20 studies are separate geometry passes over the preview prisms.

The external image index was assembled from the MARH Skopje tag, Panoramax and a supplementary Commons sample. The tools in `tools/skopje_atlas_sample.py` and `tools/skopje_reference_sample.py` are research utilities, independent of the app. Preserve the [indexed snapshot](photo-index.csv) for row references. Live services and ordering may change.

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

**Tree.** Neighbourhood → building → volume → face → row → strip → cell → element → detail. Roof and surroundings are additional branches. Every node has a size, limits, a rule for each direction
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

The original inventory is data in `backend/grammar/data`. The expanded generator uses `atlas.py` for the extra design briefs and profiles, `massing.py` for structural edits and plot patterns, `skyline.py` for roof assemblies, `public_space.py` for site geometry, `craft.py` for joinery, `observations.py` for image studies and `studio.py` for generation.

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

See `PROGRESS.md` for the historical baseline. The new clean fitter shortlists up to 32 housing candidates by dimensions and storeys, uses the best-covered elevation as a tentative front and compares cleaned walls with the original reading. Unseen returns can use a selected family's design. The revised explanation score includes all volume faces and borrowed cells. It measures design attribution, not camera visibility. The preview separately estimates exposed area from intersections. No new blind accuracy benchmark or player test is claimed.
