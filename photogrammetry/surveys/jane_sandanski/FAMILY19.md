# Family 19 | ASNOM 102, 100 and 98

## Evidence and assignment

All three OSM ways are tagged eight levels. The reconstruction retains that count. Their street elevations mostly face northeast. The nominal camera for a particular address may contain two buildings. I checked the headings of the other OSM centers relative to each camera before transferring details. Values below are bearing differences in degrees, negative to the left, positive to the right, from local east and north distances using 82,727 and 111,319 metres per degree. Rounded to one decimal.

| Camera | 102 | 100 | 98 | Interpretation |
|---|---:|---:|---:|---|
| 0260 | +2.3 | +54.3 | +92.7 | 102 lift head near center. Only the edge of 100 may be visible on the right. |
| 0264 | -3.0 | +38.4 | +47.5 | Clear high openings at 102. The brick return farther to the right belongs to the neighboring group. |
| 1278 | -47.4 | +14.3 | +31.7 | 102 at extreme left, 100 front corner right of center. The low white kiosk in front is separate. |
| 0258 | -25.2 | -11.8 | +46.6 | Opposite side of 100. At this bearing 102 is nearly 88 m away. Edge of 98 at right. |
| 1037 | -79.5 | -53.1 | +13.6 | 98 crown on right, separate high wall at far left. |

Cameras come from skopje_region_20261218_152913_324959. I inspected the inventory rows at all three addresses, additional neighboring assignments, and local satellite tiles at about 0.222 m per native pixel. Nearby frames did not yield unobstructed lower floors. The earlier capture sets with similarly numbered way IDs ending in 418 and 419 depict other buildings and were excluded. The comparison renders do not contain the trees, vehicles, kiosk or neighboring buildings.

- **102 (osm_38004416).** Nine direct records and 1278 from osm_38004414 row 1. Main comparisons use 0264, 0260 and 0263. The tower center is the inventory center. Nominal width and depth are 20.9 and 22 m with heading 217.34 degrees. The dark slit, three vents, exposed concrete wall and reddish spandrels are especially clear in 0260. The roof tile suggests a red front corner and paler surfaces behind.
- **100 (osm_38004414).** Eight direct records and 0260 and 0264 from osm_38004416 rows 2 and 4 for edge context. Main comparisons use 1278, 1039 and 0258. Width and depth are 20.6 and 22.4 m with heading 215.16 degrees. The brick flanks and pale horizontal floor bands are clearer here than on either neighboring building. The roof appears predominantly light.
- **98 (osm_38004413).** Eight direct records and 0258 from osm_38004414 row 0. Main comparisons use 1037, 1274 and 0251. Width and depth are 20.3 and 22.6 m with heading 215.36 degrees. The red roof and front shaft are distinguishable, but most of the apartments are hidden by foliage. The fence does not establish a commercial frontage.

Dimensions are working estimates informed by the tile and OSM dimensions. Widths of projected balconies, actual wall thickness and exact pitches remain uncertain. Stored camera positions and headings are unchanged.

## Review cycles

1. **Split envelope.** Replace an unarticulated slab with a pair of offset wings, a recessed circulation link and a tall three-slot shaft. In 0264 the initial silhouette approached the pale exposed wall of 102, but the horizontal sills and deeply shaded center were missing. The first 100 side had a blank middle and isolated balconies with heavy parapets. The 98 shaft needed the raised side walls visible in 1274.
2. **Flanks and entry recess.** Deepen the center slot, add fin walls and reveal strips to the stair windows, and distinguish shutter drops. Move the corner balconies toward the ends seen in 1278. Build their slab, brick apron, pickets and rail returns separately. Add projected side rooms and change the thin central brick bands into full-height piers. The second review improved the flank of 100. In the overhead comparisons all three roofs were still two uniform plates. Entrances were absent and the inferred rear had unbroken rows of identical windows.
3. **Roof, access and individual details.** Divide each wing into four shallow sloping fields using separate split positions on each side. The front left bay gets a diagonal hip. A short crosspiece links the wings while leaving their roof gap visible. Add seams, vents, a lowered valley and separate street and rear doors. The 98 entrance uses a green canopy suggested by the low feature behind the fence. The projected side bays now support shutters at different heights, glazed enclosures and exposed railings. The rear gets brick and concrete strips and occasional mounted condensers. The roof inspection confirmed the larger red hip on 102, smaller muted red face on 100 and broad red field on 98. The exact seam pattern, equipment and drainage are hypotheses. The unseen facades are more regular than the visible apartments are likely to be. No commercial names were modeled.

## Reproduction and tests

Run python -m tools.family_cycle 19 1, then repeat for 2 and 3. Stage 3 is the default. Local comparison sheets live in overfittedExports/renders/jane_sandanski/family19_NUMBER_STAGE.jpg. The last review used the RTX renderer for all 29 inventory and adjacent rows, including repeated positions, plus twelve inspection views per building. All angles were rendered. The visual review focused on the sheets and the roof, facade and balcony details. Three selected photos per site include the useful upper views. Occluded pixels supply no assumed evidence.

| Address | Review triangles | Night channels |
|---|---:|---:|
| 102 | 16,204 | 169 |
| 100 | 16,120 | 169 |
| 98 | 15,868 | 169 |

Whole stair units repeat as width increases. Additional window bays support deeper plans while retaining end terrace depths. Four workers validated generation and channel integrity using tools.package_capitol.variant for each combination of widths 16 and 52, depths 16 and 42, levels 4 and 24, and changes 0 and 4. All 48 combinations passed. The native attachment screen in tools.check_jane_attachments.isolated returned zero flagged items for each address. These checks do not prove exact facade matching, watertight solids, or conflict-free geometry for every possible edit. Production export awaits review.
