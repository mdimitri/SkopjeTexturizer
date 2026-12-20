# Family 18 / ASNOM brick towers

The four tall residential buildings around ASNOM 52, 56 and 60 share brick infill within a pale frame, window flanks with broad concrete ends, and a balcony face with a paired centre and two outer balcony stacks. Their roof subdivisions and orientation differ. The +Z direction faces the street. I used the registered 11 levels, a 0.38 m base and a 2.86 m pitch. The highest band is partly screened or altered in several views. Eleven is a working count, with occupied roof space and exact levels uncertain.

|Address|Map row|OSM way|Approximate width x depth, m|Angle in degrees|Native rows|Selected comparison rows|
|---|---|---|---|---|---|---|
|62|51|38003245|20.42 x 21.04|217.8|13|1, 3, 0|
|58|67|38003259|21.57 x 21.09|215.8|13|8, 4, 13|
|50|20|38003271|19.75 x 18.19|218.1|12|2, 11, 1|
|54|33|38003266|23.02 x 19.71|214.8|13|13, 14, 5|

## Validation and exposure

I screened assigned images and nearby rows whose camera bearings crossed the footprint, enlarged selected crops and examined locally rotated aerial tiles. The review uses approximate survey poses and isolated models. Occluders do not reappear in the comparison renders. Additional rows use the original camera pose and photograph, indexed after the native list.

- **62**. Row 1 is the clearest corner view. The camera sees the pale end pier in front of horizontal window bands on its left and a stack of glass-enclosed balconies on its right. The balcony axis rotates 90 degrees relative to 58. Row 8 is misleading because the prominent longer facade at image left is near 60, osm_38003253, whose centre is about 49 m to local left. The raised upper glazing, white base and air conditioners in row 1 are more useful. The tile shows a mixed red and grey roof.
- **58**. Rows 8 and 4 best expose the main elevation with a projected centre at the top and distinct side stacks. Row 13 appends ASNOM 36 row 6 to check the silhouette on the right. The near tall tower at the left of that photograph is 54, and the low object at the centre is excluded. Roof colours transition from red at the rear to a pale centre and grey near the street.
- **50**. Row 2 shows the upper side face, brick bands around pairs of windows, pale return and raised crest. ASNOM 54 row 7, appended as 12 here, is the same general line of sight toward 50. It should not be attributed to 54. Foliage hides most lower floors and the street face. The pale grey roof and raised centre are stronger constraints than the balcony sequence.
- **54**. Native rows are largely hidden by trees. Rows 13, 14 and 15 append ASNOM 36 rows 0, 11 and 6. The narrow end return, high vertical stacks, staggered closures, open balcony guards and reddish brick grid are visible on the left of these frames. Looking from ASNOM 36 row 6, 54 lies left of 56 and 58 to the right. I excluded the lower centre facade and the nearer utility building. The aerial shows a rear grey field and red-brown roof over the front.

## Iterations

1. Started with the OSM footprint and introduced a six-bay design on the broad face, projecting paired middle and outer balconies, concrete flank shields, stair band and brick infill. I reviewed all four sheets. The side stair strip partly overlapped a window on even layouts, the parapets were too uniform and the roof looked like a single flat lid.
2. Adopted odd flank bay counts, separated stair glazing from projected window courses, and introduced open guards, returns, side cheeks and glazed conversions. Split the overhead profile into sloping fields with different cover materials and a raised central core. Reviewing these sheets showed too little differentiation at the top storey, blank ground treatments, excess symmetry on 62 and missing resident changes. The roof needed additional cross volumes.
3. Added a raised upper return on 62, a low stair extension on 50, different red and grey service volumes on 54 and 58, roof vents, flues, eaves, slab brackets, varied upper balcony brows, railing boxes, blinds, condenser supports, window reveals and residential doors with canopies. Connectivity tests led to frame reveals and longer mounting rails. After inspecting the first detailed render I reduced the speculative accesses to the street and rear. Reran and reviewed each building. The exact entrances, rear designs, roof gradients, mechanical details and patterns of individual closures remain inferred. In particular 50 remains highly uncertain and all four would benefit from clearer near-ground photos.

## Reproduction and tests

Run `.venv/Scripts/python -m tools.family_cycle 18 1`, then repeat with 2 and 3. Sheets are local in `overfittedExports/renders/jane_sandanski/family18_{number}_{stage}.jpg`. The stage 3 run used the RTX 4070 Laptop GPU and produced all 56 survey views including the extra rows plus twelve inspection views for each address. These are row counts, with several duplicate or heavily occluded perspectives. Triangle counts are 34,878 for 62, 35,034 for 58, 31,158 for 50 and 31,410 for 54.

Call `build(number, width=None, depth=None, levels=None, changes=2, stage=3)`. Width 14 to 48 m, depth 14 to 40 m, levels 4 to 25 and changes 0 to 4. Added width repeats the six-bay group and added depth adjusts the flank bay count. These internal dimensions swap on 62. Tested each address at tuples (14,14,4,0), (14,40,9,4), (29.9,19,6,2), (30,14,12,4), (48,40,25,4) and (48,14,4,2) for positive finite box dimensions. The selected fixture connectivity check covers native builds and variants under 13 levels. Verified native stages 0, 1 and 2 against their recorded generators. Geometry tests do not establish the true layout of hidden elevations.

## Review by address and transition

Stage 4 is the default. Run `.venv/Scripts/python -m tools.family_cycle 18 4`. For clarity, stage 1 was the initial rendered interpretation of each source, followed by three inspected transitions. The comparisons below describe visible differences. No numerical image-fit scores were computed.

### 62

- **1 to 2**. The first street image showed a single red edge and identical solid guards even though row 1 shows a run of enclosed balconies on the right and the overhead view has two colours. I split the roof into red and grey fields and converted some balconies to glazed enclosures. The right elevation acquired a mix of guards and glazing and the plan acquired a grey quadrant. The roof still read as a rectangle with a single service box.
- **2 to 3**. The row 1 photograph showed equipment beneath windows missing from the flank. I added condensers, shutters and brackets plus a secondary raised roof return. These appeared on the side and above. The stack nearest the exposed corner still had too many alternating open guards.
- **3 to 4**. Row 1 has a much longer run of closed, glazed returns with small projecting shades. I increased consecutive enclosed floors on the exposed outer stacks, used glass in place of opaque side cheeks on closures and added short upper shades. The colour and dimensions of the frames are inferred.

### 58

- **1 to 2**. Rows 4 and 8 show open railings within a broken stack. The first pass had an uninterrupted line of solid balcony guards and a light flat roof. I separated railings and conversions and added a grey front roof, pale centre and red rear. This exposed more of the individual openings and approximated the main tile regions.
- **2 to 3**. The top still terminated at the same level over the centre and outer stacks. I raised the central balcony covers and added a secondary rooftop volume. The elevation gained a shallow step and the aerial gained a separate right-hand patch. The small junction between this patch and the raised centre still needed treatment.
- **3 to 4**. The centre did not read as a continuous overhang as in row 4. I added a short parapet across the centre, closed the junction at the right return and grouped outer enclosures into runs. The precise positions of roof fixtures are not known.

### 50

- **1 to 2**. Row 2 shows a raised middle crest that was absent from the first uninterrupted edge. I added the smaller core cap and divided the main roof into two pale and darker grey faces. The distinction is clearer from above than in the partially occluded camera view.
- **2 to 3**. The aerial crop suggested an attached lighter patch on the left of the raised core. I added a lower stair extension and small vent details. The second height is visible above. Exact mechanical functions and openings are speculative.
- **3 to 4**. The two cap heights met without an articulated joint and the glazed stacks had identical panel divisions. I added a joint strip, modified mullions and varied the degree of enclosure on the far face. The latter is a contextual proposal because the visible flank gives little evidence of the rear.

### 54

- **1 to 2**. The first broad elevation used solid guards throughout. Added rows 13 and 14 show open, recessed centre bays and a mix of open and solid outer guards. I used intermittent central returns, open pickets and a separate closure sequence. The second elevation shows changing depths, though the pattern still looked regular.
- **2 to 3**. The outer bays were visually interchangeable and the roof stopped at a simple slab over the lift. I differentiated the outer stacks, added a secondary cap and raised the centre brows. The closer view showed side-by-side open and glazed bays, but only one colour of glass.
- **3 to 4**. The pale flank looked muted compared with row 14 and closed balconies still had identical frames. I lightened the corner shields and added separate jamb, glazing and infill combinations. I retained the earlier distribution of open and closed outer bays at 54.

### Stage 4 inspection results

- **62**. The detail camera now shows uninterrupted pairs of corner enclosures with side glass. Upper shades project beyond the sill line. The recessed stair windows still look more regular than the visible photo.
- **58**. Adjacent open and closed groups and a wider paired centre are visible. The centre remains divided vertically. The photo shows more weathering and a darker penthouse line.
- **50**. The two-height roof reads as a connected mass with a visible joint in the overhead detail. No clear view confirms the proposed distribution of closures on the shaded face.
- **54**. The detail camera shows two- and four-pane enclosures alongside open rails. There is still less variation in brick texture and enclosed balcony shape than in the source.
- **Shared assumptions**. Pane tones use a deterministic daylight palette. Actual tint, curtains and lights cannot be inferred reliably from these views. Near-white flank shields, individual flue collars, ridge caps and flashing were applied across all four using the family resemblance. Exact hardware and roof pitches are inferred. All stage 4 comparison sheets were visually checked. Prior native stage outputs matched the preceding generators. Stage 4 triangles total 40,230 for 62, 36,738 for 58, 33,522 for 50 and 32,766 for 54.
