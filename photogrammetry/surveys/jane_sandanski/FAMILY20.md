# Jane Sandanski | Family 20

Review only. Use inventory.json and zero-based view indices. Dimensions in metres,
heading in degrees for the renderer's local axis convention. The stage sheets are
stored locally under overfittedExports/renders/jane_sandanski/family20_<number>_<stage>.jpg.
The first three rows pair inventory photos with isolated views. In blocked views
the model shows what would be behind the foreground objects.

|Address|OSM way|Width x depth|Levels|Heading|Rows|
|---|---|---|---|---|---|
|25|38003215|68.35 x 21.86|8|-54.94|5,13,7|
|23|284497929|42.8 x 18.74|4|-54|0,1,2|
|21|38003209|99.54 x 13.16|4|36.67|3,17,2|
|35|38004409|122.88 x 26.28|8|218|0,3,5|

## Evidence audit

Reviewed the 39, 31, 23 and 24 inventory rows respectively, including repeated
camera positions. Converted latitude/longitude differences from the stored centres
with 111319 m per degree of latitude and 82727 m per degree of longitude. Projected
the polygon into the model frame and rotated the local roof tile onto those axes.
The tile is approximate. No camera pixels or segmentation maps were combined.
Floor counts use the tags. A 2.86 m storey and raised 0.48 m floor are assumed.

- 35 has the clearest evidence. Camera 0 shows pale stair towers framing a
  mint bay with narrow balconies, a dark opening under it and covered entries.
  Camera 3 looks across the end at the right of that elevation. The OSM origin
  lies away from the rectangle centre. Its main northeast-facing edge is at local
  Z about 8.6 rather than half the nominal depth of 26.28. The first render of
  camera 0 shows both eave and ground, but the wrong apparent scale.
- 25 row 5 shows fragments through foliage including white and mint walls and
  short dark entrance covers. Rows 7 and 13 are largely obscured. Rows 4 and 6
  instead show nearby mint towers. Their geometry was excluded as direct evidence.
- 23 row 0 and 21 row 2 also show the small towers in the foreground. Cross-
  checked them against the street and plan review sheets for 27 and 29. Their
  orange shade, rooftop structures and closure locations belong to those towers.
  On both low blocks the facade is an inference. Reviewed the four-storey
  residential scheme at 85 for the proportions of a landing, balcony and
  low-rise entrance. Its opposing stepped end roofs do not match these tiles.
  The low blocks are fitted to their own roof bands and small offsets.

## Pass 1 to 2

- 35. The uniform slab omitted the rear offset and both terminal masses.
  Split the building into stair sections with three different front/back
  extents, adjusting the centre to the inventory coordinate.
- 25. One plate spanned the whole baseline. Split the main volume into
  four sections at native scale and shifted the first end toward the rear.
- 23. The two broad flat plates lacked intermediate breaks. Introduced three
  pairs of wings around recessed landings, with a shallower central module.
- 21. Camera direction alone does not expose the dogleg. The tile shows a
  forward shift near the right. Staggered two of seven paired residential
  sections and kept the end at its former alignment.

## Pass 2 to 3

- 35. Camera 0 placed a single stair near the middle of the photo while the
  actual elevation shows two raised heads to either side. Equal widths also
  made the right-hand projecting portion too broad in camera 3. Subdivided
  the three OSM intervals independently at 33.4%, 55.1% and 11.5% of the
  total width. At native size the middle part now has four stairs. Moved
  narrow balconies inward to flank each stair. Added ventilated headhouses.
- 25. The first transverse offset reads in the oblique. The homogeneous slab
  still erased the green and dark roof fields. Added separate opposing pitches,
  contrasting finishes and alternating headhouse positions above the cores.
  The widths and lift function of the raised sections are estimates.
- 23. The recessed stair separated the centre in plan, but no trace of the
  warm near-side roof edge remained. Mapped separate warm and neutral slopes
  and displaced the ridge by 4.4% of the wing depth.
- 21. The offset now reads in silhouette. The roof lacked the distinct red,
  grey and pale segments. Applied finishes to fourteen half-sections at
  native scale. For all four, changed coarse solid guards to toe plates with
  metal pickets and returns. Open versus enclosed state still needs review.

## Pass 3 to 4

- 35. The projected positions of the stair heads now approach the visible
  pair in row 0. The white towers remained thin, with identical windows,
  a solid wall at the opening and only one line of small windows at the
  exposed end. Widened the stair cores, introduced narrow outer lights,
  divided the floors around a through-passage and added two stacks of
  shallow side balconies. At native dimensions the passage is 3.18 m wide.
  A dark opening is visible, but its full depth is an assumption.
- 25. Green dominated the oblique. The dark entrance covers of row 5 were
  missing. Returned the main room walls to pale render with intermittent
  mint bays and introduced paired door leaves, jambs, pull handles, steps
  and a bracketed dark canopy.
- 23. The two warm pitches were clearer. There was no detail on the roof
  where the tile has small dark marks. Added flues and collars. Ground
  loggias now receive enclosed glazing when changes are enabled. The
  identity of the dark marks and exact closure pattern remain unknown.
- 21. The angled view showed entirely open rails and blank entrance glazing
  across every section. Introduced individually enclosed loggias, glazed
  returns, doors, intercoms and flues. The alterations are contextual and
  deterministic, independent of the brightly coloured foreground towers.

## Pass 4 to 5 and residuals

- 35. Four window groups repeated across the mint link where camera 0 shows
  two. The passage was pale and indistinct. Reduced the central grouping,
  offset the lights toward the balcony faces, added a lined soffit, landing
  lights, clamped leaders, eave edges, end return guards and top covers.
  Reinspection shows the two verticals, stair caps and dark passage. The
  balconies look shallower than the capture and the opening sits farther
  right. The end view in row 3 is almost coplanar with the wall in the
  inventory projection. Added an offset orbit for inspection at
  family20/35/5_36.jpg. It is not a camera match. The end is still more
  symmetric than the partially visible real elevation.
- 25. The colour break is stronger, but the darker roof fields were too
  smooth. Divided each middle green run into three planes, raised the pitch
  of the middle strip and added ridge trim. Added ribs, service windows
  to both ends, downpipes, roller boxes and address-seeded alterations.
  The green roof is now subdivided but the depth of the central roof
  recesses is still uncertain. The trees prevent checking all eight levels.
- 23. Broad roofs and identical entrance caps still made the building
  difficult to distinguish from 21. Introduced folded seam details and
  separate warm porch hoods. Added paired end openings flanking the stair
  windows. The warm near-side section and shorter scale are distinct, but
  the visible roof extension at the left may be larger than these canopies.
- 21. Inspection showed a very long uniform cream facade and no vertical
  drainage at the setbacks. Added continuous local downpipes with clamps,
  warm floor bands, projecting sills and varied blinds and condensers with
  brackets. The stagger is clearer than in the baseline. The sections
  still look regular and the southern end cannot be validated from the
  photos. The mid-block shift extends beyond the rectangular OSM outline.
  Check local paths and neighbouring footprints before production.

## Review and reproducibility

Use `.venv/Scripts/python -m tools.family_cycle 20 1` through
`.venv/Scripts/python -m tools.family_cycle 20 5`. The stage argument is
explicit and the generator now defaults to 6. All five passes were examined
per address. Compared the native outputs for passes 1 through 4 with the
corresponding generator at the time of each pass. All 16 comparisons
matched. The renderer used the RTX 4070 Laptop GPU. No branded signs.

|Address|Pass 5 triangles|Independent glazing channels|
|---|---|---|
|25|81,036|656|
|23|25,116|222|
|21|57,700|467|
|35|132,240|1,021|

Limits are width 19 to 155 m, depth 11 to 36 m, integer levels 3 to 20
and alterations 0 to 4. In addition to native geometry, tested (width,
depth, levels) at (19,11,3), (155,36,20), (155,11,3), (80,11,3) and
(19,36,20), all with maximum alterations. Positive box dimensions and
finite nonzero mesh triangle areas passed. The fixture proximity screen
flagged no isolates in these 24 cases. These checks do not certify every
structural junction. The 35 recipe uses independent intervals at width
78 m and above. Smaller variants simplify the footprint and can omit
the through-passage. This handoff is for review only.

## Pass 5 to 6

The prior five passes remain available. Compared all 20 native results with
the preceding generator. Repeated the 24 geometry and fixture checks from
the previous section at stage 6. No failures or flagged attachments.
Regenerate the current review with `.venv/Scripts/python -m tools.family_cycle 20 6`.

- 25. Prior obliques showed a continuous ridge where the tile has dark
  horizontal breaks. The middle wings now split into two separate roof
  fields above a recessed lower strip with drainage. The gap is bounded by
  blank returns without facing windows. A two-storey depth is an estimate,
  not a measurement.
- 23. The near-left projection was absent despite the light patch on the
  tile. Added a narrow, supported porch at the outer bay. This assumes a
  low cover. A projecting upper room would change that silhouette.
- 21. Repeated full-height door panes omitted the distinct door and low
  window around an open loggia. Divided each into a door and adjacent
  shorter light, varied recess depth along the sections and emphasized
  the slab edge over the shift. The arrangement remains inferred.
- 35. The underpass was too far right in camera 0 and the end balcony
  stacks were overly symmetric. Moved the native opening left by 0.852 m
  while retaining its width. Replaced the lower part of one stack by
  punched windows, retaining upper short balconies. Offset the other stack,
  added a service rib, and enclosed two of its bays when alterations are
  enabled. The occupancy of these bays remains uncertain.

After review, the slots separate the two rows of roof pitches at 25. The small
porch at 23 is subtle at street scale. The larger glazing count at 21 reflects
the new split door and window groups. The asymmetric end now reads in the
side orbit at 35. The match to the original end camera remains approximate.

|Address|Pass 6 triangles|Glazing channels|
|---|---|---|
|25|81,372|656|
|23|25,200|222|
|21|62,116|579|
|35|129,792|1,033|
