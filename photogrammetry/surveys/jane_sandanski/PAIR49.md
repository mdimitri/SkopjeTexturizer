# Jane Sandanski 49 | osm_127328372

Reference in the register is 22 assigned rows, eight camera positions. Each row remains separate. Nominal model dimensions are 18.1 by 24.3 m and eleven floors. Local +Z faces the street. This is a review candidate only.

## Evidence

- Row 11 captures the west side, two vertical shutter strips on each front return, a deep narrow central slot and stepped green right roof. The dark glazed low volume has a warm brick skirt, pale valances, a flat cap and glazing around the left corner. Its exact dimensions and occupancy are uncertain. The advertising was left out.
- Row 8 shows the green front-right roof, twin dormers and side balcony projections. Row 2 shows the upper connecting landings and canopy line. Trees cover much of the lower building. The rotated tile supports two pairs of unequal roof areas and a smaller central block. The rear elevation, internal uses and exact roof pitches are inferred.

## Independent iterations

1. Pass 02 replaced the two full-depth rectangular slabs of pass 01 with four wing masses of different lengths, four roof surfaces, two dormers and a raised lift room. The metal-framed shop started as one glazed volume. The matched camera 11 and 8 renders showed blank shop ends, uniform windows and exposed generic slabs. The plan view showed an excessively clean roof.
2. Pass 03 subdivided the annex into individual glazed bays with side returns and valances. Shutters, condensers and rail or glass infill responded to floor and alteration level. Inspection of row 11, side elevation, entry and roof revealed narrow unsupported-looking central rails, an uninterrupted brown shop base, missing window reveals and no service details on the roof.
3. Pass 04 introduced projecting piers between recessed vertical windows, side eaves and entry, landing pickets, shop brick courses and mullions, individual awning and light details, green roof seams and edge fascia, flues and a curbed central mechanical cap. The commercial vestibule, service details, hidden shutters and each individual enclosure are hypotheses.

## Reproduction

Run python -m tools.pair_cycle 49 2 followed by 3 and 4 as separate commands. Review sheets cycle49_2.jpg, cycle49_3.jpg and cycle49_4.jpg reside locally under overfittedExports/renders/jane_sandanski. Source photos and satellite tiles remain local. Width beyond one tower repeats the paired mass. Floor count repeats individual aperture and railing units. The generator produces a visual exterior, without interior plans or proof of a watertight Boolean union.

Inspection of pass 04 confirmed the dormer pair, green seam roof, railings and commercial glazing. Rear openings and flue locations are approximate and the modeled shop appears more regular than the photo. The left balcony return remains simpler than the resident-altered original. All 32 pass 04 views rendered on RTX, producing a 32,436 triangle mesh with 333 lighting channels. Stages 02 and 03 reproduced byte-for-byte. Sixteen geometry variants using width 16/48, depth 18/40, levels 5/25 and alterations 0/4 passed positive-size checks.

## Stage 5 review

The new default in pair49.py is stage 5. Run `.venv/Scripts/python -m tools.pair_cycle 49 5`. The new review model has 36,688 triangles.

- Rows 8 and 11 show the green right-hand roof and two small dormers from opposite sides. The previous green cap was flat underneath them. I formed two sloping fields with raised seams, a ridge, gutter, rear flashing and edge profiles. The dormer cheeks now extend back to meet the pitched skin. Roof pitch and joint details remain estimates.
- The side elevations in the photos have varied balcony treatments. Added selected screens, cloth shades, brackets and intermediate bars at the recessed landing. Moved side downpipes to the outside of the balcony panels.
- The low frontage gains coping, an extractor with a short duct, entrance jambs, stair rails and a lower step. The side entry has reveals, a threshold extension and pulls. No advertisements or brand marks. The screen patterns and exact mechanical layout remain inferred.
- Inspected the camera comparisons, elevations, podium and aerial render before and after the dormer and downpipe corrections. Native stages 2 to 4 still matched the preceding generator. Stage 5 produced finite coordinates and positive box dimensions for 48 combinations of widths 16, 29.99, 30, 48, depths 18, 21.5, 40, levels 5, 25 and changes 0, 4. Native fixture connectivity passed. These checks do not certify every possible intersection.
