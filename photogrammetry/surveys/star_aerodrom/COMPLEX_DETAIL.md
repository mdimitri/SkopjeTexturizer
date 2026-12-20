# Tri Biseri, Skopjanka and Biser | Pass 8

This single-worker study adds geometry to the approved Star Aerodrom models. The first seven OSM ways follow the local tri_biseri selection. The two Pitu 19 blocks flank the mapped Skopjanka centre at 17. Biser includes the three towers from Biser_kuli, the centre, parking structure and two adjacent pavilions.

Run the following from the repository root with the local survey frames and satellite tiles available.

```
.venv/Scripts/python -m tools.complex_review render
.venv/Scripts/python -m tools.complex_review audit
.venv/Scripts/python -m tools.complex_review catalogue
```

[Local comparison catalogue](../../../overfittedExports/renders/biser_detail/index.md)

## Tri Biseri

- 38002607. Camera 3 shows tall pale edges around the inset balconies. The earlier red panels were dominant. The new pale return rises past the eaves and the outer shield wraps the end of the brick stack. The photo includes a separate retail building.
- 38002608. Camera 0 shows a contrasting corner strip. The gallery wings and roof upstands now have depth. A small hip over the lift interprets the darker central patch. Its pitch remains estimated.
- 38002609. The red pitched shop roof now carries folded seams and a vented plant enclosure. Upper windows and lower shopfronts have separate projecting frames. The roof edge appears darker than some sunlit frames.
- 38002606. Followed the stepped brick plan, added hip edges, window returns, shadows under slab noses and service room louvres. Trees screen the base.
- 38002610. Camera 5 shows contrasting balcony fronts over shops. Strengthened drip edges, window heads and shading while keeping the gabled breaks.
- 38002611. The paired red and pale roof strips have distinct flashings. The office-like end wall remains sparsely visible.
- 44660204. Retained the arched openings, strengthened the glazing divisions and grouped roof folds around the existing light. Exact shop divisions remain inferred.

## Skopjanka

- 284497927. West block. The repeated flush beige openings lacked the depth of the plaza photograph. Projected concrete cheeks and spandrels, metal attic returns, soffits and smaller hipped shoulders break up the roof. The tall plain end is still less varied than the photographed front.
- 250274955. East block. Preserved the longer stair-stepped footprint, carried the metal apron around projecting rooms and split the flue clusters at the existing penetrations. The matching of individual windows to the two Pitu 19 blocks remains uncertain because the frontage cameras overlap.
- 250274769. Retained both square roof lights, gave them cross rails and glazing bars and followed the inner and outer slopes with seams. The silver screens have thicker folded edges. Roof light depth and the occupied space behind the screens remain assumptions.

## Biser

- 136173361. Paired hipped roofs, pale eaves with deep returns, a low central cap, entrance canopy and side spine details. The raised entrance approach is not a terrain reconstruction.
- 136173362. Maintained the stepped upper storeys. The round pale service cover is inferred from the aerial highlight. Balcony screens stop at the guard.
- 136173363. Retained the separate shaft and shorter crown. The white folds return over the loggias. Exact infill varies between homes and is not individually surveyed.
- 189887862. The red gallery line turns with the shopping centre. Aligned beams, canvas edges and brackets to each local frontage. Divided the roof light with raised framing. Individual shop uses were omitted.
- 189887857. The open garage keeps its visible floor gaps. Added the service screen grid, roof upstands and drainage joints. Surface staining is omitted.
- 1499931512 and 1576221216. Preserved separate shop volumes and vents. Added roof edges, seams and individual frame divisions. Trees prevent verification of interior layouts.

## Checks and limitations

255 survey camera rows, 272 edited builds and 17 native pairs were checked. Each pair kept its original glazing channel count. The box proximity screen found no detached fixtures at native dimensions or at the minimum and maximum size combinations. It cannot certify every roof intersection. The 17 detailed models total 886,856 triangles versus 420,454 previously. Use the previous versions for distance rendering until a runtime budget is confirmed. This is a local review. Published packages remain unchanged.

## Skopjanka pass 9 and publication

The two Pitu 19 blocks now vary the depth of whole apartment bays and move their glazing, shades, terrace platforms and equipment with their host wall. Upper floors have deeper returns and stepped heads. Alternating hips and folded roofs follow existing wing spans. Paired flues are attached to a shared base. At Pitu 17 the two roof wells have different pitches and raised glazing, and the gallery openings have deeper metal screen returns. Gallery rails sit over the parapets. The two Pitu 19 street cameras still overlap. Bay depths, roof pitches, flue count and the glazing profiles are architectural estimates.

Render and audit again with the commands above. Run the catalogue command for all 17 sites, then use the following publication command for this set only.

```
.venv/Scripts/python -m tools.publish_surveys --complex
```

The published set includes three stage 9 models and fourteen stage 8 models. It totals 919,840 triangles and retains 4,283 glazing channels. The 77 Skopjanka camera rows were rechecked after the final changes.
