# Star Aerodrom 120

Review only. From the project root run `.venv/Scripts/python -m tools.family_cycle 120 1` then change the final argument to 2, 3, 4 and 5. The comparison sheets are local at `overfittedExports/renders/star_aerodrom/family120_<OSM ID>_<stage>.jpg`. The angles are local renderer bearings. Camera rows are zero-based in the Star Aerodrom inventory.

| Site | ID | Assigned views | Sheet rows | Nominal span in metres | Vertical units | Bearing |
|---|---|---:|---|---|---|---:|
| St Elijah church |179607964|9|0,1,6|22 x 14.1|5 height units|2|
| Jane Sandanski 36 |136172521|27|9,23,20|100.6 x 28.3|8 tagged|304|
| 23 Oktomvri 38 |127517696|24|2,15,22|120.9 x 18|7 estimated|33|
| Angel Dimovski 8 |127517685|23|15,5,4|121.1 x 16.9|5 estimated|301|
| Jane Sandanski 32a |284497916|21|6,15,19|81.5 x 35.8|3 tagged|7|
| Car park |189887857|18|4,13,10|42.8 x 28.3|4 visible|37|

## Evidence boundaries

* The stone church sits behind the cream building with a tiled red roof in 0 and 6. The distant bell tower is separate. Church height controls the vaults and drum together. There are no five stacked floors.
* At Jane 36 a lower building across the path on the right in 9 is separate. Row 20 shows the nearby short end. Row 23 looks back from across the same end at an oblique angle. Row 0 shows glazing in red frames under the far end of this block.
* The street entrances of 23 Oktomvri 38 face local negative Z. Rows 2, 14 and 15 show a repeating projecting bay above the entrance. Rows 11, 20 and 22 show the broader projecting end beneath a gable. The red-sided building across the alley in 11 is separate.
* At Angel Dimovski 8, 15 shows five occupied tiers above the exposed base, rather than six. Row 5 shows steps and an adjoining passage between the brick bays. Row 4 shows the other side. The two apartment estimates above were revised after the first framing renders, and I regenerated stage 1 for both.
* The low office at 32a is only visible through gaps in the trees. The pale residential block in rows 0, 1, 3, 4, 13 and 16 is in front of this site. Only the red lower colour, pale upper cladding and approximate front openings are tenable at street level. The aerial crop shows the roof much more clearly.
* The garage is tagged for two levels. Row 4 clearly shows three open levels above the ground access, under a glazed upper enclosure. Rows 3 and 13 confirm the yellow beam, side mesh screens and red eaves. The lower commercial structure across the lane is separate. I omitted all advertising.

## Baseline and pass 2

* Church. The reference baseline box even had windows at dome level. I separated the western low narthex, nave, projecting transept, polygonal east apse and octagonal drum. The rounded dome now reads east of centre in plan and the height looks plausible in 0. The horizontal roof below the drum misses the curves in 0 and 1.
* Jane 36. The mapped rectangle filled the setbacks visible in the tile. I inset eight independently positioned sections with a deeper offset at the ends. The silhouette is closer to the tile. The end in 20 still has small gridded panes all over it, where the image shows two central stacks.
* 23 Oktomvri. The baseline was too continuous. I divided the block into narrower wings and wider projecting central sections. In 22 the end has a visible change of depth. In 2 and 15 there is still no dark balcony rhythm and the repeated centres are offset from the doors.
* Angel Dimovski. The unbroken baseline had the right brick colour but entirely missed the slots. Six projecting brick units now alternate with deeper recesses on both faces. In 15 the centre of the wider units still has a uniform grid in place of paired terraces.
* Office. The baseline introduced three improbable rows of identical openings. I replaced those with red lower walls, a projecting pale upper volume and a red entry zone below the central aerial roof feature. In 15 the colour split is closer, but the end wall is entirely blank.
* Garage. The baseline was a solid block, without the open parking floors clearly visible in 4. I built a slab and pier structure with a central stair core and variable column intervals. The wide vehicle bays can now be seen from both sides. The edges are still without guards and the side wall lacks the two mesh panels.

## Pass 3, elevations and vaults

* Church. I added a broad transept vault, a narrower longitudinal vault and a lower curved western roof, with narrow lights in the apse. The intermediate curves now read in 0. I corrected the directions of the two end diagnostic cameras and reran them. They show a bare west wall and no windows on the drum.
* Jane 36. I reduced the short end to a projecting central strip with paired openings and made two different terrace types side by side along the long walls. The alternating pale, brown and red panels are now visible in 23. The roof remains one colour with no raised seams or chimney clusters.
* 23 Oktomvri. Using five larger repeated groups puts a central balcony above row 2's entrance and a narrow terrace either side. The two outer groups have broader window fronts towards the street. The assembled railings still lack their uprights and the roof has no return gables.
* Angel Dimovski. I paired the central terraces, with variable closures on either side, and added concrete bands and vertical frame strips. The silhouette in 15 now shows the two narrower projections. The ground landing in 5 is still a pair of windows.
* Office. The upper fascia now has vertical seams and a dark termination. Three glazed bays interrupt the lower end wall, inferred from the openings in 6 and the tagged use. The centre remains a solid red box. The two fields of dark roof panels are still missing.
* Garage. I added the repeated open guards between the piers, two mesh-like screen towers in the side elevation and yellow beams over the vehicle lanes. In 13 the panels now occupy the central section. The major gap is the missing top storey and red projection.

## Pass 4, roof junctions

* Church. I cut the drum visually into narrow lights with stone margins and horizontal dividers, added seams across the crown and modelled the small cross. The barrel surfaces now face outward. In 0 the dome and lantern read as separate volumes. The west-facing close-up still has no portal.
* Jane 36. I divided the uneven roof into coloured folded spans, with chimney pairs and a lower return over each short-end projection. In plan the two stronger red roofs are distinguishable. The smaller fields around them are more uniform in the model than in the tile. The ground still lacks the red-framed glazing in 0.
* 23 Oktomvri. I tied the repeating red ridges to broader cross-gables near the ends and narrow ones above the inner stacks. The side profile of 22 now rises towards the centre of its bay. There is still a ground-floor window below each terrace stack in 2.
* Angel Dimovski. Lower connector roofs now span the narrower passages beside six broader folded units. The different ridge widths read in plan. The native elevation still shows the deep setback completely blocked at grade in 5.
* I checked the apartment render geometry after the first roof run, corrected a misplaced function call that had left the three sets of roofs unchanged, and regenerated the pass before reviewing the results above.
* Office. I laid out two separate module arrays with four rows of paired strips and a projecting pale service enclosure between them. The placement matches the aerial crop much better. The roof remains almost level because the imagery cannot establish pitch. The diagnostic camera still faces a solid entry wall.
* Garage. The upper glass band, pale diagonal supports and projecting red truss now rise over the open decks. I added a narrow rooftop enclosure towards the rear, as in the tile. The eave stands out in 4 but the ground lacks a central lobby and kerbs. The roof surface is much cleaner than in the tile.

## Pass 5, entrances and occupancy

* Church. On the plain west face I placed two leaves behind a stone arch, a threshold, steps and two smaller apertures. Horizontal joints break up the warm stone along the flanks. The portal appears below the barrel as intended. It is an inference from the west approach, as the camera views do not resolve its ornament. The stone shades and metal seams are approximations.
* Jane 36. I used low covered entries below the paired terrace stacks and a red glazed front at each outer end, with white sills, shades and mounted compressors above. The doors now read individually at the base. The glazing in 0 supports one end directly. Its repetition at the other end and the number of entries remain uncertain.
* 23 Oktomvri. Raised stairs now occupy the space beneath the wide balcony stacks. Uprights connect the open guards to their slabs. My first check found 840 displaced pickets because their local terrace offset was missing. I fixed the offset and inspected the fresh renders. In 2 the stairs are visible between the side stacks. Their shot alignment and the variation in enclosures are approximate. The individual ramp visible in 14 remains unresolved.
* Angel Dimovski. There is now a real opening through the ground wall adjacent to the raised entrance, with a landing, railing and canopy. The diagnostic close-up shows daylight through the recess as in 5. How often the passage recurs elsewhere along the block is inferred. The windows still vary less than the infill in 15.
* Office. I inserted a framed vestibule behind a supported canopy, with glazing above and an edge strip around the roof. The doors now read in the entry close-up, but most are obscured in 6 and 19. The number of panes, exact office entrance and rear elevation should be treated as inferred.
* Garage. I added separate glazed entrance panels, concrete guides with low red rails beside the lanes, transverse grilles over the side screens, raised roof edges and two small vents. Row 4 shows the centre aligned with the narrow structural bays. The open decks still allow views through the entire building without internal circulation.

## Pass 6, garage only

Looking through the unoccupied floors from both long sides in pass 5 revealed that the open decks were discontinuous for vehicles. I replaced the solid intermediate slabs with pieces around two openings. Each of the three rises in the native design has two opposing ramps. The run is 26 m and the rise 2.854 m. There are flat landings at both ends, low side guards and kerbs. I shifted the core towards the middle to clear the back opening, and added underslung beams, lights and short white stripes. The side and front diagnostic views now show the sloped circulation behind the guards. The intervention is an inferred circulation scheme. The photos do not determine the real internal traffic layout, and this is not a drive-tested garage interior or a construction drawing.

For the additional garage review I ran the equivalent of the following from the project root. The selection edit lasts only within the renderer process.

```python
from tools.family_cycle import run, family
model = family(120)
model.PLANS = {model.G: model.PLANS[model.G]}
run(120, 6)
```

## Validation

I inspected comparison sheets for all six sites at each of passes 1 through 5, plus the garage at pass 6. Pass 5 includes 194 camera and diagnostic poses. The 24 native geometry lists from passes 1 through 4 were reproduced exactly using the revised recipe, and the garage changes preserved all five earlier native outputs. The detailed fixture check in `tools.check_jane_attachments.isolated` reported no remaining isolated fixtures at pass 5 in 30 builds. I tested each native size, both ends of all dimension ranges and both opposite width and depth extremes. The garage passed the same five size combinations again with ramps. These are geometric screening tests. They cannot establish exact hidden surfaces, vehicle clearance, interior accessibility or waterproof roof intersections. Attic contours, balcony closures, roller shades and condenser locations are hypotheses where covered by foliage or out of view. There are no branding assets in the models.
