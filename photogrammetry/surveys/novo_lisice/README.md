# Novo Lisiče · reconstruction and transfer procedure

[93 building records](index.md) · [District release](../../../overfittedExports/3D_data/Novo_Lisice.md) · [Jane Sandanski](../jane_sandanski/README.md)

## Reading the evidence

Each address record preserves its exact archived settings where present, manifest, site and fit frames, ordered geometry link, tag counts, parameter recipe, capture candidates, package file paths, sizes and digests. The SHA values describe bytes on this checkout. Git newline conversion can change text hashes. Geometry checks compare binary files. The inputs needed to repeat a fitted model and those needed to discover it again differ. Street photographs, satellite tiles, local review sheets, the baseline ZIP and two tower iteration ZIPs remain local. A fresh clone can replay accepted geometry. It cannot reproduce the original human observations unaided.

The first bulk publication was 0e87f6f. Earlier choices below come from the stored studies and survey instructions. No complete sequence of intermediate edits, rejected hypotheses, GPU timings, camera acceptances, individual manual interventions or missing historic source versions can be recovered from that commit. An OSM target in a manifest only establishes a planned target. A zero in a geometry validator does not establish visual accuracy. Do not assign a confidence percentage to inferred architecture.

## Survey through supervised reconstruction

1. Preserve [Atlas planning](../../FACADE_ATLAS_PLAN.md), [pilot](../../FACADE_ATLAS_PILOT_500.md), [structural review](../../STRUCTURAL_REVIEW.md) and [two-district evaluations](../../FACADE_REVIEW_194_RESULTS.md) as separate experiments. The 500-image learning set, blind versus direct tests and 194-building audits are development evidence. No claim is made that every published address passed each experiment. The [first](../../FACADE_REVIEW_194.md), [second](../../FACADE_REVIEW_194_ROUND_02.md) and [third](../../FACADE_REVIEW_194_ROUND_03.md) visual logs document why generic inference alone was insufficient. Repeated errors included missing verticals, simplified massing, flattened balconies, incorrect material breaks and roof silhouettes.
2. Collect manifest rows across survey folders, preserving survey ID plus frame index, requested and panorama poses, street flag and actual file. Include the December 18 surveys 120750_345353, 152913_324959 and 171541_407309 and the December 16 city sample 233524_038476. Match by OSM way before address. Retain all buildings visible in a useful frame. Deduplicate camera locations for coverage, retain angle variants for detail. Separate cropped roof, vegetation, vehicles, foreground buildings, service faces and lens distortion. Save automatic association, manual pin or exclusion and reason. Keep the optional foreground guard off unless deliberately tested. Never average pixels or masks across cameras.
3. Inspect the saved footprint, center, orientation and levels. Check parcel ownership before changing height. Fit camera translation and orientation, horizon and perspective against identifiable corners. Check width, depth, wall offsets, heights, floor pitch and eaves using independent edges. A cropped roof gives a lower bound. Keep plausible unseen alternatives. Separate calibration error in pixels (lower is better) from similarity (higher is better), coverage and visibility. Compare each face independently. Do not let a color match compensate for a missing recess.
4. Use local overhead tiles at their own projection. Identify main runs, extensions, parapets, ridges, hips, roof equipment and voids. Compare before translating a roof relative to the OSM ground line. Keep each offset bounded and recorded. Do not warp the entire district to one roof. Shadows can constrain direction but do not determine exact pitch without illumination and material information. Retain uncertainty for slopes and equipment heights. The Bato [trace code](../../studio/bato_blocks/fit.py) stores pixel endpoints, local offsets and scale of eight pixels per metre for its rotated crops. Never transfer that scale to raw tiles.
5. Freeze the shared generator, start with the best-covered member, compare all useful sides, generate competing structural partitions and compare street and overhead projections. Model volume breaks before individual parts. Check upper floor setbacks, balcony depth and width, concrete returns, slab continuity, narrow recess balconies, corner glazing, frames, bays, stair glazing, entrance depths, canopy supports, shopfronts and roof junctions. Inspect unobserved walls by orbit. Fill from the same vertical first, then a confirmed matching neighbor, then explicit symmetry. Keep material color separate from shadow. Do not create full-height posts on open Bato balconies. Retain railings and brackets. Closed bays have their own frames.
6. Save each round's model, camera, inputs, visual differences, changes and unresolved questions. Inspect again after each geometry change. Library variants alone cannot substitute for a new mass or assembly. Transfer compatible grammar across a family, adapt individual section counts, colors and roof runs. Stop for family review before advancing in Jane Sandanski.

## Address sequence and source trail

- Start with [osm_38004600](../../studio/osm_38004600/) at Bato 41. The two supervised cycles addressed registration, deep returns and balconies. Subsequent instructions lightened shadowed ground concrete and corrected the terrace transition to the roof. Compare 39 and 43 individually. The three tower archives use registration, survey and view files where the other packages usually have settings.json.
- Bato 11, 13, 15, 17, 19, 21, 35, 37 share [hand picks and calibration results](../../studio/bato_blocks/REVIEW.md). The measured residuals refer to 1280 × 720 fitting points. Check [refinement](../../studio/bato_refined/) and [open balcony correction](../../studio/bato_west_open/). Adapt 23, 25, 27, 29, 31, 33 from context. Compare the [release register](../../../overfittedExports/3D_data/Bato_11-37.md).
- Bato 61, 65, 69, 75, 77, 83, 87, 91, 89 supplied the [eastern family](../../studio/bato_east/REVIEW.md). Compare [roof and court adaptation](../../studio/bato_east_refined/), [open forms](../../studio/bato_open/) and [release](../../../overfittedExports/3D_data/Bato_61-91.md). The inner set is 63, 67, 73, 79, 81, 85, 71. Height at 67 was specifically challenged. Use the released level count for replay.
- Compare [even-number study](../../studio/bato_even/REVIEW.md) with [ASNOM final](../../studio/asnom_final/) for 44, 48, 54, 56, 58, 60, 64, 68, 72, 74 and inner 46, 50, 52, 62, 66, 70. Inspect blue cladding, open versus enclosed balconies and roof topology. The [published identifiers](../../../overfittedExports/3D_data/ASNOM_44-74.md) take precedence over shorthand numbers.
- The [district studio](../../studio/lisice/) includes the remaining residential and special-use work. Check ASNOM 38, 40, 42 separately for flat walls, roof masses and missing depth. Compare brick blocks 34 and 36, opposite-side buildings, school components, kindergarten, police, church, retail units, filling stations and canopies by exact ID in the register. A component or canopy can have its own package. Preserve it in district placement.

## From fitted solids to editable forms

- da7c95c records joinery and rail adjustment. 2bd064d introduces independent folders and GLB lighting. 87edf8e preserves surveyed forms through resizing and local cuts. ed48013 applies section reassembly and clearance checks. a990c4d adds parent sections and courts. 7c9fd5f adds tight annex and roof handling. 696f5cd adds deep-block alternatives. 514cfea integrates shaped gardens and attachment testing. Inspect each change with `git show <hash> -- <path>`.
- Read [catalog and dispatch](../../../backend/grammar/novo/__init__.py). The library scans individual library.json entries. Its generators consume numeric inputs. Package code runs separately. Use the [recipe compiler](../../../tools/compile_novo_recipes.py) and [indexer](../../../tools/index_novo.py) only in a clean staging copy when changing recipes. Diff all changed inputs before release.
- Read [sections](../../../backend/grammar/novo/segments.py), [assemblies](../../../backend/grammar/novo/assemblies.py), [interventions](../../../backend/grammar/novo/interventions.py) and [wings](../../../backend/grammar/novo/wings.py). Preserve end caps, bay rhythm and shallow terraces. Bato 65 should lose or gain whole sections. Respect individual limits in the address record. Check narrow facing gaps before placing openings. Blank internal party surfaces may be needed. Exposed inhabited faces require plausible openings. Check the [roof section solver](../../../frontend/grammar/novo_roof_section.js) after every splice.
- Inspect [massing](../../../backend/grammar/novo/massing.py), [courts](../../../backend/grammar/novo/court.py) and [landscape](../../../backend/grammar/novo/landscape.py). Compare U, H, tower, enclosed and multiple courts against available daylight. The garden uses the actual polygon, a 2.45 m ground inset or 0.65 m deck inset, parent bay clamped to 2.6–4.5 m and cross paths at section intervals clamped to 12–23 m. Plots narrower than 6 m skip planting. Check the [yard](../../../frontend/grammar/novo_ground.js) and [podium](../../../frontend/grammar/novo_podium.js) with resident levels. These are speculative designs.
- [Mount testing](../../../frontend/grammar/novo_mount.js) checks generated alteration and study items on the final survey mesh with center and four offset rays. Normal agreement must reach 0.91 on walls or 0.8 on roofs. Reject missing support or variation above 0.22 m on walls or 0.12 m on roofs. Embed at most 12 mm. This is a geometric filter. It cannot prove structural support, ownership, clearance between every fixture or that discarded items were all unsuitable.

## Release and repeatable checks

Run from the root using the project Python environment. Generate records after verifying the release. Each address has its exact standalone command.

```powershell
python -m tools.check_novo
python -m tools.check_novo_recipes
python -m tools.novo_lighting
python -m unittest tests.grammar.test_survey_sections
node tests/grammar/novo_court.mjs
node tests/grammar/novo_layout.mjs
python -m tools.review_survey_recipes REV_podium --case podium
python -m tools.review_survey_recipes REV_garden --case residents --view garden
python -m tools.review_survey_recipes REV_mounts --case attachments
python -m tools.survey_audit
```

Use a new label on any code or input change. Reuse an unchanged label to resume. Keep JPEG, overhead layers and comparison sheets locally in overfittedExports/renders. Compare native, constrained and expanded heights, 34%, 66% and up to 186% width, chamfer, wing, recess, angle and register changes. Inspect ground, orbit, roof and night, including intersections and floating elements. Reassemble at site.x, site.north and site.angle with the manifest projection. Preserve fit transforms separately. Check DXF against plan and elevation. Report in district, family and individual order. Do not certify an unobserved side.

[Export implementation](../../../backend/facade_atlas/tower_asset.py) encodes metres, Y up, hard edges, linear vertex colors, UVs and indexed triangles. The GLB is a static instance. Keep the recipe and generator for edits. Read mesh extras nightLighting, preserve its custom scalar attribute and bind each positive integer to one independent switch. Zero stays unlit. Each target has 24 vertices. Consult [validation](../../../tools/novo_lighting.py) before changing import or batching. Validate generated metadata and hash, inspect staged paths and embedded resources, then push source and model data only.

## This verification run

93 recipe tests passed. A Windows process pool failed with invalid handle 6. Re-running the same tools.check_novo.check per key with three threads produced 93 successes, comparing native boxes and GLB bytes and exercising level limits. Lighting verification passed for 20,341 window targets on 91 models and 20 fixtures on two canopies. Thirteen focused Python tests and the two Node checks passed. The local parent_review sheets cover all 93. Some extreme edits still converge on similar tower pairs. Four garden close-ups have prominent foreground crowns. The six wing and bow tests yielded the following counts. They are a sample of mounting, not a neighborhood-wide guarantee.

|Key|Accepted|Rejected|
|---|---:|---:|
|nl_attic|652|1360|
|nl_brick|470|1013|
|nl_core|1620|701|
|nl_low_link|620|450|
|nl_offset_long|757|1650|
|nl_screen|691|765|

All 93 source/rebuild.py files also ran in separate Python subprocesses with temporary output directories. Each produced a GLB matching its manifest SHA-256.
