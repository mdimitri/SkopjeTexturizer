# Review 31 • Saint Nicholas Church and Jane Sandanski 43

This is a work batch containing two different architectural types. They use independent design rules in family31.py. Integer OSM IDs are the recipe keys. Reusing the address alone would confuse 127328367 with the other number 43 immediately to its east in local plan coordinates.

## Evidence

- **Saint Nicholas Church, osm_488874782, Boulevard Srbija.** OSM gives a roughly 8.44 × 11.86 m rectangle with no measured height or floor count. I used 91.03° yaw so local positive Z looks toward the western entry. The level control is a proportional height index with default 4. It does not imply four residential floors. I reviewed the eight thumbnails and enlarged rows 0, 1, 3, 4 and 5. The first two support a stone-coloured open porch and belfry, a separate octagonal drum with narrow arched windows and two crosses. Row 3 is the reverse angle, partly blocked by a billboard, showing a white gable, tiled cap and projecting sanctuary. Row 4 shows the return arches through trees. Row 5 is mostly vegetation. The street furniture, advertising, parked cars and nearby outbuilding are excluded. Rows 0, 1 and 3 are the comparison views.
- **Jane Sandanski 43, osm_127328367.** The way is an L measuring about 31.6 × 30.4 m, tagged four levels. The local angle is 217.69°. There are zero indexed photos. I checked candidate lines from nearby cameras to the centre and polygon vertices against other mapped footprints, then inspected the images. The three used here are osm_38003211 row 18, osm_127328366 row 2 and osm_38003211 row 1. Their camera distances are approximately 83.2, 74.3 and 80.3 m. These viewpoints show other structures and foliage. They cannot establish the target's actual elevations. The isolated candidate in the camera pose is a context hypothesis. Do not treat the visible taller structures as this building.

## 01 • Baseline inspection

- Church. The slab and square box miss the separate bell opening in row 0, the deeply shadowed porch in row 1 and the rear sanctuary in row 3. The roof comparison shows only two flat planes.
- 43. The baseline setback on the lower left of the local tile is filled by the rectangular end of the projecting wing. The side view is entirely blank. The overhead view confirms an L but lacks the shorter offsets between roof panels.

## 02 • Massing

- Church. Replaced the flat box with an east gable and octagonal sanctuary, narrower nave, second gable over an open west deck, offset drum and independent belfry. The side view now separates both roofs. It also exposes a blank tower and flat rectangular porch openings where rows 0 and 1 show arches and a hanging bell.
- 43. Split the two bars into five and three staggered wall sections and continued window runs around the ends. I used the light and dark edges in the local aerial image, retaining the overall OSM extents. The rendered outline now has a setback on the shorter wing and a stepped end to the longer wing. The roof remains one undifferentiated tan sheet. A reddish section, a pale strip, darker panels and dark spots in the source warrant a divided roof.

## 03 • Framing and roof divisions

- Church. Built the three porch arches and the four open faces of the bell stage with curved intrados and spandrel surfaces. Added a flared hanging bell, beam and crosses. The frontal detail now shows a recessed door and three real openings under the gable. The bell is visible through the upper stage. The oblique detail still shows a featureless drum, while the rear view misses the narrow arched recess on the sanctuary.
- 43. Built eight individually pitched roof fields, pale/terracotta/gray finishes, separate ridge caps and vent stacks. The plan reads closer to the divided tile. The inferred red patch occupies the full central field, whereas a strip near its back is pale in the source. The ground detail has repetitive windows all the way around with no entry or stairs. Neither ventilation nor pitch is directly measurable from this tile.

## 04 • Openings and inhabitation

- Church. Added stacked circular lights and arched rust surrounds to each drum facet and the apse. Narrowed the lower side glazing and added arch heads with vertical red returns. Lower nave opening count is an inference from the partly occluded side.
- 43. Replaced selected columns with entrances and vertically continuous staggered stair lighting. Added balcony door bays, returns, rails, coloured parapets and slabs. Kept the projecting wing's inner side clear of projecting balconies.

The rear church view now shows the vertical light stack and the side view distinguishes the drum facets. The entry detail still shows a single dark door rectangle and blank support piers. The 43 close-ups show an entry at each of the two visible shafts, but no door hardware, interchangeable brown balcony fronts with no pickets and no ground plinth. In plan the rear portion of the red bay still lacks the lighter apron.

## 05 • Close inspection and final review

- Church. Modelled double leaves, recessed-tone panels, pull hardware, round-headed jambs, course lines, stone bases, stepped octagonal cornices and eaves. The final enlarged entrance shows separate panels and the roof detail shows an open bell bay and distinct tier edges at the drum. The three front spans still have equal spacing. The photograph suggests a higher central arch, but the ratio cannot be measured reliably through foreground obstructions. The exact door design, cross section, pier joint spacing and lower side windows are interpretive. The actual drum lights are represented by dark circular mesh inlays, with the six rectangular nave panes independently addressable. This is a fixed-use chapel without resident alterations.
- 43. Split selected back slopes into two colours, lightened the rear of the red bay, added plinths, transoms, handles, picks under the rails, sills, shades, awnings and partial enclosure variants. The final entrance detail shows the paired pulls and the residential detail shows open and enclosed bays beside the same shaft. The elbow has a pale strip in plan, although the relative field sizes are still approximate. The 164 pane instances at default settings are design choices. No clear view supports those exact colours, window counts, entry positions or household alterations.

## Reproduction and checks

Use `.venv/Scripts/python -m tools.family_cycle 31 5` and replace 5 with 1 through 4 for the earlier passes. I inspected each of the ten sheets. The local sheets follow `overfittedExports/renders/jane_sandanski/family31_<OSM integer>_<pass>.jpg`. Inputs are in PLANS, VIEWS and EXTRA_VIEWS. Width and depth are metres. The church supports 7–17 × 10–26 m and height index 3–7. The residential L supports 22–68 × 20–65 m and 3–15 levels. Both accept changes 0–4. Only the L varies household details with that setting.

The final recipe reproduced the cached GLBs of passes 1–4 byte for byte for both sites. The box proximity fixture screen with details enabled returned zero flagged items on the default, joint minimum with changes 0 and joint maximum with changes 4 at each site. This screen does not prove a watertight mesh or test custom triangles. The local pass-5 review GLBs have 7,380 and 13,446 triangles respectively. Production export remains separate.
