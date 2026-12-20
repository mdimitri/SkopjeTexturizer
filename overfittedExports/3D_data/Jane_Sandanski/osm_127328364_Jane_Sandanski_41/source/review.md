# Jane Sandanski park housing | Family 23

This is a review set. Each model retains its OSM identity. In particular,
43 in this set is osm_284497930. Another address record, osm_127328367,
also uses 43. Do not combine their observations by house number.

## Survey geometry and visibility

The axes were obtained from the long polygon edges projected in local
metres using 111319 m per latitude degree and 82727 m per longitude degree.
Local positive Z on 37, 39 and 41 points toward the shared parking area.
The local Z axis of 43 instead follows its own footprint orientation.
Heights assume a 0.48 m raised floor and 2.86 m per tagged storey.

|Address|OSM way|Width x depth|Storeys|Heading|Rows shown|
|---|---|---|---|---|---|
|37|127328365|53.57 x 21.48|6|-54.19|0, 11, 6|
|39|38003211|58.87 x 28.59|6|-51.67|7, 5, 0|
|41|127328364|56.86 x 19.96|4|-54.40|1, 3, 7|
|43|284497930|29.47 x 16.28|4|35.11|1, 0, 3|

Screened all 14, 31, 8 and 7 rows respectively as contact sheets. Reviewed
nearby candidate angles by checking cameras within 80 m of each centre,
less than 34 degrees away from its bearing and grouped in 4 m bins.
None supplied a clear full additional face. No foreground pixels were
merged with the target. Each roof was inspected separately in local axes.

- **37.** Rows 0 and 11 show a pale wall, balcony fragments and green trim
  through foliage. The roof resembles 39, with different finish patches.
  Their centres are about 81 m apart. The similar roofs do not identify
  the same building.
- **39.** Row 7 gives the strongest direct evidence above a small utility
  structure. The upper horizontal slabs, white walls, projecting dark
  eaves and at least one glazed enclosure are visible. Row 5 shows part
  of the exposed flank. Avoid treating the utility structure as an entrance.
- **41.** Views across the parking area run through the nearer buildings
  and trees. The tall white building in row 0 is not a four-storey facade
  of this footprint. Facade treatment is inferred with low-rise context
  from 21 and 23 and the local roof. Use overhead shape for review here.
- **43.** The road in the supplied views lies about 65 m from the centre.
  Intervening buildings and trees block the facade. Pitched divisions,
  dark vent positions and the short two-section span follow this tile.
  Windows, balconies and entrances are contextual.

## Baseline to pass 2

- 37. The simple bar omitted the wider end roofs. Moved the left end
  forward and set the central sections back to approximate the tile.
- 39. The rectangle filled a large exterior notch. Four intervals use
  the distinct returns of the OSM polygon, including the off-centre
  origin. The left arm now projects in front of the centre.
- 41. The roof in the tile has a shallower centre back and a wider
  forward middle. Reversed the direction of the step relative to 37 and
  used its own two end lengths.
- 43. The single continuous edge missed the landings. Split the compact
  body into two paired sections with shorter central strips.
- Added sheltered entrance recesses, narrow door bays and outward
  balcony slabs. At this pass the rails were still solid panels.

## Pass 2 to 3

- 37. The stepped plan now reads overhead, but the neutral flat cap
  contained none of the darker green/grey changes. Applied a local palette
  to the slope fields. The raised heads are interpreted as stair access.
- 39. Very narrow panels near the change of depth squeezed an entire
  landing into a short bay. Simplified the transition at this width and
  used a wider stair. The exposed green roof edge and low open guards
  follow the upper floors seen through trees in row 7.
- 41. Pass 2 lacked the lighter forward strips and right-hand patch.
  Moved the ridge along local Z, split the field finishes and added
  separate short caps over the landings.
- 43. The unbroken neutral roof hid the small reddish grey repair on
  the front left. Added that separate field and an asymmetric ridge
  position. The low loggia projection uses the same smaller depth as 41.

## Pass 3 to 4

- 37. The oblique revealed unbroken blank side returns and no enclosed
  balconies, while the branches in camera 0 reveal dark strips between
  the white slabs. Added selective infill on the slab, white corner
  jambs, glazing and caps. The enclosure indices are conjectural.
- 39. The central recess had an uninterrupted side wall and identical
  open balconies. Paired small service windows now occupy the extended
  return. Openings are restricted to sides projecting more than 4.2 m
  beyond the neighbour. Introduced glazed infill on the penultimate
  floor, following the general appearance of row 7. The exact apartment
  location is uncertain.
- 41. The central light strip blended into its roof. Split off a lighter
  apron on the two middle sections at native dimensions. End panels now
  include horizontal joints and small flanking windows.
- 43. The paired entries read as flat glazing and the eave was too
  uniform. Introduced a separate lower apron, projecting canopy caps
  above the doors, pale flanking jambs and bracketed lights. Equivalent
  door details on all four sites are inferred residential assemblies.

## Pass 4 to 5 and remaining checks

- **37.** Tall windows were unshaded and the roof stopped at a thin
  edge. Added deeper green eave returns on the two middle sections,
  seam strips, sill projections and white blinds. The oblique now
  separates the inner bays, but the left side in camera 11 remains
  more heavily fenestrated than the visible wall fragment.
- **39.** The narrowed rear shoulder from the footprint was lost when
  rebalancing stair widths. Added an extension behind the solid outer
  room of the first section with its own opening stack. Replaced the
  previous glass behind it and introduced the deeper green edge visible
  near the upper floor. The return is approximate and the actual
  sequence of exposed slab lengths needs a clearer view.
- **41.** The open faces resembled the taller group too closely and
  roof penetrations were sparse. Added pale floor bands, restrained
  shades and a second vent in a central field. The low oblique now
  separates horizontal floor lines. The centre roof is still simpler
  than the tile and the facade remains unverified.
- **43.** Single vents did not reflect the small clusters near the roof
  centre. Paired the flues, added flashing, warm awnings, glazing bars
  on enclosed balconies and rail-mounted planter boxes. These break
  up the regular grille. The exact material on the darker left patch,
  access path and lower window pattern are unknown.

The four models share gutter and pipe attachments, door hardware, side
rails and intermittent bracketed condensers. The distribution is a
repeatable design choice. It is not a record of actual residents.

## Reproduction

Run `.venv/Scripts/python -m tools.family_cycle 23 1` through
`.venv/Scripts/python -m tools.family_cycle 23 5`. Local sheets are
`overfittedExports/renders/jane_sandanski/family23_<number>_<stage>.jpg`.
Stage 5 is the default. Compared all 16 earlier native results to their
respective generator versions. All matched. Stage 5 renders used the
RTX 4070 Laptop GPU. No production packages were generated.

|Address|Triangles|Independent glazing channels|
|---|---|---|
|37|46,180|350|
|39|41,880|348|
|41|34,132|249|
|43|16,916|132|

Valid widths are 20 to 130 m, depths 14 to 36 m, integer levels 3 to
20 and alterations 0 to 4. Tested the four native designs and six
variants per design with maximum alterations. The (width, depth, levels)
triples were (20,14,3), (130,36,20), (130,14,3), (38,14,3), (69,14,3)
and (20,36,20). Positive box dimensions and finite nondegenerate roof
triangles passed. Fixture screening reported no isolated fittings in
the 28 cases. These checks do not certify every possible intersection.
Widths below 38 m simplify the long plans. On 39 the full interval
pattern is available above the narrow-layout threshold at 69 m.
