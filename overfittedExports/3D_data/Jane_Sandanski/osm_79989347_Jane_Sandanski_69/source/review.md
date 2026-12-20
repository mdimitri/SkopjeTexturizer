# Jane Sandanski 69, 95, 105 and 109 | Family 26

These are four individual fits sharing a procedural generator. Inventory rows are
zero based. All views are compared from their recorded poses. Surrounding objects
are deliberately absent in the renders. Treat a foreground wall as a source of
occlusion even when it occupies the entire image.

|Address|OSM way|Width x depth|Tagged levels|Bearing|Rows shown|
|---|---|---|---|---|---|
|69|79989347|20.45 x 22.00|7|-53.50|1, 0, 9|
|95|127328369|22.94 x 19.21|9|36.38|1, 6, 3|
|105|127328377|51.81 x 20.91|8|-53.27|4, 8, 2|
|109|488866604|118.14 x 18.78|6 and 10|36.81|15, 10, 2|

## Evidence and identity

Inspected contact sheets of 13, 7, 13 and 18 assigned rows respectively and
rotated each roof tile into its local frame. Used planar scale factors 82,727
and 111,319 m/degree at the local longitude and latitude. The footprint determines
heading. Heights use an estimated 2.86 m pitch and 0.48 m raised base.

- **69.** Rows 0 and 1 resolve the brick tower across from the shopping centre.
  The other brick buildings visible behind and across the bridge are separate
  records. Nearby 67 and 59 support the construction vocabulary of a concrete
  frame and brick spandrels, lower commercial glazing and upper enclosures.
  No shop name or logo was transferred.
- **95.** The most obscured site. The adjacent 101 and 103 lie at local
  (23.3,-39.7) and (46.2,21.1) m. Upper towers in nearby captures lie between
  street cameras and the target. Inspected nearby camera candidates within
  90 m and 34 degrees of the centre bearing. These do not resolve a complete
  face of 95. Use the tile for relative roof patch placement and read the
  facade as a hypothesis based on the nearby high-rise context.
- **105.** Row 4 shows the pale high wall, short projecting head, sloped
  eaves, balconies and air conditioners. Row 8 shows the other upper section
  from an angle. Rows looking across the next brick tower must not supply
  this building's material. The tile shows a central dark opening like the
  smaller blocks in the interior, including 93 behind this footprint.
- **109.** Row 15 looks toward the tower with the aerial, row 10 across
  two towers and the lower connector, row 2 down the boulevard. Compared
  with the earlier 107/77 tower and link recipe. The wider footprint here
  needs three tall parts, two connectors and a warmer ochre finish. The
  additional top row above the shoulders is interpreted as ten residential
  levels above the ground level. This exceeds the high OSM level count by
  one at the central portion and remains an interpretation.

## Pass 1 to 2

- 69. The regular brick grid missed a broad masonry margin on the left,
  white horizontal beams and the two balcony lines. Separated the shafts,
  added exposed beams and varied the depth of the wall strips.
- 95. A flat box did not capture the differing lengths of roof fields.
  Recessed the central glazing and two balcony stacks relative to forward
  room strips. The small plan controls the number of repeated sections.
- 105. The straight wall lacked distinct stair sections. Introduced two
  sets of lighter wing strips, recessed landings and balcony openings.
- 109. The uniform slab contradicted both outline and height changes in
  row 10. Separated three masses and connected them with six-storey
  setbacks along the boulevard edge.

## Pass 2 to 3

- 69. Uniform-height roof strips and windows at pavement level still
  disagreed with row 1. Added glazing to the lower two floors, dropped the
  left shoulder, introduced red pitched roof fields and mixed glazed and
  open balcony fronts.
- 95. The dark continuous roof did not distinguish the light and repaired
  areas. Introduced different front and rear finishes and a rear stair head.
- 105. The central opening was missing. Split the two inner tips into
  opposed pitches separated by an open well over a lower landing roof.
  No windows were placed opposite each other inside this gap.
- 109. The stage 2 silhouette was a row of level parapets. Raised the
  main verticals one floor above the outside shoulders, added hooded stair
  projections and pitched both the tall and low parts.

## Pass 3 to 4

- 69. The oblique showed a solid brick side with horizontal stripes. The
  photograph has vertical piers and a pronounced white cornice. Added a
  pale side frame, extended the eave over the upper rooms, subdivided the
  slopes and added flues, collars and canopy returns. The lower glazing
  receives a door assembly where a wide bay can hold one.
- 95. The red repair extended across the entire right edge. Reduced it to
  one of the secondary strips, added lower end aprons and introduced an
  additional service window line and a recessed entrance.
- 105. The central void now reads from above but the end wall lacked a
  smaller opening stack. Added this, separate roof aprons, parapet trim
  and an articulated front door below the landing windows.
- 109. The initial glazed landing appeared too wide in row 15. Narrowed
  the continuous lights to one side of a solid stair wall, added paired
  projecting ribs, introduced a darker link stair, and broke up the
  exposed upper side walls beyond the lower roof connections.

## Pass 4 to 5

- 69. The oblique still showed a series of short hoods above plain window
  bays. Added a deeper white return at each deck, a continuous trim under
  each roof strip, darker blinds, grille boxes and wider side display panes
  on the two lowest levels. The bridge to the other block is not assumed
  to be part of this individual footprint.
- 95. The broad upper wall read as one level across its full width.
  Lowered the two outer strips by a storey and capped both with an
  extended light hood and a short raised screen. The stepped shoulder is
  a proposal based on the separate edge fields in the tile.
- 105. The stage 4 central landing still read as a full-height glazed
  slot. In row 4 it has a pale solid face and smaller openings. Added
  a landing wall around smaller windows, short sills, dark leaders and
  bracketed equipment. Added brown projecting brows with rafter ends.
- 109. The roof in row 15 includes a mast. Added a supported aerial on
  the final tower's central head only, extended the eaves on the lower link
  and main strips and added ridge trim, flues, intermittent planter boxes
  and individually shaded balconies. Street glass and stair guardrails
  now give the base a more defined scale.

Shared fittings use deterministic variation. The number and exact addresses
of the enclosed balconies, lowered blinds and condensers were not measured.

## Reproduction and tests

Use `.venv/Scripts/python -m tools.family_cycle 26 1` through
`.venv/Scripts/python -m tools.family_cycle 26 5`. The stage 5 recipe is
the default. Review sheets use the local paths
`overfittedExports/renders/jane_sandanski/family26_<key>_<stage>.jpg`.
No production packages or advertising were generated. No images are
included in this document.

The valid ranges are 14-144 m width, 14-36 m depth, integer levels 4-20
and alterations 0-4. On 109 the central mass receives one additional
storey above its lower shoulder, and connector storeys are rounded from
60 percent of the nominal count. On 69 the left shoulder is one level
below the main wing. On 95 the outer strips step down one level.

The four native models plus six maximum-alteration variants per site
passed positive box dimensions, finite nonzero mesh triangle areas and
the isolated fixture screen. Tested (width, depth, nominal levels) at
(14,14,4), (144,36,20), (144,14,4), (38,14,4), (69,14,4) and (14,36,20).
These 28 cases cannot certify every combination. Compared the final
generator with its pass 4 predecessor at all four earlier stages.
All 16 native results matched.

## Final inspection

|Address|Triangles|Glazing channels|Remaining check|
|---|---|---|---|
|69|17,064|142|White roof returns now read above the enclosed stacks. The broad blank end is still too regular. The dark middle feature of the roof may be a deeper recess.|
|95|23,832|193|The roof has a lower perimeter and distinct right-hand repair. Exact wall rhythm, central strip depth and balcony arrangement remain unverified.|
|105|58,860|370|Pale landings, smaller openings and dark eaves are visible in row 4. The central return still appears shallower than the angled photograph suggests. Trees hide the base.|
|109|124,140|843|The thin stair glazing and aerial are visible in row 15, with a more distinct tower shoulder. Lower side porches, link details and antenna height are still approximate.|

All four passes after baseline were rendered with the shared RTX 4070 Laptop
GPU and inspected by address. This is a review set. No production package was
generated.
