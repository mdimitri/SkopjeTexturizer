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
