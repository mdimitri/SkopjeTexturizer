# Star Aerodrom | family 122

Reproduce the individual sheets using .venv/Scripts/python -m tools.family_cycle 122 STAGE with stages 1 through 5. Images are local at overfittedExports/renders/star_aerodrom/family122_ID_STAGE.jpg. The inventory centroid anchors each building. All dimensions above grade are interpretations. The school and apartment building with the same house number are distinct sites. No signage is used.

## 1 to 2 | silhouettes and plan

* 284742281, rows 1, 3 and 0. The bounding box missed the warm upper storey and raised gable ends. Added a darker top wall and pitched roof.
* School at Macukovski 4 / 476196276, rows 0, 13 and 23. The baseline filled open ground between the school wings. Restored eight abutting sections including the long rear block, central links and sports hall. Only exterior runs receive windows.
* Macukovski 2A / 284663564, rows 1, 0 and 6. The baseline was too pale and lacked the grey upper slopes. Introduced a warmer envelope with a shallow gable.
* Mitrev 27 / 284663579, rows 6, 2 and 11. Added the missing dark green-grey hip and reddish end fields.
* Macukovski 4 apartments / 236535214, rows 7, 10 and 12. Added the red roof above the pale wall seen through trees.
* Macukovski 6 / 236535215, rows 2, 7 and 13. Added a darker warm roof with a peach-tinted wall.
* Mitrev 24 / 284663576, rows 12, 1 and 13. Kept the five registered levels and added the pale hip over cream walls.

## 2 to 3 | relief and openings

* 284742281. The flat end lacked the two stacked balconies below the upper ledge. Added terraced bays and the horizontal transition.
* 476196276. The wings read but the solid orange wall still had domestic windows. Inserted concrete uprights and beams, larger classroom windows and transoms. Removed openings from the hall gables.
* 284663564. The featureless face in row 1 lacked the high stair towers and grouped terraces. Added three towers with coloured central inserts and two vertical strips of glazing.
* 284663579. Openings pierced the full width of the brick corners. Kept blank corner fields around the end grid. Introduced terrace bays on the long runs.
* 236535214. The long wall lacked the projecting terraces seen near the end. Added terrace stacks and three stair shafts using the neighbouring blocks for context.
* 236535215. Row 2 showed deep upper projections. Added three-storey oriels, shaft stacks on the long side and balconies at the end.
* 284663576. Added the missing glazed stair strips seen in row 12, flanked by terraces.

## 3 to 4 | entries, stair towers and railings

* 284742281. The long wall had no visible point of arrival. Added portals with glazing, handles and hoods. Positions are inferred.
* 476196276. The classroom frame continued uninterrupted at grade. Added entrances at the long exposed teaching and circulation runs.
* 284663564. The stair glazing was missing the rounded head, divisions and door beneath the hood. Added curved glass heads with red infill, divided the glazing and modelled the portals.
* 284663579. The end missed the distinctive dark window guards. Added bars and cross rails and a central entrance on each long face.
* 236535214. The stepped window surrounds in row 10 were absent. Added white belts and uprights on the ends and door assemblies at the stair bases.
* 236535215. The end terraces were square. Rebuilt the slab and guard as curved meshes. Added doors below the shaft strips.
* 284663576. The stairs had solid blank bases. Added paired glazed doors with hoods and divided the tall upper windows.

## 4 to 5 | roof systems and local variation

* 284742281. The roof lacked the bent profile in row 1. Split each pitch into a shallow top and steep eave section, then added transverse dormers and vents.
* 476196276. The south wing ridge ran across the building and had no dark panel array. Turned the ridge along the wing and set panels directly onto its sloping face. Added the hall roof upstand and two strips of roof glazing.
* 284663564. The roof was uniformly grey, missing the repeated edge projections. Added independent dormers, changed sheet tones, added vents and varied guard details.
* 284663579. The long edges were plain where the tile has small repeated projections. Added gabled dormers, vent crowns, shutters and supported appliances.
* 236535214. Red roof fields lacked the large pale repairs on the right. Divided each slope into fields, added vents and introduced some glazed terrace conversions.
* 236535215. The tile showed brown changes and a dark patch absent from the continuous red roof. Divided it into separate fields and added vent crowns and selected local coverings.
* 284663576. The pale hip continued through the darker left field. Split that area off with its own gable and separating wall. Added the raised hood profile at stair entrances.

The pass 5 close-ups revealed that the first set of arch faces at 2A was back-facing and some rows of apartments had condensers repeated at every window. I corrected the head orientation and changed how the fixture variation depends on the bay and floor. I rerendered and checked the corrected results.

## Final observations

* 284742281. The bend and stacked end balconies read. The upper fenestration is more regular than row 1 and entrance positions remain uncertain.
* 476196276. The long ridge and panel rows are present. The concrete frame and infill reflect the apparent construction state in the imagery. The fence obscures the lower openings. Final finishes, wing heights, panel function and linking roofs are uncertain.
* 284663564. The red stairs have visible glazed arched heads in row 6. The twin canopy layers and repeated terrace enclosures remain approximations.
* 284663579. End grilles, cladding and dormer silhouette are visible. Tree cover limits confidence in the long walls and dormer count.
* 236535214. The stepped pale end and separate roof fields read. Stair glazing and deck spacing on the long runs are inferred from the neighbouring series. The tile does not establish exact repair boundaries.
* 236535215. There is a curved upper terrace above the end projection. The actual curved run is wider in row 2. The opposite end, lower recess and exact shaft rhythm remain uncertain.
* 284663576. The lighter hip and darker end are visible. The door hood is stepped and the wall between roof fields is an assumption. Individual shutter states are illustrative.

## Validation

I inspected each of the seven individual sheets after each pass. All 28 successive native geometry changes were distinct. All 28 native geometry lists from passes 1 through 4 were unchanged from the saved stage 4 generator. The stage 5 geometry and fixture checks covered native dimensions at change level 2 and both width limits crossed with minimum depth and levels and with maximum depth and levels at change level 4. All 35 cases had positive dimensions, finite nondegenerate mesh triangles and zero isolated fixtures reported by tools.check_jane_attachments. The tests do not establish watertight roof intersections or accurate unseen details.
