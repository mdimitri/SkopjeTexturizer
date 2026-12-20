# Star Aerodrom 111

Run `.venv/Scripts/python -m tools.family_cycle 111 1` from the checkout. Repeat for 2, 3, 4 and 5. The local sheets are `overfittedExports/renders/star_aerodrom/family111_<OSM ID>_<stage>.jpg`. Camera numbers are zero-based in `inventory.json`. Plans below are orthogonal approximations in metres in the coordinate system of the original centroid. The regularized plan can therefore be off-centre in the diagnostic view.

| Building | Key | Views | Main rows | Width x depth | Floors estimated | Bearing |
|---|---|---:|---|---|---:|---:|
| Vladimir Komarov 21 |35541939|10|0,1,3|19.8 x 17.6|12|33|
| Jane Sandanski 12 |38001059|26|4,8,0|125.4 x 108.7|9|122|
| Vladimir Komarov 36 |127517711|24|18,8,22|100.4 x 28.4|5|212|
| Vladimir Komarov 33 |127517686|18|4,0,11|61.5 x 39.9|6|303|
| Kindergarten |39306995|18|14,12,7|45.2 x 36.1|1|32|
| Kosta Novakovik 48 |127517680|17|4,7,16|58.2 x 36.3|6|122|

## Evidence checks and first revision

* At 21 a simple tower filled in the central slot visible in both 0 and 1. I projected paired piers either side of two deep central wells and pulled back each outer corner. The revised plan has the two notches but the field of red windows still misses the balconies and the dark open stairs.
* At Jane 12 the box even put camera 4 inside the model. The real outline moves diagonally through six overlapping volumes. I rebuilt these and removed shared intervals before populating the elevations. The stepped ground plan clears 4 and frames the repeated wings in 0. Camera 8 still faces a single blank grid. Rows 3 and 5 look through the footprint of number 10 on their way to 12, so I excluded their nearer stair entrances. The rotated satellite crop clips both ends of this large building.
* At 36 the rectangular slab omitted a raised offset at its left end in plan. A second block now forms the offset. The distant rear in 8 fits between the two much nearer new towers. Door views 0, 4 and 6 are from local Z about 59 m. The footprint of 38 occupies Z 32 to 53 m between those cameras and the intended wall. I excluded those nearer entrances. The small cream building beside the path in 18 and 22 gives a much better indication of the end materials than the generic grid.
* At 33 camera 4 showed a projecting bay where the box left a flat elevation. I modelled the long bar with opposing offsets, the right one towards the street. The rendered street end has the right broad placement but lacks the central balcony stack and the stepped band at the top.
* The kindergarten baseline filled the open yard between the two wings. I made a U plan with a connecting corridor on the right, matching its roof tile. The new view from the grass side has a real opening between buildings. Most walls are obscured by trees and construction screens. In 14 only an unfinished pale wall and part of the angled brick end are visible. The low blue gable seen from 12 may be a separate play structure.
* At 48 the original box filled in the approach from 4. A narrower spine and staggered returns now frame that view. In 16 the red end and pale panel strips are still missing. The plan is related to 33, but the left and right returns have different lengths and positions.

## Pass 3, facades and circulation

* At 21 pale window strips flank landings with narrow railings and dark outer bays now have projecting concrete balconies. The contrast is visible in 0 and 1, but the well still lacks the diagonal members and steps.
* At Jane 12 the fronts now have paired pale balcony towers framing two windows. The end in 8 has two broad blind brick returns and a lighter inset, but both eaves are horizontal. The dark lower glazing in 4 is still missing.
* At 36 the larger slab resolves into three repeated bay groups along its length with separate cream piers and maroon infill. The end in 22 now has staggered wall depths. The four separate roof sections visible from above still read as a single piece.
* At 33 the foremost wing carries one large balcony stack, with a much smaller opening to the right. The end in 4 reads more clearly. The main wall behind still lacks the vertical stair element, and its roofline is perfectly straight.
* The kindergarten has a frame with grouped glazing and lower panels. Looking towards the courtyard from row 12, the structure still has no low gables. There is too much glass to represent the unfinished wall behind the fence in 14.
* At 48 staggered groups of openings alternate with terraces and pale piers along the main bar. The visible end in 16 has too many openings, and 4 shows that the upper gable and central projecting stair detail still need attention.

## Pass 4, roof systems

* At 21 a raised equipment room now spans the slot, with perimeter curbs, low vents and lighter cap strips over the piers. The roof view reads as a single tower with a service spine. In the lower close-up the rails still block access.
* At Jane 12 each stepped volume now has its own hipped roof, vents and two small street gables, with higher paired pitched ends at camera 8. Viewed down the chain, the roof now follows rather than bridges the steps. The frontage remains red all the way to grade in 4.
* At 36 I split the roof according to the offset and three adjacent modules of the long bar. Each carries a hip, a raised core and smaller stacks. The plan view now has four distinct covers with paired details. The street diagnostics still show unbroken masonry between ground windows.
* At 33 the axial folds turn at the end returns and there is a row of smaller street dormers. The aerial view exposed a problem at the junction, where they would run into the right wing. The street view lacks the raised shaft of 11.
* At the kindergarten the lighter roof now has two smaller transverse gables and the opposite wing has repeated darker shallow roof sections. These read clearly in the oblique. The dark wing is still much more regular than the construction visible from above.
* At 48 the roof now turns to cover each return, with small gabled projections along the spine. The pitched profile is apparent from 4, though the lower brickwork remains too regular. Trees prevent matching the full extent of the roof at the left intersection.

## Pass 5, use of the lower floors and resident detail

* At 21 the entry now opens under the upper landings. The stair flights and diagonal cross members read much better in the front detail. On checking the geometry I narrowed the floor landings to leave space for the inclined flights. The second ground entrance is inferred from the symmetry of 0 and 1. Treat the stair geometry as visual evidence of circulation only. Clear widths, access and structural details are unverified.
* At Jane 12 dark bays at street level now follow the steps and have individual openings and a shallow projecting shade. The opposite approaches have smaller doorways. I corrected the ground beneath the broad returns in 8 after the first rendering stopped those returns at the next floor. Exact commercial frontage length, roof intersections between overlapping sections and the position of each internal entrance remain uncertain.
* At 36 the raised entrances are grouped by the four repeated roof sections, with paired flanking windows and short maroon awnings. The upper panes have subdivisions and the dark panels carry occasional outdoor units. The end visible in 22 still needs finer variation in the brickwork. I have no direct proof for the locations of the four entrances.
* At 33 a vertical glazed core and rooftop shaft rise to the left of the projecting street wing. The wing now has an overhanging high enclosed bay and a covered entrance beneath the lower balconies. I suppressed dormers where the next wing joins. The flank and entrance are visible in 4 but the exact balcony depths and the smaller gables cannot be measured from this angle.
* The kindergarten now has doors at the wing ends, a sheltered entrance and a much more solid pale wall with high windows on the construction side. The two roofs are legible in 12, though the imagery cannot establish the finished design. I omitted the fence, temporary construction equipment, play structures and branding.
* At 48 the left end has a narrower central light strip and fewer side windows as seen in 16. The shaft and a sheltered entrance appear along the spine. I checked the roof junction again and dropped the closest dormers to avoid running across this shaft. The exact position of the entrance is a hypothesis from related residential blocks. Paint and shutter variation behind the trees remain approximate.

## Review assumptions and checks

The default is pass 5. The models use 2.95 m storeys except for the kindergarten, which uses 3.831 m as a design assumption. Each rests on a separate plinth. The plans, floors and roof geometry are visual approximations. Roof slopes and vents are inferred, and intersecting roofs are independent pieces. No interior, neighbouring buildings or foreground screens are rendered in the comparison. A shifted camera can also change the apparent alignments.

Resident level defaults to 2 on a scale of 0 to 4. Enclosures, shutters and wall units are deterministic variations. The kindergarten has no resident fixtures. Section counts adapt on the long bar at 36, within the brick elevations and along the classroom fronts. The number of large footprint steps stays fixed to the OSM form. The admissible ranges are recorded in `LIMITS`.

I inspected the six individual sheets for each pass. For each pass-5 building I checked the native version, the two opposite limits and mixed width and depth extremes at resident setting 4. Mixed variants used 9 and 8 levels clipped to the local maximum. All 30 cases passed positive box dimensions and finite position and size checks. `tools.check_jane_attachments.isolated` with resident details found no disconnected fixtures. That test uses box proximity and does not guarantee complete collision avoidance. All 24 earlier native builds compared equal to their saved sources. The sheets and GLBs are local review material only.
