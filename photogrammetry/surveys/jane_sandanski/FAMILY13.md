# Family 13 | Jane Sandanski 101 and 103

## Evidence

- 101 (osm_127328383). The inventory has eleven rows. 0668 (row 4) and 0672 (row 6) show the stair side from two bearings. 1120 (row 0) shows the crown and annex. The ground level is behind shrubbery and fencing. Front-facing evidence is strong. The back is inferred. The local positive Z direction faces northeast, with an OSM-based heading of 216.2 degrees for the camera looking straight at that face. Width and depth are 24.52 and 18.98 m.
- 103 (osm_127328385). Seven rows are available. 1124 (row 0) and row 6 repeat one location and heading. Only 1123 (row 4) adds a substantially different bearing with a legible roofline. Tree crowns block the remainder. The upper side includes a small inset opening, a recessed service balcony and dark green eaves. Separate satellite evidence shows four roof fields with pale and grey finishes. The reproduced stair elevation and base at this address are context hypotheses. The OSM footprint measures approximately 23.77 by 19.77 m, with a 215 degree local heading.
- Both records cite skopje_region_20261218_152913_324959 and the local satellite mosaic. The overhead views are rotated to building axes. No imagery is embedded in the generator. The roof shadows and parallax preclude measuring exact pitches and depths.

## Render, inspect and revise

1. **Stepped wings.** Break the unstepped baseline into a narrower circulation core, two high interior volumes, recessed loggias and lower outer shoulders. Add the two low lateral extensions. Inspection showed that the OSM count alone left 101 short of the observed crown in 0668. The plain stair mullions did not match the horizontal divisions and the loggia fronts were undifferentiated. At 103 the roof appeared to the left of the visible fragment and the upper service opening was missing.
2. **Stair and returns.** Treat the input of nine levels as the repeated residential tiers above a ground storey. This is a visual hypothesis, including its transfer to 103. Use H-shaped stair transoms, dark lining, masonry strips and select closed loggias. Supply separate balcony slabs, doors, side returns and rails. Install small roller housings and bracket-depth condenser boxes. Reconstruct the side service stack and thin windows from the limited 103 views. The roofline height in 0668 improved, but the paired roof surfaces remained joined into a single flat sheet. The front entrance was still a window. The 103 review needed a further heading correction for 1123.
3. **Independent roof fields and entrances.** Add separate split points for each side, four sloping main plates, lower side plates, standing seams, stacks, raised central service box and end vents. Use reddish surfaces on 101 and two tones of grey with green trim on 103. Give the ground floor recessed glazed doors with handles, a step and landing, and separately supported shelter roofs beside the portal. The final roof slabs now read separately, while chimney heights and seam count remain uncertain. The 101 front retains more regular infill and cooler glass than the photograph. The 103 base and its exact cladding remain unverified. Neither building carries advertising.

Review camera bearing offsets at 103 are -11.4 and -20 degrees to approximate the observed upper corners, with no change to the OSM transform. Rows 0 and 6 must only count once as evidence. Comparisons show unobstructed geometry and do not simulate vegetation.

## Reproduction and limits

Run python -m tools.family_cycle 13 1, then repeat with 2 and 3. Local sheets live in overfittedExports/renders/jane_sandanski/family13_NUMBER_STAGE.jpg. The third cycle requested every inventory camera and eight inspection views per building on the RTX renderer. Each final review geometry has 16,900 triangles and 198 night channels. Production export awaits review.

Width changes add complete stair sections. Depth changes add side service stacks and annex openings. Changes from 0 to 4 affect closures, blinds and air conditioners. Four workers validated 16 generation and channel combinations on each address via tools.package_capitol.variant, crossing widths 16 and 48, depths 18 and 40, levels 5 and 25, and alterations 0 and 4. These checks do not certify every intermediate dimension or collision. Visual inspection used the native dimensions.

## 04 | Roof junctions, openings and fixtures

Run python -m tools.family_cycle 13 4. Stage 4 is the review default. Neither inventory pose was modified.

- 101 (19,984 triangles, 200 night channels). The first low left loggia now has a solid guard, the next a dark shade and an upper enclosure a smaller inset window. These changes and the irregular condenser layout follow 0668. The right ground bay gets a separate glazed entry under a light canopy. The central entry now has a fanlight, attached pulls, light, bell and handrails. The front render matches the stair rhythm but retains cleaner undamaged finishes. The rear doors and hidden ground treatment are conjectural.
- 103 (20,836 triangles, 200 night channels). The visible upper return has finer horizontal rails, a slatted shade on guides and green apron with narrow seams, following the small exposed area of 1124. The split between lighter and darker fields is offset from the neighboring roof. Additional ridge flashing, drain edges, service-room cap seams and stack bases also appear on 101. The upper roof match is much better supported than the ground floor or the apartment loggias. Exact cladding type and vent stacks remain inferred.

A review of the final detail renders confirmed the handles and canopy arrangement at the native scale. Eight disconnected pulls on each building received short anchors and both passed tools.check_jane_attachments at their native settings. Sixteen extreme variants per building passed generation and channel validation. Native stages 0 through 3 matched their prior primitive lists exactly. No production export.
