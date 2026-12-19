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
