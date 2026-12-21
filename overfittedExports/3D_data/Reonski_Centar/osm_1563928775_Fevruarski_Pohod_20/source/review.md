# Reonski Centar family 201: south towers (Fevruarski Pohod 8, 10, 16, 18, 20)

Survey `skopje_region_20261220_234607_990088`. Recipe `family201.py`, registration `calib201.json`.
Review renders (local only) under `overfittedExports/renders/reonski_centar/`. Nothing exported to production yet.

## Method

* Cameras and envelopes are registered jointly per tower from hand-measured silhouette and cornice-corner
  observations (`tools/reonski_calibrate.py`): plan offset, wall plan, roof-edge height, a shared pitch bias
  (prior -3.05 deg from the anchor) and a per-pano shift. RMS 2.0 to 4.1 px on 1280x720 frames.
* Elevations are measured by back-projecting pixels onto the registered wall plane (`tools/reonski_measure.py`).
  Every segment edge, window column and storey sill in the recipe comes from such a measurement unless marked inferred.
* Each pass is inspected with `tools/reonski_compare.py` (photo, edge overlay, render, previous pass) and
  `tools/reonski_pair.py` (full-size crops). The next correction is decided from that inspection only.
* Siblings start at pass 2 with everything the anchor learned (feature level 6 in `level()`), then take their own rounds.
* Brand names, adverts and printed shop graphics are left out (betting shops, the casino pavilion lettering,
  rooftop signs).

## Tower 18 (anchor, osm_1563928778)

Registered on cams 0, 1, 2, 3, 4, 12. Plan 21.38 x 23.38 m, roof edge 28.86 m, G+9.

| Pass | Finding from inspection | Change |
|---|---|---|
| 1 | OSM box misplaced by metres in every frame | joint registration |
| 2 | Open corner-loggia hypothesis contradicted by zoom (solid terracotta corner bands with per-floor openings) | replaced by the skin-and-core tower |
| 3 | Measured east (stair curtain), west (central loggia stack), north | first measured elevations |
| 4 | North band at the east end missed; loggia bays differ floor by floor; cornice heavier | remeasured north, per-floor loggia states, 0.9 m cornice, stair transoms, roof housing and vents from satellite |
| 5 | North centre column carries the french balconies; shop fascia and canopy; coursed stone base; AC units | window kinds, fascia, cladding courses, AC rule |
| 6 | Cam 1: only a low box clears the roof; storey ledges on bands (seen on 16); corner openings clipped (seen on 10) | low housing, band ledges, corner openings slide inward |

South face is never photographed: inferred as a 180-degree rotation of the north.

## Tower 16 (osm_1563928777)

Registered on cams 1, 2, 10. Plan 21.65 x 23.40 m, roof edge 28.43 m. North and west measured; same type as 18.

| Pass | Finding | Change |
|---|---|---|
| 2 | Transfer good; black single-storey commercial pavilion along the north face | pavilion added (no lettering) |
| 3 | Pavilion too deep in cam 2; band openings floor by floor; west loggia states | depth 2.2 m, height 3.1 m, band patterns, loggia states, storey ledges on bands |
| 4 | East cream column carries one wide window; dark glazed box at the west ground end | window kind, ground recess |
| 5 | Cam 2 full size: the pavilion wraps the NW corner and runs along the west ground storey | west pavilion leg |
| 6 | Corner openings clipped to slits | openings slide off the corner pier |

East: far views only, borrowed from 18's east. South: rotation of north.

## Tower 10 (osm_1563928774)

Registered on cams 2, 3, 10, 11 (corner identities chosen by the smallest pano shifts among alternatives).
Plan 21.72 x 23.43 m, roof edge 27.51 m. **It is the anchor turned a quarter**: the central loggia stack is
on the north, the cream/terracotta pier face on the west. East and south are borrowed from 18's north and
east (stair) faces accordingly; the satellite housing south of the apex supports this.

| Pass | Finding | Change |
|---|---|---|
| 2 | Registration good in all frames; residential ground storey with windows | resid ground kind, garage ramp |
| 3 | Garage forecourt runs along the face; canopied entrance under the loggias; window grilles | forecourt, terrace, striped retaining wall, entrances, grilles |
| 4 | Cam 10 frontal: sills step 2.69 m from 3.21 m, so the first floor is at about 2.3 m; glazed lobby | ground storey 2.3 m, lower ground windows, lobby |
| 5 | Cam 3 full size: corner band openings clipped to slits | openings slide inward (later applied to 16 and 18) |

## Tower 8 (osm_284497964)

Registered on cams 2, 3. Plan 21.73 x 23.46 m, roof edge 28.22 m. Same quarter-turned arrangement as 10, with shops.

| Pass | Finding | Change |
|---|---|---|
| 2 | Transfer and registration good | |
| 3 | Shop row splits into dark glazed, vinyl-papered and cafe units | vinyl and cafe ground kinds (adverts omitted) |
| 4 | Cam 8: ramp lies east of a raised shop terrace with steps | sunken ramp, plaza, steps |
| 5 | Cam 3 frontal: sills step 2.55 m from 4.50 m; about 2 m of terracotta above the top windows | shop storey 3.5 m, 1.75 m frieze under the cornice |

Roof furniture is copied from tower 10 (not read separately).

## Tower 20 (osm_1563928775), the variant

Registered on cams 0, 1. Plan 22.85 x 23.61 m, roof edge 30.65 m. OSM says 11 levels; the frames show a ground
storey and nine upper floors at a 2.98 m pitch. New vocabulary: cream corner stacks of recessed balconies
(`cband`), a central stack of projecting balconies (`balc`), cream window surrounds.

| Pass | Finding | Change |
|---|---|---|
| 2 | Layout and registration good | new generators |
| 3 | Corner stack recesses covered; balcony backs too dark; roof edge pale and shallow; ground storey terracotta; rainwater pipes | open stacks, light backs with framed doors, pale cornice, pipes |
| 4 | Corner balconies still dark; coping dark; no grilles on this tower | light back walls and doors, pale coping |
| 5 | Satellite: no stair housing, only an apex hatch; vent rows | roof furniture from sat20 |

North and west are never photographed: half-turns of south and east.

## Mapped assembly

`tools/reonski_assembly.py` places the five best passes in one frame with their registered cameras.
Neighbouring towers land where the photos show them (for example 16's black pavilion in 18's cam 2).
Board: `overfittedExports/renders/reonski_centar/family201_assembly.jpg`.

## Known limits

* Garage forecourts below street grade are drawn at grade (the review ground is one plane).
* Material colours stay at the anchor's palette; photos of shaded faces read darker.
* Inferred faces: 18 south, 16 east and south, 10 and 8 east and south, 20 north and west.
