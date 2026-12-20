# Star Aerodrom | family 113

Review command from repository root is .venv/Scripts/python -m tools.family_cycle 113 STAGE with stages 1 through 5. Each numbered sheet is kept locally at overfittedExports/renders/star_aerodrom/family113_ID_STAGE.jpg. The inventory centroid, rotated footprint and cameras guide placement. All level counts and dimensions above grade are interpretations. The two Pitu 15 entries are distinct footprints. No advertising is included.

## 1 to 2 | massing and roof silhouettes

* Anastas Mitrev 5 / 284663593, rows 3, 9 and 1. The off-white box had no charcoal end, raised plinth or pale pitched roof. Added those three elements.
* Pitu 15 commercial / 38001270, rows 7, 10 and 4. The silhouette was short and the walls missed the warm cladding colour. Added height at the base, an orange-brown envelope and a red hip.
* Venijamin Macukovski 2 / 236535217, rows 2, 0 and 14. The plain block lacked the warm cream walls and red pitched roof. Adjusted those fields first. Row 2 resembles the neighbouring stairs as well and is treated as a stylistic reference.
* 284663589, rows 6, 7 and 9. Both short ends had central windows despite the visibly blank ochre walls. Removed those windows, added a red hip.
* Venijamin Macukovski 21 / 284663570, rows 10, 5 and 11. The roof silhouette was flat. Introduced a darker pitched roof and pale walls.
* Pitu 15 apartments / 284497926, rows 4, 6 and 0. The bounding rectangle closed the actual step backs. Recreated the stepped perimeter with four abutting runs and dark penthouse caps. Openings are generated on the exterior spans.

## 2 to 3 | bays and projections

* 284663593. The dark end read in row 9 but adjacent terraces and contrasting rear panels were still absent. Added repeating balcony decks and charcoal fields.
* 38001270. The grid was still residential. Replaced with long bands of reflective glass and tall divided strips at the edges above double-height glazing.
* 236535217. The broad blank face lacked the stair towers and grouped terraces. Added three projecting shafts, central red inserts and glazing on both sides.
* 284663589. The end was now blank but lacked the vertical relief and pipe visible in row 6. Added the narrow pilasters and corner downpipes and respaced side windows.
* 284663570. The upper floor cantilever in row 10 was still absent. Added a projecting two-floor bay with soffit and the adjacent recessed line of terrace stacks.
* 284497926. The stepped envelope now read, but the balcony rhythm was missing across the court. Added projecting terraces on wider spans and moved the top windows onto the dark cap.

## 3 to 4 | portals, circulation and top floors

* 284663593. Solid balcony runs continued across the stair locations, leaving no louvre or door. Replaced those bays with tall louvres and portals and added pale fins to the neighbouring stacks.
* 38001270. The office bands read but the long walls remained flat and the front had no entrance. Stepped the horizontal courses forward to approximate the curved face and cut in the ground portals.
* 236535217. The raised stair shafts lacked glazing divisions, entrances and projecting hoods. Added glazed doors with handles, wider hoods and high-level glazing divisions.
* 284663589. The end was closer, but there were no chimney stacks on the ridge as visible above and to the side. Added stacks, gutters and inferred side entrances.
* 284663570. Cantilevers were visible but the roof still lacked the dormer windows prominent at the left of row 10. Added transverse dormers and door assemblies.
* 284497926. The court at grade had domestic windows where the image shows tall bays and piers. Added divided glazed bays, headers, piers and entrances.

## 4 to 5 | roof fields and custom details

* 284663593. The roof lacked the two raised rectangular shafts revealed by the overhead tile. Added two caps, vents, glass guards in varying tones, shutters and supported condensers.
* 38001270. The bare red hip was missing the dark grids. Placed individually pitched panel modules on all four roof slopes. Module count and function are estimates.
* 236535217. The shafts still lacked the arch shape at their heads. Added curved glazing and infill. Split the main roof into red and pale fields and added railing courses over lower balcony bases.
* 284663589. The blank end still needed the small high vents and lower weathered band. Added vents and a darker base. The side window treatments are contextual.
* 284663570. Dormers now read but the roof was still one colour despite the pale repairs in the tile. Introduced separate slope strips with different finishes and added rails and local window coverings.
* 284497926. The overhead was missing the transverse top strips and the street wall lacked variation between open and glazed terraces. Added raised volumes and local enclosures along with selected piers and belts.

## Final inspection and limitations

I reviewed all six comparison sheets after each of the five passes.

* 284663593. Both shafts and vertical screens are visible. The front is still short on masonry infill and pale central fins in row 1. The entry is at grade instead of the visible raised steps.
* 38001270. The grid occupies the hip fields, with clear red borders. Coverage is more regular than the tile. The end misses the rounded corner tower, and the bow is faceted. The separate parking canopy was outside the footprint and was omitted.
* 236535217. The three stair towers, pale patch and terrace stacks read. Tower heads, roof transitions and rail patterns remain simplified. Exact staircase ownership is uncertain.
* 284663589. Wall vents and roof stacks are clear. Vegetation obscures nearly all of both long elevations. Side openings and entries are assumptions and the chipped end finish is missing.
* 284663570. Cantilevers and dormers are visible. The strip pattern and dormer count are regularized. Vegetation prevents firm placement of the lower openings.
* 284497926. The court steps, arcade, projecting balconies and roof strips now read. The strips are more regular than the tile. Some court recesses, closed balconies and penthouse overhangs remain unresolved.

Native geometry lists differed at every transition for all six sites, including the commercial roof change which edits mesh data without adding rows. I compared native stages 1 through 4 with the generator saved before stage 5. All 24 matched. I checked native stage 5 at change level 2 and four variants per building at change level 4. Each width limit was paired with minimum depth and levels and with maximum depth and levels. All 30 cases had positive box dimensions, finite nondegenerate mesh triangles and zero isolated fixtures reported by tools.check_jane_attachments. This does not certify continuous roof junctions or every edit combination.

## Stage 5 correction for 236535217

When adapting the stair arch to the neighbouring block I discovered that the curved heads were originally drawn in local facade coordinates inside the block. The corrected pass transforms them onto the three projecting stair faces, orients the triangles outward and adds a backing panel. I rerendered and confirmed three visible heads in camera 2. All five size and fixture checks on this building passed again. Among all 30 native outputs, only 236535217 stage 5 changed.
