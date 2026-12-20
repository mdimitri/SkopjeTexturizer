# Family 28 • ASNOM 38, 40, 42, 48, 52 and 56

## Ownership and reconstruction basis

I compared the six source contact sheets, selected larger street crops, registered OSM outlines and overhead imagery. I checked the towers in FAMILY18.md and the longer residential bars in FAMILY15.md for context. To identify foreground blocks I cast a segment from each camera to the centre of its planned footprint in local metric coordinates, testing intersections with other inventory polygons. This is a conservative two-dimensional indication of blockage. A clear ray in this calculation does not remove trees or an unregistered shed. Positive Z faces the primary camera corridor. Photo poses stay fixed across passes. The models are shown without the foreground.

| Number | ID | Base dimensions in m, levels, yaw | Evidence and limitations |
|---|---|---|---|
| 38 | osm_79989373 | 20 × 14, 4, 306.95° | Six rows. In five views the centre ray crosses 48. Row 4 crosses 54 and 36. Comparison rows 1, 0 and 4 are context only. |
| 40 | osm_79989349 | 65.1 × 20.6, 4, 309.47° | Ten rows. All centre rays cross 46. Rows 2, 4 and 8 give the approach context. The visible brick building cannot be used as a direct observation of 40. |
| 42 | osm_79989359 | 49.2 × 18.4, 4, 38.34° | Twelve rows. Rows 9, 0 and 2 have partial views through trees. Row 9 supports narrow pale piers, brick infill and glazing at the base. Row 2 shows screened ground bays. |
| 48 | osm_79989368 | 43.6 × 24.8, 5, 306.71° | Fifteen rows. Rows 2, 4 and 8 show parts of the white structural grid, red wall fields and entrance approach. Row 2 looks along the gap by the left wing. The balcony stack at the far left can belong to 46. |
| 52 | osm_38003270 | 17 × 12.6, 5, 216.62° | Eight rows. Rows 0, 6 and 3 show the courtyard opening between 50 and 54. The clearest evidence is for a low red-roofed object with brick and pale ground-floor strips. Upper openings are obscured. |
| 56 | osm_38003263 | 20.2 × 15, 5, 213.47° | Eleven rows. Rows 2, 6 and 0 show the short centre building between 54 and 58. The nearest detached utility structure is excluded. The pale roof, contrasting red wall strips and narrow glazed vertical at the upper centre are the strongest cues. |

## Baseline and first improvement

The baseline uses the OSM plan reference with the two obvious step changes on 40 and 48 and uniform glazing everywhere. The satellite method uses a 750 × 750 native crop centred on the OSM position, rotated by yaw, then crops the region (175,280)–(575,470) and doubles it to 800 × 380. A displayed pixel is about one ninth of a metre. SECTIONS lists the first x, common reference point for the building, then successive x breaks with rear edge, pitch break, front edge and colour pair. Reference offsets allow a single local roof displacement per site. The wall rectangles use these roof proportions as estimates, including inferred setbacks. Slant and height remain hypotheses.

- **38.** The plain rectangle missed two offset pale roof halves. I separated them with a short intermediate strip and shifted each wall pair to the corresponding eaves.
- **40.** The baseline had only the far end step. I inserted the warm end, repeated paired pale sections, middle breaks and offset right cap as nine unequal strips.
- **42.** Its uniform wall missed the brick fields and bright frame visible between trees. I divided the width around the two major roof colour groups and gave the end a shorter front extent.
- **48.** The large left step was visible but the blank right arm lacked all secondary offsets. I divided the front and rear into eight portions and placed pale structural bands around the floor fields.
- **52.** The simple box did not capture the red projecting pair with a dark return. I used five sections with a shorter centre rather than assigning the tall neighboring mass to the site.
- **56.** The two visible towers make the low middle object easy to miss. I retained five levels and used a separate wider light-roofed five-part plan with a stronger central recess.

The brick frame on 38 and 40 is inferred from surrounding blocks. The dark diagonal across both 52 and 56 may be shadow, so I did not force a diagonal wall cut along that line.

## Second improvement after inspecting stage 2

The projected brick frame was a better colour cue, but each roof strip still had one colour across both slopes. I generated two planar slopes per interval with a ridge at the local tonal break. The shared boundary logic cuts each gable where one roof overtakes the other, exposing only the higher side. Pitches are approximate, inferred from the family and extent of each plate. Compact roof marks were interpreted as vent groups, with approximate count and diameter.

- **38.** Two flat dark plates missed the pale forward slopes. I separated them along the observed grey-to-light transition with a compact cap between them.
- **40.** The stepped right termination read more clearly but broad fields were blank. I retained the left red element, added the staggered pale pitches and distinguished the two grey rear roof panels.
- **42.** In the plan the red area ran together. I broke it at the high narrow strip and added service hatches over two short fields. The dark diagonal at the outer end remains ambiguous.
- **48.** The first change captured the near projection but produced long grey decks. The split finish now isolates the narrow warm patch, light forward eaves and clustered stacks on the irregular rear fields.
- **52.** The previous red cap appeared too smooth and the lowered central head nearly cut into the highest window frames. I raised the central eave and separated the red slopes at slightly different ridges.
- **56.** The upper part of the central bay had the same clearance issue. It now has more headroom, with a different right field and fewer vents than the longer apartment bars.

## Third improvement after inspecting stage 3

All six roof studies showed the intended changes in pitch, but each building still had the same square opening in every frame. I reassigned specific strips to stairs, doors and terrace groups. The short blocks needed a separate interface check before adding openings. At native size I transformed their geometric box projections into common coordinates and compared them with nearby default builds of 36, 50, 54 and 58. This detected very short separations that were less obvious against the inventory polygons alone.

- **38.** The model left about 0.59 m to 36. I reduced the longitudinal section projection, shifted the paired wings away from 36 and treated the tight-facing end as a wall with ventilation, with a central stair on the approach.
- **40.** The long bar repeated one unbroken grid beneath multiple roof pairs. Three short transition fields now carry stair entrances. A warmer panel is inserted into the open terrace fronts. This is a contextual rhythm, not an observation through 46.
- **42.** The ground grid contradicted rows 9 and 2, which suggest larger glazed openings. I set glazed ground fields under the terraces with separate transoms and two entrance positions. Upper levels use open metal rather than a full panel.
- **48.** The isolated grid missed the variation between projecting wings and the deeply shadowed approach. The shortened return is a stair position, with other stairs at the main bends. The external terraces use open pickets and lower front edges, inspired by the adjoining blocks.
- **52.** The projected footprint gave only about 1.16 m to 54 and the end had regular windows. I reduced its width to the scale of the mapped envelope and moved it toward the wider side. I also used a quiet end wall near 54, with a sheltered central portal.
- **56.** The initial roof outline left about 1.87 m to 58. I adjusted the footprint and reserved both close end walls for vents. The central recess takes stair glazing with projecting bays either side.

These adjustments move the local wall geometry within the asset. The map origin, yaw and camera poses remain fixed.

## Fourth improvement after inspecting stage 4

The brick framing and door openings were now visible. The metal pickets were too regular, the end walls lacked their pale vertical returns and all glazing looked equally exposed. I added framed terrace closures, local blinds and exterior equipment, entrance supports, intercoms, a visor and end strips. Alterations are contextual and suppressed by setting changes to 0.

- **38.** The blank closer end had a safety reason but looked like a continuous red sheet. I retained the ventilation, detailed the corners and added a wall-mounted drain without creating a facing apartment window.
- **40.** The long bar needed some breaks in the highly repetitive central bays. I retained the three stairs, varied terrace closure and blind placement, and introduced narrow secondary lights beside the main end strip.
- **42.** Row 2 shows screened ground bays where the model had uniform exposed glass. I added lower screens and slats, non-slip strips on the entry platform and intermittent balcony infill.
- **48.** I moved the outer terrace in the first field toward the end, introduced attached upper shades and brick joint relief, and retained the projecting bands. The physical ownership of the far-left balcony in row 2 remains uncertain.
- **52.** Open balconies occupied almost every bay in the stage 4 model. I consolidated them into two front stacks, offset the rear stacks and returned the remaining fields to pale-framed punched openings.
- **56.** The centre of row 2 shows pale infill at the top and a sheltered circulation recess. I reduced the terrace count and enclosed the upper landing of each retained front stack. All fixtures on the residential upper levels are inferred.

## Ground plans and interface checks

Rounded values in m² compare the sum of the native stage 5 ground wall rectangles with inventory areas before balconies and hoods. The main disagreements are the narrower profiles of 40 and 42. A roof image does not establish where every lower-floor wall ends. These should be reconciled with direct field evidence rather than filling the larger OSM outlines blindly.

| Address | Model | OSM |
|---|---:|---:|
| 38 | 261 | 281 |
| 40 | 826 | 1113 |
| 42 | 627 | 906 |
| 48 | 749 | 814 |
| 52 | 216 | 213 |
| 56 | 243 | 302 |

At the native stage 5 dimensions the closest pairs in the checked set are 38 to 36 at 2.98 m, 56 to 58 at 3.46 m, 52 to 54 at 4.43 m and 56 to 54 at 5.62 m. These values refer to the union of projected boxes including small attachments, ignoring the triangular roof faces. Default builds of 36, 50, 54 and 58 were used. This confirms geometric separation for these pairs alone. It does not certify street clearances, daylight, legal setbacks or arbitrary edited sizes.

## Replay

Run `.venv/Scripts/python -m tools.family_cycle 28 1` at the repository root and repeat with 2, 3, 4 and 5. The comparison sheets are local at `overfittedExports/renders/jane_sandanski/family28_ADDRESS_STAGE.jpg`. The stage argument defaults to 5 in build. Native rows regenerated for all 24 prior review GLBs at stages 1–4 gave byte-identical assets. The detailed fixture proximity audit returned zero flags at native settings, the minimum dimensions with changes 0 and the maximum with changes 4 at each address. These are attachment checks, not a full collision or interior design validation.

- 38, 52 and 56 allow width 14–48 m and depth 12–36 m.
- 40, 42 and 48 allow width 32–118 m and depth 14–42 m.
- All six accept 3–15 levels and variation 0–4.

## Final inspection

I inspected each of the 30 stage sheets. The final sheets include the selected three photo rows, overhead and oblique views, isolated elevations and detail views. The later stages additionally render the unselected camera rows, which I did not compare one by one at full resolution.

- **38.** The two ridges and offset end remain distinct. The central entry and mixed closures are visible. The side by 36 is intentionally windowless. The street photographs mainly describe adjacent buildings.
- **40.** The warm left cap, three cores and varied infills are visible. The middle of the long bar still appears quite regular. Additional direct evidence is needed.
- **42.** The entry view now shows screened lower openings. The right end and actual number of terrace groups are tentative.
- **48.** The upper shades and stepped entry are legible in the detail study. Camera 2 still shows an offset relative to the photographed gap, and the number of openings across the wing is uncertain.
- **52.** The reduced front stacks and alternating pale fields avoid the all-balcony appearance of the prior stage. The dark slot between red plates is represented as a recess, with unknown true depth.
- **56.** The lower central door and upper enclosure now align vertically in the model. The utility structure blocks the photographic base and the extent of top-floor glazing remains provisional.

No commercial lettering or production packages were added.
