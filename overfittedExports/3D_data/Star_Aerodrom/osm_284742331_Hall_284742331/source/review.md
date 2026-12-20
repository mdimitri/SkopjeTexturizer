# Star Aerodrom | family 116

Use .venv/Scripts/python -m tools.family_cycle 116 STAGE for each stage from 1 to 5. Per-building sheets are retained at overfittedExports/renders/star_aerodrom/family116_ID_STAGE.jpg. The inventory centroid anchors each building. Irregular outlines have been squared to local axes. Heights and levels are estimates. No advertising or source text is applied.

## 1 to 2 | silhouettes and plan

* 284742331, rows 6, 7 and 3. The plain rectangle missed the two red roof wings around a low field. Introduced a lower inset and warm peach wall runs.
* Bojmija 8 / 38001273, rows 6, 7 and 1. The tower block lacked the central red rooftop structure flanked by low grey slopes. Added both and split off the central top volume.
* Komarov 7A / 1176331801, rows 7, 9 and 2. The generic window grid extended right down to grade, missing the dark base and hip. Added a metal-coloured podium and dark slopes.
* Komarov 18V / 242205055, rows 5, 11 and 0. The bounding box erased the L-shaped setbacks. Used three aligned runs with separate pitches and red shop fascia.
* Garages / 1451078842, rows 4, 10 and 5. The baseline was too tall with domestic windows where the image shows low garages. Rebuilt as a 2.58 m shell with a shallow fall. The initial entirely blank shell had no lighting channel for the renderer. The revised pass 2 includes inferred high rear daylight slots to provide one. They are not confirmed in imagery.
* Makedonska Brigada 31 / 284663596, rows 8, 0 and 1. The generic grey box missed the warm brick colour and low roof. Changed both. Rows 0 and 1 are at the edge of the footprint and poorly framed in projection. They are retained for detail reference, not for estimating dimensions.

## 2 to 3 | use and architectural depth

* 284742331. The peach corner read, but the equal housing grid missed the dense rows in camera 6. Rebuilt with narrower window modules.
* 38001273. The roof projection read, but the tall grey-blue centre, flanking balconies and brown edges were absent. Separated those verticals, with projecting corner cladding.
* 1176331801. The dark podium was present but there were no alternating closed ochre bays or open decks in camera 7. Added cantilevered oriels and stacked decks.
* 242205055. The setbacks read but the walls lacked balcony projections at the corners. Added decks on the longer exterior spans.
* 1451078842. The street end read, but the long wall was still featureless. Added paired garage leaves on the presumed access side facing the lane.
* 284663596. Camera 8 showed stacks separated by red verticals. Added a spine and grouped terrace slabs.

## 3 to 4 | doors and ground level

* 284742331. Dense windows extended uninterrupted through the entrance in row 7. Added glazed doors with hoods and thresholds.
* 38001273. Two lower levels under the brown corners were blank and the centre continued as residential windows. Added shops, a divided office level and a horizontal shoulder.
* 1176331801. The podium was entirely blank at the corner visible in row 7. Inserted wraparound glass and doors while keeping the long blank side in row 2.
* 242205055. The red fascia sat over residential windows. Inserted commercial bays with repeated doors.
* 1451078842. The garage panels lacked hardware. Added hinge straps, pulls and lintels.
* 284663596. The raised spine had no door and the short end lacked the shop in row 0. Added a central portal and end shop with red fascia.

## 4 to 5 | roof reconstruction and local variations

* 284742331. The small group of roof rectangles in the satellite tile was missing. Added a cluster of three curb-mounted lights and framed the window rows with dark sills and lintels.
* 38001273. The lower roof shoulders ran continuously through the hip in the overhead. Added individual raised side decks, coping and stacks. Introduced local glazing conversions and suspended equipment on the walls.
* 1176331801. The dark hip was solid where the tile has a rectangular depression. Rebuilt it as four slopes around a bordered well with a lower deck. Added vents and changed the terrace fronts to glazed rails.
* 242205055. Two parallel ridges appeared over the shop wing despite a single main pitch with transverse dormers in the tile. Joined the slopes at one ridge and closed the exposed link. Added projecting dormers and replaced square deck fronts with semicircular slab and guard meshes.
* 1451078842. The single sheet roof missed the patch variation visible in the overhead strip. Added separate covering panels on the back portion and a gutter.
* 284663596. The plain pitches missed the short repeated masses on the back. Added broad raised caps, vents, brick courses, some enclosed terraces and local shutter changes.

## Final inspection and limitations

Reviewed each of the six sheets at every stage.

* 284742331. Three raised roof panels and the low inset read. Use of the panels as rooflights is inferred. The trees obscure the number of public entrances and west wing openings.
* 38001273. The central red cap and flanking shoulders now read. The narrow corner projections and podium geometry are simplified. Total storeys and concealed roof equipment are uncertain.
* 1176331801. The recessed roof and alternating ochre bays are clear. The central well depth is inferred. The image has additional grey oriels and larger windows than the reconstruction. The poster locations have plain cladding.
* 242205055. Camera 5 shows the curved deck sections over the red shopping strip. The return still has excess doors. Eaves, upper projections and dormer spacing are approximate.
* 1451078842. Hardware and strips of different roof finish are visible. The lane orientation and high rear slots are hypotheses. No attempt was made to reproduce painted lettering.
* 284663596. Raised cap rhythm and brick courses read in the overview. The projected rows 0 and 1 still clip into the shop canopy, so judge the body from row 8 and the obliques. The rear stair return and infill panels remain simplified.

The native geometry lists differed at all 24 changes between successive stages. All 24 native lists for stages 1 through 4 matched the saved stage 4 generator. The stage 5 geometry and fixture checks covered native dimensions at change level 2 and both width limits crossed with minimum depth and levels and with maximum depth and levels at change level 4. Garage height is fixed to a single storey. All 30 cases had positive box dimensions, finite nondegenerate roof and detail triangles and zero isolated fixtures reported by tools.check_jane_attachments. These tests do not establish watertight junctions, exact registration or support for untested edits.
