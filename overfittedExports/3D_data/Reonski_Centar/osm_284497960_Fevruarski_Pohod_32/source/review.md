# Reonski Centar family 206: Fevruarski Pohod 32 and Bulevar Fevruarski Pohod 21

Survey `skopje_region_20261220_234607_990088`. Recipe `family206.py`, registration `calib206.json`.
Review renders (local only) under `overfittedExports/renders/reonski_centar/`. Processed autonomously after
family 201's approval. Each block's approved pass is pass 5.

## Method

As families 201 to 205: joint camera and envelope registration from hand-measured cornice tips and wall
silhouettes, elevations measured on registered frames, every pass inspected against the photographs and the
satellite before the next correction was chosen. The register grouped the two as light-render blocks with dark
corner bands. Only Fevruarski Pohod 32 is one. Bulevar Fevruarski Pohod 21 turned out to be the twin of family
205's Fevruarski Pohod 31: the same ochre plank panels, corner balcony stacks, timber-slat central balconies and
red-brown tiled hip with the same stack layout, about a metre larger each way. Both plans and bearings come from
the satellite roofs (bearing -57.6), not the mapped outlines.

New rules in this family:

- a garage ramp under a light steel canopy (`garage`)
- an open raised porch with a tubular railing (`porch`)
- a balcony stack cut short by the corner the next face owns keeps a single bay

## Fevruarski Pohod 32 (anchor, osm_284497960)

Registered on cams 3 and 1: 26.66 x 19.48 m, cornice tip 25.7 m, rms 2.4 px.

| Pass | Finding from inspection | Change |
|---|---|---|
| 2 | Cam 3: cream render framed in dark brown corner bands, a grey-green strip with a loggia stack and a grey-green band. Cam 2: dark corner bands with loggias, central loggias, a dark ground storey at the east end | measured west and north faces |
| 3 | Cams 3 and 2 full size: the dark band runs under the attic storey, not at the eave; the raised ground storey is 4.0 m | bands and ground height |
| 4 | Cam 3: the west ground storey is a garage ramp under a white steel canopy | `garage` |
| 5 | Cam 2: the north-west corner is an open raised porch with a railing, and the corner band stops above it; satellite: stacks and a raised attic housing | `porch`, roof furniture |

East face: the west face turned half round (cam 9 sees it at grazing). South face unseen: the north face turned
half round.

## Bulevar Fevruarski Pohod 21 (osm_284497955)

Registered on cams 0, 5 and 7: 26.72 x 20.56 m, cornice tip 22.8 m, rms 2.3 px. Cam 0's recorded position was
some 38 m out and the registration moved it, so its frames are matched by the silhouette rather than the
recorded location.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cam 0: grey render, blind ochre plank panels, corner balcony stacks with ochre parapets, a central balcony stack; shops in the ground storey | measured west face; east face from cams 5 and 7 |
| 3 | Cam 0 full size: as on the twin, the west face's central balconies have timber-slat balustrades in a dark slot; a garage ramp runs down in front of the south shops | slats, slot, ramp |
| 4 | Satellite: red-brown tiled hip with ten stacks, laid out as on the twin | roof colour and furniture |
| 5 | Cam 7: the north ground storey is glazed shopfront along its length | ground storey |

The north and south faces are inferred, the west face's scheme stretched (cam 7 sees the north face at grazing).

## Inferred faces

| Block | Verified | Inferred |
|---|---|---|
| Fevruarski Pohod 32 | west (cam 3), north (cam 2) | east (grazing on cam 9), south |
| Bulevar Fevruarski Pohod 21 | west (cam 0), east (cams 5, 7) | north (grazing on cam 7), south |

Shop names, signs and window graphics are left out.
