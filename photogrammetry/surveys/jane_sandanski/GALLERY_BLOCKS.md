# Jane Sandanski 67 and 59 | Family 05 | Review

[Register](register.md) / [Model](gallery_blocks.py) / [Renderer](../../../tools/review_gallery.py)

The two long parallel footprints have two commercial levels below white concrete framing, red brick fields, projecting balcony stacks and narrow dark stair strips. Start at 67 for its less obstructed street face. Survey sectors count camera locations, including duplicates and photos of neighbors. Camera rows are zero-based. The 37 rows were screened individually as a contact sheet. No pixels were transferred between captures.

## Evidence

* 67, osm_79989330. Frame 2 shows the entrance strip, four regular residential levels above commercial glazing, two stacks flanking the stair and an extended attic. Frame 3 resolves the shop awnings. Frame 7 shows the long blank brick margin at the other end. Frame 8 constrains the end slot. Row 0 points toward the other block. The rear wing, dormer caps and shop divisions remain approximate. Model 23,568 triangles and 266 glazing IDs.
* 59, osm_79989333. Frames 12 and 10 show enclosed balconies, strong brick bands, short window groups, air conditioners and the stair recess. Frame 9 shows the upper boxes. Rows 0 and 4 look across nearer structures including 67. Trees hide much of the lower level. Enclosure states, ground access and the opposite face are proposals. Model 22,932 triangles and 278 glazing IDs.
* The rotated tiles support two bars around a central opening and smaller end notches. The floors under those openings are inferred. The cross wings and ridges are still too regular, particularly the narrow rear strip at 67. Roof slopes, flue positions and exact service volumes are estimates. Shop signage has no copied text or photography.

## Review history

00 checks an unbroken envelope. 01 divides the plan into two wings and two cross links over a shared commercial base. Direct comparison showed a superfluous full floor, uniform balcony placement, missing stair recesses and flat roofs. 02 moves the top level into partial roof enclosures, changes balcony closure by address, groups stairs with paired projections and adds pitched roof meshes, service heads, shop fronts, metalwork, awnings and equipment. Reinspection led to a wider blank brick margin at 67 and alternating solid shop bays at 59. Local camera offsets (x,z metres) of (-1.5,+2.6) at 67 and (+2.6,+2.8) at 59 apply to selected parking lanes only. The site coordinates remain unchanged.

Run `python -m tools.review_gallery 0 1 2` with local captures and satellite tiles. Inspect gallery_street2, gallery_second2, gallery_detail2, gallery_plan2, gallery_roof2, gallery_orbit2 and gallery_sequence2 JPEGs in overfittedExports/renders/jane_sandanski. WebGL used the RTX 4070 Laptop GPU. Run `python -m unittest tests.grammar.test_gallery_blocks tests.grammar.test_frame_blocks`. Four tests passed. The separate threaded GLB and lighting checks exercised all combinations of width 32/110, depth 16/36, levels 5/18 and changes 0/4. These checks cover generation, not all visual intersections. No production packages issued.
