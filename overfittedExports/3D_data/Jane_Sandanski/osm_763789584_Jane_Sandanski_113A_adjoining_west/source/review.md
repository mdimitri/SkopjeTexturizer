# Jane Sandanski 113A and adjoining sections | Family 14

Provisional review. The inventory assigns four separate OSM IDs to this group. Only the eastern
parcel has a confirmed number. The numeric catalog key 113 denotes Jane Sandanski 113A. The
other keys are way numbers. Do not assign those as street numbers.

|Local key|Way|Local dimensions, m|Levels, including shops|Primary camera rows|
|---|---|---|---|---|
|113|osm_38004669|25.36 x 26.44|6|3, 7, 0|
|763789586|osm_763789586|23.012 x 12.952|5|1, 0, 2|
|763789585|osm_763789585|23.012 x 13.416|6|3, 4, 6|
|763789584|osm_763789584|16.738 x 26.32|6|3, 1, 10|

## Registration and ownership

I screened 12, 9, 7 and 12 assigned views respectively, including repeated frames and photographs
of nearer structures. The camera indices above are zero based. The complex has a shared rotation
of 36.3 degrees. The boulevard is +Z and the parking court is -Z. The east parcel centre is the
local reference. Approximate relative X/Z coordinates from inventory centroids are 0/0,
-24.183/+6.717, -24.197/-6.467 and -44.066/-0.002 metres. This puts 586 and 585
back-to-back on a common 23 m edge. The native-width models snap their two long party
lines to x = -12.68 and -35.692 m, and the front/back split to z = 0.24052 m.
These small per-parcel corrections are baked into the local geometry from stage 3 onward.
The shared angles and original geographic centroids stay unchanged.

The colour transition to the dark western frontage falls inside the western way. With native
widths, approximately 6.86 m of the paired loggia pattern continues into that way. Western
and central modules use the same floor datum and pitch. The western extension has different
numbers of storeys on its two faces. All parcel backs against another wall remain solid.
Each contact sheet also shows views of an isolated section. Read the street comparison on
family14_assembly_4.jpg to include the adjacent sections. Some old images taken during
construction show an exposed flank of 113A with an empty lot. I used the photographs and
roof tiles that include the adjoining buildings for the present-day interpretation.

## Inspection and changes

1. Reconstructed the two ends and recessed central street wall. Set the main storeys
   behind a 3.96 m shop base at 2.95 m spacing. The assembled render showed the step
   and paired loggias. Camera 0 at 113A exposed the empty east end and the continuous
   flat red roof. Cameras 1 and 3 of 584 showed missing lines and a recessed rear balcony
   stack. The central open bays lacked the vertical brown screens visible from both sides.
2. Added east-facing loggias, split 113A into a recessed penthouse and supporting walls,
   and fitted a shallow curved roof in twelve facets. The repaired red side faces the
   parking court. The modern sections received opposing shed planes and paired balcony
   screens. The western end gained panel joints and a fifth residential loggia row
   on its rear. The assembled oblique review still showed an uninterrupted shop strip,
   overly wide east balconies, missing rooftop equipment and no resident alterations.
3. Subdivided the eastern return into smaller bays and added upper windows, an overhang,
   roof seams, a service room and vent stacks. Split the ground-floor glass into entrances,
   shuttered cells, piers, transoms and canopies. Added shade rollers, alternating blinds,
   condensers and balcony enclosures. The western dark panel return now has service
   openings and the lighter inner portions share roof flashing and vent groups.
   No logos or commercial names were modelled.
4. The default stage now uses the western roof diagonals, detailed entrances and
   resident alterations. The following refinements remain independent of stages 1-3.

### Refinement by parcel

- **113A.** Camera 0 shows projecting loggias on the end and a blue shade. I added
  full upper deck returns on both sides of each projecting section and tied shades
  to the slab above. The end shop has a framed entrance, two step heights and a light
  under its canopy. Cameras 3 and 7 show repeated window roller boxes and condensers.
  Added paired brackets to support the equipment and a folded edge under the gutters.
  Inspection of the assembly showed the drains continuing straight down outside the
  recessed shop line. They now turn under the first floor and descend on the shop wall.
  The transverse vault, pale front and red rear roof fields remain from pass 3.
- **763789586.** Camera 1 shows dark balcony screens interrupted by vertical
  brown panels. The lower front wing now has individual guided blinds and planters
  clamped to the rail. The sloped roof receives edge flashing and drain shoes.
  The street shops have separate transoms, kick plates, door sidelights, intercoms
  and canopy lamps. Advertising is omitted.
- **763789585.** Cameras 3 and 4 show taller rear bays above a commercial arcade.
  The same balcony modules respond independently to resident changes. The taller
  section carries counterflashing where its exposed wall meets the lower roof.
  Canopies project 2.12 m at the parking court and 1.96 m at the boulevard. These
  depths are estimated from context.
- **763789584.** In plan the tile shows diagonals toward a central ridge, especially
  at the southwestern and northeastern corners. Replaced the two continuous slopes
  with four hip faces, a short ridge, folded hip caps, two gutters and side verges.
  The two neighbouring sheds step down at different levels. Their turned aprons
  meet the taller wall. The two paired loggia runs still cross the parcel boundary
  in the assembled view. The service room and two flues retain estimated heights.
  The exact drainage path and hidden roof junctions are inferred.

The stage 4 joint review contains 42,178 triangles across the four parcels and 394
lighting channels. The individual counts are 17,616 for 113A, 6,520 for 586,
7,696 for 585 and 10,346 for 584. The detail views expose the shop fronts,
balcony fittings and roof from each side. The two middle sections retain
intentionally blank walls facing the other parcels.

## Reproduction and limits

Run these commands from the repository root. Each produces individual inspection sheets
and a joint street and overhead comparison under overfittedExports/renders/jane_sandanski.

    .venv/Scripts/python -m tools.family_cycle 14 1
    .venv/Scripts/python -m tools.family_cycle 14 2
    .venv/Scripts/python -m tools.family_cycle 14 3
    .venv/Scripts/python -m tools.family_cycle 14 4

The build interface accepts width 14-54 m, depth 10-38 m, 3-20 levels and changes 0-4.
These are independent geometry edits. Non-native edits do not move adjacent OSM parcels.
Resizing one section in isolation should therefore be evaluated as an independent asset.
The generator retains party-wall assumptions on those variants.

The 324 native/minimum/maximum size, level and resident combinations had finite values,
positive box dimensions and matching roof vertex and colour counts. The fixture screening
tool found no isolated tagged fixtures at native dimensions with changes 0, 2 and 4.
For stage 4, repeated these checks and screened four additional high-alteration variants
per parcel at widths/depths/levels of 14/10/3, 14/38/10, 54/10/10 and 54/38/20.
No tagged fixture was flagged. Compared stages 1-3 against their previous rows at the
native, minimum and maximum size presets. All 36 comparisons were identical.
Those automated checks do not certify collision clearance or construction dimensions.
The ground-floor entrances are partly concealed by trees and cars. Exact canopy profiles,
individual shutter positions, the unobserved far west elevation, vent counts, service
rooms and the roof curvature remain estimates. Camera comparisons retain positional
and perspective differences. No production export.
