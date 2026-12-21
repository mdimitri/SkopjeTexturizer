# Reonski Centar family 202: G+5 blocks (Fevruarski Pohod 12, 14, 26A, 26B)

Survey `skopje_region_20261220_234607_990088`. Recipe `family202.py`, registration `calib202.json`.
Review renders (local only) under `overfittedExports/renders/reonski_centar/`. Processed autonomously after
family 201's approval; each block's approved pass is pass 5 (four inspected correction rounds after the envelope).

## Method

As family 201: joint camera and envelope registration from hand-measured cornice-tip and wall-silhouette
observations (`tools/reonski_calibrate.py`), elevations measured by back-projecting pixels onto the registered
wall plane (`tools/reonski_measure.py`), and every pass inspected with `tools/reonski_compare.py` and
`tools/reonski_pair.py` before the next correction was chosen. The skin-and-core vocabulary of family 201 is
carried in a copy so the package stays self-contained; this family adds its own rules (below).

Registration tool additions used here, all optional per block: `height_prior` (a sibling's registered cornice
height), `offset_sigma` (for mapped outlines known to be far off), `pano_sigma` (to stop per-pano shifts absorbing
such an offset).

Brand names and shop graphics are left out (the betting-shop and casino lettering beside 14, the supermarket
signage on 14's shop row).

New rules in this family: hipped roofs with satellite roof furniture (housing boxes, stacks), a raised terrace
with a stone retaining wall and fence, a plinth under residential ground storeys, ground kinds `door`, `lobby`,
`pier`, `passage`, `pergola`, window kinds `fbw`, `fbt`, `sq`, `cas` (paired casements with balconettes), cream-framed
loggia stacks, awnings in band and corner-bay loggias, mirrored faces, and half-hipped slab roofs that run on over
a party wall.

## Fevruarski Pohod 12 (anchor, osm_284497966)

Chosen as anchor over 14 (the register's first pick) because cam 10 is frontal and unobstructed on its north-west
face. Registered on cams 10, 0, 2, 4: plan 25.13 x 20.29 m, cornice tip 19.11 m, rms 3.9 px.

| Pass | Finding from inspection | Change |
|---|---|---|
| 1 | OSM envelope | registration |
| 2 | Overlays align in all four frames; teal entrance band wrong; window sizes wrong; no plinth | measured sills (4.75, 7.73, 10.64, 13.43, 16.00 m), first elevations |
| 3 | Cam 10: french doors in the B band, wide french windows behind low balustrades, square windows, a raised terracotta ground storey with a stair door, lobby and plinth | window kinds `fbw`, `fbt`, `sq`; ground kinds `door`, `lobby`; plinth; terrace with retaining wall |
| 4 | Cam 4: corner A openings sat on the corner; the south-west face has three narrow bands, not one | remeasured south-west bands and widths |
| 5 | Satellite: housing box south of the ridge and thirteen stacks | roof furniture from the satellite crop |

North-east and south-east faces are never photographed by 12's own cameras: inferred by point symmetry from the
north-west and south-west faces.

## Fevruarski Pohod 14 (osm_1563928776)

Registered on cams 6 and 0 (cams 1, 8 and 11 are dominated by tower 20). Plan held near 12's (sigma 0.5 m, OSM gives
both the same footprint): 24.73 x 20.73 m, cornice tip 19.28 m, rms 5.7 px. **It is 12 reflected**: loggia corners
B and D, window corners A and C.

| Pass | Finding | Change |
|---|---|---|
| 2 | Cam 6 frontal: blank cream panels, narrow window bands, a cream-framed loggia stack, shop row along the street | measured north-west face, cream-framed loggias, shop storey 3.7 m |
| 3 | Cam 6 full size: the B band is wider and the cream panels narrower; shopfronts separated by stone piers | remeasured bands; rusticated stone piers |
| 4 | Satellite: eave pair, a file of four stacks on the west slope, two clusters, a low hatch | roof furniture |
| 5 | Cam 9 (through trees): the bay under corner B is an open covered passage with a corner column | `passage` ground kind |

South-west face: tree-hidden on cam 2 and grazing on cam 0, so 12's south-west face reflected. North-east and
south-east: unseen, turned half round from the measured faces.

## Fevruarski Pohod 26B and 26A (osm_565112381, osm_284497962)

**Scope finding.** The two mapped outlines lie on the garage deck. The real building is one six-storey slab,
about 53 m long and 16 m deep, standing 11 to 13 m north of them: projected outlines landed in front of the
building in every frame, and the satellite shows both hipped roofs north of the outlines. Each half is
registered independently with the offset left free:

* 26B: cams 3, 4 (apex D from the south-west) and 6 (frontal on the south-east face). Offset -7.47, -13.03 m,
  plan 27.42 x 16.11 m, cornice 19.09 m, rms 3.7 px, per-pano shifts under 0.6 m and 0.6 deg.
* 26A: cams 9 (frontal on the east end) and 0 (from the north-east, apex B). Offset -7.45, -11.26 m, depth 16.14 m
  (its free solve gave 16.2 m, matching 26B), rms 4.0 px. Its west end is not seen; its length (26.0 m) is held so
  that it meets 26B's registered east end.

They meet at a party wall where 26A's south-east face stands 2 m proud of 26B's (the step in cams 6 and 7). 26B is
hipped at its west end only and 26A at its east end only; the roofs run on over the party wall (gable stub
closes the gap where the two depths differ). The party faces are blank terracotta.

A first 26B solve read display-scaled pixel positions and came out at 34.5 x 13.4 m; it was redone in frame
pixels and the 26A cross-check confirmed the corrected result.

26B:

| Pass | Finding | Change |
|---|---|---|
| 2 | Overlays align in cams 3, 6, 4 | measured south-east face (corner bay, recessed stack, window columns) and west end |
| 3 | Cam 3 full size: west-end windows are paired casements; corner bay opens; cream cornice band | `cas` windows, pale cornice, open corner bay |
| 4 | Corner bay: light back walls, awnings at the top two loggias; satellite stacks | bay awnings, roof furniture |
| 5 | 26A's cam 11 along the face: the two stacks east of the bay are balconies projecting on pale slabs | `balc` stacks |

26A:

| Pass | Finding | Change |
|---|---|---|
| 2 | Overlays align in cams 9 and 0 | measured east end (cream panels, central pilaster, corner window bands) and the north-west face from cam 0 |
| 3 | Cam 9 full size: cream runs down to the plinth; paired casements with balconettes; steel pergola along the end | `cas` windows, cream ground, `pergola` ground kind |
| 4 | Satellite: stepped housing north of the ridge, a file of stacks along it | roof furniture |
| 5 | 26B's cam 7 zoom: awnings over the upper loggias at corner C | band awnings |

26A's north-west face is seen only at grazing (cam 0), its south-east face only obliquely through trees (26B's
cam 7, measured on 26B's plane and shifted 2 m); 26B's north-west face is unseen and carries 26A's.
