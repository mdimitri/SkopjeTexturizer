# Jane Sandanski · family 04 · ASNOM 24 and 60

[Survey register](register.md) · [Procedural source](frame_blocks.py) · [Review runner](../../../tools/review_frame_blocks.py)

## Selection and evidence

Start with the elongated stepped block at ASNOM 24, the highest remaining target by sector and frame count. The OSM way is 136167846. ASNOM 60, way 38003253, has the same white concrete bands, brick fields and offset end geometry. This is a working architectural grouping. No claim is made about their architect or date. The nearby square footprints at 26 and 28 and Jane Sandanski 83 have different plans or insufficient direct evidence for sharing this recipe. They remain pending.

Each has 21 target rows. Inspect the local photos separately. Nine nearby candidates for 24 and sixteen for 60 were also screened by camera direction and proximity. Overlapping frames include other buildings and repeated views. The family assignments depend on visible architecture and mapped geometry. No masks or pixels were fused.

- **ASNOM 24**. Camera 18 and 20 show two window columns in a raised end bay, dark lower infill, a glazed panel at the left, a closed panel at right and blank brick flanks with white bands. The left perspective on the same projecting bay is corroborated by 1236_osm_38003248.jpg from survey 20261218_152913_324959. Camera 17 shows the offset and part of the long wall. The close camera hypothesis shifts the camera outward 4.5 m and reduces pitch three degrees. The opposite gable is inferred. Seven upper window rows above grade inform the end section. The location of the taller nine-level section is an estimate. Hidden balconies and the exact roof runs are uncertain.
- **ASNOM 60**. Cameras 00, 02 and 13 and nearby 1018_osm_38003250.jpg from the same survey show projecting stair landings, interruptions in the brick, filled loggias, railings and condensers. The camera hypothesis moves selected near-side positions by 3.9 m along the block axis. The side entrance and location of the second stair stack are approximate. Vegetation conceals most of the ground floor. The opposite facade is a contextual proposal.

## Iterations

Pass 00 uses one envelope to check orientation. Pass 01 separates six volumes at 24 and five at 60 and adds floor beams, pier spacing, window groups, ground glazing and stacked balcony slabs. It left flat ends, too many identical bays and unbroken roof planes.

Pass 02 adds pitched roof meshes with varying roof finish, end gables, raised stair volumes, hoods and projecting caps, balcony closures, balusters, shutters, equipment and entry platforms. Open stacks retain low railings. The camera registration, grouping of stair cores and visible brick were adjusted on reinspection. The roof silhouettes and local flue counts remain simplified. The two end bays use related geometry even where only one end is supported. The generated balcony and blind states do not inventory actual individual apartments.

The repeated entrance spacing on 60 and missing small roof changes on 24 deserve review. The street render isolates the building without foreground trees. Satellite crops supply separate shape and finish evidence. The plan sheet rotates the tile to the model axes. The oblique sheet keeps the tile north-up. These are comparison views rather than a surveyed overlay.

## Reproduction and tests

Run `python -m tools.review_frame_blocks 0 1 2` from the repository root with the local survey and satellite tiles available. The renderer used Chrome WebGL on the RTX 4070 Laptop GPU. Reuse unchanged stamps for per-view resume. Find frames_street2.jpg, frames_second2.jpg, frames_orbit2.jpg, frames_plan2.jpg, frames_roof2.jpg and frames_sequence2.jpg under overfittedExports/renders/jane_sandanski.

Run `python -m unittest tests.grammar.test_frame_blocks tests.grammar.test_ochre_review tests.grammar.test_jane_towers`. All passed. The separate multithreaded variant checks exercised width 45/135, depth 19/42, levels 5/19 and alterations 0/4. All 32 combinations passed geometry generation and light validation. Native previews have 70,356 triangles and 573 glazing IDs at 24 and 59,148 triangles and 483 IDs at 60. These checks do not certify every edit or hidden face. Both are review candidates only.
