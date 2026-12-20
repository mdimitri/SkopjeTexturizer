# Jane Sandanski | education and sports | family 29

Review assets only. All sizes in metres. Site origins remain the inventory centres, which are offset relative to the bounding rectangles. Rotation in PLANS is the local bearing in degrees. Front means local +Z, not necessarily the public entrance. Render each stage with .venv/Scripts/python -m tools.family_cycle 29 STAGE, replacing STAGE with 1 to 5. The comparison sheets are local overfittedExports/renders/jane_sandanski/family29_ID_STAGE.jpg.

## Limits of the imagery

* School 179484774. Rows 3, 11 and 4 sample different front positions. They resolve pale eaves and long windows against red masonry. Planting and parked cars obscure the thresholds. Back and courtyard details are inferred.
* West kindergarten 475240711. Rows 0 and 4 are nearly the same position, looking from local -Z and -X. Row 9 is a second position. The taller green residential building to the right is a separate property. Only part of the coloured school frontage is readable.
* East kindergarten 488874778. Rows 0, 4 and 7 cover two distant positions through trees. Material and opening details have low confidence even where the roof footprint is legible.
* Sports facility 179484771. Rows 0 and 1 are distant and heavily obstructed. The third comparison is school row 5 looking past the school. The visible brick school frontage cannot serve as direct evidence of hall windows. The sports tags include building=yes and leisure=pitch.

## 1 to 2 | massing

* School. The baseline erased the entire left yard, both internal courts and the low front range. Replaced the slab with ten attached volumes, opening the two interior voids from roof evidence. Kept red masonry and larger panes at the street.
* West. The unbroken tall rear wall in row 4 conflicted with the visible low wing. Separated the low left pavilion, a jogged link and stepped end blocks. The link position follows the overhead approximation.
* East. The baseline roof was a rectangle, missing the south spur and deep opposite offset of the end bays. Added the short projecting pavilion, a connecting neck and the staggered rear and flank.
* Sports. A two-storey classroom grid contradicted the long central roof and side steps. Changed this to a double-height hall with high openings and two lower attached wings. The pale roof and dark panel pair support interpreting this polygon as enclosed. Native levels denote height equivalents.

Each exposed perimeter run excludes attached sections before laying out openings. The orthogonal plan is simplified from the survey and local tile. It does not claim surveyed interior rooms.

## 2 to 3 | roof structure

* School. Two courts read in plan but the roof stopped at a thin horizontal edge, unlike the steep pale cover in rows 3 and 11. Gabled the frontage and turned the ridges along the corridors. Rise is estimated, with a shallower cap on wide sections.
* West. The height step now reads at the left but the overhead subdivision into several light modules was absent. Added three slightly staggered central fields, independent transverse roofs and darker grey end covering.
* East. The forward bay became legible, yet the roof bore no resemblance to the red roofscape. Assigned terracotta slopes, separate connector and twin right-hand fields with stepped ridge.
* Sports. The side steps and high windows now read. The tile shows a long central ridge, while the model still had a flat lid. Added a longitudinal pitched span and smaller side ridges.

## 3 to 4 | occupied elevations

* School. The roof returns read above the yard. At the near camera the low face still had only double panes with no way in. Changed to broad white mullion groups, transoms, a concrete grid and dark two-leaf glazed entry to the low range. Kept a secondary door at the rear.
* West. The entrance close-up showed three identical windows on the small green pavilion. Replaced its middle bay with a sheltered door. Gave the sills coloured spandrels, suggested by glimpses of coloured trim.
* East. The tile now read as a red roof but the projecting bay was indistinguishable from the upper classroom elevations. Added a central door with a contrasting warm canopy, smaller modules and alternating panels. This is a kindergarten analogue, not recovered paintwork.
* Sports. The lower wing still terminated in two windows and a bare brick wall. Converted one bay to a sheltered entrance and added structural piers on the court envelope. Service access is inferred on the opposite end.

## 4 to 5 | individual residuals

* School. The entry and concrete grid appeared in the close-up but the tall face was continuous where photo 11 shows a narrow setback with solitary windows. Cut in that vertical and narrowed its windows. The court crossbar missed the dark rectangular field visible in plan. Added stepped banks following the roof slope. Panel dimensions and electrical function are inferred.
* West. The entrance was still a compact doorway with a shallow canopy, unlike the long free-standing cover seen to the right in row 4. Added the deeper covered approach across the pavilion with outer posts tied into the canopy. Its length and the connection to the porch are inferred.
* East. The close-up showed an isolated door in a plain bay. The fascia stopped before the end wall. Added continuous shelter over the short facade, projecting supports and red return trims under the gables. This detail is a contextual proposal, since the trees mask those returns.
* Sports. The roof views were missing the pair of dark banks seen to one side of the ridge. Added two groups on the local +X slope and a stronger band below the high windows. Added low intake grilles to relieve the exposed blank side. Grille location and services are hypothetical.
* The changes control now drives a deterministic selection of window coverings. It does not attach residential balconies or household fixtures to education buildings.

## Final inspection and tests

Inspected the four comparison sheets after each pass. Also reviewed school 5_11, west 5_22, east 5_17 and sports 5_13 at larger scale. The school now shows a narrow setback with one window per level. Its street roof still reads shallower than in the photograph, and the isolated view exposes more wall than the trees allow. West has four posts aligned outside the glazed door, but the colour and exact column spacing remain approximations. East shows a sheltered row and a smaller central projecting canopy. It is not possible to confirm a matching entrance through the foreground trees. The two dark roof banks are distinct on the sports hall. The lower side connections are simplified and no details of an indoor court were reconstructed.

Stage 5 native review meshes have 24,324 triangles at the school, 14,448 west, 13,164 east and 3,388 sports. Bounds are 18 to 125 m width, 18 to 110 m depth, integer levels 1 to 5, changes 0 to 4. Tested all four native defaults and width/depth/level triples (18,18,1), (125,110,5), (125,18,1), (18,110,5) at changes 4. All 20 returned positive box dimensions, finite nondegenerate roof triangles and zero isolated items under tools.check_jane_attachments.isolated. Native stages 1 through 4 were compared against the pre-stage-5 generator and matched. These tests do not certify every connection or floor layout. No production package generated here.
