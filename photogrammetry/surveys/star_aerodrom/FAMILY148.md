# Star Aerodrom 148 • per-building inspection

Street rows are zero-based. The first render of each site is a flat-roof, evenly fenestrated box with the same orientation as later stages. All sectors use metres and local Y up.

- 144204246 Franjo Kluz 11B. Views 0 and 1 are from local (+13,−27) and view 4 is from (−4,+27). The slab far left in 0 belongs to another parcel.
- 284742279 3 Makedonska Brigada 31B. View 0 shows a blind flank and brick base. Views 2 and 8 face across the boulevard towards the white arch. The low gable now behind the block is 284742264.
- 37977912 Jane Sandanski 3. Views 4,7,9 are partly screened by trees, with red brick, horizontal ties and corner balconies visible through gaps. The rotated polygon spans roughly 63 × 62 m along its structural axes. OSM lists seven levels. Some wings may be shorter.
- 38001268 Vladimir Komarov 19. Rows 0 and 6 show the same cropped front, with a deeply recessed centre and distinctive parapet pattern. Trees occupy most of 4. Top-floor count and the far side remain particularly uncertain.
- 242205062 Vladimir Komarov 18B. Rows 2,8,5 establish the muted red stripe, storefront cornice and two arms of the recessed shopping frontage. Number 18V lies roughly 19 m west and 31 m back in the local frame.
- 35541926 Vladimir Komarov 23. Views 5 and 3,4 face opposite flanks. Compare the paired central balcony stack and nearly blank red side panels. Dense canopy hides the base.
- 958603638 Sarlo 9. Rows 0,1,4 show the red-and-tan side, blue stairwell and end. The pale slab in the other direction is a separate building. The overhead confirms the hip and central service interruption.

## From baseline through pass 3

| Subject | Pass 1 → 2 | Pass 2 → 3 |
|---|---|---|
| Franjo 11B | Control missed the broad blind strip on the right. Concentrated lights off centre above a stone base. | Unbroken wall planes lack projections. Added three narrow balcony stacks including an edge stack. |
| Brigada 31B | The visible lower red and upper white division was absent. Inserted the split and removed side lights towards the blank wall. | The side was still red and the centre glazing wrong towards the boulevard. Wrapped the side in pale render and inserted a wider central balcony with narrow stacked flank loggias. |
| Jane 3 | The coarse rectangular control covered the open courts. Traced the orthogonal footprint into two offset ends, central bar and short link, with windows only on exposed spans. | Long regular arrays miss the deep brick panels and end stacks. Reserved brick intervals, added level ties and assigned balconies to selected edge bays. |
| Vladimir 19 | The control missed the central return. Recessed the paired end centres behind the flanking piers. | The return read almost flush. Darkened its back, projected the flanking stacks and split the outer windows with vertical fins. |
| Vladimir 18B | The control hid the retail corner and setback. Followed the measured re-entrant wall, raised the storey pitch and inserted the upper red band. | Domestic ground floor inappropriate. Introduced continuous shop glazing, fascia and selected upper terraces. |
| Vladimir 23 | Too many lights on the visible red ends. Consolidated windows at the centre, differentiated the lateral elevations. | Missing paired balconies and pier rhythm. Added two narrow stacks on the photographed flanks and deeper outer stacks to the other faces. |
| Sarlo 9 | The control missed the central stair and red verticals. Added a narrow blue glass strip with red frame and a wider end-wall panel. | The flat colouring missed physical depth. Added paired red balconies, smaller cream stacks beside the glass, and corner returns. |

## Roof and entrance inspection

- Franjo 11B. Pass 3's single flat top misses the white gable, red quarter and three smaller cross ridges. Pass 4 added these over the light wall and capped the projecting bays. Pass 5 addressed the still-open uniform balconies, absent entry and bare roof slopes with selective glazing, shutters, equipment, an inferred entrance and stacks. The roof patch and narrow stacks register more clearly, though closure choices and cross-pitch angles remain approximate.
- Brigada 31B. Pass 3 lacked the prominent rounded head in row 8. Pass 4 built a vaulted cover, springers, rear slopes, service room and horizontal flank bands. Pass 5 added lower access opposite the boulevard, roof vents and varied glazing. Its glazing closed off the upper arch and the sides of the balcony stack remained too exposed.
- Jane 3. Pass 3 had an angular plan but one flat roof. Each bar now carries two parallel shallow pitched fields. Pass 4 gave the southwest end a red section. The aerial dots and possible access points were still missing. Pass 5 placed staggered stacks and three separate entries, and varied the individual openings and enclosures. The court boundaries now track the plan and the roofs read separately. The roof breaks, exact brick spans and access locations are inferred where hidden.
- Vladimir 19. Pass 3 did not express the long central roof spine. Pass 4 combined service spine with two slopes and raised end sections. Pass 5 added smaller roof huts, vertical spandrels, a door in the return and the observed chevron relief on parapets. The close-up showed that the balconies still read as free projecting trays instead of deep niches.
- Vladimir 18B. Pass 3 missed the comb of small roofs in the tile. Pass 4 joined two hips, alternating small gables and a short service cap. The retail ribbon still lacked physical doors and a low broad terrace. Pass 5 added posts, pulls, thresholds, transoms, a first-floor canopy and the three smaller gables on the second arm. The courtyard retained uniform punched windows where row 8 shows tall openings with black guards.
- Vladimir 23. Pass 3 was flat above the central stacks. Pass 4 added the raised centre over the paired balconies and a central roof system. Pass 5 added service boxes, flues, varied enclosures and the entrance behind an extended canopy. The side stack in close-up lacked deep side walls and too many enclosures aligned on one side.
- Sarlo 9. Pass 3 missed the broad hip and red horizon line. Pass 4 built the hip, central roof cap and red fascia. The overhead still missed the run of service penetrations. Pass 5 added stacks, recessed-looking stair entries, stone joints and selective glazing. The photographed facade still had stronger red returns, a bluer centre and a more broken skyline.

## Targeted sixth pass and limits

- Brigada 31B. Removed the centre infill under the vault, extended its side reveals to grade and wrapped the corner bay ends. The arched front now reads as open in the roof detail. The extent of the top setback is still uncertain.
- Vladimir 19. Added full-depth lateral returns and a narrow face to the light well. The parapets now sit between wall projections and the interrupted centre aligns better in row 6. The actual depth at the back is unknown.
- Vladimir 23. Deepened the cheeks of both central stacks, picked out the edge drainage lines and changed the enclosure sequence independently by level and side. The two sides now alternate open and enclosed units. The lower floors remain largely extrapolated.
- Vladimir 18B. Added two full-height glazed verticals with iron guards, a shallow cornice and drain lines. The two guarded rows are identifiable in view 8. The specific shop subdivision and upper terrace treatment are approximations. No advertising is reproduced.
- Sarlo 9. Applied deep red returns to paired balcony groups, lowered the enclosure frequency, articulated the stair glass and staggered the red roof projections. The oblique render now shows distinct paired recesses. The reverse side uses the same logic and remains speculative.

## Reproduction and tests

Use `.venv/Scripts/python -m tools.family_cycle 148 5` for all subjects. Stage 6 applies to the five rows below marked 6. Local sheets use `overfittedExports/renders/star_aerodrom/family148_<osm_number>_<stage>.jpg`. Alterations 0–4 control selected shutters, awnings, enclosures and equipment. These placements represent plausible variations. No independent floor or elevation survey was available.

| Site | Pass | Native metres × levels | Allowed width / depth / levels | Triangles | Pane rows |
|---|---:|---|---|---:|---:|
| Franjo 11B | 5 | 19.77 × 20.03 × 9 | 16–30 / 16–28 / 5–13 | 32442 | 311 |
| Brigada 31B | 6 | 20.34 × 16.59 × 8 | 17–32 / 13–26 / 5–13 | 21048 | 201 |
| Jane 3 | 5 | 62.73 × 62.37 × 7 | 52–97 / 51–96 / 4–11 | 28488 | 270 |
| Vladimir 19 | 6 | 19.38 × 19.49 × 12 | 16–27 / 16–30 / 6–18 | 34248 | 312 |
| Vladimir 18B | 6 | 34.62 × 22.68 × 7 | 28–51 / 19–34 / 5–11 | 22974 | 270 |
| Vladimir 23 | 6 | 20.47 × 21.24 × 12 | 16–29 / 18–29 / 6–19 | 30468 | 318 |
| Sarlo 9 | 6 | 49.92 × 17.45 × 11 | 39–78 / 13–26 / 5–16 | 74490 | 596 |

I checked detail proximity and positive area for custom triangles on all seven pass 5 models and the five pass 6 revisions. Native dimensions with changes 2, simultaneous minima with changes 0 and simultaneous maxima with changes 4 showed no flagged fixtures. I regenerated and verified byte identity for the 28 earlier GLBs at stages 1–4 and the five superseded pass 5 files. These checks cover samples only. They do not certify every intermediate setting, internal roof intersections, watertightness or the hidden elevations.
