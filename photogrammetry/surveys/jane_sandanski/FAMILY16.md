# Family 16 | ASNOM 116, 112 and 110

## Ownership and geometry

All three ways have eleven tagged levels. Only 116 and 112 are supported as towers. The inventory stores a camera's planned object. Neighboring facades can occupy most of the picture. The headings below compare each center bearing against the panorama yaw, using 82,727 m per degree longitude and 111,319 m per degree latitude. Negative bearings are left of center.

| Frame | 108 | 110 | 112 | Interpretation |
|---|---:|---:|---:|---|
| 0741 | -43.0 degrees | -2.0 degrees | +36.9 degrees | The tall left mass is 108, the low central block partly behind trees is 110, the rose-railed tower on the right is 112. |
| 1464 | -6.0 | +29.9 | +72.0 | The right edge shows the best view of 110's deep balconies. The nominal target is 108. |
| 1132 | -84.3 | -48.4 | -6.3 | A second crop from the same camera position shows the left part of 110 and crown of 112. |
| 0807 | -84.6 | -61.2 | -29.0 | The visible low and middle storeys on the left show 112's rose rails and repeated condensers. The nominal target is 114. |

These four rows are in skopje_region_20261218_152913_324959. Local positive Z faces northeast. The input OSM centers are retained. The plan dimensions include the observed offsets of the wings and the projecting bays. Estimated widths from the satellite patch exceed OSM at all three addresses, particularly at 110 where the gray roof runs roughly 22 m across. The satellite mosaic is approximately 0.222 m per native pixel. Camera headings and building coordinates have no per-photo tuning.

- **116, osm_40012373.** 19.8 by 20.8 m, 11 levels, 217.3 degrees. Ten camera rows. Rows 5 (1057), 1 (0353) and 7 (0351) show the upper white rails, gray-blue spandrels, smaller stair windows and enclosed portions. The right edge of the road view includes a separate shorter neighbor.
- **112, osm_136175226.** 19.5 by 19.5 m, 11 levels, 217.6 degrees. Nine rows plus 0807 from osm_136175234 row 5. Row 0 is 6073 in skopje_region_20261216_233524_038476. Row 7 is 1132. The tone of the railings, raised returns and light roof surfaces differ from 116.
- **110, osm_136175227.** 21.6 by 15.55 m, 5 inferred levels, 213 degrees. Seven rows plus 1464 from osm_136175228 row 6 and 1132 from osm_136175226 row 7. A single gray ridge spans this footprint. Four repeating apartment tiers above a low base fit the photographed eaves and long balconies. The lowest storey is screened and the exact floor count needs confirmation. No change was made to the OSM record. Additional views are resolved by index without modifying the inventory.

## Three review passes

1. **Envelope.** Assemble two offset diagonal wings and lower returns for the towers, and a separate wide low slab for 110. Compare the three selected views and rotated roof tile for each address. The stepped tower outlines are visible, but solid parapets obscure the loggias. In 0807 the rose panels are visibly too solid. The 1464 view reveals that 110's center should project nearly as far as the terrace slab.
2. **Opening depth and balconies.** Split the tower balcony guards into a short kick, pickets and light rails. Add independent doors behind them and model closed bays as full volumes. For 110 extend the center bays forward, add small guarded landings and subdivide the broad terrace openings into door and window groups. The second inspection shows three undivided flat roofs, repetitive glazing and no credible approaches at grade. Several windows and blinds visible in 0807 are missing.
3. **Roof, access and individual fittings.** Lift the tower shoulders, build paired roof slopes with fascias and seams, connect them to a vented core and add porticos. The rotated 112 tile places the roof's red field on the positive-X rear return. The first overhead inspection exposed its wrong placement and the final pass corrects it. Use a single offset ridge over 110 with two vents. Add shutters, condenser mounts, side windows, high shades and covered entrances. Ground access, unseen rear facades and the widths of roof subdivisions are inferred. Explicit exterior geometry remains more regular than the imagery, particularly the canopy depths and closures. No commercial names are applied.

## Reproduction and limits

Run python -m tools.family_cycle 16 1, then repeat for 2 and 3. Review sheets are local under overfittedExports/renders/jane_sandanski/family16_NUMBER_STAGE.jpg. Pass 3 renders all direct and extra inventory rows plus eight inspection views per address. Stage 3 review meshes have 29,124 triangles and 228 night channels at 116, 30,868 and 228 at 112, and 14,844 and 96 at 110.

The generator accepts width 14 to 48 m, depth 14 to 40 m, 4 to 25 levels and resident changes 0 to 4. It repeats sections on wider plans, keeps ordinary balcony depths bounded, and adds service windows to deep low-rise ends. Sixteen extremal combinations per address passed generation and channel validation with four workers in tools.package_capitol.variant. All three native recipes passed tools.check_jane_attachments.isolated. These tests do not guarantee intersection-free geometry or validate the reconstruction as surveyed construction. Production export awaits review.

## Pass 4 | Individual refinement

Run python -m tools.family_cycle 16 4 to reproduce the current default. The shared renderer generated 22 views for each tower and 21 for the lower block. The contact sheets and detail views were inspected separately.

- **116.** The third pass extended the red roof too uniformly to the back. A raised red front stair wing now meets a lower transition strip, an independent rear ridge and a lighter descending end. Flashing follows the step changes. The service head has a raised edge and center seam. In 0351 the white stack has a broad opaque closure at mid-height. The return now has two adjacent enclosed tiers with front and side glazing. The tower's main camera in 1057 supports the narrower lateral stacks and the upper condensers. The exact ground entry behind foliage and some lower closures are inferred. Review geometry has 35,372 triangles and 265 channels.
- **112.** A deeper red-roofed return descends into a short pale rear field. The offset core separates the two principal light slopes from the smaller gray street-side surfaces. In 0807 the rose balcony aprons continue below open rails. Some have privacy panels or an enclosed sash under a shutter. These states were split into separate assemblies with reduced projection on the return elevations. The repeated condensers remain on the left infill strip. Glare and partial visibility leave the upper enclosure sequence uncertain. Camera 9 still has a perspective mismatch. Review geometry has 36,380 triangles and 262 channels.
- **110.** The satellite patch supports retaining one ridge. Its flue penetrations now have flashing, with gutters, elbows, downpipes and clamps at the eaves. Frame 1464 shows two independently lowered shades over the broad upper balcony. The updated terrace uses separate rollers and unequal drops. A high strip of lower glazing in 1132 motivates the subdivision of the base. The recessed entrance is framed and lit. Neither its precise location nor commercial use is established. The five-level interpretation is unchanged. Review geometry has 16,260 triangles and 104 channels.

The models have no tenant or advertising names. Each received the same sixteen extreme variant checks as pass 3. All 48 passed. No native fixture was flagged by the attachment screen. Triangular roof fields are outside that proximity test, so the intersections were also reviewed from above. Earlier native primitive lists for all three addresses matched their prior generators exactly at stages 0 through 3. These checks cover renderability and contact at the tested settings. Roof pitches, internal drainage and concealed elevations remain estimates.
