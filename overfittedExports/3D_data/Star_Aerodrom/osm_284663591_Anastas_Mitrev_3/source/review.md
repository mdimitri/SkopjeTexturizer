# Star Aerodrom | family 110

Use .venv/Scripts/python -m tools.family_cycle 110 STAGE with stages 1 through 5. Per-building sheets are at overfittedExports/renders/star_aerodrom/family110_ID_STAGE.jpg. The inventory centres are retained. The labels identify the properties, without placing advertising or names on the geometry.

## 1 to 2 | buildings and wings

* Pitu 17 / 250274769. Rows 0, 11 and 1. Despite the residential building tag the visible asset is a low commercial centre. The apartment blocks sit behind it. The baseline lacked the higher commercial storeys and two pale roof fields. Changed to a silver wall, added height and split the roof.
* Komarov 5 / 322459677. Rows 15, 20 and 16. The solid baseline filled the large school courtyard and missed the projective street wing. Recreated eight connected runs, keeping the rear classrooms low and taller blank gables toward the street and playing court.
* Mitrev 1 / 284663588. Rows 10, 11 and 0. Changed the unbroken grey box to a tan envelope with the shallow pitched brown roof in the tile. The perceived depth of the end bays still needed work.
* Macukovski 1A / 284663565. Rows 10, 5 and 12. The baseline erased the tall brown end panels and red roof. Added those darker fields and steeper pitches.
* Mitrev 3 / 284663591. Rows 6, 1 and 17. The narrow end grid missed the dark central vertical and the wide pale hip. Introduced a separate panel and a true four-sided roof.
* Pitu 26 / 236542249. Rows 12, 0 and 15. The rectangular baseline joined across a deep exterior void. Stepped the wings following the inventory perimeter and added red hip fields. Front evidence is heavily obstructed by trees.

## 2 to 3 | depth and openings

* 250274769. The roof split read but the two residential window rows looked nothing like the commercial frontage. Replaced the wall with a recessed glazed body and broad projecting parapet, with stone-toned columns and alternating upper screens.
* 322459677. The open school plan was recognisable but the low wing had apartment windows in row 15. Introduced large divided classroom windows and pale piers, keeping the tall end gables unpierced.
* 284663588. The narrow end grid missed the broad balcony openings and strong white course lines. Added grouped decks and white belts wrapping the corners.
* 284663565. The end was missing the central balcony stack and the long sides lacked the brown balcony runs. Added the three-dimensional end returns and deep stacked terraces.
* 284663591. The dark end stripe still contained a plain even grid. Added a shaft projection with centrally aligned openings and alternating warm and cool bays on the long runs.
* 236542249. The stepped plan now read but all faces had identical windows. Inserted terrace stacks only on larger exposed faces to avoid crowding the shorter returns.

## 3 to 4 | portals and facade structure

Correction after audit. The original C, D and E pass 4 generated the same geometry as pass 3. My first notes for those rows described intended changes which had not reached the generator. I reinspected pass 3, corrected the implementation and regenerated passes 4 and 5. The corrected pass 4 shows the end entrance on Mitrev 1, shop doors and panel joints at Macukovski 1A, and glazed verticals with portals on Mitrev 3.

* 250274769. The openings now read behind the parapet but the plain sheet areas missed the corrugation in row 0. Added slim ribs on the upper screens and doors at grade.
* 322459677. The warm colour continued incorrectly onto the tall end gables. Changed the paired taller blocks to pale walls and gave the classroom and circulation runs separate entrances.
* 284663588. Rows 0 and 11 were still missing the tall gridded glazing and entrance bays respectively. Introduced separate rear stair strips and entrances with glazed transoms.
* 284663565. The long wall lacked the wrapping storefront in row 10. Added commercial glazing and doors on the long parking side, plus fine scored lines on the brown cladding.
* 284663591. The upper bays were too flat and the entrance locations indistinct. Added projecting white fins and separate portal assemblies.
* 236542249. The lower levels were still residential windows in place of the long glazed front in row 15. Added divided shop glazing and doors on exposed runs, with a continuous low base.

## 4 to 5 | roof recovery and material variation

* 250274769. The two hips were solid where the tile suggests recessed areas on each half. Replaced both with pitched rings around recessed glazing, plus a raised central service volume and planter boxes along the gallery.
* 322459677. The overhead views missed three dark rectangular fields and the wing ridges ran across the long wings. Turned those roofs and inserted sloped panel rows on the right-hand slopes. Their function, pitch and module spacing are inferred.
* 284663588. The roof lacked the distinct patch changes seen from above. Divided each slope into fields, added vents and sills, varied shutters and wall fixtures.
* 284663565. The red roof did not have the repeated upper openings prominent in rows 5 and 10. Added transverse dormers on both pitches, vent crowns, smaller solid guards, horizontal rails and mounted appliances.
* 284663591. The overhead was missing two raised rectangular roof structures. Introduced independently capped stair shafts along the ridge and varied the exposed terrace guards with clear-finish panels.
* 236542249. The bare roofs and constant guard heights read uniformly across all three wings. Added separate vents to the larger roof fields. Changed the guards to a lower base with horizontal rails and added local window coverings.


## Final visual review

I inspected each of the six sheets at each of the five stages. The street photos and overhead tiles guide the interpretation. The models are review candidates.

* 250274769. The two inset fields, central service box, metal ribs and gallery openings now read clearly. The glazing in those fields is inferred. Gallery spacing and cladding coverage remain uniform. The angled fascia, awnings and planting in the source need further work.
* 322459677. Three panel groups are visible on the rotated roofs. Higher gabled wings contrast with the lower circulation wings. North junction details remain uncertain, as does the function of the panels.
* 284663588. Shaded roof fields and the major balcony groups are visible. Brick courses and arched glazing heads are unresolved.
* 284663565. Dormers, brown end panels and glazed frontage read together. Dormer shapes and counts are approximate.
* 284663591. The two capped shafts and dark end are distinct. Portal placement and raised steps are uncertain. Camera 17 appears to show neighbouring Mitrev 5, also seen in family 113. Treat this frame as context only. The glazed stairs and white fins are hypotheses.
* 236542249. The separate hips and stepped wings are legible. Trees hide much of the facade. Colours and commercial uses at grade remain uncertain.

## Checks

I compared the corrected generator against the version before the audit. Only the six geometry lists for stages 4 and 5 of Mitrev 1, Macukovski 1A and Mitrev 3 changed. I checked the native stage 5 models at change level 2 and four variants per building at change level 4. Each width limit was paired with minimum depth and levels and with maximum depth and levels. All 30 cases had positive box dimensions, finite nondegenerate mesh triangles and zero isolated fixtures reported by tools.check_jane_attachments. These checks do not establish watertight roof intersections, confirm occluded geometry or cover every edit combination.
