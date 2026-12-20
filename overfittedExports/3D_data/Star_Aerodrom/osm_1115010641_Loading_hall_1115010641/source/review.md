# Star Aerodrom | family 119

Run .venv/Scripts/python -m tools.family_cycle 119 STAGE for each stage from 1 to 5. Per-building sheets are retained at overfittedExports/renders/star_aerodrom/family119_ID_STAGE.jpg. The inventory centroid anchors each building. All dimensions above grade are estimates. No advertising or source text is applied.

## Shared edges and orientation

I checked shared polygon vertices in the register. The low buildings form one commercial and workshop complex. Six footprints use the same local X direction of 32.5 degrees clockwise from east. Native centre offsets in metres relative to 1115010641, rounded using 82727 metres per degree longitude and 111319 per degree latitude, are listed below. Straightening the plan leaves small differences from surveyed skew. Individual dimensional edits require rechecking placement of neighbours.

* 1115010641 at (0,0) connects with 1115010650 at its back and 1115010658 at its left.
* 1115010650 at (1.03,-11.44) meets 1115010641, 1115010658 and 1115010640.
* 477572506 at (-39.43,-3.30) meets 1115010658. It shares a vertex only with 477572507.
* 1115010640 at (21.08,-8.86) meets 1115010650 and 1115010646.
* 1115010646 at (32.36,-7.11) meets 1115010640.
* 1115010658 at (-23.06,-4.52) was added to this group because it connects 477572506 to the red halls.
* 284663567 sits across the yard. It shares no vertices with the complex.

## 1 to 2 | massing

* Loading hall 1115010641, rows 1, 6 and 4. The flat windowed box missed the red yard wall and pitched roof. Added the positive Z half of a shared pitch.
* Street hall 1115010650, rows 8, 6 and 4. The back half required a matching height and descending street roof. Removed openings on adjoining walls.
* West workshop 477572506, rows 5, 6 and 3. The housing grid and flat roof missed the taller grey hall. Added its gable.
* East hall 1115010640, rows 0, 6 and 3. The yellow wall and sloping red gable were absent. Built a transverse ridge and a distinct gable material.
* Annex 1115010646, rows 0, 3 and 7. The small east roof and low walls were missing. Added a narrow, warm-coloured wing.
* Venijamin Macukovski 3 / 284663567, rows 0, 1 and 7. Replaced the pale flat top with two low pitches and added the dark end.
* Link workshop 1115010658, rows 3, 1 and 8. The bounding rectangle closed the loading notch. Restored the setback and gave the projecting portion a shorter roof.

## 2 to 3 | replacing the generic grid

* 1115010641. The solid yard wall was still punctured by domestic windows. Replaced with a broad loading door and high transom.
* 1115010650. The street wall should be nearly continuous red. Limited openings to a small door and high glazing.
* 477572506. The window heads were too low and the access side had no gate. Raised the strip and introduced large sliding leaves.
* 1115010640. The gable read, but the paired windows were too low. Introduced a high ribbon of divided glazing across the wall.
* 1115010646. The annex missed the sequence of small panes. Increased the number of openings at a lower sill than the main hall.
* 284663567. There was no balcony projection or solid end perimeter. Added terrace stacks, the base and blank outer end strips.
* 1115010658. Windows along the back did not match the largely blind rear. Limited the lower glazing to the setback side.

## 3 to 4 | doors and architectural details

* 1115010641. The red door was nearly indistinguishable from the red wall. Added vertical fluting, canopy, jambs and pulls.
* 1115010650. The street entrance lacked hardware and the underside lacked lighting bars. Added a narrow canopy and a run of linear fixtures.
* 477572506. The access frontage showed a closed blank slab. Added dark recessed gate infill, a sliding guide and glazing bars.
* 1115010640. The entry and window transoms were absent. Added a yard portal, sills and transoms.
* 1115010646. The wall missed the long shade and smaller entrance. Added a projecting brow, sills and doorway.
* 284663567. The corners were all open decks. Replaced the second bay with brown infill and added projecting white fins and entrances.
* 1115010658. The notch lacked its characteristic covered area. Added a gabled metal shelter with posts and beams.

## 4 to 5 | roof systems and connectivity

* 1115010641. The roof was uniformly red. Added the pale covering patch at the join and ribbed seams.
* 1115010650. The street roof was missing corrugation, ridge and gutter. Added all three and flashed the angled join.
* 477572506. The upper metal band was missing. Added ribbed cladding and gutters.
* 1115010640. The bare gable needed the vertical ridged finish. Added narrow red ribs and a ridge cap.
* 1115010646. Added the missing darker base, narrow upper panel, gable ribs and cap.
* 284663567. The two raised roof rectangles were missing. Added capped shafts, vents, projecting roof edge members, glass guards and local shutters.
* 1115010658. The rooftop patchwork and rear vents were absent. Split the main slopes into fields. Offset the geometry by (+0.563,+1.044) m at native size to account for the difference between the L footprint centroid and the centre of its bounding box. This corrects the gap on the hall side and overlap on the workshop side.

## 5 to 6 | combined review

I assembled the six adjoining buildings at their register offsets. The street views revealed a reversed gate and eaves much too shallow to show the metal skirts. This warranted an extra pass.

* 1115010641. Added a steep ribbed edge over the loading side and a narrower service door.
* 1115010650. Extended a steep ribbed edge over the lighting bars.
* 477572506. Reversed the street gate position towards the adjoining link in camera 6. Added a projecting track and jambs.
* 1115010640. The gable windows lacked edge definition. Added narrow jambs and two corner pipes.
* 1115010646. The exposed end needed deeper shade. Added a separate supported awning.
* 284663567. The base and end infill read as unbroken fields. Added basement grilles and thin horizontal joints on the warm cladding.
* 1115010658. The shelter was a smooth slab. Added underside members and a grille behind it.

The first pass 6 side view showed a reverse fall behind the steep red roof skirts. I raised the two main roof fields and shortened their run so the metal slopes now drain continuously to the skirts. I rerendered both halves and the assembly.

## Final review

I checked all seven sheets after every pass. Additional assembly images are at overfittedExports/renders/star_aerodrom/family119_assembly_5.jpg and family119_assembly_6.jpg. I used the assembly helper with the six same-bearing plans, 1115010641 as origin, the Star inventory and camera indices 0, 3, 7 and 15 in the combined list. The individual sheet command does not create these assembly images.

* 1115010641. The red yard wall, ribbed loading gate and steep skirt read. The left transition to the neighbouring pale bay is still too abrupt. The parked vehicle hides the service door location.
* 1115010650. The repeated lights and ribbed skirt show in camera 8. The plain red field intentionally omits branding. Door location and canopy width are approximate.
* 477572506. The opening now sits by the link. The recess is dark infill with no internal storage geometry.
* 1115010640. The corrugated gable and ribbon read. Yard portal placement and the slope towards the eastern annex remain hypotheses.
* 1115010646. The smaller yellow extension and supported shade are visible. Vegetation obscures the exact rear openings.
* 284663567. Both roof cores and the brown bays read. Window group sizes, exact deck enclosures and roof ledge spacing remain regularized.
* 1115010658. The shelter is visible next to the red wall. The covered area lacks the exact curved truss form and glazed subdivisions in the image.

All 35 successive native geometry changes were distinct. All 35 earlier geometry lists matched the version saved before stage 6. The latest generator was checked at native size with change level 2 and at both width limits crossed with minimum depth and levels and with maximum depth and levels with change level 4. All 35 builds had positive dimensions, finite nondegenerate mesh triangles and zero isolated fixtures reported by tools.check_jane_attachments. This does not establish watertight roof seams, exact survey coordinates or simultaneous alignment after independent edits.
