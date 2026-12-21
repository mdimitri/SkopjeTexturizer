# Reonski Centar family 204: two-tone point blocks (Fevruarski Pohod 23, 36, 48, 60)

Survey `skopje_region_20261220_234607_990088`. Recipe `family204.py`, registration `calib204.json`.
Review renders (local only) under `overfittedExports/renders/reonski_centar/`. Processed autonomously after
family 201's approval. Each block's approved pass is pass 5 (four inspected correction rounds after the envelope).

## Method

As families 201 to 203: joint camera and envelope registration from hand-measured cornice-tip and
wall-silhouette observations (`tools/reonski_calibrate.py`), elevations measured by back-projecting pixels onto the
registered wall plane (`tools/reonski_measure.py`), and every pass inspected with `tools/reonski_compare.py` and
`tools/reonski_pair.py` before the next correction was chosen.

The four blocks are G+7 point blocks of the same period that share one idea, a facade split into two colours of
render or cladding, but differ in every detail. So the family is a set of rules rather than one design:

- per-block wall colours (`WALL`, with `WALL_FROM` for a colour corrected at a later pass)
- `clad` plates, which put a second colour on part of a face, optionally between two heights for horizontal bands
- `setback` storeys behind a terrace rail, with the windows re-hung on the back wall
- framed projecting boxes (`FRAMES`)
- loggia stacks with a frame colour, a back-wall colour, parapet colour and deep fascia bands
- balcony stacks with solid parapets
- tiled roof colour (`ROOF_COLOR`)

Revisions now apply in pass order whatever their listing order.

## Fevruarski Pohod 36 (anchor, osm_284497957)

The best covered block of the family (15 frames all round). The mapped outline (29.4 x 27.3 m) is larger than the
roof on the satellite (about 25 x 21 m), so the plan prior is the satellite roof. Registered on cams 13, 11 and 7:
24.97 x 19.36 m, eave tip 24.0 m, rms 2.8 px.

| Pass | Finding from inspection | Change |
|---|---|---|
| 1 | OSM envelope (too large) | registration from the satellite roof |
| 2 | Cams 11 and 13: two-tone and point-symmetric, a brown mass on corners A and C, white on B and D, a recessed loggia stack between | measured south and west faces, clad zones, loggia stacks, entrance |
| 3 | Cam 11 full size: the brown is mauve; it runs through the ground storey; white frame strip round the french windows | colours, ground storey, frame strip, thin coping |
| 4 | Cam 13: the brown plate hid the white-framed balcony stack and the entrance; a brown frame projects round two balconies at the D end | plate extents, open balconies, `FRAMES` |
| 5 | Satellite: twelve stacks | roof furniture |

East and north faces are the west and south faces turned half round (point symmetry, as cam 7 confirms for the
east face).

## Fevruarski Pohod 48 (osm_284497951)

Seen from the west street (cams 0, 7 and 2). The east-side views look at block 60 in front of it. Registered on cams
0 and 7: 24.12 x 22.55 m, eave tip 24.1 m at the brown mass, rms 3.0 px.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cam 0: a dark brown full-height mass at A; grey part with a balcony band, a set-back top and an open parking undercroft | measured west face, `setback` rule |
| 3 | Cam 0 full size: only the sixth storey is recessed (dark back wall), the top storey comes forward again; striped awnings | setback between heights, awnings |
| 4 | Satellite: hip roof with a small deck and nine stacks and hatches | deck, roof furniture |
| 5 | Cam 2: also point-symmetric (brown end at C on the south face); the south face has plain windows and a short balcony stack; undercroft turns corner D | south face remeasured, east and north faces by the half turn |

## Fevruarski Pohod 60 (osm_284497948)

Buff brick on the east road. Registered on cams 6 (frontal, east face) and 2; the pitch was held near the
family's (a free pitch gave a 20.6 m block with 2.6 m storeys): 22.80 x 20.73 m, eave tip 22.25 m, rms 4.3 px.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cam 6: central loggia stack with red back walls, punched windows, glazed shop storey; balcony stacks on the side faces | measured east face, loggia back colour |
| 3 | Cam 6 full size: two-pane wide windows; side balconies have solid dark grey parapets | window kinds, solid parapets |
| 4 | Cam 2 zoom: deep dark grey fascia bands across the loggia stack; paler buff brick | fascia bands, wall colour |
| 5 | Satellite: red-brown tiled hip, deck east of centre, nine stacks | roof colour, deck, stacks |

The west face is never seen (the west views look at the shopping hall): the east face turned half round. The
south face is the north face reflected.

## Fevruarski Pohod 23 (osm_284497956)

Registered on cams 8 (frontal, east face) and 2, with a height prior from the siblings (which improved the fit):
25.94 x 19.18 m, eave tip 24.9 m, rms 1.9 px.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cam 8: light grey framed by dark grey corner bands and a band under the top storey; a yellow-green stack | measured east face, horizontal clad band |
| 3 | Cam 8 full size: the stack is recessed loggias with yellow-green parapets; the ground storey is an open undercroft | loggia parapet colour, undercroft |
| 4 | Satellite: red-brown hip, lift and stair housing through the ridge, six stacks | roof colour, housing, stacks |
| 5 | Cam 2: no dark band at corner D; the south face has three recessed loggia stacks; light grey ground storey | remeasured west and south faces |

North face unseen: the south face turned half round.

## Inferred faces

| Block | Verified | Inferred |
|---|---|---|
| 36 | south (cam 11), west (cam 13), east (cam 7) | north (point symmetry) |
| 48 | west (cams 0, 7), south (cam 2) | east, north (point symmetry) |
| 60 | east (cam 6), north at grazing (cam 2) | west, south |
| 23 | east (cam 8), west and south (cam 2) | north |
