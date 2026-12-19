# Family 15 / ASNOM 32, 34 and 36

Candidate review only. Use `family15.build(number, width=None, depth=None, levels=None, changes=2, stage=3)`. The six or eight roof fields correspond to repeated dwelling sections grouped in pairs. Street exposure is heavily skewed toward the back (-Z) and the negative X gable of 32. The garden elevations along +Z have little direct coverage.

|Address|OSM way|Map row|OSM width x depth, m|Angle in degrees|Inventory views|Review rows|Confidence|
|---|---|---|---|---|---|---|---|
|32|38003248|46|63.79 x 16.66|-52.43|20|1, 13, 10|High on exposed gable. Partial on long elevations.|
|34|38003250|65|64.12 x 16.48|34.74|15|1, 5, 11|Roof and footprint supported. Elevations mostly contextual.|
|36|38003256|49|85.27 x 15.34|34.26|16|6, 11, 0|Roof and footprint supported. Partial stair and balcony evidence.|

## Ownership check

I screened assigned photos, enlarged selected crops and searched nearby assignments by projecting camera bearings onto each span. I also compared rotated aerial views. The building register records four levels on all three. The narrow end at 32 has four small window positions, a brick gable above and a large projecting pale return beginning above the base. The model uses a 0.44 m base, four floors at 2.86 m and a pitched roof. These are working dimensions.

- **32**. At row 1, the block is on the right. The taller slab opposite at local Z near -33 m is osm_136167846. Rows 13 and 10 show the pale projecting corner and the high-set small windows. The exposed flank in row 1 contains the maroon upper loggia shade, brick spandrels, cream beams and enclosed balcony. Outer roof sections step forward relative to the centre.
- **34**. Row 12, previously proposed as a loggia reference, faces the taller osm_38003253 at local X about 2 m and Z about -40 m. The camera is approximately -6 m, -69 m. The visible high storeys and commercial base cannot be assigned to 34. Row 5 shows a red roof edge through trees, with its exact boundary uncertain. Rows 1 and 11 are obscured. The six fields and red western end follow the overhead image. I borrowed the lower sibling's structure, with revised section offsets, roof tones and deterministic balcony alterations. No confident direct entrance reading.
- **36**. Row 6 gives a thin sightline to a lower brick and pale framed upper section beyond the utility enclosure. Tall neighbours near Z -35 m include osm_38003259, osm_38003263 and osm_38003266. Rows 0 and 11 primarily show those foreground buildings. I used the distant change in upper ledge, while the eight fields, two red roof portions and terminal vent grouping follow the overhead view. The distribution of balconies beyond the visible portion is a hypothesis.

## Review cycles

1. Replaced an undivided flat block with staggered roof sections, exposed brick gables, structural beams and projecting pale corner shields. The 32 silhouette was recognisable but the living elevations were a uniform grid. One half of the pitched roof was missing in the first inspection due to reversed triangle orientation.
2. Corrected roof and gable winding. Added ridge caps and pale verges, projecting stair bays, paired entrances, open and enclosed loggias. Stage 2 rendered both roof pitches correctly. The aerial inspection still showed large continuous surfaces where the tile has roof seams and vents. The street details lacked canopies, blinds and air conditioners.
3. Added individual flashing strips and stacks, gutters, downpipes, blind boxes, condenser grilles, open balcony brackets and occasional canvas shades. Modelled threshold steps, lights and entry hardware. Number 36 has centre stair eyebrows and paired terminal vents. The final sheets show better roof separation, but the inaccessible facades remain regularised. No lettering or advertising was added.

## Reproduction and limits

Run `.venv/Scripts/python -m tools.family_cycle 15 1`, then repeat with 2 and 3. Contact sheets are local at `overfittedExports/renders/jane_sandanski/family15_{number}_{stage}.jpg`. I inspected all three sheets after each pass. Stage 3 rendered all 51 assigned inventory rows plus eight extra inspection angles per address on the RTX 4070 Laptop GPU. These renderings show the isolated model at the survey camera position. They deliberately omit foreground buildings and trees, and the camera poses remain approximate. Triangle totals are 25,656 for 32, 25,596 for 34 and 33,768 for 36.

The width range is 19 to 130 m. The recipe adds or removes complete pairs of sections near a combined span of 21.25 m. Depth 13 to 36 m changes the main volume while limiting roof rise and balcony reach. Levels 3 to 20 add complete storeys. Changes 0 to 4 alter resident treatments. The native models passed the fixture connectivity test. Per address, tested width, depth, levels and changes tuples (19,13,3,0), (31.9,18,6,2), (32,13,12,4), (130,36,20,4), (130,13,3,2) and (19,36,20,4) for positive dimensions and finite box positions. These checks do not certify every possible intersection or determine hidden layouts.
