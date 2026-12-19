# Jane Sandanski 27 and 29 | Family 07 | Supervised review

[Register](register.md) / [Model](mint_towers.py) / [Review](../../../tools/review_mint_towers.py)

## Association

The 39 rows at 25 and 31 at 23 include overlapping photos of the smaller towers on the next street. The towers have different footprints from 25 and 23. Match each tower by local camera bearing, the other tower in the same frame and the color and enclosure pattern. Keep 25, 23 and 15 pending. No source pixels were fused. All references use zero-based row indices in inventory.json.

* 27, osm_38003218. Start here with four camera positions and 12 assigned rows. Rows 0 and 1 show the green upper volume and two upper left enclosed balconies. Row 5 shows the side facing 29. Extra evidence from 25 row 6, 23 row 0 and 21 row 2. Wider central block, staggered blinds, split side finish, dark top rail and light and gray roof fields. The lower left closure pattern is partly hidden. The side entry locations and rear layout are hypotheses. 24,804 triangles, 179 glazing IDs.
* 29, osm_38003221. Three camera positions and ten assigned rows. Rows 0 and 1 show the orange shade on the right, white upper canopy and enclosed lower bays. Row 2 shows the side beside 27. Extra evidence from 23 row 4, 21 row 2 and osm_475240711 row 9. Modeled narrower frontage, different railing and closure pattern, ground canopy, warmer roof sections. The dark central roof feature is modeled as a roof light. Its function is unverified. 25,164 triangles, 176 glazing IDs.

## Iterations

Pass 00 tests a plain eight-level envelope. Pass 01 separates the top level and establishes green outer walls, paired center windows and two street stacks. Inspection showed excessively solid balcony fronts, a continuous roof, missing side galleries and the need for local pose corrections. Pass 02 uses individual glazed and open balconies, returns, rails, canopy brackets, exterior air conditioners, side stairs, entrance doors, roof curbs, stepped slabs, vents and a projecting green upper storey. Reinspection prompted side string courses, canopy and trim changes, corrected orbit framing and camera adjustments. Local x shifts up to 5.9 m and pitch adjustments up to four degrees in camera() affect the inspection images only.

The satellite source supports a roughly three-by-three subdivision. Heights, cap materials, ventilation details and rear bay order are inferred. Neither tower has a clear complete rear photo. The models are unbranded. No production packages were created for this review.

## Reproduce

Run `python -m tools.review_mint_towers 0 1 2` with local captures and satellite tiles. Review uses resumable WebGL on the RTX 4070 Laptop. Find mint_towers_street2, detail2, second2, orbit2, plan2, roof2, entries2, compare2 and sequence2 under overfittedExports/renders/jane_sandanski with the mint_towers_ prefix.

Run `python -m unittest tests.grammar.test_mint_towers tests.grammar.test_boulevard tests.grammar.test_gallery_blocks tests.grammar.test_frame_blocks`. Ten tests passed. Separately, tools.package_capitol.variant with four threads checked GLB generation and night IDs for both towers at all combinations of width 15/48, depth 15/40, levels 5/24 and changes 0/4. All 32 combinations passed. Visual checks cover the native models only.

## Supervised pass 03

The review covers 12 assigned rows for 27, 10 for 29 and three neighboring rows per tower. The 28 camera rows include repeated positions. Images remain separate. The overhead comparison uses rotated local tiles for plan inspection and north-up tiles for context.

Both towers now have separate front and rear penthouses joined by a narrower link, three upper caps and six uneven wing slabs with individual curbs, flashing and vents. The sides carry offset stair bays with landing windows, projecting galleries, downpipes and base bands. Sheltered side doors have glazing, sidelights, intercom, steps, handrails and canopy lights. Hedges obscure the entrances. Their positions and details, the rear apartments, exact projections and relative roof heights remain estimates.

- 27 (osm_38003218) has a stronger left roof step, a 1.55 m front upper projection and estimated street slab projections of 1.39 and 1.63 m including edges. The upper left closures contrast with the open right bays. Review mesh has 27,780 triangles and 205 lighting channels.
- 29 (osm_38003221) has a 1.28 m upper projection, bracketed top canopy, orange right shade, 1.51 and 1.44 m street slab projections and warmer roof sections. The dark central patch is modeled as a skylight provisionally. Review mesh has 28,200 triangles and 203 lighting channels.

Street reinspection prompted a clearer separation between balcony doors and kitchen windows, recessed glazing and lower open rails. Entrance views were widened to include steps. Open balconies have no full-height posts. Side and rear window repetition is still more regular than the observed resident alterations.

Run python -m tools.review_mint_towers 0 1 2 3 to rebuild the series or use 3 with prior passes present. The pass 03 sheets include upper3 for penthouses, doors3 for side entries and entries3 for balcony details. The four unittest modules above passed 11 tests. Both pass 02 review GLBs reproduced byte for byte. All 32 pass 03 variant checks above passed for generation and lighting. These checks do not certify every intersection. Production export awaits review.

Approved and exported via python -m tools.package_capitol 27 29. Each package includes GLB, DXF, settings, source, metadata and checks. Binary mesh and lighting payloads match the reviewed GLBs. Production node names use the address and OSM ID.
