# Star Aerodrom 156 | hidden courts and attached wings

Use `.venv/Scripts/python -m tools.family_cycle 156 S` for integer S from 1 through 5. Find the local comparisons at `overfittedExports/renders/star_aerodrom/family156_<OSM ID>_<S>.jpg`. PLANS records metric extents, levels and bearing. VIEWS indexes the inventory rows followed by EXTRA_VIEWS in listed order. Nearby frames are context when the target is behind another building. For these six records I checked the available and nearby camera thumbnails, enlarged selected frames and compared each overhead crop with the mapped outline in its local frame. Wider local satellite mosaics at 4.51 pixels per metre cover the long blocks.

## Passes 1 and 2 | volume decisions

- **492441632 | 90** - The first strip ignored a large offset on the southwest end. The second version steps through three short volumes and a narrow neck to four principal groups. The tall end in camera 4 belongs to 86 in front of this site, so I retained three floors.
- **136174332 | 94** - The broad rectangle missed the light, lower-left roof in the tile. The new elbow reaches farther south with the longer arm behind it. The row 0 foreground extends across the main block of 116 and cannot verify its facade.
- **489591139 | 118 main** - The baseline suppressed the apparent division into two major blocks. The next version models mirrored sections with shallower central bays and a five-storey connector to 489591140. The high parts use eight levels from the mixed height tag.
- **136174335 | 92** - No assigned views. The cameras from 489591139 and 489591142 see the foreground cluster. An overhead view supports two residential groups on the west with a set-back eastern section at the other end of the plot. The south extension is shorter than at 90.
- **489593266 | 50 return** - Two inventory rows share a position. The detached rectangular baseline missed the narrow junction and split tile colors. The second version joins the western terminal of 489593265 and steps the eastern half back.
- **489593264 | 48 return** - No inventory views. The separate end building is west of the 50 return and attaches in reverse to 489593263. The stepped western flank was placed according to the tile. I used the lower three levels of the mixed height tag for continuity.

## Pass 3 | responding to the generic openings

- **90** - The long flat grid did not distinguish end sections or terrace bays. The third model has open railings on the south and alternating solid fronts to the north. This is a lower adaptation of the cream and rust cluster, not a reading of individual apartments.
- **94** - The second sheet lacked deep side articulation. Added terminal decks and a sequence of pale balcony fronts opposite the darker landing strips. The lower wing design uses adjacent low blocks as context.
- **118** - Camera 0 shows alternating terracotta and very pale projections, a yellow-brown balcony and smaller paired windows. I added tall ribs on the light projections, enclosures and separate end balconies. The contact face toward the return remains plain.
- **92** - The east end was visually indistinguishable from the rest. The new elevation has a wider terrace, paired smaller lights and solid aprons. All windows and balcony choices here are inferred.
- **50 return** - The identical square windows of the baseline did not relate to 50. Adapted its open rails and divided balcony groups to the partial width. The side deck faces away from the contact wall.
- **48 return** - Modelled solid red aprons at the front and a short western projection flanked by narrower windows. These follow 48 rather than the taller background captured in the neighboring camera rows.

## Pass 4 | roof hypotheses

- **90** - The flat third roof failed to capture two visibly red areas. A hipped west end and red middle range now differ from the paler folded fields to either side. Added a small red cover over an eastern projection. The new high opening still needs glazing.
- **94** - The overhead image has a light western elbow, pale middle patch and a shorter warm area near the east. Those are now separate hips and paired folds with short raised service volumes. The roof divisions into individual flats are inferred.
- **118** - A single pitched slab would miss the distinct tones and central valley. Separate east and west fields surround raised service heads with parapet edges at the junction. The lower contact cap matches family 144 without continuing an eave across the joint.
- **92** - The large red patch on the east now covers the lower elbow and the rest of the block has two groups of gray-brown fields. The rainwater routes between adjacent strips are not modeled.
- **50 return** - A darker western fold meets the lighter eastern wing. The northern cap stops inside the shared line and the raised stair fold follows the dimensions used on the longer part of 50.
- **48 return** - Kept the browner colors concentrated in the middle, hipped the short contact section and extended a cover over the western deck. The neighboring overhead image does not resolve small ridge transitions.

## Pass 5 | access and fixtures

- **90** - The blank stair bases now have railed steps, a hood and recessed doors facing the court. Added occasional fabric shades and glazed the small red projection on the eastern roof. The camera sheets do not verify shade locations.
- **94** - The deeper openings now receive longer hoods, planters on selected open rails and low panels below the narrower windows. These features help break the repeating pattern. The exact number of entries is uncertain.
- **118** - A single sheltered entry serves both central landing strips. Smaller shades over the lower red fields follow camera 1. Added air conditioners, divided glazing and selected troughs. On enlarging the elevation I found a trough crossing the landing glass. I restricted those attachments to the outward deck faces. The hidden upper balcony pattern and rear entry are contextual.
- **92** - Added short covered approaches below the stair lights and an additional small balcony stack on the eastern wing. A few porch closures vary the otherwise uniform lower decks. This remains a reconstruction from context.
- **50 return** - The isolated model showed an overly blank side panel beside its contact wall. Added an opening in the free return, upper landing lights, covered entrance and a pale spandrel band. The full blank face is where it abuts 50.
- **48 return** - Set a short stair and hood between the unbroken panel group and solid balconies. Added raised terracotta window panels and two narrow flashing strips. The paired-window rhythm is inferred from 48.

## Native joint checks

The numerical checks use the family camera conversion for each adjacent footprint center and the same bearing for both packages. Coordinates below are local metres in the family 156 frame. These values register model components to one another. They do not measure photographic accuracy.

| Model | Adjacent model | Contact plane | Along contact | Plinth top | Wall top | Flat cap top |
|---|---|---|---|---:|---:|---:|
| 489591139 | 489591140 | X 21.22358 | Z -10.75421 to -1.00421 | 0.477 | 14.979 | 15.142 |
| 489593266 | 489593265 | Z -7.19543 | X -7.80563 to 2.93037 | 0.843 | 9.405 | 9.568 |
| 489593264 | 489593263 | Z -7.25835 | X -1.90319 to 7.81201 | 0.843 | 9.405 | 9.568 |

After transforming the adjacent boxes at native dimensions, the largest coordinate difference for any of the three contacts was below 0.00001 m. No cross-package axis-aligned box pairs intersected by more than 1 mm in all three axes. The checks do not certify roof mesh intersections or registration after one member of a pair is independently resized.

I reviewed all 30 comparison sheets and rechecked the revised upper landing at 118. The 24 native outputs for stages 1 through 4 were identical to the intermediate generator results. For stage 5 all 30 native and dimension-limit builds passed the finite dimension and isolated attachment checks. Only the roofs and layout are well supported on the hidden blocks. No direct camera was assigned to 92 or the return of 48.
