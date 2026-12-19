# Family 09 | ASNOM 74 and 64

Both blocks are in the Jane Sandanski survey. At review stage 02 neither is a production asset. Survey inventory and local tiles are inputs to python -m tools.review_core_blocks 0 1 2. Sheets use the core_blocks_ prefix in overfittedExports/renders/jane_sandanski. Camera rows are rendered independently on the RTX GPU.

74 (osm_45421428) has 21 target rows from 13 positions. Start with cameras 0, 2 and 13 facing the parking side. A clear view of two red-brown cores, overhanging heads, narrow loggias with small pitched caps and glazed ground floor informed the interpretation of both wings. Local camera depth increases 3.8 m for the parking side, with a 2 m lateral shift near center. The footprint step follows the roof tile since OSM supplies a rectangle. Front is local +Z.

64 (osm_45421432) has 16 target rows from 10 positions. The parking-side rows 0, 3, 8, 12 and 14 show 74 in front. Use 2 and 4 for the tree-screened core side and 5 for the exposed end. Local -Z faces the street. A 1.52 m lateral camera adjustment applies on that side. The two reddish and two pale roof caps and the opposite displacement of the wings follow the satellite tile. The end gable has small service apertures. Trees obscure most of the frontage, so the balcony rhythm and ground glazing lean heavily on 74.

00 tests a single prism. 01 separates the staggered wings with two pitched spans and introduces four projecting shafts. Review showed overly tall heads, open blank gables, uniform balcony panels, missing cross gables and missing ground-floor subdivision. 02 varies the heads and their caps, adds side glazing, service grilles and roof penetrations, uses cross gables at the stacks, separates open and glazed cells and adds unbranded entry pairs and window bays. The placement of individual closures, doors, roof vents and rear details is inferred. Ground-floor repetition and simplified roof intersections remain visible. Exact pitches are unmeasured.

02 has 26724 triangles and 430 glazing channels for 74, 27048 and 418 for 64. Each passed all 16 GLB and lighting trials with width 42/124, depth 18/30, levels 4/14 and changes 0/4 on four workers using tools.package_capitol.variant. Review native views separately from variant checks. Run python -m unittest tests.grammar.test_core_blocks tests.grammar.test_split_blocks tests.grammar.test_mint_towers.

## Supervised pass 03

The four stair towers per block now have separate shafts, landing windows, service louvres, overhanging heads, soffits and capped parapets. Shaft projections and lengths of the head returns vary. The two main roof slopes per wing are divided at the towers and at the two valley lines of each cross gable. The valley endpoints come from the intersection with the adjacent slope. Folded flashing, dormer ridge pieces, end rakes, eaves and narrow vents are separate geometry. This is a visual exterior reconstruction. Neither a watertight shell nor measured drainage slopes have been established.

- 74. Inspect frames 0, 2 and 13. The upper balcony lies between projecting walls. Camera 2 shows the light shade and dark dormer front, mixed closures, brown aprons, white mullions, raised plinth and glazed entrance. The model varies these elements with landing level, wing and resident setting. The taller ground-floor panes have transoms. Recessed paired doors alternate locations within each commercial run. Exact tenants and shop divisions remain unknown. No lettering or advertising was added.
- 64. Inspect frames 2 and 4 for the large overhanging heads and frame 5 for the small gable vents and pitch. The model maintains brick-red cap surfaces on the western pair and light caps on the other two. Its ground glazing starts higher and the doors are offset differently. Tree cover limits direct evidence of the ground floor and balcony infill. These arrangements use 74 for context.

Inspection found that projecting new window fields extended past the old roof edge. The revised overhang is 1.49 m. Gable rise is estimated at 2.71 m on 74 and 3.36 m on 64. The assembly and lighting trials check generation and addressing. Only native dimensions received visual review.

Reproduce with python -m tools.review_core_blocks 0 1 2 3. Run only 3 if passes 00 to 02 are present locally. The progress3 sheet compares the previous and current elevations. See tops3 and junctions3 for roof geometry, close3 and doors3 for balcony and shop details. Production export awaits approval.

Final pass 03 checks. 74 has 33292 triangles and 545 lighting channels. 64 has 33124 triangles and 510 channels. Nine tests passed across core_blocks, split_blocks and mint_towers. All 32 combinations above generated with valid light channels. Both prior pass 02 review binaries reproduced byte for byte.

Approved and exported with python -m tools.package_capitol 74 64. Both payloads match pass 03, and the Jane Sandanski viewer lists 21 sites.
