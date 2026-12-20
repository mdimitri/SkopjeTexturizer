# ASNOM 26, 28, 44 and 46

Run `.venv/Scripts/python -m tools.family_cycle 27 1` from the checkout, then repeat for stages 2, 3, 4 and 5. The local sheets are in `overfittedExports/renders/jane_sandanski/family27_<number>_<stage>.jpg`. Camera numbers use the zero-based per-building inventory index. The locally aligned tile is the overhead reference. A camera association only says that a frame is pointed towards the address. It does not imply that every visible wall belongs to that address.

| Address | OSM | Envelope in m | Levels | Bearing | Survey rows | Comparison rows |
|---|---|---|---|---|---|---|
|26|38084127|18.74 x 18.83|8|217.4|13|05, 00, 03|
|28|38084128|19.28 x 20.56|8|219.65|10|00, 01, 03|
|44|79989357|65.07 x 18.16|8|37.5|19|03, 14, 17|
|46|79989375|63.04 x 25.32|5|308.26|23|01, 06, 00|

## Evidence checks

* I inspected all assigned contact sheets, nearby candidate viewpoints and the rotated overheads. The row counts include repeat panoramas. I used the OSM level hints where trees or street obstructions prevent counting storeys.
* 26 camera 05 shows a small patch of white-framed red masonry behind the trees, a white shutter, mechanical unit and balcony. The same wall is visible on the right of 28 camera 00. The two photographs show the same tree and parked vehicles with a change of heading.
* 28 has no unambiguous clear principal facade among the inspected frames. In camera 00 the visible wall belongs to 26. The other angles are largely behind trees. The fit for 28 uses the nearby 26 as an architectural hypothesis with the separate 28 roof and geometry. No individual window, entrance or wall colour on 28 should be treated as independently confirmed.
* 44 has unusually useful views around its end. Camera 14 shows red brick panels, bright concrete grid lines, a narrow projecting stack of service balconies and small high openings to one side. Camera 03 looks along the building towards the raised pale stair core, but a vehicle hides the entrance. The separate block beyond to the right is not part of this facade.
* 46 camera 01 shows the five-storey corner with exposed concrete bands, brick and long open balcony fronts. A hedge hides much of the lower wall. The white wall at 06 looks substantially lighter than the masonry at the end. Greenery conceals much of the middle, so the exact changeover is uncertain.

## Baseline and first revision

* 26. The baseline was a solid square with almost uniform red walls. Camera 05 showed a pale zone and the overhead showed separate longitudinal fields. Stage 2 split the tower into offset residential wings and a stair strip. The window-to-balcony depth is clearer but the roof has no actual pitch. The visible side in 00 is still short on windows.
* 28. The baseline repeated the rectangular footprint from the inventory. I used the same assembly principle as at 26 with the 28 depth and dimensions. In plan the flat cap does not reflect the large red repair visible near the upper left in the aligned tile.
* 44. The initial rectangle blocked the gap between the short western block and the longer slab. I split the end block, left the cross path unroofed and added the narrow service stack and paired stair. The separation now shows in plan. Camera 14 still lacks the roof ridge step and enclosed service bays. This assignment follows the satellite and inventory centre. The next registered 42 lies about 61 m to the west.
* 46. The baseline had neither the stepped plan nor the lighter window infill. I set the two end blocks forward of two wider centre bays and placed shallow terraces beside the cream stair strips. The front notch shows in plan. Camera 01 suggests a wider deck, and the repaired tiled roof is still absent.

## Stage 3

* 26. The white roof was missing the long parallel spanning directions in the tile. I added two paired folds with a separate central cap and a red patch on the back of the right-hand section. In plan the offset and colour split appear, but the outer edges still look much straighter than in the tile.
* 28. I moved the warmer repair to the back half of the left-hand section, leaving the right-hand roof grey. The rotated tile and the rendered roof now share the dominant patch location. The red field looks rectangular and the edge canopies are missing.
* 44. Views 12 and 14 show an asymmetric ridge line, while 03 shows a high stair head. I made a split ridge with a step at the centre, projected the eaves and added capped lift volumes. The roof and end geometry now stand above the parapets. Camera 14 still shows seven identical open aprons where the real end mostly has enclosed additions.
* 46. I fitted red over the left and central spans, leaving grey replacement fields to the right, with separate ridges at the forward ends. The oblique confirms that each projection has its own cap. The street level still repeats the same compact balcony type used on the taller buildings.

## Stage 4

* 26. The white-framed wall in 00 and 05 needed more than a single small side opening. I fitted flanking pairs, roller shutters, sills, bracketed exterior units and a stepped double-door entry on the main face. The side view now has inhabited edges, but the openings sit in a flat plane without the corner projections seen overhead.
* 28. I transferred the paired opening logic from 26 with a distinct window and resident schedule. The side and rear are populated and the entry now opens from the stair. The roof edges are still very straight alongside the irregular outline in the tile. This is a plausibility check only.
* 44. I enclosed selected service decks to reflect the open break in the end stack of 14 and added partial infill elsewhere. The enclosed stack is now legible in 14. The last balcony projects past its cover, the stair cap lacks vents and the entrance is generic because of the vehicle in 03.
* 46. I increased the width and depth of the terraces and replaced the solid front guard with open railings and partial glazing. The front views now have continuous balcony runs. The long red corner return in 01 is too bare and the centre remains redder than the fragment in 06.

## Stage 5

* 26. I moved the side window strips onto separate projecting bays of unequal depth with shallow caps. I added a raised roof lantern, transoms, a pale return beside the brick strip and hardware to the entrance. The oblique view has a deeper profile and the side is no longer uniformly red. The leaf cover still prevents verification of the entrance position, the number of window divisions and individual closures.
* 28. I moved the service head to the opposite end of the spine relative to 26 and gave both ends projecting side bays. The plan retains the rear-left repair and the side view distinguishes shallow infill from enclosed decks. The repair boundary is more regular than the tile and the facade remains a contextual hypothesis.
* 44. I covered the last service landing, increased the width of the major end-wall pier, introduced ventilation above the landing stack and added door hardware. Camera 14 now shows the thin discontinuous service bay over the ground-level plinth. The colour is a material approximation without texture photography. The individual enclosures on the hidden western section and the exact outline of the cross path remain uncertain.
* 46. I carried the white structural grid around the exposed returns, lightened the infill of the group visible behind the trees in 06 and added entry paving, planting and selected balcony boxes. The street view now has an identifiable corner and pale middle section. The location of this colour transition and the contents of the balconies are inferred.

The final RTX review generated 19,644 triangles for 26, 20,028 for 28, 50,472 for 44 and 39,756 for 46.

## Adaptive and reproduction checks

Stage 5 is the default. I compared the complete geometry rows of stages 1 through 4 at each address with the individual builders used at those stages. All 16 matched.

The tower pair accepts widths of 14 to 54 m and the slabs 32 to 132 m. The common limits are 14 to 44 m depth, 4 to 24 integral levels and 0 to 4 changes. New width adds stair groups. The separate block at 44 uses a minimum of three groups and is omitted on compact variants. The outside returns at 46 stay at the ends. Deck projections have bounded depths, levels repeat behind the original roof and the resident schedule is deterministic.

I checked finite row extents and ran `tools.check_jane_attachments.isolated(rows, details=True)` on all four native stage 5 models at changes 2, then at changes 4 at (minimum width,14,4), (40,22,4), (maximum width,44,24), (41,19,10) and (28 for towers or 63 for slabs,41,12). Zero isolated fixtures were flagged across these 24 builds. This proximity test cannot prove structural support, certify every roof interface or resolve uncertain building ownership. The native models received the visual reviews. Only procedural checks were run on the extreme edits.
