# Star Aerodrom, towers and brick apartments

All numbers passed to the generator are OSM building IDs. Source indices are zero-based in the local Star Aerodrom inventory. Local images and satellite crops belong under `overfittedExports/renders/star_aerodrom`. The stage contact sheets are `family105_<id>_<stage>.jpg`. Regenerate from the project root using `.venv/Scripts/python -m tools.family_cycle 105 1` and repeat for 2, 3, 4 and 5.

| Address | ID | Rows | Comparison indices | Width and depth in metres | Modelled levels | Bearing |
|---|---|---|---|---|---|---|
| Jane Sandanski 76 |136173361|10|9,3,2|20.55 x 17.80|17|307.60|
| Jane Sandanski 13 |970921471|22|6,7,10|88.40 x 20.80|9|33.85|
| Vladimir Komarov 29 |127517683|19|18,1,3|61.90 x 39.50|7|301.40|
| Kosta Novakovikj 42 |127517690|18|14,5,16|71.80 x 16.40|5|211.00|
| Vladimir Komarov 25 |127517713|18|2,3,10|76.80 x 15.20|5|213.00|

Only 76 has a recorded level count. The other four use estimates. I compared the camera positions in the local building axes while checking the individual headings. Different rows sometimes share a camera origin, and several are duplicates.

* At 76, 9 shows the entrance and 3 faces the narrow rust-coloured side of the centre tower. The nearer towers in the same frame are separate footprints, including the 15-storey neighbour offset approximately 35 m in both axes.
* At 13, 6 reverses the order of the two facade treatments compared with 7 and 10. The charcoal base continues all the way around the end in 5. The abrupt change from red piers to pale angled balconies occurs inside one mapped object. Signage and advertising are excluded.
* At 29 the projecting return has narrow grey-edged balconies in 1. View 18 has the clearest end skyline and 3 shows a gabled addition through trees. The playground is outside the building.
* At 42 I used 14 to identify the sunken entrance between the two red wings and 5 for the horizontal concrete bands. Nearly all opposite-side views are dominated by vegetation.
* At 25, 1, 2 and 3 show a tall glazed bay among brick panels. The low road-side glimpses in 6 and 10 are useful for the raised foundation. In 7 the bright red building across the street lies outside the target. Roof shape and the positions of doors beneath the trees carry more uncertainty here than at 42.

## Baseline to pass 2

* At 76 the plain box in camera 9 had no recess. Two cream wings now flank a recessed rust-coloured core and raised base. The gap matches the front ordering better. The side was still a uniform grid despite the two red stacks in 3.
* At 13 the single red box failed even the material boundary in 6. I separated the two apartment volumes in depth and colour over a continuous projecting charcoal podium. In 7 and 10 the base is still a blank band without shops.
* At 29 the first rectangle filled the open spaces at the street ends. Four connected sections now follow the opposing returns of the OSM polygon. The outline reads from overhead, although the entrance face in 1 still resembles an office wall.
* At 42 I used the roof gaps and central recess in 14 to replace a straight slab with four broad sections alternating with three narrower links. The main recess is now physically cut back. The two rows of generic openings above the stair were too wide.
* At 25 the first rectangular plan ignored the multiple roof necks. I used slightly longer bays and narrower links than 42. The overhead view now reads the four blocks. From 2 it still lacked glazed verticals and the pale floor lines visible through foliage.

## Pass 2 to 3

* At 76, views 2 and 3 required two long balcony stacks on the narrow end. I separated them with a projecting white spine and selected rust balcony panels. The entrance elevation has paired openings, central terraces and two short groups of projecting balconies on the flanks. The top still ended in a dark plate.
* At 13, the earlier smooth elevations missed the difference between the strongly vertical red half and the white staggered half. I modelled brick piers and inset openings on the red side, then alternated the splay of slab fronts, parapets and rails on the pale side. View 10 shows more depth but there was no roof-edge screen.
* At 29 the main projecting face needed the grey balcony column visible between the trees. I put a stack within the raised concrete floor bands and distributed companion stacks on the longer wing. The street end in 18 was still a flat window grid without the rounded top.
* At 42 I replaced the narrow connector windows with paired vertical slots and separated outward balconies from the principal openings. Horizontal floor edges now return around the sections. The stair base remains a solid wall in 14.
* At 25 the wider bays now alternate between wall openings and darker enclosures. Pale horizontal bands and edge posts separate the terracotta sections in 2. At roof level the rendered plate still had none of the pale and red patchwork in the tile.

## Pass 3 to 4

* At 76 I placed a raised service head between two low hips with paired vents. This picks up the central roof rectangle and diagonals visible on the tile. The tall roof is displaced in the satellite image relative to the OSM centre, so I used its internal shape without applying that displacement to the model. The central recess in 9 still had a solid ground wall.
* At 13 I replaced the dark plate with a pale deck, parapet, grouped boxes and fine perimeter outriggers. The open grid now shows above the wall in 7. The service lids are more regular than the roof crop. The shop band remained entirely blank.
* At 29 the hooked skyline now has a hip and gable over the broad end, a rounded pale head, two cross-gables and red roofs over the transverse return. These brought out the peak changes in 18, although the rounded head still read as a small isolated feature.
* At 42 I separated the flat covers and raised four service heads. The differing finishes and smaller vent group on the first section are visible overhead. The base still had no raised entrance landing.
* At 25 the dark red patches appear on only part of each roof. I used adjacent sloped coverings, shallower connecting roofs and smaller transverse folds. The silhouette is closer to the staggered top in 10, but the openings below lacked frames and individual details.

## Pass 4 to 5

* At 76 the ground wall now has a door under a projecting rust roof, a raised landing and side handrails. Individual enclosures and blinds break up the centre and the side stacks. The entrance and flanking short balcony runs are easy to distinguish in 9. The stair is simplified to the building frontage and excludes the second flight across the lawn. The side window groups remain more regular than in 3.
* At 13 I split the podium into dark recessed panels on the less transparent side and glazed shop bays elsewhere. I built solid red infill between selected upper piers. The first detailed view still had red piers across the entire left end facing the boulevard. I rebuilt this part as a warmer, flatter brick field with slit openings. The right section has individually angled solid slabs with darker front guards. The roof-edge lattice is inferred, and the shop units, metal panels and balcony reversals are an approximation.
* At 29 the rounded roof head now sits above a second framed glazed band. I added basement lights, raised steps, divided frames, equipment and enclosed balconies. The initial oblique still showed a tall bare return, so I carried the floor edges and a more limited window rhythm around exposed parts of the wing. Glimpses through the trees do not establish the positions of every upper balcony or all doors.
* At 42 I fitted raised stairs inside the recesses, introduced shutter variation and modelled the basement lights. The central column initially stood in front of one pair of door leaves. I divided the opening into separate glazed entrances on either side of that support. The central approach in 14 guided the design. Other entrance positions are inferred from equivalent massing.
* At 25 the dark glazed bays and individual panes now sit above low basement lights. The links gained separate landings and doors, following similar geometry at 42 without the centre post. The principal facade is still heavily occluded, so the detail on the far side is a contextual proposal.

## Checks and boundaries

| ID | Width m | Depth m | Storeys |
|---|---|---|---|
|136173361|14-38|14-32|7-28|
|970921471|52-127|16-36|5-16|
|127517683|44-87|32-54|4-12|
|127517690|26-114|12-32|3-12|
|127517713|26-114|12-32|3-12|

Dimensions are generator ranges. Adjustment changes the number of openings, terrace stacks or linked sections as appropriate. Alterations from 0 to 4 affect enclosure, shade and equipment patterns. I retained the original survey camera on each sheet. Differences in distance and crop, most visible on 29's end view, limit pixel alignment. Roof slopes, the functions of rooftop boxes, cladding shades and hidden details are estimates. No advertising or named shop panels are included.

I tested each native stage 5 recipe at alteration setting 2 and four synthetic edits at setting 4. These use minimum dimensions and storeys, maximum dimensions and storeys, minimum width with maximum depth and nine levels, and maximum width with minimum depth and eight levels. All 25 builds returned finite box values and passed `tools.check_jane_attachments.isolated(..., details=True)`. The box screen excludes triangle assemblies such as roof slopes and splayed terrace fronts. It cannot certify watertightness, concealed junctions or every combination. All 20 native outputs at passes 1 through 4 compared equal to the respective original generator outputs.
