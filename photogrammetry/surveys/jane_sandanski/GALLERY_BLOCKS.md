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

## Pass 03 | supervised refinement

Use `python -m tools.review_gallery 0 1 2 3` on a fresh checkout with captures and tiles, or run stage 3 after the earlier stages. The RTX review generated all 37 camera rows and nine additional views per model. The same-camera comparison holds the stage 02 pose fixed. For the main street sheets, local 67 parking poses shift by (+1.32,+0.70) m relative to 02. Selected 59 positions shift by -1.65 or -4.6 m along the block. The map transforms stay fixed.

* 67. Frames 2 and 3 show shallow gables over the raised terrace stacks, a planted balcony and projecting shop awnings. Frame 7 shows brick margins and a different end condition. Added attic returns beside the shaft, folded caps with soffits, variable balcony depths, planter boxes and a rolling shutter. A narrower back bar and offset cross volumes follow the roof tile. The real attic steps and commercial divisions are still more varied. Review mesh 30,156 triangles, 316 glazing IDs.
* 59. Frames 9, 10 and 12 support a mix of side-glazed and open balconies, with the two middle levels enclosed immediately left of the stair in 12. Separated entrance thresholds and displays, differentiated rendered bays, canopy arms and recessed access. The stepped roof and short links leave light slots around the service cores. Lower entrances behind the trees, small roof fittings and exact closure states elsewhere are estimates. Review mesh 29,796 triangles, 356 glazing IDs.
* Both. The openings in plan inform the central courts. Floor level at the top of the commercial base, gallery glazing, side windows, high lights, joints and drains are hypotheses. No observed courtyard interior. Shop colors are indicative, without business names. Individual tenant changes at alternate settings use procedural variation. Native and resized assets remain subject to visual review.
* Inspect gallery_street3, gallery_second3, gallery_detail3, gallery_shops3, gallery_plan3, gallery_roof3, gallery_court3, gallery_compare3 and gallery_orbit3 under the local render folder. Five tests passed after reducing the deepest slab from 1.73 to 1.69 m. Both pass 02 GLBs regenerated byte-for-byte. Threaded geometry and lighting verification passed all 32 pass 03 variants at the extremes listed above. These previews await approval.

## Approved pass 03 export

Run `python -m tools.package_capitol 67 59`. Standalone builds matched byte for byte and binary buffers matched both approved previews. Each passed 16 edit and lighting checks. The local snapshot includes the ridge helper with its import made standalone.
