# ASNOM 78, 80, 82 and 84

Run `.venv/Scripts/python -m tools.family_cycle 24 1` from the checkout. Repeat with stages 2, 3, 4 and 5. The local sheets are in `overfittedExports/renders/jane_sandanski/family24_<number>_<stage>.jpg`. Camera references are zero-based indices within each building. Local +Z faces the street under review. The mesh contains no vehicles, neighbours, signage or vegetation.

## Ownership and reference limits

| Address | OSM | Envelope in m | Levels | Bearing | Survey rows | Comparison rows |
|---|---|---|---|---|---|---|
|78|53724725|45.65 x 22.26|6|130.3|13|02, 06, 01|
|80|53724734|45.93 x 23.01|6|127.75|17|09, 05, 06|
|82|53724739|47.24 x 30.77|8|34.26|20|03, 07, 12|
|84|53724741|59.31 x 31.28|8|36.16|20|12, 10, 00|

The row counts include repeat photographs. I looked at all four contact sheets, enlarged the useful street fragments and checked the roof tiles and views assigned to nearby buildings. Foliage and overlapping neighbours make the row count an especially poor measure of evidence here. No alternate clear front view of 84 emerged. The OSM footprint extents give an envelope for the recipe, while the tile controls how much of that envelope to occupy. In particular 84 has a broad central setback absent from its coarse polygon.

* 78. Camera 02 is the clearest observation of a grey double window stack next to salmon-coloured guards and white concrete, with external mechanical units. The far-left block in 04 is not used as the main reference.
* 80. The building on the right of the gap in 09 has a red recessed wall between mostly white ends. I used the fragment of blue-grey wall in 06 and the neighbouring 78 apartment arrangement. Camera 05 mostly sees trees. Its unobstructed far right edge is closer to the 82 group.
* 82. In 03 and 12 the distant red brick tower at left is a different building. I used the layered pale concrete block at right with a raised stepped end, narrow opening strips and recessed balconies. The offset red roof in the tile belongs to the lower-right group in the local plan.
* 84. Roof evidence gives three offset groups, two pale and one terracotta, with a notch between them. The painted balconies between trunks in 12 give a weak colour cue. The foreground building at the left of 10 should not be attributed wholesale to 84. This is a context-based model with limited direct facade evidence.

## Stages 1 and 2

* 78. The baseline had paired grey openings but no salmon guard in 02, and an entirely flat rectangular top. I split the end banks, opened the centre and introduced projecting decks. The salmon sections read in 02 and 06. The two roof colours and projecting eaves are missing.
* 80. The baseline lacked the recessed red return visible in 09. I split the flanking rooms around a deeper, narrow stair opening. The side view now shows the red shaft, while the roof comparison shows an opening indistinct from the surrounding viewer ground.
* 82. The baseline recovered a broad dogleg but missed the broken ends and stacked projections in 03. I increased the offset and broke each end into separate returns. There are now two independent stacks, but no high end screen or differences in roof colour.
* 84. The baseline filled too much of the central garden. I shortened and recessed the middle group, changed the rear extent of the right-hand group and added smaller wings around both. The oblique view has a clear forecourt. The same flat cap on all volumes does not explain the tile.

## Stage 3

* 78. I split the roof into longitudinal main spans and separate short shoulders around the open slot, with a warmer red left field. The plan reads as two distinct generations of roof finish. The landing windows below are still flat and the entrance is absent.
* 80. The same shaft now has a paved floor below its mouth and discrete gable edges. The left group is dark grey and the right pale to follow the tile. The end recess is visible in the side view but the facade appears unoccupied, with identical open balconies.
* 82. The two high masses have individual grey and red roof fields. I added a raised divider at the side of the red wing corresponding to the stepped wall in camera 03. The top profile is less uniform. The left stack of the closeup is particularly sparse, without resident details.
* 84. Each component has its own gable, side roofs and flues. The red field moves to the rightmost group. The resulting notch is visible in plan but the rear is still an inference. The centre faces the court with the same windows at grade as in the flats.

## Stage 4

The entry and residential diagnostic views move from the default middle seam to the second module in this pass. The three capture poses and standard orbit remain unchanged. The final generator uses this closer framing for regenerated diagnostics at stage 3 as well.

* 78. I added a covered entrance under each paired stair, mounted condensers and shutters, and modelled the separating vertical blades. The closeup now shows individual units and divided windows. More of the central grey strips in 02 are shuttered than in the model.
* 80. The resident variation rule now permits enclosed balconies and the window backs have actual frames. Camera 09 still loses most of the red recess behind a deep blank return. The entrance looks identical to the one at 78 apart from finish.
* 82. Balconies received partial enclosures, glazing and horizontal rail detail. The broad shield in 03 still has too regular a top edge and insufficient depth at the corner. The visible deck stacks are thin.
* 84. Each part has a protected entry to the court side. The resulting entrance view is legible but the immediate ground lacks the planted margins suggested by 12. The tile also has a stronger return from the middle roof towards the street and a small rear cap.

## Stage 5

* 78. I varied the opening infill, deepened the drop on the shutters in the wide grey strips and gave the balcony lips darker returns. The new closeup shows the pale shuttered columns between salmon-coloured guards and isolated condensers. The number of closed shutters is an estimate based on 02, especially in the other half. Roof pitches are inferred.
* 80. I brought the recessed red stair forward inside the two white end wings, added shallow end-wall joints, changed the rate of enclosures and modelled the door return, light and intercom. The side inspection shows the stair more clearly. The 09 camera still exposes much less of this strip than the photograph. The depth of the returns and the rear elevations remain uncertain.
* 82. I widened the side masses, projected the left corner of the forward group and stepped the parapet again over the main roof. The 03 silhouette now has a raised end. The balconies have deeper dividing cheeks and a greater share of the residential bay. The detailed lift and roof construction behind the wall cannot be read from the tile. The end supports and sheltered threshold are contextual.
* 84. I pulled the middle group further back, extended a narrow return on the left of the central court and added an independent rear roof head. The top view now contains the irregular joint and larger void, while the entry view has planted margins and a recessed door. The amount of glazing, balcony repetition, returns and entrance positions remain weakly constrained. This building should be the first candidate for a winter or inner-court survey.

A preliminary attachment check found that shutters on narrow openings without mullions could sit away from the top of the frame. I fitted a physical roller box spanning each opening and rendered the final stage again. Stage 4 is retained as a historical comparison and may contain those offsets.

## Checks and adaptive limits

The default is stage 5. Stage 0 uses the baseline. Native stages 1 through 4 were compared against their individual geometry builders for each address. All 16 matched. The stage 5 shutter roller fix is guarded to that stage. RTX review produced 19,320 triangles for 78, 18,480 for 80, 24,336 for 82 and 31,440 for 84.

The accepted widths are 32 to 132 m, depths 15 to 44 m, levels 4 to 24 and changes 0 to 4. Width changes the number of complete paired stacks. Depth changes the bank lengths and preserves a bounded opening. The projection of the balconies stays at 1.15 m or 1.36 m for 82. Level edits move the roof to the top of the rebuilt stack. The resident setting drives shutters, machines, balcony fills and planter variants deterministically.

I checked finite row extents and fixture proximity with `tools.check_jane_attachments.isolated(rows, details=True)` on all four native stage 5 models at changes 2, then with changes 4 at (width, depth, levels) of (32,15,4), (40,22,4), (132,44,24), (41,19,10) and (63,41,12). The corrected 24 builds returned no isolated fixtures. This is a geometric screening test. It does not certify the concealed structure, roof intersections, accessibility or all possible combinations. The native models received the visual comparisons.
