# Reonski Centar family 203: ochre point blocks (Bulevar ASNOM 7, 9, 13, 15)

Survey `skopje_region_20261220_234607_990088`. Recipe `family203.py`, registration `calib203.json`.
Review renders (local only) under `overfittedExports/renders/reonski_centar/`. Processed autonomously after
family 201's approval. Approved passes: block 7 pass 6 (a fifth correction, justified below), blocks 9, 13 and 15
pass 5 (four inspected correction rounds after the envelope).

## Method

As families 201 and 202: joint camera and envelope registration from hand-measured cornice-tip and
wall-silhouette observations (`tools/reonski_calibrate.py`), elevations measured by back-projecting pixels onto the
registered wall plane (`tools/reonski_measure.py`), and every pass inspected with `tools/reonski_compare.py` and
`tools/reonski_pair.py` before the next correction was chosen.

All four blocks are the same G+7 design: a square ochre point block with shallow render grooves at every half
storey, a deeper-ochre recessed centre panel on the street face, two side wings that project ~0.45 m from the
first floor up, paired small windows and a french-balcony column in each wing, a 1 m pale band under a deep eave,
and a truncated hipped roof stopping at a flat central deck. Each has a portal undercroft at one end of its
measured face. The entrance lettering over the portal is left out.

Registration note. Every camera of a block stands on one street to one side of it, so distance and size trade off
along the view line: a free plan on block 7 gave 22.2 x 18.5 m with a 2.3 m storey pitch, which is not credible.
All four plans are therefore held to the mapped footprint (sigma 0.3 m); the mapped outlines are within 2.3 m of
the photographed blocks. Heights are registered (23.7 to 24.5 m to the eave tip).

New rules in this family: render grooves; projecting side bays over the ground storey; a pale frieze band; window
kind `ow` (small paired windows); ground kind `pilotis` (an open parking undercroft on two rows of columns); and
truncated hipped roofs with a parapeted flat deck and the satellite roof stacks.

## Bulevar ASNOM 7 (anchor, osm_284497949)

Chosen as anchor over 13 (the register's first pick) because cam 5 is frontal and unobstructed on its north-east
face; 13 is seen only through trees. Registered on cams 5 and 2: 20.30 x 21.51 m, eave tip 24.5 m, rms 5.4 px.

| Pass | Finding from inspection | Change |
|---|---|---|
| 1 | OSM envelope | registration |
| 2 | Cam 5: plain envelope, wrong storey count (G+8 mapped, G+7 seen) | measured sills (3.72 ... 20.0 m), wings, centre panel, french-balcony columns, portal |
| 3 | Cam 5 full size: paired windows much smaller; ground storey ochre, not stone; grooves at every half storey | `ow` windows, ochre ground storey, grooves, straw-ochre palette |
| 4 | Satellite: truncated hip, central deck with dark parapet shadow, seven stacks | `ROOF_DECK`, roof stacks |
| 5 | Cam 5 ground zoom: both wings stand proud of the centre panel | projecting side bays |
| 6 | Against 9, 13 and 15: the pale band under the eave is ~1 m deep, not 2.7 m | cornice band corrected |

The north-west face is seen only at grazing (cam 2, balcony stacks); the south-west and south-east faces are never
seen and are the measured faces turned half round.

## Bulevar ASNOM 9 (osm_284497950)

Registered on cams 0 (frontal, north-east face) and 2: 20.43 x 20.17 m, eave tip 23.7 m, rms 1.6 px.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cam 0: block 7's composition shifted half a metre; portal at the south end (cam 2) | measured north-east face |
| 3 | Cam 0 at full size: as block 7 pass 3 | `ow` windows, ochre ground storey, grooves; satellite deck and stacks |
| 4 | Cam 0: the pale band is only ~1 m; wings project | cornice band 1.35 m, side bays |
| 5 | Cam 2 zoom: the portal is a true parking undercroft on columns; the south-east face has recessed loggias | `pilotis` ground kind, loggia stacks |

North-west and south-west faces unseen: turned half round.

## Bulevar ASNOM 15 (osm_284497952)

Seen only from the west street (the east-side cameras look at it through blocks 7 and 9). Registered on cams 4
(frontal, west face) and 1, height prior from 7 and 9: 23.47 x 21.27 m, eave tip 24.45 m, rms 1.8 px.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cam 4: the west face repeats block 7's street face; portal at the north end | measured west face |
| 3 | Cam 4 full size; satellite | `ow` windows, ochre ground storey, grooves; deck and stacks; G+8 mapped, G+7 seen |
| 4 | Cam 0 (south face at grazing): three balcony stacks with punched windows between | south face measured, north face its turn |
| 5 | Cam 0 zoom: striped awnings and shutters; the cam 1 silhouette at corner A is flat, so the A-end stack is a recessed loggia stack | awnings, shutters, corner loggias |

East face unseen: the west face turned half round.

## Bulevar ASNOM 13 (osm_284497953)

Seen only from the west street, mostly through cypresses. Registered on cams 6 (frontal, west face) and 8, height
prior from 7, 9 and 15: 24.17 x 20.38 m, eave tip 24.0 m, rms 1.2 px.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cam 6: the west face repeats the family composition | measured west face; ground storey taken from 15 (hidden) |
| 3 | Cam 6 full size; satellite | `ow` windows, ochre ground storey, grooves; G+7 |
| 4 | Satellite: truncated hip and deck | deck and stacks; south and north faces from 15's measured south face |
| 5 | Cam 8: corner A silhouette flat (no projecting balconies there); wings project | follows 15's corner loggias; side bays |

East face unseen: the west face turned half round. South and north faces inferred from block 15.

## Inferred faces

| Block | Verified | Inferred |
|---|---|---|
| 7 | north-east (cam 5), north-west at grazing (cam 2) | south-west, south-east |
| 9 | north-east (cam 0), south-east at grazing (cam 2) | north-west, south-west |
| 15 | west (cams 4, 1), south at grazing (cam 0) | east, north |
| 13 | west (cams 6, 8) | east, south, north |
