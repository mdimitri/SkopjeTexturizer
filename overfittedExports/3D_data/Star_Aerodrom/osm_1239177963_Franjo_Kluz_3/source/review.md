# Star Aerodrom | family 101

Five independent review recipes. Inventory centres are retained. The plan tuples use metres, estimated storeys including the shops and a local bearing in degrees. Run .venv/Scripts/python -m tools.family_cycle 101 STAGE for each stage 1 through 5. Find the comparison sheets at overfittedExports/renders/star_aerodrom/family101_ID_STAGE.jpg. Source panoramas can have several crops from a single position. The visible front and back of a curved building can use very different finishes.

## Baseline to stage 2 | survey footprint and roof

* Rudi Cajavec 1 / 958603649. Rows 7, 12 and 1. The baseline filled the courtyard behind the dark projecting end. Followed all perimeter turns with a continuous wall mesh, turning the hipped roof through both returns. Gave the street and internal faces different materials.
* 1292629354. Rows 7, 13 and 6. The baseline missed the large kink obvious in row 6 and the satellite. Joined the diagonal segment to the straight range with a shared ridge and separate oblique faces. No house number asserted.
* Franjo Kluz 3 / 1239177963. Rows 11, 12 and 6. The footprint was close but the flat top and nearly blank narrow wall failed at the corner. Added the pale hipped roof and openings on all walls. This building meets the adjacent white block. The isolated review renders exclude its neighbour.
* Franjo Kluz 7 / 958625695. Rows 2, 0 and 1. The baseline failed to turn at the far end. Made the skew end and its gabled ridge one connected volume.
* Franjo Kluz 16 / 958625694. Rows 17, 3 and 11. The baseline was flat topped with a single window stack at the end. Added the slight plan skew, end elevations and a hip at each end.

## 2 to 3 | bays, terraces and adjoining walls

* 958603649. The dark end and bent plan read correctly, but row 12 had broad identical windows and a bare court. Narrowed the end openings and created ochre inner bays and alternating deep terrace lines behind the dark returns.
* 1292629354. The bend now read from row 6 but openings continued onto a party wall. Compared the two inventories in local coordinates. The first 20.62 m diagonal is shared with Franjo Kluz 3. Removed its openings and introduced white bays and slab stacks around the two street arms.
* 1239177963. Row 11 still lacked the dark corner balconies and glazed ground floor. Added projecting corner stacks and retail glazing, reserving only the exposed 13.6 m of the 34.22 m attached side for openings. The resulting blank portion should be hidden by 1292629354 at native assembly size.
* 958625695. The turn now agreed with the plan. Rows 2 and 0 still had no green or deep repetitive loggias. Inserted the first high green fields with balcony runs and glazing below.
* 958625694. The skew ends were present but the whole building was brown with a small regular grid. Broke up the street side into cream and buff uprights and balcony stacks over a brown base.

## 3 to 4 | occupied frontage and local language

* 958603649. The closer view of the street was still too pale. The end apertures were equally aligned while the photograph shows alternating sill heights. Added narrow, alternating framed panes at the ends, charcoal window bands and warm brick-red slab edges at the street. Opened entrances within the lower glazing.
* 1292629354. The bend now reads but the rows of identical glass at grade missed the dark portal seen in row 0. Added a warm-coloured surround and transoms, a stepped bay depth and joints on the outer grey panels.
* 1239177963. The blank shared wall is expected. The broad end stacks were washed out and the transparent base did not have the strong black trim in row 11. Added grey panels, charcoal fins, divided retail frames and doors with slim pulls.
* 958625695. The high fields read but the rear elevation wrongly carried uninterrupted shops. Added lower green accents and converted the rear to a service base with small windows and access. Increased the room depth next to terraces.
* 958625694. The angle study showed a single-storey base rather than the two-storey brown zone of rows 3 and 17. Extended it upward and added the projecting belt and dark surrounds seen in the buff verticals.

## 4 to 5 | roof systems and occupied details

* 958603649. The dark end and pale strips were legible. Too many balconies shared the same red surround. Reverted selected stacks to cream and added glazed guards and mounted condensers. The dark multi-wing roof was conspicuously clean against the tile. Added ridge vents on turning runs.
* 1292629354. The entrance was legible, but all bays looked equally vacant and both roof arms lacked penetrations. Added clear-finish guards, selected small canopies and a shared capped ridge with flues kept off the neighbouring building.
* 1239177963. The lower glazing was divided. Upper terraces had opaque guards and the room windows lacked any of the shutters seen in row 6. Added clear-finish guards, selected shutters, condensers and equipment along the hip ridge.
* 958625695. The green now stepped across levels, but the balcony fronts were solid to the rail. Replaced the upper part with three thin horizontal rails on supports. Added intermittent awnings at shops, brackets and sunshades at selected residential bays, plus vents following both sides of the angled gable ridge.
* 958625694. The brown podium and black surrounds were legible but the upper guards were still solid. Added seven horizontal slats with end posts to suggest the photographed pierced metalwork. Added the eave ledge, ridge and vents along the main axis.

Roof controls use homologous points at adjoining slopes. The rise of 1.48 m, vertical ducts and spacing are estimates. Window coverings and appliances respond deterministically to changes from 0 to 4. No storefront carries names, advertisements or source imagery.

## Scope and reproducibility

Reviewed the five camera and roof sheets after each pass. The fifth set revealed clearer slatted guards at 16, changes of rail height at 7 and the ridge equipment following the bends. The close camera on the internal face of 958603649 still shows overly continuous light strips on the charcoal end and more glazing in the base than can be confirmed. Photo 11 at number 3 shows a connected outside corner while the proposed decks still present as two aligned projections. The portal locations, visible openings and green panel breaks are approximate. Shop glazing is schematic. Side by side comparisons show isolated assets including surfaces occluded by neighbouring buildings in the source. These reviews do not establish window-level ground truth or interior floor plans.

| Inventory ID | Width m | Depth m | Estimated storeys | Variant width m | Variant depth m |
|---|---:|---:|---:|---:|---:|
| 958603649 | 92.81 | 56.73 | 10 | 62-135 | 41-75 |
| 1292629354 | 80.30 | 33.16 | 11 | 53-128 | 24-49 |
| 1239177963 | 34.22 | 19.77 | 11 | 21-68 | 15-34 |
| 958625695 | 74.21 | 30.79 | 10 | 47-125 | 23-44 |
| 958625694 | 59.50 | 20.45 | 10 | 25-124 | 15-35 |

Variants support 4 to 22 integer storeys. Bay counts are recomputed by run, using fixed physical guard, canopy and slab depths. Independently resized buildings require separate siting. Attachment screening found disconnected blinds on resized versions of number 3. Extended the frame backing into the wall in stage 5 and repeated the checks. All 25 tested cases passed positive dimensions, nonzero finite mesh triangles and tools.check_jane_attachments.isolated with details=True. Cases per site were the native model plus all four extreme width and depth pairs with changes=4, minimum levels at minimum depth and maximum levels at maximum depth. The attachment test uses conservative bounds for rotated components. Native stage 1 through 4 rows matched the saved stage 4 implementation exactly after stage 5. No production package generated here.
