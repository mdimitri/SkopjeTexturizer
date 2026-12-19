# Jane Sandanski 15, 17 and 19 | Family 08 | review

All three OSM rectangles carry eight levels. They share projecting parking-side gables and two parallel rows of roofs. Trees hide most of the frontage at 25, which has more target frames but a different length and axis. Keep it pending. The local positive Z direction faces the parking lane.

## Individual evidence and review

- 15, osm_38003194. 32 rows at 8 positions. Frames 3 and 5 show the blank green gable on the right, windows around the return and a setback to its left. The two green front roof panels follow the dark green patch. The left end and entrance are poorly observed.
- 17, osm_38003195. 24 rows at 8 positions. Frame 0 shows the off-white window stack, joints and roller blinds. Frame 1 also contains 19 at right. Frame 10 shows part of the upper balcony stack. The dark rear roof is split into two bays. Their precise pitch and junction are uncertain.
- 19, osm_38003197. 21 rows at 7 positions. Frame 4 shows the darker left projection, its single windows and AC equipment. Frame 3 shows a pale right gable. East roof sections are red with one gray front panel. The rear subdivisions remain more regular than the tile.

## Iterations

00 uses a single prism. 01 separates two wings and parallel bars. Street comparison showed the end walls too broad and missing vertical window stacks. Roof inspection showed an excessively long slot and missing changes of material and direction.

02 models four sections per bar at native width, two outer wings divided into front and rear sections, narrower transverse gables, service links closing both ends of a 2.18 m slot, pitched roof triangles, gutters, ridge trims and vents. No openings face into the slot. Separate slabs, rails, glazing, shutters, condensers and sheltered entries replace the repeated plain bays. Reinspection shortened the slot, varied the setbacks and widened the elevation camera. Review-only lateral pose corrections in camera() reach 5.1 m. The two entrances per block, precise roof heights, slot depth, hidden apartments and individual balcony closures are hypotheses. Tree cover precludes a complete visual match.

## Reproduction and limits

Run python -m tools.review_split_blocks 0 1 2 with local captures and tiles. All 77 rows render separately in passes 01 and 02. Pass 00 uses selected views. Files in overfittedExports/renders/jane_sandanski have the split_blocks_ prefix. Sequence shows all three stages. Street and second show camera comparisons. Plan and roof show satellite comparisons. Orbit includes inferred rear elevations.

RTX 4070 Laptop WebGL review. Pass 02 has 24660, 25020 and 24756 triangles respectively with 316, 317 and 318 lighting channels. Four workers ran tools.package_capitol.variant for each recipe with width 34/80, depth 19/34, levels 5/18 and changes 0/4. All 48 generated and passed lighting checks. Only native sizes were visually reviewed. Run python -m unittest tests.grammar.test_split_blocks tests.grammar.test_mint_towers tests.grammar.test_frame_blocks tests.grammar.test_boulevard tests.grammar.test_gallery_blocks. No production packages until approval.

## Supervised pass 03

The previous central facade repeated the same two stacks across all three blocks. Pass 03 defines different four-part frontage widths and depths, independently ordered rear elevations and a stair and entrance bay on each long face. Each interval has two uses chosen from a loggia, paired windows, wider living room window, narrow kitchen window and stair landing. Uses are visual hypotheses. No apartment floor plans were available.

- 15, frame 3. Preserve the blind green end and narrow open railings on the return. Shift the recessed entry to the left of center, vary the adjacent paired lights and bring the two green roof sections forward and up. The green upper patch is supported by the tile. The corresponding change in height is inferred.
- 17, frames 0 and 10. Separate the partly enclosed balcony stack from the white end wall. The upper striped shade on the right, pale roller blinds and mixed open and enclosed bays guide the detailing. The visible satellite dish and laundry are omitted. Place a larger entrance near the center and step the dark rear roof sections.
- 19, frames 3 and 4. Use small paired openings on the light side wall, deeper returns at the outer bays and a landing strip right of center. Retain the red east wing and gray front roof section. The large green and pale end walls remain intentionally asymmetric.

Open loggias have short side returns and either vertical rails or a solid apron with shorter pickets. Enclosures add side and front glazing. Shutters, planters and awnings vary by level. Entrances use framed double doors, a transom, side glazing where space permits, canopy fixture, intercom, steps and rails. Inspection found the stair panels obscuring the doors. The panels now begin above the canopy. Entrance design and placement are inferred on all three buildings.

The side-by-side roof joins split metal strips at both ridges and at crossings of the two height profiles. Valleys and gable aprons cover the wing transitions. The full-depth light slot, its links and roof drainage details remain interpretations of the overhead shadows. The roof meshes are separate solids. No watertight union or structural certification is claimed.

Rebuild the series with python -m tools.review_split_blocks 0 1 2 3 or resume with 3 if earlier renders are present. Review sheets with suffix 3 include progress (02 versus 03), doors (balconies and inferred entries) and junctions (two aerial angles). Compare with street, second, plan, roof and orbit. Images remain local.

Pass 03 review meshes for 15, 17 and 19 contain 35100, 37068 and 36312 triangles with 367, 361 and 396 lighting channels. All 14 tests passed along with the same 48 extreme generation and lighting cases. The three stage 02 GLBs reproduced byte for byte. Visual review covered native proportions only. Production export pending.

Approved and published with python -m tools.package_capitol 15 17 19. Each production binary payload matched the approved mesh and lighting. Only the GLB node name changed. Rebuild and all 16 adjustment checks per package passed.
