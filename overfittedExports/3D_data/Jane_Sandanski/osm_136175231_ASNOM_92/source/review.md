# Family 25 • ASNOM 86, 88, 90, 92 and 94

## Context reconstruction and confidence

These are four-storey **contextual** candidates. All five OSM records give four levels. The distant cameras largely see parked cars, vegetation or other buildings. I reviewed the source contact sheets and local satellite crops and compared the nearby 78/80 studies, 104/106 and shorter 110/114. Similar appearances are priors for modelling. No photographed face has sufficient support to infer all of the actual door, balcony, colour or alteration positions. None of the foreground towers was reassigned to these blocks.

| Address | OSM | Local plan reference and yaw | Evidence used for camera rows |
|---|---|---|---|
| 86 | osm_136175233 | 35.6 × 18.6 m, 127.99° | Five indexed rows all from nearly the same position, around 74 m from the centre. Row 1 and two additional views, osm_53724741 row 10 and osm_53724739 row 4, show substantial vegetation and adjacent buildings. |
| 88 | osm_136175229 | 40.0 × 20.4 m, 127.83° | No indexed photographs. All three are nearby context views. Rows 0–2 are osm_40012373 row 7, osm_53724725 row 4 and osm_136175234 row 5. The visible tower is not this building. |
| 90 | osm_136175230 | 63.4 × 16.0 m, 212.92° | Five indexed rows, two positions. Row 0 and two additional views from osm_136175227 row 2 and osm_53724725 row 4. The taller buildings and trees in front obscure this inner block. |
| 92 | osm_136175231 | 57.6 × 18.6 m, 215.78° | Eleven indexed rows. Rows 4, 7 and 9 show the approaches. The gabled balcony tower behind the blue building in row 4 belongs to number 106. |
| 94 | osm_136175232 | 73.7 × 19.1 m, 123.73° | Sixteen indexed rows. Rows 1, 5 and 14 show the end approaches and the nearer number 104. Row 5 looks along a relatively clear map bearing but actual trees obscure the elevations. |

The neighboring camera check counted intersections along segments from candidate camera locations to the centre and footprint vertices. This only tests two-dimensional occlusion by mapped buildings. It does not account for vegetation or elevation. In particular, even the borrowed views of 88 have blocked rays. The visual comparisons present the complete isolated candidate in the camera pose with foreground objects absent. A camera row is not a guarantee of visibility.

## Baseline and first improvement

For stage 1 I used the OSM dimensions and, for number 94, the corner cut. The stage 2 section intervals come from registered satellite crops. To reproduce the reference frame, sample the local mosaic about the inventory centre, rotate a 750 × 750 native-pixel tile by the listed yaw, crop x=175..575, y=280..470 and display at double size. The origin is (400,190) and the approximate scale 9 displayed pixels/m. Each FIELDS row stores the next x break, rear and front y, approximate pitch break and tone keys. Projection of the high roof onto ground is approximate. Dimensions are allowed to extend past the simplified OSM bounds. The measured plan is a shape guide, not a cadastral revision.

- **86.** A plain box omitted the white end, central notch and offset warm wing. I traced eight sections with the southward projection concentrated toward the right.
- **88.** The baseline was nearly indistinguishable from 86. I replaced it with eight separate sections, bringing the lower left forward and extending the upper block behind the centre.
- **90.** The straight bar ignored two deep opposed offsets. I fitted ten sections around the short connector and two pale rear projections.
- **92.** The regular grid omitted the deep projection just inside the red end and staggered far return. I traced eleven strips with two enlarged ends and shallower intermediate widths.
- **94.** The single corner cut missed the steps on both sides. I separated the short left arm, middle block and offset right wing into eleven component intervals.

## Second improvement after inspecting stage 2

The revised footprints gave direction to the wings but each interval still ran a single flat colour from front to back. I split the pitches at the contrasting fields in the enlarged local images, constructed inclined faces and generated the exposed gable where one profile rises above the next. Pitch is estimated. The algorithm splits the boundary where profiles or wall heights cross. It avoids putting two full gable surfaces at the same internal plane.

- **86.** The red top swallowed most of the pale end. I carried the light left plate over the warm interval and changed the depth and tone below the rear return.
- **88.** The straight strips missed the dark front of the left projection. I changed the pale rear to grey below the offset crease, with a warmer end across the notch.
- **90.** The rightmost wing looked entirely pale. I separated the grey and warm front fields from the two bright rear slopes and used different ridge positions across the narrow connection.
- **92.** The flat study ran the brightest fields through the lower roof where the satellite shows darker returns. I divided the slopes and assigned vent groups to the longer fields.
- **94.** The warm centre extended too far forward. I changed the front of the red ridge to grey and brown and split the opposite end into its stepped light and grey pitches.

## Third improvement after inspecting stage 3

The roof detail renders now showed distinct changes of height and tone. The façades still read as uniform window grids. I used the plan's stepped ends to propose stair bays and balconies at the larger exposures. Narrow strips are unsuitable for a terrace. A front stair includes a glazed entrance and canopy. The lower levels remain an interpretation.

- **86.** The wide, recessed front looked blank below the folded red roof. I placed two circulation bays and warm apron terraces on the outward branches, recalling the lighter gable stacks of 106.
- **88.** The two offset groups lacked a visible common entry rhythm. I separated them with three stair cores and alternating muted-panel and open rail fronts.
- **90.** The view into the central notch showed identical openings across both sides. I assigned a stair to the central group, two more on the wings, and projected rail balconies on the broader flanks.
- **92.** Its longer stepped frontage appeared as one continuous apartment grid. I used four stair sections and returned warm balcony panels at the outer ends.
- **94.** There were no openings large enough for access at the transition of the arms. I distributed three entrances and alternating closed-apron and open-rail balconies along the L-shaped building.

## Fourth improvement after inspecting stage 4

All five had a single column of openings in otherwise blank end walls. The terraces repeated the same configuration on every level, balcony enclosures were absent and the upper slopes lacked sheet subdivision. I added framed end strips and joint lines, individual closure assemblies, sliding lights, sun control, planted boxes, compressor cases and sign-free entrance trim. The controls select a deterministic subset of changes. Awning rails anchor at the host wall, planters rest on slabs and condenser grilles meet their cases. The new folds track each local pitch rather than running across the ridge.

- **86.** The wide ends only had a stair slit. I added a narrower secondary light where the return is deep enough and layered the porch coping. The revised detail shows framed enclosures between the red fronts. The end pattern and exact red hue are inferred.
- **88.** The middle of the block looked almost identical across both sides of the notch. I used more glazed closures, a pale apron and short vents in the end panels. The revised right-hand group retains more exposed railing. No camera confirms these individual choices.
- **90.** The stage 4 bay detail showed three identical balcony rows across the pale wing. I added partial infill, a local awning and an offset secondary window on the end. In stage 5 the three stacks have different levels of enclosure. The dark gap between the two wings may contain less building than the narrow connecting interval assumes.
- **92.** The corner projection and recessed front entries had very similar trim. I added contrasting entrance fascia and coping, warm and glazed balcony panels, vents and exterior equipment. The rear remains repetitive and this elongated candidate extends beyond both ends of the broad OSM rectangle.
- **94.** There were long bare end walls and an unbroken grid next to the central stairs. I introduced a second end light, door kick plate and transom, a greater fraction of enclosed bays and locally varied blind drops. The door study now shows the transition to the recessed wing. The central return and all individual fittings need direct evidence.

## Ground projection check

I compared the union of the native wall rectangles excluding the balcony projections against the inventory polygons in local metric coordinates. Rounded areas in square metres are model / OSM.

| Number | Areas | Nearest other mapped polygon, metres |
|---|---:|---:|
| 86 | 723 / 658 | 12.50 |
| 88 | 734 / 815 | 4.50 |
| 90 | 959 / 1011 | 12.12 |
| 92 | 1,194 / 1,075 | 11.44 |
| 94 | 1,003 / 1,213 | 14.51 |

The nearest polygon for 88 is the nominal outline of 90. The dimensions above refer to walls versus inventory, not clearances between edited models. OSM is an approximate envelope and the roof patches can be displaced from their wall positions. The larger differences at the ends of 92 and 94 should be checked against further views before treating them as precise.

I also transformed all five native box assemblies into one east/north coordinate frame and checked the ten pairwise plan distances, including projecting balcony slabs and entry hoods but excluding triangular roof faces. The smallest gap was 8.46 m between 86 and 88. The 88–90 gap measured 10.08 m. These are geometry checks, not measured separation distances on site.

## Reproduction

Run `.venv/Scripts/python -m tools.family_cycle 25 1` from the repository root and repeat with 2, 3, 4 and 5. The default stage is 5. I inspected the individual comparison sheets at each of the five stages. The files are local at `overfittedExports/renders/jane_sandanski/family25_ADDRESS_STAGE.jpg`. The 86 and 92 overviews can crop the most projecting ends at the original inspection framing. Use the oblique studies for the entire form.

All twenty GLBs regenerated for stages 1–4 at native geometry were byte-identical to their saved review versions. The detailed fixture proximity check returned zero flags in all five final native builds, the minimum size with variation 0 and the maximum with variation 4. Bounds are width 25–120 m, depth 14–42 m, 3–15 levels and variation 0–4. A proximity pass does not prove that a resident's exact alterations were observed, that shadowed links exist or that the interior circulation is usable. Candidates only. No commercial names, lettering or production packages were generated.
