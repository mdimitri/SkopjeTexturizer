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

Run python -m tools.family_cycle 19 1, then repeat for 2 and 3. These are the first three historical passes. Local comparison sheets live in overfittedExports/renders/jane_sandanski/family19_NUMBER_STAGE.jpg. Stage 3 used the RTX renderer for all 29 inventory and adjacent rows, including repeated positions, plus twelve inspection views per building. All angles were rendered. The visual review focused on the sheets and the roof, facade and balcony details. Three selected photos per site include the useful upper views. Occluded pixels supply no assumed evidence.

| Address | Review triangles | Night channels |
|---|---:|---:|
| 102 | 16,204 | 169 |
| 100 | 16,120 | 169 |
| 98 | 15,868 | 169 |

Whole stair units repeat as width increases. Additional window bays support deeper plans while retaining end terrace depths. Four workers validated generation and channel integrity using tools.package_capitol.variant for each combination of widths 16 and 52, depths 16 and 42, levels 4 and 24, and changes 0 and 4. All 48 combinations passed. The native attachment screen in tools.check_jane_attachments.isolated returned zero flagged items for each address. These checks do not prove exact facade matching, watertight solids, or conflict-free geometry for every possible edit. Production export awaits review.

## Pass 4 and review history by address

Use python -m tools.family_cycle 19 4 for the new default. The following comparisons describe differences visible in the selected frames and sheets. The first model was a working baseline. Passes 2 through 4 were the three revisions following inspection. This is a retrospective record of observed differences, not a contemporaneous log of individual optimization decisions.

### 102

- **1 to 2.** In 0260 and 0264 a tall three-slot head sits over a pronounced dark opening. Pass 1 had the slots but the link underneath read as pale glazing. A dark inner lining, deeper shaft faces and narrow stair glazing separate the shadow from the brick strips in pass 2. Width and depth remain estimates.
- **2 to 3.** The stage 2 plan had two unbroken roof planes where the tile has short fields, a diagonal change of tone and a red strip crossing the center. Splitting the wings and forming an actual hip put two red facets at the front left in the overhead render. The crosspiece is an inferred connection.
- **3 to 4.** The earlier slopes ran straight to the rear edge and the tile has two lighter subdivided ends. Shorten both rear slopes and insert separate pale stepped decks with a 63 percent width split. Additional fin bars, panel joints and a porch edge refine the front. The fourth top view now separates pale end panels and preserves the red hip, with a more regular center gap than the tile suggests.

### 100

- **1 to 2.** The first oblique comparison with 1278 showed a blank strip between the end balconies. Brick piers, projecting rooms and pale bands filled this space. The second side elevation now has a continuous apartment frontage. Foliage prevents counting all lower bays.
- **2 to 3.** In pass 2 the pale roof was uniform and closed balconies looked like undifferentiated infill. Offset slopes, the small muted hip, glazed sashes and shutter drops broke up those areas. The roof is predominantly light in the third overhead view. The muted hip color and closure locations are hypotheses.
- **3 to 4.** The third side elevation looked regular, with the top corner partly filled and equal balcony depths. The visible high corner in 1278 and the opposite flank in 0258 suggest greater relief. Keep upper terraces open, project the forward stack farther, strengthen brick piers and divide the enclosed windows. The rear roof gets the pale two-part termination. The final side view shows the open upper rails and pale lintel bands, but the obscured brick piers and most shutter drops remain inferred.

### 98

- **1 to 2.** The first render of the head lacked the thin raised edges visible in 1274. Full-depth cheek walls and capped edges produced a taller edge around the dark openings in pass 2. The additional side bays follow 100 because comparable areas of 98 are screened.
- **2 to 3.** Two solid red roof fields did not show the central depression or the staggered roof runs. The third overhead render separates four short fields per wing and retains the red finish. A visible green detail behind the fence suggested the entrance canopy color, but its exact position and use are uncertain.
- **3 to 4.** The third roof was red to the very back despite lighter tile features. The entrance was still a flat canopy over a door. End decks, an edge fascia, intercom, framed soffit and supported handrails add depth. The rail layout follows the other two addresses. The rear windows and resident fixtures are contextual throughout. In the fourth sheet the ends contrast with the remaining red fields, and the entrance view shows the green fascia and paired supports. Exact entrance shape is unverified.

The final attachment screen found unanchored intercom boxes in the first version of pass 4. They were moved onto the door jambs. All three native addresses then passed the box-based fixture test, as did generation and channel validation for 48 extreme variants. The earlier native primitive lists from stages 0, 1, 2 and 3 matched exactly. These checks cover the sampled geometry and cannot establish the exact stepped rear profile from a single satellite view.

The fourth pass review models have 21,388 triangles for 102, 21,976 for 100 and 21,244 for 98. Each has 169 night channels. No production export.
