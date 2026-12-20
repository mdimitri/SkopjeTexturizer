# Jane Sandanski inner court | Family 17

These are four-storey housing blocks facing the interior green. Review only. The inventory
names and OSM IDs are distinct from nearby eleven-level towers. Building level counts are
from the inventory. Heights use a 2.91 m storey and 0.43 m raised base, both estimates.
The long local axis is X. Positive Z faces the outside of the complex.

|Address|OSM way|Local width x tagged depth in metres|Bearing|Camera rows shown|Confidence in facade|
|---|---|---|---|---|---|
|85|127328379|50.52 x 23.61|126.97|8, 7, 0|Partial end and first corner|
|87|127328381|53.66 x 23.04|126.26|4, 5, 9|Inferred from neighbouring blocks|
|89|127329253|79.53 x 22.66|36.01|3, 6, 2|Inferred behind taller frontage|
|91|127328382|79.10 x 18.54|37.45|8, 4, 9|Inferred behind taller frontage|
|93|127328375|50.09 x 22.27|-53.74|9, 0, 10|Inferred from neighbouring blocks|

## Visibility audit

The 49 assigned images were screened individually as contact sheets. I also checked
459 distinct image paths from nearby inventory entries. The search projected the
inventory polygons into a common local plane relative to 85 at 36.3 degrees. The
conversion factors were 82,727 m per degree longitude and 111,319 m per degree latitude.
The search considered cameras within 130 m of an outline and points within 43 degrees
of the capture heading. For each camera I sampled 24 positions along the perimeter
and checked intervening OSM polygons. I visually checked candidate contact sheets
after suppressing nearly coincident camera positions. Only 32 inventory footprints
were in this search rectangle. This is a conservative screening aid. It cannot certify
visibility, especially through tree crowns or where inventory coverage is incomplete.

- **85.** Rows 8 and 0 look toward the short end from the northern street. The two
  sloped ends, stacked small windows, recessed centre and enclosed upper balcony
  are visible. Row 7 gives a partial oblique view of the first long side. Rows 6,
  9 and 10 point through the separate parallel building osm_127328384.
- **87.** The nearer apartment block osm_127328378 intervenes between the cameras
  and this target. Rows 4 and 5 supply context for pale wall panels, vertical glazed
  landings and balcony treatment. Row 9 appends neighbour osm_127328378 row 7.
  Do not assume a one-to-one match to the residents or the yellow ground canopy.
- **89.** Rows 3 and 6 show a narrow gap in the taller foreground row. The garden
  and trees obscure the lower facade. The eleven-level masses and red bands in row
  2 are foreground evidence. Excluded these from the target design.
- **91.** The intervening row includes osm_488866604 and osm_1545139495. Row 9
  appends osm_488866604 row 4. The taller stairs and balconies in rows 4 and 8
  do not establish corresponding parts on 91.
- **93.** The eastern street faces the parallel block osm_127328377. Dense trees
  and intervening buildings prevent reliable identification of individual target
  balconies. Row 10 appends osm_127328385 row 6 as context.

All indices are zero based. The contact sheets show unmasked captures and isolated
models. For 87, 89, 91 and 93 the camera comparisons describe the obstruction.
Their corresponding 3D views deliberately omit the foreground buildings. Evaluate
the site-specific roof and the inferred facades separately.

## Reconstruction record

1. Repeated two or three residential sections with a glazed landing between
   simple rectangular wings. Inspection exposed the flat ends at 85, missing
   internal voids at 85, 87 and 93, and the missing central setback of 89 and 91.
   A straight footprint with a continuous roof is incompatible with the tile.
2. Split each wing into a main roof strip and opposed shorter ends, with the
   narrow stair between neighbouring wings. Recesses in adjoining ends open into a
   small internal lightwell in 85, 87 and 93. The recesses remain unfenestrated
   where neighbouring walls are close. Two- and three-section layouts follow
   the local satellite image independently of the continuous OSM rectangles.
   Offset the middle pair at 89 and 91 toward the park. Used the red/grey roof
   patch pattern of each tile. Inspection improved the 85 silhouette but revealed
   missing side porches, repeated identical open balcony rails, unarticulated
   entrances, and roof fields without vents.
3. Added a narrow ground projection on the visible end of 85. Added flues, pitch
   seams, landing entrance assemblies with handrails, transom, lights and canopy,
   window shutters, condenser brackets, balcony enclosures, supported shades and
   planters. Updated the central setback to the approximate tile break. The gutter
   uses each core's actual Z position, including the staggered cores of 89 and 91.
   Rerendered and inspected the corrected results. The visible roof patches and
   chimney locations remain approximate.

The final offset is the smaller of 55% of the wing depth or 10.43 m. The outer
pairs sit 12.7% of the wing depth toward the street relative to their OSM centre.
Consequently 89 and 91 reach behind the original rectangle. This is intentional.
Check park paths and neighbouring collision geometry against the exported extent
before any eventual production use. Other parcels use opposing shifts up to
1.59 m. The colour fields, balcony variants and upper roof seams are hypotheses.
There is insufficient evidence to validate the openings of every facade.

|Address|Review triangles|Lighting channels|Most useful remaining check|
|---|---|---|---|
|85|19,276|185|Small end porch and lower wall behind vegetation|
|87|19,348|194|Rear entry and red roof divisions against an interior view|
|89|28,044|270|Clearance of the central wing toward the park|
|91|27,372|264|Exact width and height of the short links|
|93|19,588|194|Right-hand roof patch extent and street entrance|

## Reproduce

    .venv/Scripts/python -m tools.family_cycle 17 1
    .venv/Scripts/python -m tools.family_cycle 17 2
    .venv/Scripts/python -m tools.family_cycle 17 3

Sheets are local under overfittedExports/renders/jane_sandanski/family17_<address>_<stage>.jpg.
The default is stage 3. Bounds are width 20-130 m, depth 14-36 m, integer levels
3-20 and alterations 0-4. Widening changes the number of paired sections.
A 405-case check used each combination of minimum, native and maximum width,
depth and level count with changes 0, 2 and 4. Positive dimensions and finite
nondegenerate roof faces passed. Fixture screening found no flagged items on
native models and 20 extreme variants. This does not certify geometric clearance
at every size. No production export, advertisements or source imagery included.
