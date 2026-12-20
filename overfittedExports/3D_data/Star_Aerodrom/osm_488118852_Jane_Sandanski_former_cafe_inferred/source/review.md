# Star Aerodrom 129

Run `.venv/Scripts/python -m tools.family_cycle 129 1` from the checkout, then repeat with stages 2, 3, 4 and 5. Each local sheet is `overfittedExports/renders/star_aerodrom/family129_<OSM ID>_<stage>.jpg`. Camera rows start at 0 in the Star Aerodrom inventory. Several rows reuse the same point with different image crops.

| Address | ID | Rows inspected in source grid | Sheet rows | Nominal metres | Levels | Bearing |
|---|---|---:|---|---|---|---:|
| 3 Makedonska Brigada 39 |660789861|15|11,1,9|39.45 x 34.6|1|32|
| 3 Makedonska Brigada 37 |660789860|14|4,2,0|40.5 x 27.3|8|31|
| Jane Sandanski former cafe |488118852|13|8,11,9|48.9 x 13.35|2 tagged|38|
| Vasko Karangelevski 13 |660789867|13|2,5,1|36.62 x 16.9|8|302|
| Angel Dimovski 2 |127517695|12|1,7,9|40.56 x 13.3|5|32|
| Angel Dimovski 40 |127517714|12|0,2,9|41.2 x 12.58|5|31|
| Vladimir Komarov 31 |127517721|12|5,10,1|40.49 x 12.42|5|31|

## Ownership and sources

* At 39, rows 11 and 9 show a low pavilion and a heavy rectangular portal. At 1 and 5 the same low structure backs a play area. Row 2 points much farther west at a tall L-shaped apartment block. The inventory labels 37 a restaurant, but the exterior signage, overhead plan and views 0, 2 and 4 indicate that the tall block occupies 37's footprint and the low restaurant occupies 39's. I used the footprint numbers and omitted all lettering.
* The cafe is marked disused. Trees hide nearly all its elevations. Through gaps in 8, 10 and 11 I can identify a low overhanging metal edge, warm walls and dark openings. The local roof crop shows two brighter masses within a dark strip. There is no clear view that proves both are two full storeys high. The assigned frontage and upper floor are tentative.
* Vasko 13 has an earlier construction state in 3, 7, 8 and 9. I used the finished elevation in 2 and 1 and the end in 5. The underground ramp is external to this package.
* Angel 2 and 40 show the same paired stair and balcony layout from opposite street directions. The roofs and end balconies differ. Vladimir 31 shares their stepped plan, red walls, basement vents and five levels in 5 and 10 but trees block most of the centre. The apartment end at right in 5 is separate. I used the other two as context for hidden parts. No extra inventory camera nearby provided a better unobstructed view.

## Baseline and pass 2

* At 39 the box filled the outside terrace and failed to reach the actual front edge. I moved the two bars into the local OSM frame, leaving the western inner corner open. The L now corresponds to the darker portion of the tile. The light terrace covering and opening to the street are missing.
* At 37 the baseline lost the inside corner in row 2. I moved the long range south of the local origin, extended the eastern end toward the rear and shifted the central bay forward. This exposes the inner corner and returns but leaves all sides looking alike.
* At the cafe the baseline was a solid two-storey strip. I lowered both ends and the link between two higher areas. The discontinuity is visible in the street comparison. The tile still shows a broader continuous dark perimeter than the model.
* At Vasko 13 the street edge was flat. I cut paired recesses across both long faces, leaving the principal window piers in front. Their shadows are now visible in 2 but the recesses still contain small windows and no railings.
* Angel 2 lacked the deep inset at the entrance. I used two modules with stepped cheeks, inner stairs and an elevated base. The tile and plan now have four projections in front. The openings still cut across areas that are clearly blank brick in 1.
* Angel 40 required the reverse orientation. I projected the bays toward local negative Z and raised the basement to 0.88 m. The stair slots face the parking strip in 0 but the distinctive corner balconies are missing.
* Vladimir 31 shares that orientation. I made the slot shallower to fit the roof outline and placed the blocks on a lower basement. The upper silhouette still looks flat against the red divided roof in the tile.

## Pass 3, elevations

* At 39 the small punched openings on the low bars made them read like housing. I used dark glazed screens with individually spaced supports, replacing the rear bar glazing with an opaque green screen toward the play area. The horizontal band reads more clearly but still lacks the sheltered court.
* At 37 I added a brown upper rectangle, smaller windows and balcony stacks, a separate pair of brown ribs on the end and glazing along the base. The elevation in 4 now has a distinct dark centre. The row of roof lights and projecting upper edge are absent.
* At the cafe I replaced residential windows with intermittent larger panels under high smaller lights, using solid shutters at the back. The two higher volumes are still too conspicuous without the dark overhang. The smaller lights are a hypothesis about the second level.
* Vasko 13 now has recessed terrace stacks between paired lights, and narrow window rows on the end face. The section across each stack has real depth but the skyline in 1 still lacks the projecting roof units.
* Angel 2 now has mostly plain projecting brick planes, narrow terraces at the outsides and stair glazing. Horizontal concrete bands mark the levels. The uppermost terrace edges are exposed in 1.
* Angel 40 received deeper outer terraces, stairs and a pair of solid upper end balconies based on 2. The shadows in 0 now run down the sides of each section. The pale slab extending across the edge is missing.
* Vladimir 31 now has four alternating balcony rows, narrow stair glazing and smaller lights toward positive Z. The lighter panelled ends are inferred from the adjacent examples. In plan the silhouette still lacks the repeated red peaks.

## Pass 4, roofs

* At 39 I crossed two brown ridges and placed individually supported pale panels inside the L. The light area now appears in plan and the pavilion has a low triangular end. The large reddish portal in 9 is still missing.
* At 37 I introduced a setback attic, separate small projecting lights, a repeated light edge and flues. This produced a row of visible roof units, although counting the added attic as well as all previous floors put the roof too high.
* At the cafe I ran one continuous dark canopy under both upper volumes with standing seams at its margins. Two pale rectangles now sit inside the continuous strip in plan, with low perimeter upstands. The outer edge seems to float without supports.
* Vasko 13 now has a main fold interrupted by a cross ridge, flues and wider overhanging lights at the end bays. The ridge pattern and light roof projections read from above but the ground still shows a railing blocking the entrance and the roof accommodation increases the floor count.
* At Angel 2 I introduced four hipped sections in the contrasting colours visible from above. Each overhangs its balcony. The deep window strip between projections still runs to the pavement and lacks an entrance.
* At Angel 40 the broad flat caps now cover the ends of the projections. The overhead view reveals that the covers are too clearly separated. The satellite crop suggests a continuous central deck.
* Vladimir 31 now has individual red gables and lower roofs over the stair bays. From above these capture the divided outline. The true junctions and ridge heights remain uncertain. The basement still appears solid in the ground detail.

## Pass 5, access and equipment

* The open court at 39 now has a red portal and a glazed inner door, with a timber screen beside the aperture. The separate portal appears to the left of the gable in 9 and 11. Its exact dimensions are uncertain. The hedge and play equipment are excluded.
* At 37 I counted the attic in the eight levels, shortened the upper brown panel to three storeys and added shop doors, smaller display windows and condensers. The lower projecting canopy now reads above the shop. The detail camera exposed a solid patch blocking two open balcony doorways on the brown panel.
* At the cafe I added canopy supports, boards over selected shop openings, slatted back panels and access through the link. The canopy now visibly rests on posts in the oblique. Glazing is a proposal for a former cafe, with no claim it currently operates. Neither business hours nor night occupancy can be read from these photos.
* Vasko 13 now counts roof rooms in the eight levels and uses a pair of glazed entries under the loggias. Window equipment is mounted below the sills. Comparing 2 and the detail view, the pier in front of one wide balcony door still looked like an obstruction.
* At Angel 2 the stairs now have a canopy, steps and patterned upper castings. I included basement vents, light frames, lowered glazing and a darker base. The row 1 comparison shows the model still uses many bars where the guard has a large grey inset.
* At Angel 40 the pale roof deck now spans the recessed portions. The stair entrance and raised basement align with the towers in 0. The terrace close-up shows the same excess railing density as 2.
* At Vladimir 31 I added pale window frames, basement vents, steps and patterned stair screens inferred from the same construction family. These break up the previously uniform base. The location of its entrances, railing treatment and distribution of enclosures are contextual. I did not see enough of this building to transfer the exact pattern of glass panels from Angel 2 and 40.

## Pass 6 on four sites

Run `.venv/Scripts/python -c "from tools.family_cycle import run,family; m=family(129);m.PLANS={k:m.PLANS[k] for k in (m.M37,m.V13,m.A2,m.A40)};run(129,6)"`. Explicit stage selection is required for these revisions. Direct calls default to stage 5.

* At 37 I moved the entire upper terrace assembly to the front of the projecting panel and increased its depth. The detail now shows glazing behind each open parapet. The width and setback of the brown panels remain estimates.
* At Vasko 13 each paired loggia now has a proper dividing wall with separate door panels and independently enclosed halves. The entry view shows the two doors clear of the divider. I inferred the rear division and cannot match every screen behind foliage.
* Angel 2 now has broad grey guards framed by thin rails, with a narrower doorway and an adjacent light behind. The guard reads as one continuous panel in 1. Its opacity and exact finish are uncertain.
* Angel 40 received deeper versions of the same guards and an additional enclosure on an intermediate level in each module based on 0. The open and enclosed units are distinct in the comparison. Their repeated layout is an approximation.

## Checks and confidence

I examined all 39 local comparison sheets, the source grids and the rotated overhead crops. Stages 3 onward render every assigned camera. Stages 1 and 2 render the three selected rows and synthetic views. ANGLE reported the RTX 4070 Laptop GPU. These comparisons do not remove camera calibration error or establish surveyed dimensions.

At pass 5 for seven sites and pass 6 for four, I tested native dimensions at changes 2, both limit corners and crossed width and depth variants at changes 4. All 55 builds produced finite box coordinates and no isolated rows reported by `tools.check_jane_attachments.isolated`. All 28 earlier nominal row sets still matched their retained generators after pass 5. All 35 nominal sets still matched after pass 6. This is a contact and repeatability check. It cannot certify clearances, transparency, watertight roof intersections, code compliance or actual use of the interior. Roller blinds, enclosure choices and equipment vary deterministically. Counts and exact placement outside the photographed portions are inferred.
