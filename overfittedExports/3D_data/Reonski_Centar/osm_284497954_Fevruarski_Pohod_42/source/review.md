# Reonski Centar family 205: ASNOM 33, Fevruarski Pohod 31, 34, 42

Survey `skopje_region_20261220_234607_990088`. Recipe `family205.py`, registration `calib205.json`.
Review renders (local only) under `overfittedExports/renders/reonski_centar/`. Processed autonomously after
family 201's approval. Each block's approved pass is pass 5.

## Method

As families 201 to 204: joint camera and envelope registration from hand-measured cornice tips and wall
silhouettes, elevations measured on registered frames, every pass inspected against the photographs and the
satellite before the next correction was chosen.

The register grouped these four as red-brick blocks with glazed stairs. Only ASNOM 33 and Fevruarski Pohod 42
fit that description, and they are twins. Fevruarski Pohod 31 is an ochre-panelled block and Fevruarski Pohod 34
a vermilion and white one. They stay in this family because they share its period, its G+7 point-block plan and
its machinery. The mapped outlines of this group are turned about 5 degrees off the roofs and include forecourts.
So every plan and bearing comes from the satellite roof (bearing about -58 to -60).

New rules in this family:

- cladding plates are laid last and cut round every opening, so loggias, set-backs and frames show through
- plank joints on a cladding colour (`CLAD_STRIPES`)
- a per-stack balcony parapet colour and projection
- open timber-slat balustrades (`SLATS`)
- render grooves broken at every opening (`GROOVE_COLOR`)
- a second colour on part of the ground storey (`ground_parts`)
- blind ground-storey stretches
- balconette windows (`wr`)

## Bulevar ASNOM 33 (anchor, osm_284497958)

Registered on cams 1, 6 and 5 with the plan held to the satellite roof: 25.87 x 20.66 m, cornice tip 24.4 m,
rms 3.6 px. Sills 5.34 ... 22.52 m (2.87 m storey) over a 4.4 m shop storey.

| Pass | Finding from inspection | Change |
|---|---|---|
| 2 | Cam 5: beige panels between red piers, corner loggia stacks, a glazed stair strip on the south face, shops in a stone-faced ground storey | measured south, west and east faces |
| 3 | Cam 5 full size: windows in the red piers are tall behind balconettes; a red band tops the ground storey | `wr` windows, band |
| 4 | Cam 6: the beige render is laid out in storey and half-storey panels | grooves |
| 5 | Satellite: a dozen stacks and a stair hatch over the glazed stair | roof furniture |

North face unseen: the south face turned half round without the stair glass (cam 6 shows none at that end).

## Fevruarski Pohod 42 (osm_284497954)

The twin of ASNOM 33: the same plan within 0.1 m, the same roof furniture on the satellite, the same south face.
Registered on cams 1 and 9: 25.90 x 20.64 m, cornice tip 24.7 m, rms 3.4 px.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cams 1 and 9 match ASNOM 33 | every face borrowed from the twin; east face piers remeasured |
| 3 | Cam 9 full size: the east face has its own window rhythm and a blind stone ground storey | east windows and ground |
| 4 | Cam 9 ground: the shop front is a short glazed stretch; north of it an open recess | ground storey |
| 5 | Satellite: thirteen stacks and the hatch | roof furniture |

## Bulevar Fevruarski Pohod 31 (osm_284497959)

Seen from the west street only (the north views look at nearer blocks, the south views at ASNOM 33). Registered
on cams 0 and 10: 25.02 x 19.39 m, cornice tip 21.8 m, rms 0.9 px. Sills 4.12 ... 19.57 m (2.6 m storey) over a
3.15 m shop storey.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cams 0 and 10: grey render, ochre panels, corner balcony stacks with ochre parapets, central balconies | measured west face |
| 3 | Cam 0 full size: the ochre panels are blind and planked | windows moved to the grey strips, plank joints |
| 4 | Cam 0: timber-slat balustrades in a recessed dark grey slot | slats, slot |
| 5 | Satellite: red-brown tiled hip with ten stacks | roof colour and furniture |

North, south and east faces are inferred: the west face's scheme, stretched to the long faces.

## Fevruarski Pohod 34 (osm_284497961)

Registered on cams 2 (frontal, north), 0 and 7: 24.38 x 19.41 m, cornice tip 23.8 m, rms 0.9 px.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cam 2: point-symmetric vermilion and white, a balcony slot between, a set-back top storey on the vermilion | measured north and west faces |
| 3 | Cam 2 full size: both colours run down through a rendered ground storey; the cladding hid the loggias and the set-back | ground colours, cladding cut round openings |
| 4 | Cam 2: the slot in the vermilion is a projecting white frame round the second to fifth storeys | `FRAMES` |
| 5 | Satellite: a dozen stacks | roof furniture |

The east face is the west face turned half round (cam 7, behind trees, agrees). The south face is the north face
turned half round, with the open undercroft that cams 6, 10 and 13 show.

## Inferred faces

| Block | Verified | Inferred |
|---|---|---|
| ASNOM 33 | south (cam 5), west (cam 6), east (cam 1) | north |
| Fevruarski Pohod 42 | east (cam 9), south and west (cam 1) | north, plus details borrowed from the twin |
| Fevruarski Pohod 31 | west (cams 0, 10) | north, south, east |
| Fevruarski Pohod 34 | north (cam 2), west (cam 0), east (cam 7) | south |

Shop names and signs are left out.
