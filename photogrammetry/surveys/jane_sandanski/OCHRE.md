# Jane Sandanski 61, 63, 65 · review family 03

[Register](register.md) · [Recipe](ochre.py) · [Camera review](../../../tools/review_ochre.py)

These three near-square towers form a separate working family. Layered cream and yellow window bays, brick stair shafts, interrupted bands of recessed and enclosed balconies and a central orange vertical distinguish them from ASNOM 68–72. Nearby ASNOM 24 has more target rows but an elongated stepped plan. It remains in the queue. The repeated colors alone do not establish an identical floor plan.

## What was observed

- **65 · osm_38003228**. Begin here. Rows 03, 07 and 08 show the dark brick flank, ochre window stack, orange central strip, projecting parapets, enclosed loggias, external equipment and entrance steps. Rows 04, 10 and 13 help constrain the return. The approach is heavily shaded. For the close frontal view the provisional adjustment is 3 m farther out and 13 degrees added to heading. Vertical scale and the lower level break remain approximate. Keep pale gray, brown-gray and buff roof fields.
- **63 · osm_38003227**. Rows 02 and 10 show the tall red stair volume on the right, narrow vertical slots and an adjacent light balcony stack. The edge of the frame targeting 61 at index 07 is useful corroboration. Do not copy the near tower in row 06 as primary evidence. Most base details are obscured. Use a stronger projecting stair return and lighter secondary cladding. The overhead view supports red roof fields surrounding lighter flat spans.
- **61 · osm_38003224**. Rows 08, 09 and 11 show a backlit face with the pale stack on the right and a warm central strip. Rows 03, 06 and 07 have competing foreground buildings. Rotate the entrance axis a quarter turn relative to 65, with the tall elevation facing the visible camera. The roof is mostly red with irregular breaks and a pale apron. It is the weakest street fit of these three. The rear and entrance steps are inferred.

## Procedure

The 48 direct rows include repeat panoramas and trees. A separate local check of 36 nearby camera candidates selected by direction and distance found overlap with these same views. No cross-view pixel blending. Check each local source before treating a foreground wall as a direct match.

1. Pass 00 tests a mapped envelope and repeated windows. Candidate dimensions in metres are 29.1 × 22.7 at 65, 29.7 × 24.5 at 63, 26.3 × 28.6 at 61. The tagged counts are 15, 15 and 18. Use 4 m at grade plus 2.86 m per additional floor. These are working assumptions.
2. Pass 01 separates projecting walls, recessed cores, parapets, balcony returns, stair slots, cornices and plinths. Review showed overly uniform retail glass, narrow stairs at 63 and nearly featureless roof decks.
3. Pass 02 widens the stair shafts, builds mixed infill, blinds, planters and supported equipment, and separates the side base from the stepped entrance. Four independently divided strips form sixteen roof fields. Each has a height, color, coping or inclined cap with closed ends. The model approximates roof edges and service details. Inspection showed excess base entrances and repeated openings, so side entrances were replaced with windows and columns, and frontal window spacing was increased. Neither shop use nor rear layouts are established. There is no field survey of the roof slopes or mechanical equipment.

Run `python -m tools.review_ochre 0 1 2` with local captures and satellite tiles. Local outputs are under overfittedExports/renders/jane_sandanski and numbered subfolders. The sequence uses one orbit, the street pairs use individual cameras and the overhead comparisons place north-up imagery beside an oblique model. Use these to identify discrepancies. The orbit includes speculative portions. The test matrix exercises width 20/48, depth 19/40, levels 7/27 and alterations 0/4. It checks generated geometry and light channels, not visual fitness of every parameter combination. No export or catalog registration pending user review.
