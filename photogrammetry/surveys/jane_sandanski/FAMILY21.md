# Jane Sandanski 83, 81, 79 and 79A

## Frame of reference and evidence

Use `.venv/Scripts/python -m tools.family_cycle 21 1` from the checkout. Repeat with stages 2, 3, 4, 5 and 6. The generated review sheets live in `overfittedExports/renders/jane_sandanski/family21_<key>_<stage>.jpg`. Camera numbers are zero-based building view indices, not global frame IDs. The roof comparison turns the tile to align with local X and Z. Angles, dimensions and camera selections are in PLANS and VIEWS. The mesh origin follows the survey center. Camera registration and roof imagery can differ by metres. Vegetation hides many entrances. Street renders show the isolated building without its vegetation or neighbours.

| Key | OSM | Width x depth envelope in m | Levels used | Street views |
|---|---|---|---|---|
|83|127328386|76.95 x 30.00|9|04, 11, 09|
|81|127328384|49.96 x 21.26|6|01, 00, 06|
|79|127328378|56.24 x 22.72|6|02, 00, 11|
|790 (79A)|38004665|66.03 x 18.34|5|07, 11, 00|

83 uses the stair and shoulder arrangement of the nearby tall blocks as context. The 101 reference has a pronounced stepped roof and stair opening, while 77 joins taller blocks across a low link. Here the tile instead shows three comparably high but staggered stacks. 81 and 79 share the pattern of lower end bays and two offset stair sections. The two OSM seven-level hints are uncertain. I used six visible rows on the higher parts and five at the edges. 79A has a different use and section entirely. Its numbered key avoids colliding with 79. Its +Z side carries blue curtain walls and the -Z side carries painted balcony aprons. No shop names or rooftop branding are included.

## Stage 1 and the next decision

* 83 camera 04 already shows the dogleg, but the red spine stands proud and the shoulders are flush. Camera 11 misses the slot of stacked railings altogether.
* 81 camera 00 has an empty white panel between two window columns. Camera 01 reads as a single six-storey box where several shoulders and stepped eaves should overlap.
* 79 camera 02 has the stair colour in the wrong place, a red band instead of tall recessed glazing. The balcony and low frontage beside it are absent.
* 79A camera 07 has three uninterrupted glass rectangles and a flat centre. Camera 00 needs curved aprons and open guards instead of straight slabs.

## Stage 2 - split the volumes

* 83. I moved the stair wall behind its side bays, dropped the outer flats one level and split the outside corners to make a service balcony recess. In 04 the core sits between projecting rooms. In 11 the void now separates the paired walls but too many bays look enclosed and the projecting decks lack roof cover.
* 81. I staggered the two shoulders of each stair module in opposite directions, cut a continuous lightwell between modules and framed the outside balcony wells with shorter pale returns. In 00 the two rails now sit within a deep shadow line. In 01 the shoulders step up but their flat caps lose the pitched profile.
* 79. I removed the coloured stair face, pulled back the glazed landing stack and projected the flanking rooms and balconies. In 02 the taller recessed glazing reads clearly. The top pane runs into the cap, and 00 still lacks the plum paint.
* 79A. I sampled circular arcs through the endpoints and apex of the front drum, separated blue bands and modelled curved decks with aprons on the back. Camera 07 shows a projecting cylinder, but the wings still look like solid paint. Camera 00 has five curved stacks. The aprons hide most of the fine rails.

## Stage 3 - recover the roof fields

* 83. The formerly flat blocks each received a gable with an eave, soffit, ridge, paired flues on the high shoulders and a warmer repaired field on the middle section. I extended caps to the upper loggias. The roof comparison separates three groups and the red patch is legible, though the tile shows more local discolouration. The entrance closeup is still a window.
* 81. The offset blocks now have separate ridges for their taller and shorter parts and short returns which stop at the service wells. Oblique inspection shows distinct eaves and a surviving opening at the centre. The lighting of that opening is too pale to judge its actual depth. Camera 06 lacks the low covered forecourt.
* 79. I raised the stair cap enough to cover the last pane, split the roof around the central opening and used a warmer finish. The roof views show two sets of high ridges with their lower centre. The entrance view is still a row of domestic windows, without the green covering visible in 02.
* 79A. I broke up the blue wings into three paired glazed and spandrel courses with mullions, added top openings and fitted a shallow pale gable, two glazed rooflights and a line of stacks. The courses read in 07 and the rooflight pair is clear overhead. The roof still lacks the denser central equipment. The entrance detail shows no doorway.

## Stage 4 - occupied ground floor and mounted details

* 83. I gave each recessed stair an entrance, steps, canopy, door reveals and handles. The residential closeup now shows individual sills, shutters and mounted equipment. However the balconies retain opaque panels where camera 11 shows open bars. The dogleg returns are blank.
* 81. I framed the stair glazing, added ochre covered platforms beside the entrances and varied the shutter drops. The low roof is visible in the detail view. Camera 00 still shows a bare corner rather than the single-storey structure, and the deck immediately above the porch in 06 looks too narrow.
* 79. I added projecting green porch roofs, recessed double doors and a plum finish on the two inner units. The forecourt now casts a continuous shadow across each veranda. Views 00 and 02 show an overly dominant dark central rectangle.
* 79A. I added central stairs, ochre columns and capitals, shopfront glazing, neutral fascia panels and vertical divisions on the drum. The entrance is distinct in the low view. The side is featureless, the curved glazed bay looks too squat, all five rear stacks read as solid peach and the inner roof still needs plant.

## Stage 5 - review result

* 83. I replaced solid panels on open decks with closely spaced metal pickets. Return windows are placed within the exposed part of the offset only. The closeup now shows narrow open rails and stair belts, and the high oblique shows articulated returns. The real level-by-level pattern of resident glazing and the far side of the centre block remain uncertain.
* 81. I widened the first outside balconies across the lower bays and added one-storey ochre corner rooms. Camera 00 shows this low volume on the left and the entry view now has an extended deck. The mirrored far corner is inferred. The real corner roof appears more inclined than the model. The number of enclosed balconies may be too low.
* 79. I narrowed the painted section into two separate muted strips, widened the lower end decks and separated the guards with pickets. Camera 02 now has a pale centre between two coloured verticals. The exact extent of paint and the repeats on the garden elevation remain uncertain. The neighbouring 81 is much more informative on side geometry.
* 79A. I raised and deepened the glazing of the drum, added narrow punched strips on either side, punched bays at its ends, sparse side openings and a central roof plant group. I lowered the peach aprons, added railing posts and differentiated open and glazed curved balconies under projecting caps. Cameras 07 and 00 now show distinct glazing systems. The end-wall layout, fan count and individual balcony closures are inferences. The model still reads wider and lower than the photograph in 07. The two blue wings are straight and glass reflections are simpler than the captured scene.

## Reproduction checks

The default build is now stage 6. Stage 0 uses the same blockout as stage 1. I compared the complete native rows of stages 1-4 against their saved generator versions for all four addresses. All 16 matched. Stage 5 rendered with the shared RTX viewer. Native triangle counts were 59,232 for 83, 17,940 for 81, 19,416 for 79 and 43,164 for 79A.

I checked finite box values and `tools.check_jane_attachments.isolated(rows, details=True)` on the four native models at changes 2, then on each at changes 4 with width, depth and level combinations (32,15,4), (40,22,4), (132,44,24), (41,19,10) and (63,41,12). No isolated fixtures were reported in the 24 builds. This proximity test cannot prove a structurally valid support or exclude roof intersections. Width changes adjust the number of stair modules or curtain-wall panels. Depth changes adjust the footprint, with bounded projections on outside balconies. Height changes repeat courses and move the roof. The 32-132 m width, 15-44 m depth, 4-24 level and 0-4 alteration limits are generator guards. The extreme variants are computational tests and have not received the native models' visual review.

## Stage 6 - structural lightwells and commercial frontage

* 83. Camera 09 shows the service landings deep between blank side piers while the stage 5 decks nearly reached the outer face. I moved them inwards, differentiated the service entrance and added projecting stair reveals and top vents. The slot now reads darker and deeper in 11. The service portal is a reconstruction because vegetation hides the actual threshold.
* 81. In the top view the original open shaft looked like a pale roof panel because the viewer ground was visible below. I enlarged the cutout to about 4.86 x 4.52 m between walls and gave the inner faces coping, vents and drains above a paved floor with a service door. The final top and oblique views both show a continuous open well. I also adapted the higher bronzed shades to the stepped balcony stack in 06. The wall lining, service access and shading schedule remain inferred.
* 79. Here the darker rectangular opening in the tile is wider than at 81. I separated the two connector ends around an approximately 5.66 x 5.04 m well, with roof edges stopping short of its centre. The final oblique inspection shows the exposed inner faces below a separately capped perimeter. In 02 the broad covered frontage needed a projecting green edge and pilasters beside the glazing. These are visible in the new detail. The well depth and service arrangement are assumptions because the imagery sees only the mouth.
* 79A. In the stage 5 entrance view the drum lost its mullions behind glass and adjacent displays had no doors. Camera 11 clearly shows tall vertical divisions and wall units beside the drum. I moved the curved frame to the exterior, added edge trim, wall-mounted units, entrance returns and column bases. Shop modules now have separate glazed doors, handles, display plinths, transom heads and lights. The ground detail shows a framed centre with individual side openings. Tenant boundaries and interior uses are unknown. Fascias are intentionally unlettered.

All 20 earlier native stage and address combinations reproduced their previous geometry rows. I repeated the 24 geometry and fixture checks described above on stage 6, with no isolated fixtures flagged. Stage 6 native triangle counts in address order 83, 81, 79, 79A were 59,736, 19,440, 20,916 and 45,804.
