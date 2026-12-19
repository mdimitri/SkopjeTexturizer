# Skopje Facade Atlas — action plan and progress tracker

**Paired continuation 207-306** [Protocol](PAIRED_REVIEW.md) and [live review](Facade_Review/Structural%20207-306/Review.md) cover the 102 original and 100 additional views. Closure at 206 applies only to the previous series.

**Current status · 18 December 2026** [Multi-wall geometry review](#multi-wall-geometry-review) covers 102 photos from the 500-image pilot. See the [structural iteration log](Facade_Review/Structural%20107-206/Review.md) and [the 100-step comparison](Facade_Review/Review%20106.html) or [the earlier review](Facade_Review/Compare.html) or open [start_library_rtx.bat](../start_library_rtx.bat) and choose **Facade Atlas → Saved surveys → 500-image pilot → Grammar studio**. [Pass 24 and partial facades](#pass-24-and-partial-facades) remains the last complete cross-building pilot under **Learn & refit → Wall review**. The main 64-frame survey is still available separately. M1 and M2 accuracy audits remain open.

**Earlier decision · 17 December 2026** Treat one photograph as the normal input. A second view is optional evidence. No step requires another panorama, and no texture fusion or automatic transfer to unrelated cameras is enabled. Run 11 is the calibration trial. Keep run 10 as the reference.

### Geometry first · 2026-12-17

**Earlier operator action · 17 December** Reopen the RTX launcher after the update. From **Facade Atlas** select the latest completed 64-frame run and click **Recompute geometry** under Run history. This starts a separate survey using frozen inputs, masks, manual edits and the original foreground setting. It does not launch a library fit or grammar discovery. Keep the 64-frame baseline available in history. This section supersedes earlier guidance that a cropped roof supplies no useful height evidence.

**Review** Use **Cropped roof**, **Joint fit applied** and **Geometry alternatives** to find cases. In **Edit height & footprint**, compare the current solution, **Before joint fit** and trials under **Geometry preview**. Higher scores indicate better agreement within this search. They are not probabilities and cannot be compared to camera error. Previewing a trial sets a camera lock on apply. Check that lock, use Undo or close without applying. A dotted gold upper edge is a minimum, never a measured roofline. A previously measured height can be higher. A single view rarely resolves rear depth or the exact split between camera translation and building translation.

1. [Height](../backend/facade_atlas/heights.py) checks for an observed eave. If cropped, backproject up to 97 top-border rays per face and trace continuous semantic support anchored to the target wall. Reject nearer geometry, narrow isolated patches and long gaps. A broad supported strip can establish a lower bound. If a ragged silhouette obscures the eave, use a conservative height reached by neighbouring connected traces. A minimum alone cannot shorten a higher prior. Disagreement across faces requires inspection.
2. [Joint registration](../backend/facade_atlas/envelope.py) scores camera east/north, yaw, pitch and horizontal field of view with building shift, rotation, width, supported depth and height. It tests local corner, wall-plane and existing wing adjustments. The vertex count stays fixed to protect saved wall identities. Unobserved returns and new wings remain unresolved. The camera height stays at 2.5 m and roll at zero. Manual shape and pose locks take precedence.
3. Visibility, silhouette contrast and image edges are checked against projected depth. A rectified strip supplies masked vertical-edge coherence, estimated storey pitch, window spacing and a candidate ground-floor break. A bounded Torch search scores batches of up to 96 candidates with CPU frame preparation. Automatic acceptance requires independent edges, agreement in both sample sets and a valid polygon. [Ownership](../backend/facade_atlas/ownership.py) rerenders the neighbourhood and checks support before accepting. Up to three alternative geometries remain reviewable. Scores refer to the search prior to final visibility and lower-bound checks.
4. The geometry revision participates in the scene cache key. [The survey worker](../backend/facade_atlas/worker.py) commits each scene independently, preserves reserved cameras and appends eligible development views after the fixed pilot for larger requested scopes. The dashboard requests changed rows during processing and refreshes the full list at state transitions. Large-set accuracy, memory and throughput remain unvalidated. No 10K run has been launched.
5. The isolated 64-frame CUDA test used the real run 1 masks. It evaluated 36,051 trials across 52 targets and skipped joint search on 12 with inadequate outline support or complex geometry. Eleven joint fits passed the automatic checks. Eleven frames used a roof estimate and seven used a minimum. The categories overlap. Repeating the survey reused all 64 checkpoints. Zero worker errors does not certify geometric correctness. Inspect #5452 for conflicting heights on different faces.
6. On #5653 the assumed 12 m changed to a 32.25 m minimum at the initial pose, then 31 m after adjusting camera, width and rotation. The fitted front was about 53.23 m wide, versus 59.97 m initially. The roof remains unknown. The earlier 39 m manual hypothesis is compatible with that lower bound. The camera and footprint changes are hypotheses, not edits to OSM.

### Cross-building pilot · 17 December 2026

**Decision.** Continue at 500 images. The end-to-end software loop works, but the coverage and architecture are insufficient for broad deployment. A lower image error alone cannot establish that the building is correct. Keep automatic results isolated from published assets. The current loop is a procedural rule learner, with no neural retraining.

#### Reproduce and inspect

1. Open [start_library_rtx.bat](../start_library_rtx.bat). Select **Facade Atlas → Saved surveys → 500-image pilot** to access the [pilot database](../work/learning-500/atlas.sqlite) in the same window as the Library. No new survey is needed.
2. Select **Learn & refit** in the Atlas toolbar. The original survey is 1. The final compute pass is 10, the pause test is 11 and the cached replay is 12. The phase bar, checkpoint message, age, errors, per-level counts and hardware remain available during work. Closing the dialog leaves the worker running. Closing the library window still permits a detached worker to finish.
3. **Wall review** shows the photo and fitted model. Toggle Original and Refit without moving the camera. Try Overlay, Orbit and Front. Check entrance level, spacing of window centres, reveals, visible slab ends and rail geometry. Compare the full camera error and reserved-pixel error. Lower is better in both. The rectified image objective is a different scale. Prefer the actual image to a single score.
4. Use **Edit 3D rules** to inspect and modify the five levels in Grammar studio. A refit has its own revision history. Fit & propose shows an independent **Learned** choice after the normal search for the same wall. Compare all includes the standard presets, photo and architecture candidates. Parts edits and procedural rule edits are separate. Publication is explicit. Rejected results stay in the audit history and are omitted from subsequent searches. Close and reopen existing searches after feedback.
5. Give a verdict and note for the current candidate. **Exclude as source** prevents the original wall teaching other walls in a new pass. This does not discard the photo, change the survey association or block fitting that wall. **Edit origin** corrects the neighbourhood, street and number per OSM building. Restore OSM clears the manual override. For association errors, return to **Inspect in Atlas** and adjust geometry, pin a wall or exclude the frame. Use **New pass** after changing the evidence. A resume keeps the prior source exclusions and refuses an altered wall manifest.
6. **Learned library** shows the source buildings, rule keys, rarity and the count of distinct training buildings where a selected transfer included the rule. A count is association, not proof of causation. Search by frame, OSM, neighbourhood or street. **Merge checks** lists the candidates, similarity (higher is closer), donors and per-probe error changes (positive is worse). **Detector coverage** distinguishes the catalogue from automatically measurable features.

#### What runs and why

- **Discover.** Process every eligible wall in each selected frame, starting with the automatic or pinned target. Respect exclusions and skip stale manual associations. Reuse an immutable discovery only for the same detector, scene and wall. Store negative results as well. A copied family, user revision, refit or unsupported wall supplies no training vote. Fallback bars alone cannot establish an element. Preset reveal depths, colour estimates and guard styles remain hypotheses.
- **Split.** With at least 20 distinct buildings, deterministically reserve about one in five OSM IDs by hash and exclude their camera sites from voting. Smaller runs rely on excluding the query building and camera. Each bucket has at most one vote per OSM ID and per original camera location rounded to centimetres. This does not remove every near-duplicate panorama or split-building alias. The pilot split is exploratory. Preserve the independent regional evaluation pool for M7.
- **Freeze.** Read elements, assemblies, sequences, designs and family profiles separately. Omit donors with conflicting geometry, less than 25% coverage, less than 50% semantic support, incidence below 0.4 or fewer than six readings. Omit family votes with cropped, assumed or contested height. Use raw observations to build a versioned vocabulary. Rare singletons remain inspectable. Recompute affected representatives after excluding the target and its camera and require two remaining independent sources. A representative is an observed example closest to the group's median context. It is not a fully calibrated parameter distribution.
- **Fit.** CUDA ranks compatible candidates. A bounded process pool prepares geometry. Torch batches masked raster tests on the GPU. Use up to five candidates per level and three successive accepted steps, stopping when the best training candidate fails validation. Hold back spatial blocks for a veto. The original detector saw the full photograph, so those blocks are a guard against overfitting, not an independent test. A wall without a discovery can attempt a family transfer against a plain median-colour baseline. Label any successful rescue provisional.
- **Preserve structure.** Whole-family transfers must be compatible in height, width, storey count and aspect ratio. Keep measured footprint and height. On detailed models require 90–120% of the opening count, 67–150% of the opening area, matches near at least 75% of the original centres, and preservation of at least 80% of original rail positions. Limit added rails. These are engineering heuristics, not calibrated confidence intervals. The four-opening to 98-opening failure on frame 4875 is a regression case.
- **Verify.** Render finalists with the actual [viewer](../frontend/grammar/fit_scene.js) in local headless Chrome, using the same camera, visibility mask and 400-pixel scoring width as Compare all. Veto gains at or below 0.01 camera error. Give detailed transfers with weak input, a camera gain below the larger of 0.1 and 0.3%, or rectified error gain below 0.1 a separate review-only status. No evidence that a score gain establishes faithful geometry. Complete predictions of unseen façades remain out of scope.
- **Merge and recheck.** After fitting, compare compatible buckets within each level. The [merger](../backend/facade_atlas/consolidate.py) considers geometry, dimensions, profile positions and phase-compatible rhythms. Try independent source probes on both variants. Require at least three independent sources, two valid probes and no increase in full or reserved image error. Keep both names, donor lists in the original snapshot, and a compact successor. Retest changed shortlists against the original baseline. Keep the prior result on regression. One disjoint merge generation per pass limits drift. Support still comes only from original measurements. A rejected or weak proposal is never added as an observation.
- **Restart.** [The worker](../backend/facade_atlas/learning_worker.py) checkpoints discoveries, snapshots, merge probes and scored walls separately. Results depend on the code, scene, wall, split membership and ordered donor shortlist. New passes reuse unchanged checkpoints. A pause finishes an active unit. An interrupted worker can resume from committed units. The CUDA discovery pass still needs the NVIDIA runtime. Chrome and local renderer modules are needed for unseen finalists. Do not copy an open SQLite file without its WAL. Use SQLite backup for live snapshots.
- **Reuse boundary.** The learning universe is the survey selected for a pass. A larger nested survey can reuse earlier discoveries, then refit earlier and later samples against its updated vocabulary. An unrelated survey does not silently inherit another area's training set. Fit & propose attaches an already computed result for the corresponding survey and wall. Cross-survey imports and automatic publication into the general procedural catalogue remain separate work.

#### Evidence from the 500-image pilot

The [pilot](../work/learning-500) used the deterministic development selection from `skopje_region_20261216_233524_038476`. It reused 500 segmentation masks, recomputed scene geometry, and left the optional foreground filter off. Original live survey data stayed separate. No 10,000-image pass ran.

| Stage | Result | Interpretation |
|---|---:|---|
| Input | 500 frames | Includes a deliberately mixed development prefix |
| Eligible | 275 walls, 274 distinct OSM IDs | 225 frames outside the automatic or pinned eligible set |
| Original detailed discoveries | 84 | 165 lacked reliable floor spacing, 26 lacked repeated apertures |
| Training | 45 independent source buildings | Other evidence withheld or excluded by quality gates |
| Retrieval and synthesis | 1,793 scored proposals | Counts include changed-shortlist retests |
| Final camera decisions | 50 checks, 12 vetoes | 15 clear score gains and 23 review-only gains |
| Detailed originals kept | 46 | Includes vetoed proposals |
| No usable replacement | 191 | No provisional family rescue passed |
| Held out | 59 walls, 13 detailed | 2 clear gains, 4 review only, 7 retained, 46 unsupported |
| Consolidation | 53 evaluated pairs, 4 merges | All four involved assemblies. 77 shortlists changed and 2 final scores improved further |
| Replay | 275 discovery hits and 275 initial refit hits | All changed-shortlist results reused too. No errors |

| Level | Shared before merging | Rare before merging | Scored trials | Selected steps in the 15 clearer gains |
|---|---:|---:|---:|---:|
| Element | 25 | 7 | 770 | 7 |
| Assembly | 36 | 17 | 603 | 12 |
| Rhythm | 10 | 10 | 280 | 5 |
| Design | 4 | 4 | 108 | 4 |
| Family | 4 | 3 | 32 | 0 |

The compact vocabulary contains 77 shared and 39 rare groups. Different steps can contribute to one wall. The UI step count includes review candidates. The 15 clearer gains have mean camera error 33.86 → 33.32, median improvement 0.51. This statistic is conditional on a win. Only 2 of 13 detailed held-out walls passed the stronger gate. This is too little evidence for a claim of citywide accuracy.

Version prefix `ff2edfe67a`, raw snapshot `665ceb82d7`, compact snapshot `3307222e1b`. Survey geometry took 68 s with the cached masks. Pass 10 took 22 s on the RTX 4070 Laptop GPU and four CPU workers using already computed wall discoveries. The cached replay took 3 s. These exclude the original mask inference and discovery time, user review and release validation. [Run log](../work/learning-500/verified-final.txt) · [tests](../work/learning-500/tests.txt) · [browser checks](../work/learning-500/validated-ui.txt).

**Additional 3D checks.** Among the 15 score improvements, 2 beat the architectural reconstruction preview. None beat the lowest-error returned library layout. The [benchmark tool](../tools/atlas_benchmark.py) records the unedited scores against the refit and exact search version for display in Wall review. A stronger competing layout should become a starting point for local, geometry-preserving changes. Assess missing visible structure and occlusion before rating an entire elevation. See [the full camera comparison and visual review](FACADE_ATLAS_PILOT_500.md).

**Inspection examples.** [First three](../work/learning-500/comparison-1.png) · [more 1](../work/learning-500/comparison-2.png) · [more 2](../work/learning-500/comparison-3.png) · [more 3](../work/learning-500/comparison-4.png) · [more 4](../work/learning-500/comparison-5.png) · [review-only](../work/learning-500/comparison-6.png). Regenerate with `.venv\Scripts\python.exe -m tools.atlas_compare`. Check frame 6730 for unfinished construction confused with balconies, 7363 for missing middle bays, 5022 for shopfront and rooftop omissions, and 4840 for a thin slice of a much larger structure. Keep visual verdicts separate from score changes.

#### Address provenance

The [offline index](../backend/facade_atlas/origins.py) uses the source building's OSM ID and footprint, never a camera address. Prefer tagged street and house number. A single compatible address node within the footprint can supply a missing field. Keep ambiguous candidates separate. Neighbourhood comes from an address tag or containing polygon, otherwise label a nearby place within 850 m with ≈ and distance. A suburb or quarter can be broader than a neighbourhood. No street number is interpolated. On the 274 buildings, 132 have both street and number, 12 have boundary matches, 257 have nearby labels and 5 have no area. Of 45 training sources, 32 have both address fields. Five have boundary matches. Keep an individual origin per donor when merging.

The optional local place cache is generated with [atlas_places.py](../tools/atlas_places.py) and pyosmium from a [Geofabrik Macedonia extract](https://download.geofabrik.de/europe/macedonia/). The pilot indexed 99 place labels or closed ways and 1,441 address nodes. Multipolygon relations are not included. With the optional index missing, building tags remain available. Data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The application performs no per-building network geocoding.

#### Missing architectural evidence and next build

**The five levels are a hierarchy of rules, not a feature inventory.** The [catalogue](../assets/facade_element_categories.csv) contains 800 categories in 32 groups. Neither a catalogue entry nor a preset can count as an observation. See **Detector coverage** for a searchable audit. Partial cues exist for groups 01, 02, 04, 05, 09 and 21. Group 23 contributes height evidence only. No detector establishes the exact named style of each catalogue item. A flat top on the viewport shell carries no evidence of a flat roof.

1. Audit incorrect or missing support first. Stratify the 225 excluded frames and 191 weak walls by scale, view angle, ownership, occlusion, roof visibility and building use. Record where a human could place the wall. Audit examples with the foreground filter toggled. Avoid learning a tree, adjacent façade, shadow or skeleton under construction as finished architecture.
2. Mark missing regions explicitly. Score coverage and unsupported additions alongside camera error. Compare matched aperture centres, widths, aspect, storey grid, rail presence and handedness against annotated examples. Detect unmodelled regions with strong repeated edges. Preserve a cropped side, unseen upper floors and hidden entrances as unknown. Do not let an impressive small improvement hide a mostly empty elevation.
3. Separate façade planes from details. Model loggias, recessed galleries, deep reveals, projecting wings, enclosed balconies, bays, fins, panels, structural frames and setbacks. Distinguish entrance doors, stairs, canopies, ground-floor shop glazing and signs. Learn their placement relative to floors and bays before adding decorative variants.
4. Build a roof evidence layer independent of the wall crop. Determine visible eaves, parapets, gables, ridges and overhangs against sky and neighbouring ownership. Give roofing material, tiles, sheet seams, gutters, downpipes, dormers, chimneys, tanks, rooftop services and later additions independent visibility states. Compare roof hypotheses using silhouette and supported roof pixels. A cropped roof can constrain minimum height only. Unseen slopes, rear faces and hidden ridges stay unknown until separate evidence exists. Show alternatives and editable 3D roof geometry before permitting roof rules to teach.
5. Add cladding modules, concrete relief, masonry bonds, colour zoning, ornament, shutters, air conditioners, external pipes, antennas, fixtures and repairs. Separate permanent architecture from temporary objects and renovations. Check applicability across years, neighbourhoods and building uses. Borrow only when supported by the target.
6. Freeze a blind building and panorama split before the next experiment. Compare original discovery, architectural preview, best library, free reading, hybrid and learned models on identical visible pixels. Validate the strongest proposals with blind visual review. Only then consider wider automatic reuse, a larger survey or promotion into the permanent library.

### Fresh start · operator walkthrough

1. Launch [start_library_rtx.bat](../start_library_rtx.bat). Open **Library ▾ → Facade Atlas**. Check **Ready**, **0 frames** and **Start your first survey**. Select `skopje_region_20261216_233524_038476`. Leave **Frames 64**, **CPU workers 4**, **CUDA batch 2** and **Foreground filter Off** for the first baseline. This is a deterministic pilot. The next pilot size is 500. The optional larger queue is capped at 10,000 eligible captures. Keep it unused until validation.
2. Click **Start** once. Expect manifest checks, OSM indexing, CUDA segmentation, wall projection and saved checkpoints in **Recent activity**. The first model load can take time. Watch the progress timestamp, device and memory indicators. The initial clean survey should have zero reused results. At completion check the processed count, errors, and review queue. A review frame can be a valid photo without a reliable target. A failed frame has a processing error. Use **Pause** and **Resume / retry** to continue compatible work.
3. Enter **5653** in **Frame #** and click **Go**. It was first in the archived pilot. Compare **Source**, **Projection**, **Ownership** and **Isolate**. Gold indicates the automatic target. Check that the selected face belongs to `osm_1292629354 / 0`. Use the bottom-right **Inspect wall** panel to change selection. A selection is temporary until **Pin this wall**. Exclude only an unusable frame. Inspect **Rectified** and **Wall mask** for stretching or unsupported openings. A white pixel is eligible evidence. It may still be a foreground object.
4. Wait for the survey to finish before changing geometry. The archived experiment used a manual height of 39 m on this building, up from 12 m. The fresh database has no such override. The roof extends beyond this photo. Check the footprint, base and storey spacing first. Use **Edit height & footprint → Apply & recompute** to test a correction. For a comparable experiment, 39 m is a prior hypothesis. Record the evidence before adopting it. Recheck pins after recomputation.
5. To compare the existing library, choose **Fit & propose → Fit this wall**. Inspect the photo and 3D view, toggle the overlay and orbit to see balcony and recess geometry. **Create new model** is a separate editable candidate. Compare camera errors on the same visible pixels. Lower is better. A high score can reflect the camera, height, missing foreground mask or illumination.
6. To learn reusable rules, open **Grammar studio → Discover wall** directly from Atlas. It needs no prior library search. Choose **Discover / resume run** to process eligible auto or pinned walls across the sample. **Pause after wall** commits the current wall. Inspect **View breakdown → Skipped walls → Inspect in Atlas** from the direct Atlas entry. A skipped wall has insufficient evidence for the current algorithm. A second photograph is optional.
7. Check the discovery in **Photo** and **Orbit**. Select an opening in 3D and switch between the five levels below. Adjust a field, watch the linked geometry, then **Undo**, **Restore discovery** or **Save rules**. Switching discoveries or closing the studio also attempts to save changes. Use **Publish reviewed family** only after review. Publication creates an Atlas review snapshot and leaves the production catalogue alone.
8. For transfer, select the receiving wall under **Discoveries**, record its camera error, choose another discovery from the donor list and click **Try another design here**. The building envelope stays with the recipient. The facade rules come from the donor, including saved edits. Inspect coverage, missing floors and any openings outside the envelope. Lower camera error is better. Undo before leaving if the trial should be discarded. Transfer currently requires two supported discoveries in the same run. Automatic ranking of all donors on an unseen wall remains open.

### Foreground filter · optional RTX experiment

**Off by default.** Compare an unchanged 64-frame sample with a second **Start** after enabling **Foreground filter**. Resume and geometry edits retain the run's original setting. Turning it off and pressing **Start** uses the unfiltered pipeline again. A switch change alone leaves the displayed survey untouched. The original source images and YOLO masks remain available in either mode.

The [foreground worker](../backend/facade_atlas/foreground.py) uses the locally cached Depth Anything V2 Small model with CUDA. It estimates relative inverse depth, then fits the relationship to projected inverse depth separately on each sufficiently large wall. A robust slope handles oblique facades. Only coherent, substantially closer regions inside the semantic building mask qualify. Very small, ambiguous and excessively large proposals are left alone. Corrected masks feed a fresh geometry observation, rectification and both fitters. The neural prediction and filtered observation have separate cache keys. A geometry edit can reuse relative depth. No model is downloaded when the filter is off.

Check **Foreground** for red exclusions, **Mask** for the original semantic mask and **Wall mask** for the final evidence. **Depth** displays projected OSM depth. Test thin posts, glass, trees, parked cars, stepped buildings and balconies. In the archived #5653 trial the filter removed 6,261 semantic pixels, including a halo of real wall near the lamp post. On #1067 it removed none. A single image cannot separate every occluder. Before changing the default, annotate genuine foreground and genuine projections separately, compare recall and accidental removal on the same corrected walls, and inspect downstream fits. A lower error from removing difficult pixels alone is insufficient.

### Five-level discovery · implementation and limits

| Level | Image evidence and model | What to check |
|---|---|---|
| Element | Horizontal and vertical gradient profiles suggest mullion and transom positions. Guard styles use edge cues. | Mullions can fall back to regular pane spacing. Thickness is a preset. Inspect bars against the source. |
| Assembly | Group repeated detections by bay. Share a frame and optional guard, fit dimensions and estimate relief. | Width is fitted. A recess uses a preset. Balcony depth and angle are estimates from one view. |
| Rhythm | Encode handedness by floor and assembly plus vertical rule across bays. Test short repeated and reflected words with explicit exceptions. | Keep unknown slots empty unless deliberately testing completion. Distinguish a missing observation from a designed break. |
| Design | Combine bay centres, reference height, floor pitch, ground glazing, wall colour and sequence. | Compare the opening count and roofline. A mirrored design, alternate offset and completion can be manual trials. |
| Family | Combine the design with the surveyed envelope and compare ten shape and layout features across OSM IDs. | Similarity is higher for closer prototypes. The 0.89 threshold is heuristic. Unseen elevations remain unknown. |

[Rules](../backend/facade_atlas/rules.py) compose bounded geometry primitives. They can propose new arrangements, profiles and cycles. They do not train a new neural network or invent arbitrary mesh classes. The [worker](../backend/facade_atlas/grammar_worker.py) batches profile sampling and nine masked width and phase trials in Torch on CUDA when available. It uses a bounded CPU pool for candidate preparation. The coarse raster objective is distinct from the [studio](../frontend/grammar/grammar_studio.js) camera comparison in WebGL. Both errors are lower when the fit improves. A background worker records completed and unsupported walls individually. A compatible retry retains both. Keep the saved database with its frozen inputs.

Read badges at field level. **Learned** comes from image features or a fitted pattern. **Mixed** indicates a possible fallback that old saved graphs cannot distinguish. **Estimate** uses a geometric or appearance assumption. **Default** is a preset. **Survey** comes from the projected or manually corrected building. **Copied** and **Edited** mark transfer and deviations from saved source rules. Inferred openings have no direct image support. Inspect the linked counts and the source view together.

**Archived run 13** contained 500 frames, of which 273 had eligible walls. Grammar job 2 paused after 82 walls. Job 3 finished the remaining 191 with zero failures. A repeat queued zero. There were 81 editable discoveries from 81 OSM IDs in 26 proposed families, including 13 singletons. The largest family contained 22 buildings. Ten families had at least three. Of 192 unsupported walls, 163 lacked reliable storey spacing and 29 lacked repeated apertures. These are sample counts, not citywide accuracy estimates.

| Estimated wall height | Supported / checked |
|---|---:|
| Below 12 m | 1 / 74 |
| 12 to under 21 m | 43 / 142 |
| 21 m or taller | 37 / 57 |

**Next engineering action** Test a low-rise path using individual aperture contours independent of floor repetition. Manually check wall masks, height, crop and pose before attributing failures to architecture. Hold out entire buildings when evaluating prototype transfer. Compare against both a library baseline and the target's own discovery on identical masks. Record geometry errors, unsupported slots and per-wall time along with image error.

**Outstanding calibration audit** Inspect the 11 frames under **Auto pose changed** and compare their camera, wall selection and roofline with archived run 10. Audit the 100 complete frames marked in [run 10](HEIGHTS_20261217.csv) across strata and rejection reasons. Compare against [ownership alone](OWNERSHIP_20261217.csv) and the [original pilot](PILOT_20261217.md). Audit roof estimates separately from wall identity.

### Operating the geometry inspector

1. Reopen the RTX launcher after code changes. In Facade Atlas use the latest run. Filter by **Auto height changed**, **Uncertain roofline**, **Manual geometry**, **Audit sample** or **Audit pending**. Only completed samples have audit flags. Freeze the CSV before comparing algorithm versions because changes to outcomes may change the stratified sample.
2. Select a frame, then click a wall in the photo or ownership image. Inspect it in isolation, rectified form and its wall mask. The automatic target remains separate from the inspected region. Depth is camera-forward distance, stored in centimetres. Warm colours are near. Black means no projected depth. The visibility grid is half image width and height.
3. Use **Pin this wall** to confirm or reassign a frame, **Exclude frame** to withhold it or **Restore auto** to clear that association decision. An optional note records the reason. Pinned neighbours retain their own OSM identity. Older runs are read-only. Changed geometry can invalidate a pin. Recheck it rather than silently attaching it to a new label.
4. Choose **Edit height & footprint** on the latest finished run. Verify the selected building in the editor. Drag a gold roof edge or corner vertically, enter metres, move the slider or use the ±3 m buttons. The dashed roof is the original estimate. A cropped roof does not constrain a measured height. Check another view if possible.
5. Drag blue base corners on the photograph or individual vertices on the north-up plan. Drag inside the plan to translate it or scale by ±5% around its centre. The image drag assumes a horizontal ground plane and 2.5 m camera height. Changes to a shared corner update adjoining walls. Inspect the live projection, undo mistakes, or load the original polygon. Crossed polygons, inverted winding, changed wall count and displacements over 30 m are rejected.
6. **Apply & recompute** stores a local override and starts a checkpointed run. It checks the rest of the pilot for valid cache entries, then recalculates visibility and all affected walls within the edited frame. **Remove override & use automatic** returns to the automatic estimator. **Original geometry** instead loads the source shape and height into the editor for an explicit manual override. Neither changes source OSM files. The default geometry scope is this photograph. Use **Check geometry in** for a live preview against another available camera. **Geometry · all matching photos** explicitly replaces geometry for that OSM ID with identical original vertices in the current run's target and observed views. Review the affected count first. This also replaces earlier manual geometry on those views. Each edit is versioned against that photograph's mask and baseline. Reset uses the chosen scope.
7. Drag a vertical edge sideways to correct yaw or enter camera offsets in degrees and metres east/north relative to capture metadata. Offset edits enable a local camera lock. **Use capture pose** sets a zero offset lock. Choose **Camera only** to keep building settings intact. Unlock and apply for automatic pose estimation. Geometry reset also clears the current camera lock. A storey count fixes the floor count for discovery. It does not imply a known ceiling height. Leave blank for estimation.
8. The comparison selector projects the same editable polygon into another photograph. Its listed metres show that view's prior result. Only the original photograph's pose is editable. Side-by-side disagreement can indicate a bad camera, a footprint error, sloping ground or a different building part. Do not average incompatible heights.

### Calibration trial and failure cases

[Alignment](../backend/facade_atlas/heights.py) scores up to 135 pose hypotheses on CUDA for the dominant visible target wall. The offsets are yaw ±2°, pitch ±1° and east/north ±0.6 m. Pitch stays fixed without the base. Paired samples about seven pixels inside and outside each projected side and base seek a building-to-background transition. This excludes the roof from the pose objective so a bad OSM height cannot by itself justify a tilt. The initial visible span and occlusion still depend on the input height. An offset penalty favours smaller moves.

Require two supported edges, a mean trial score above 0.35, improvement above 0.14, two edges above 0.25 and no edge loss above 0.08. These are engineering thresholds. Edge contrast is not a calibrated probability. Recompute depth with accepted pose, estimate height from roof traces, then rerasterize after any accepted height change. Save source pose, applied pose, available edge indices and trial diagnostics where measurable. This sequential solve deliberately holds FOV, roll and camera elevation fixed. A single view cannot uniquely distinguish camera translation from footprint displacement. Attached houses can lack both side boundaries. Trees and roof silhouettes can fool the semantic mask. Unsupported pose stays unchanged.

### Single-wall discovery and review

1. Inspect the rectified wall and valid mask. Choose **Fit & propose**. **Fit this wall** uses the inspected label, including an eligible neighbour. **Fit / resume all selected walls** snapshots the run's effective automatic or compatible pinned wall per frame, skipping compatible exclusions. A batch ignores the gallery filter. Changes made after launch require a new search. The pilot has no dependency on fused observations.
2. [Discovery](../backend/grammar/discovery.py) requires a usable observation, 25% visible coverage and dimensions between 2 and 150 m. It works at 12 pixels per metre, estimates a floor count unless locked, and compares a photo-derived grammar reading against compatible stored presets and compact family representatives. CPU workers compose, recolour and rasterize. CUDA scores batches of up to 12 layouts. Tune axes on three promising configurable families before attributing a residual to a missing design. The search is selective and can miss a good variant.
3. Score only observed pixels before patching or borrowing. Mean absolute RGB error is capped at 80 per pixel. Flag mean error over 19 or more than 20% of pixels above 34. Compare observed, closest library, free reading and any panel trial. **Fit residuals** finds flagged frames. Exposure, shadows, vegetation, wrong storeys or registration can all trigger review. A low error can also reward a bland wall. Neither outcome proves architectural identity.
4. An **element** is a candidate coloured panel over a coherent error region with at least four levels of local mean improvement. Its depth and purpose remain unknown. A **pattern** records the most frequent supported strip width and ordered cell types, with occurrence count. One instance is a motif hypothesis. A **design** requires the free wall to improve error by more than one. A **building type** additionally requires at least half the wall visible and at least three levels of improvement. It wraps that face and footprint as a provisional grammar tree. Unseen elevations remain unknown. Verify recurrence on independent buildings and compare existing axes before promoting a type. No draft changes the production library.
5. Level checkboxes filter review and JSON export. The worker saves all supported levels together to avoid repeating the search. Export includes wall provenance, scene and fitter hashes, scores and selected grammar nodes. Treat the full JSON as a review record. It is not a directly installed library preset.
6. [Search worker](../backend/facade_atlas/search.py) persists one transaction per completed wall in the Atlas database. A separate process survives closing the viewer. Watch family progress in the dialog or the Atlas header. Pause at a wall boundary. Repeat the batch after interruption to skip matching scene, wall and fitter versions. A hard stop can cost the current wall. Inspect work/facade_atlas/search-<id>.log for failed walls. Automatic retry is by resubmission. Measure sustained memory and renderer responsiveness before city-scale use.

### 3B.1–3D.1 · editable single-view review · 2026-12-17

The launch point remains **Facade Atlas → Fit & propose**. Restart the RTX launcher after changing the backend. A fit made before recipe storage needs one new wall search. Existing masks, corrected geometry and earlier search rows stay intact. The pilot stores complete compressed face trees for up to five distinct library choices plus a free reading and a hybrid. The hybrid tries compatible library strips on the observed layout. It can score worse after recolouring or changing the edge structure. Keep the free result.

1. Check the original photograph against projection, ownership, depth, isolate, semantic mask, rectification and wall support. A good roof with a displaced ground line can be a pose error. Use **Height, floors & footprint** on the current finished run to correct the selected building. Reinspect the new scene before fitting. Prior edits belong to the previous scene.
2. **Create new model** compares all original candidate slots, including any saved edits. It takes the better of the two photo layouts into a separate editable slot, leaving both inputs intact. After global refinement it tests vertical alignment and relief in up to eight groups of bays. This is a local search and can lose to an existing family. Compare **My model** with **Best library** at the same camera. The percentage is relative camera error reduction, never a confidence or reconstruction accuracy estimate. One custom slot is restored per scene, fitter version and wall. Save a reviewed copy before experimenting further. Use **Improve my model** for another pass. Click a solid or choose **Edit parts** for manual controls.

   **Compare all** renders all available candidates including saved edits through the saved camera and selects the lowest measured error. The initial numbers in the selector are rectified errors. Camera scores marked **3D** use a different metric. Switch to blend, wipe or residual, then orbit to inspect relief. The blue-grey shell represents the corrected prism. Only the inspected edge carries observations. A low frontal error does not establish balcony depth or a rear facade.
3. Click geometry and check the selection count. Scope a change to an element, assembly, bay, approximate storey, same type or whole face. Dimensions apply as deltas. Edits lock affected parts. **Auto** releases them to refinement. **Try draft panel** adds the suggested residual patch at a provisional depth. **Try draft bay** substitutes a matching photo-derived strip into the selected bay. Inspect before repeating. Adding a balcony, tilted balcony, opening or panel creates editable solids. Repeat adds copies along X or Y at a pitch in metres. Check overlaps and bounds. Hold the original-fit button to compare. Undo stays in this session. Reset restores the generated candidate.
4. **Refine current fit** tests positive and negative changes to position, relief, width and height at three scales, retaining improvements only. The viewer stays open for this pass. It yields between trials, skips locked parts, saves every six trials and checkpoints on pause. Resume on the same candidate. A hard interruption can lose the current group. The unattended CUDA batch still ends at saved candidate generation. Ranking and refinement are interactive. Revision checks reject competing saves from stale windows.
5. Promote a named element, cell assembly, bay, design, family or extension only after inspection. The [review store](../backend/facade_atlas/fit_review.py) records the source scene, label, parent, fitter version, revision and frozen parts. Browse **Atlas reviews** in the main explorer. In another fit, **Replace & fit** maps the reviewed item into the corresponding selection or whole wall, keeps the target footprint and starts refinement. Similarity here means source-wall dimensions. Family and extension entries retain their parent association as reviewed proposals. They do not automatically change generated city presets or introduce new production axes. Verify independent examples and compact repeated geometry into parameterized rules before production adoption.

**Measurement protocol.** [Camera rendering](../frontend/grammar/fit_scene.js) uses instanced WebGL solids and a corrected extruded footprint. Resolve the saved grammar into rectangular parts. Curved outlines and clipping details are approximate. Score a 400-pixel-wide camera render on samples that inverse-map into the valid wall mask. The current loss combines 55% capped colour error, 20% each for vertical and horizontal gradient disagreement and five points times the fraction without model coverage. This is a proxy for appearance. It does not independently identify floor, opening, silhouette or relief correctness. Rendering uses the browser GPU. Pixel reduction runs in JavaScript. The original search uses CPU workers and CUDA.

**Regression case.** Run 13, frame 5653, label 3, osm_1292629354, face 0, corrected height 39 m, 12 estimated floors, 51% coverage. Search 6 compared 139 layouts. Original library winner 37.78, free reading 28.41, hybrid 30.06. On the development browser the free reading led the camera ranking at 24.86 over 32,801 samples. A temporary copy with a locked edit reached 24.03 after pause and resume. Do not treat this example as a blind benchmark. Test corrections, occlusion, repeated bays, oblique cameras and renderer parity on independent scenes before extending to unattended 3D search.

### Architectural model and geometry preference · 2026-12-17

This supersedes the earlier pixel-only selection and single custom slot in 3B.1–3D.1. Open a fitted wall to request an architectural preview. **Create new model** saves an independent architectural copy and runs camera refinement. Existing photo layouts remain accessible. **Inspect depth** frames a selected opening or an angled balcony. Orbit to check the returns, top rail and soffit. Click any constituent solid to edit its parent assembly. Save a reviewed assembly or design to reuse it.

- **Prefer geometry.** Compare all places recessed assemblies first, relief next, flat layouts last. Within each group, lower camera error is better. A smaller error on a featureless slab cannot by itself displace the architectural fit. Keep raw scores visible, including when a manual override is selected. Error ↓ means lower is better. Alignment similarity ↑ means higher is better. Neither score measures physical depth accuracy.
- [Detector](../backend/facade_atlas/architecture.py) estimates vertical repetition using masked edge agreement across candidate floor pitches on CPU workers. Window heads and sills vote for the main layout and shifted wings. CUDA tests candidate sloping slab edges in parallel where available. Narrow bands require stronger evidence to qualify as decks. Repeated thin highlights support horizontal guards. Panel or picket infill, depth, pane count and angle remain hypotheses. Near-horizon views have weak depth cues. When repeats are unsupported, keep the strongest available alternative and report the limitation.
- [Procedural geometry](../frontend/grammar/architecture.js) subtracts opening intervals from wall courses. Each opening generates the reveal, frame, sill, mullions and glazing. Balcony decks have two independent front depths with guard returns following the edge. The saved model records parameters and evidence. The detector composes these known primitives into wall-specific assemblies. It does not learn arbitrary new primitive classes from a single image.
- Detection runs when the wall is opened in the studio. Cache results by scene, wall, fitter and detector hash. The detached library batch still produces base recipes. Browser refinement tests global, grouped and per-opening changes. Keep local proposals only when the combined camera error decreases. Preserve locked assemblies, checkpoint every six trials and resume on the saved model. This interactive stage needs the viewer open.
- **Development check.** Frame 5653 produced 63 window candidates, 17 ground-level openings and 27 balconies including 19 angled fronts. The development fit reached 24.41 vs 33.25 best library camera error and 23.88 for an earlier flat refinement. These are sample measurements. Verify false balconies, missed openings, projected alignment, weak support and camera sensitivity across independent sites before interpreting counts as surveyed facts.

### Geometry evidence and known limits

- [Ownership](../backend/facade_atlas/ownership.py) queries nearby bounding boxes within a 125 m square radius and always includes the target. CUDA intersects camera rays with finite walls in groups of 16. A separate low-roof test handles roofs below the camera. Reserved neighbours occlude but cannot contribute extracted observations. Semantic support is a necessary filter. A wrong footprint, height or camera can still give the wrong owner.
- [Roof estimation](../backend/facade_atlas/heights.py) samples 25 projected vertical traces on eligible target walls at 0.25 m intervals. It checks current wall ownership, semantic support below the boundary, visible clear pixels above it, spatial separation and agreement. At least nine traces and 72% agreement among valid traces are required. Disagreement across walls, small corrections and conflicts with explicit tags have separate guards. A foreground tree, another building or a setback can mimic an eave. Single-view estimates are provisional. This is not a full camera or multi-view adjustment.
- [Review and adjustment records](../backend/facade_atlas/api.py) are stored separately from computed results. Association changes require the expected revision. Geometry overrides retain original footprint and mask identity. A changed image or footprint causes a stale override to be skipped. Original runs, including their projections, remain in history.
- [Run 9](OWNERSHIP_20261217.csv) reused all 500 masks and 64 previously processed scenes. Of 2,638 wall observations, 1,965 were incidental. The automatic path proposed a target in 260 frames. Relative to run 7, 55 former review cases gained a candidate and 119 former candidates were flagged. All 1,221 reserved IDs were absent from extracted observations. This is association filtering, not evidence that the evaluation split is free of leakage.
- [Run 10](HEIGHTS_20261217.csv) reused all masks and applied 123 provisional height changes, 86 lower and 37 higher. It retained 361 cases without sufficient visible edge evidence, 8 close to the prior, 7 inconsistent across walls and 1 conflicting with a tagged height. There were 2,666 observations including 1,990 incidental walls, 273 target candidates and 227 flags. Thirteen additional candidates versus run 9 require review. The increased yield is not a measured gain in accuracy.
- Remaining work includes camera refinement, independent view validation, confidence calibration, automatic cross-view consistency, region-level grading, mask editing, durable backup jobs and sustained resource benchmarks. The original 500-frame cap remains in effect.

## Current development sequence

The order below translates M1–M7 into implementation batches. Bring a small M5 fitting experiment forward to test the observation format before investing in city-wide clustering.

### Evidence and split audit

Of the 499 pilot targets, 231 have one recorded camera coordinate, 158 have two, 85 have three and 25 have four across the full manifest. The 268 with extra positions are candidates for multi-view calibration. Verify common visible surface, independent baseline and capture-date consistency before combining them. A repeated panorama crop is not an independent measurement.

The provisional 1,221 reserved targets have no shared direct target ID with the pilot and no shared panorama ID or coordinate with development. Three previously inspected images (2294, 3705 and 4309) belong to reserved targets. Quarantine their buildings and shared views from any future blind score. Keep the original split frozen for comparison. Treat reserved neighbours as occluders, exclude them from development observations, and audit visually exposed neighbours before claiming independence. Near duplicates, geographic boundary effects and repeated estates still need checks.

### Builds and intervention points

| Build | Automatic path | Optional intervention | Evidence to keep |
|---|---|---|---|
| 2A · scene ownership | Spatially index OSM footprints, project nearby surfaces, resolve the nearest surface along each ray, intersect with the semantic mask and rank target and incidental walls separately | Click an image region or choose a wall, inspect its crop, pin the correct association, exclude an unusable frame or restore automatic selection | Raw target, camera, scene revision, depth, ownership, candidate scores, wall mask, geometry, effective decision and event history |
| 2B · calibration | Estimate pose and height per photograph. Cross-check other views when present. Keep geometry transfer explicit | Drag a roofline, align a vertical edge, enter a known storey count, lock reliable values and rerun the affected scene | Original and corrected parameters, residuals, support cameras, lock scope and uncertainty |
| 2C · observation quality | Grade walls and individual roof, base, core and typical floor regions for occlusion, truncation, incidence, scale, sharpness and alignment | Brush out an occluder, split a crop, correct a region grade or reassign a wall | Unedited mask, edit deltas, reason, reviewer decision and affected observations |
| 2D · resilience throughout | Check free space, snapshot inputs, checkpoint stages, measure throughput, back up SQLite and adapt to GPU pressure | Set interactive or unattended preference, pause, resume, retry only failures, invalidate an affected stage | Versioned dependencies, restart point, backup verification and timing history |
| 3A · structural fingerprint | Infer floors, bay centres, rhythm, blank ends and repeated modules from masked evidence | Mark reference floors, split a module, correct a missing or blank bay | Supported and inferred features separately, confidence per field |
| 3B · fitting experiment | Shortlist distinct families, adapt dimensions, tune bay and section choices, then relief, openings, material and alterations | Pin or exclude a family, lock parameters, compare automatic and manual best fit, refit one wall | Per-candidate score, parameter search state, seed, library revision, fit residual and runtime |
| 3C · comparison | Render through the same calibrated camera, show the top five, aligned frontal views and residuals | Overlay opacity, wipe comparison, accept features, flag a gap or save a reviewed recipe draft | Side-by-side renders and cause of discrepancy |
| 4A–4B · discovery | GPU similarity search, clustering and gap grouping by independent buildings | Merge, split, rename, retain singletons and promote a modelling task | Stable family IDs, evidence links and reasons |
| 5 · city deployment | Resume tile jobs, monitor quality drift and route exceptions to a queue | Inspect by district, constrain resources or retry selected jobs | Completion, error and coverage reports by district |

Manual decisions overlay the original output. No uncertain frame should stop unrelated work. Preview before applying, provide an explicit return to automatic, preserve notes and reject stale edits. A changed input should trigger revalidation. Avoid propagating a correction to an entire block without evidence. Height changes can affect neighbouring occlusion, so invalidate the local scene. A wall selection alone should reuse projection and mask results.

### Calibration and fitting experiments

The ranges below are wider experiments for later evaluation. The active single-view trial uses the tighter bounds above.

Start with bounded development trials around the measured camera pose (horizontal ±3 m, elevation ±1 m, yaw and pitch ±5°, horizontal FOV ±8°). Adjust height bounds by source confidence. These ranges are hypotheses. Check multiple neighbours before attributing errors to the camera. Do not fit height or orientation to validation views.

For the first 30 development buildings aim for five slabs, four towers, five detached houses, four multi-generation houses, four contemporary apartments, three commercial or institutional examples, three unusual forms and two difficult cases. Document substitutions. Use 10–20 distinct candidate families per eligible wall. Compare coarse 128–256 px layouts, refine at 512 px and validate against available native resolution. Batch scoring on CUDA separately from the interactive viewer. Test whether one-axis refinement misses coupled choices. Retain the best five and classify each mismatch as evidence, recognition, parameter, assembly or geometry failure.

**Exit gate for 2A–2D** Inspect the source frame, nearest wall, visibility, rectification and supporting views for one building. Verify that manual corrections survive restart and can be reverted. Publish association precision, missed eligible walls, recovery of old rejects and a sustained concurrency benchmark before scaling beyond the pilot. Preserve the 30-building benchmark as a development exercise, separate from the final holdout.

## RTX and multicore engineering requirements

**User requirement, 2026-12-17.** Design every stage for scalable RTX acceleration and multicore execution. For each computational stage document the execution device, parallelism, throughput, memory cost and measured bottleneck. Use batched CUDA for suitable dense operations and bounded CPU parallelism for independent host tasks. Keep control logic, database commits and UI interaction lightweight. Require explicit selection of a diagnostic CPU mode if required CUDA inference is unavailable. Never silently report a CPU run as RTX accelerated.

**Verified environment.** RTX 4070 Laptop GPU with 8,188 MiB dedicated memory, Core i9-13900H with 14 cores and 20 logical processors. Project PyTorch 2.15.0+cu132 successfully ran a small CUDA matrix multiplication. OpenCV reported zero CUDA devices in this environment. This verifies basic compute availability only. Browser adapter, segmentation throughput and sustained concurrent performance still require a live benchmark.

### First build — M1 with a minimal M2 and M4 path

- [x] Add a Facade Atlas workspace through [atlas.js](../frontend/grammar/atlas.js). Reuse [Stage](../frontend/grammar/stage.js) and its active preview. Page through 24 thumbnails at a time.
- [x] Keep [start_library_rtx.bat](../start_library_rtx.bat) as the entry point. Register the atlas API alongside the grammar router in [tools/library_rtx.py](../tools/library_rtx.py).
- [ ] Complete the inventory and split tasks below before displaying development images. Use one fixed subset of 64 pilot frames covering different sizes, occlusions and camera angles. Exclude evaluation frames. Record input IDs and hashes.
- [ ] Run a bounded decode queue, one persistent CUDA inference process, CPU geometry workers and a single result writer outside web request handlers. Initialise CUDA inside its Windows-spawned worker. Keep model weights resident across batches. Send IDs and paths through queues where possible. Measure data copies before adding shared buffers.
- [ ] Demonstrate source frame → CUDA building mask → projected OSM candidate → masked wall crop → stored result → inspection beside an existing library preview. Record failed associations explicitly. Use manually selected library models until matching exists.
- [x] Implement start, pause, resume, cancel and retry with per-frame checkpoints. The separate worker continues independently of the local server. Explicit pause or cancel exits it at a safe boundary. Resumption creates a new history entry and reuses valid stage results.
- [ ] Show actual browser adapter separately from CUDA device, model device, batch size, active workers, queue depths, images/s, ETA, RAM, total GPU memory use, preview FPS and errors. Label unavailable measurements. Keep a machine-readable run summary.

### Performance experiment and acceptance

1. Measure the same rotating library scene alone, the 64 frames alone, then both together. Separate cold startup from warmed throughput. Repeat representative configurations and record power mode, input resolution, model, precision and cache state.
2. Begin with CUDA batch 1, then try 2 and 4 if memory permits. Compare 2, 4 and 6 CPU workers. Limit nested OpenCV and numerical library threads. [PreviewQueue](../frontend/grammar/preview_queue.js) can already use up to 12 browser workers. Coordinate worker limits across both workloads. Do not equate 20 logical processors with 20 available worker processes.
3. Measure decode, transfer, inference, projection, rectification and write times separately. Compare projected masks and crop coordinates with a reference path before accepting mixed precision or GPU warps. Use CUDA events or synchronised benchmark boundaries for asynchronous GPU timings.
4. Offer interactive and throughput modes. Give the preview priority during navigation. Reduce queue depth, CUDA batch size or CPU concurrency under resource pressure. On allocation failure retry a smaller batch with a bounded retry count, then pause with an actionable diagnostic. Account for browser and desktop GPU allocations beyond PyTorch.
5. Provisional interactive goal is at least 30 FPS on a representative scene where the idle preview supports it. Record p95 frame time and relative slowdown too. Select the fastest stable configuration satisfying responsiveness and correctness. Validate steady memory use on the full pilot before starting a city run.

**Exit check** All 64 inputs have a result or recorded failure, the GPU path is verified, multi-worker scaling is measured, browsing remains responsive and an interrupted job resumes correctly. Attach the benchmark and selected settings to the log. This prototype does not complete the entire M2 or M4 scope.

**Navigation** · [Goals](#goals) · [Baseline](#source-baseline) · [Action checklist](#milestones) · [Scorecard](#scorecard) · [Backlog](#modelling-backlog) · [Progress log](#progress-log) · [Development handbook](#development-handbook)

Use the checklist to track completion. Read handbook sections 2–8 for the matching milestone's reasoning and implementation steps. Sections 9–10 cover storage, tests, decision history and handoff templates.

## Goals

1. Catalogue the range of street-facing architecture visible across the Skopje map, from common houses and apartment blocks to one-off landmarks.
2. Identify what the current library can reproduce, what the automatic fitter can recover, and which observed features genuinely need new geometry or rules.
3. Add reusable parts, assemblies, facade grammars, complete Skopje building types and dedicated models. Preserve links to the observations that motivated each addition.
4. Learn local distributions of building types and modifications to guide plausible generation where photographic evidence is missing. Mark generated details as inferred.
5. Measure improvements on independent buildings, track runtime and geometry cost, and keep a reviewable register of unresolved cases.

**Scope limit** A street photograph can establish visible appearance. A single view rarely establishes exact depth, hidden walls or the full building volume. Keep unknowns explicit. Report coverage of usable observations separately from coverage of the entire map.

## Source baseline

| Inventory item | 2026-12-17 audit |
|---|---:|
| OSM buildings considered | 18,608 |
| Buildings sampled | 9,315 |
| Planned views | 12,865 |
| Manifest rows and matching JPEG files | 11,273 |
| Missing or unlisted JPEG files | 0 |
| Distinct targeted OSM IDs captured | 8,618 (46.3% of considered buildings) |
| IDs with 1 / 2 / 3 / 4 photographs | 6,393 / 1,865 / 290 / 70 |
| Distinct recorded panorama coordinates | 9,038 |
| Target IDs with at least two recorded camera positions | 2,037 |
| Headings within 5° of the planned facade midpoint bearing | 10,967 |

The [capture plan](../cache/capture_plans/skopje_region_20261216_233524_038476.json) uses a 50% building selection probability. The [planner](../backend/capture_planner.py) allocates extra views by footprint area, with a square-root multiplier capped at four. Height does not enter the weighting. Count independent buildings when estimating prevalence. Report any area-weighted estimates separately.

The [manifest](../captures/skopje_region_20261216_233524_038476/manifest.csv) records both planned and actual camera poses. Median displacement was about 16 m and the 95th percentile about 48 m. Use actual panorama fields for projection. Good aim does not establish visibility or identity. Nine random thumbnails showed examples of vegetation, fences, parked cars, cropped views and useful neighbouring buildings. Usable yield remains unmeasured.

### Existing project resources

- **Inventory correction, 2026-12-17.** The live `/api/grammar/library` endpoint originally listed 2,341 configurations. The compact API now returns 171 family entries, shared axes and a separate configuration count. These entries are candidate designs. Independent evidence is still required to establish architectural uniqueness. See the [library guide](../docs/grammar/README.md).
- [Photographic audit](../docs/grammar/photo-findings.md) provides candidate gaps from external imagery. Confirm them against local observations.
- [Manifest loader](../backend/manifest_loader.py), [visibility](../backend/facade_visibility.py), [evidence](../backend/grammar/evidence.py) and [layout guidance](../FACADE_LAYOUT.md) are starting points for extraction.
- [Fitter](../backend/grammar/fitter.py), [unexplained patches](../backend/grammar/unexplained.py) and [holdout](../backend/grammar/holdout.py) provide comparison tools. The [current runner](../backend/grammar/run.py) works on saved areas. Add an atlas adapter before batch processing.
- [Prior evaluation](../docs/grammar/PROGRESS.md) records limitations of comparing against a baseline fitted using held-back images. Give both versions the same evidence.

## Milestones

Check a task when its output is available. Record the date, evidence path, version and remaining issues in the progress log. All estimates are planning ranges for one developer and exclude unattended processing time.

| ID | Deliverable | Initial effort | State |
|---|---|---|---|
| M0 | Metadata and source audit | Included in pilot | Complete |
| M1 | Frozen inventory, evaluation split and pilot | 1–2 days | Pilot processed, split provisional |
| M2 | Associated facade crops and quality review | 3–5 days | 500 geometry results, 275 eligible walls, accuracy review pending |
| M3 | Architectural descriptions and similarity groups | 7–12 days | Pilot available, wider validation pending |
| M4 | Review interface | 5–8 days | Inspector, five-level editing, origin review and feedback operational |
| M5 | Library comparison and baseline report | 7–12 days | Pilot available, wider validation pending |
| M6 | First ten improvements and full survey | 3–8 weeks for initial expansion | Planned |
| M7 | Independent evaluation and release review | 1–2 weeks | Planned |

### M0 — Establish the source baseline

- [x] Match manifest filenames to JPEG inventory and target IDs to plan indices.
- [x] Check sampling implementation, camera displacement and bearing agreement.
- [x] Inspect a small visual sample and identify existing grammar and evaluation tools.

### M1 — Freeze the pilot and evaluation protocol

- [ ] Record manifest, plan and OSM snapshot identifiers, file hashes, code revision and random seed. Preserve the plan outside disposable caches.
- [ ] Reserve approximately 15% of geographic blocks for final evaluation. Check the resulting share of usable buildings after extraction. Group related buildings, repeated panoramas and near-duplicates. Quarantine cross-split observations, including incidental views of held-out buildings.
- [ ] Select 500 distinct development photographs using the quotas below. Draw the random group first, then fill mutually exclusive slots from remaining photographs. Prefer distinct buildings, document thresholds and substitutions, and spread selections geographically.
- [ ] Save selected indices, target IDs, sampling reasons, split and seed. Keep other views of pilot buildings available as supporting evidence. Record any previously reviewed examples.

| Pilot stratum | Photographs |
|---|---:|
| Random across development area | 200 |
| Large residential | 75 |
| Small residential | 75 |
| Tall buildings | 50 |
| Unusual footprints | 50 |
| Commercial, industrial or institutional candidates | 50 |
| **Total** | **500** |

**Exit check** Re-running selection produces the same 500 IDs and no known evaluation leakage. Use the random subset to estimate yield. The enriched sample is for discovery.

### M2 — Extract visible facades

- [ ] Project nearby OSM prisms from actual camera poses. Compare building masks, foreground occlusion and depth ordering. Include useful incidental facades.
- [ ] Assign each observation a stable ID, source image, camera, target or incidental role, candidate OSM ID, wall index, crop coordinates and association confidence.
- [ ] Store perspective and rectified crops, masks, scale estimates and calibration quality. Retain useful unassociated examples for appearance review only.
- [ ] Rate whole walls and individual regions using visible area, viewing angle, sharpness, truncation, occlusion, resolution and projection agreement.
- [ ] Manually check a stratified sample of at least 100 observations, including rejects. Record incorrect associations, missed facades, grade disagreements and representative failures.
- [ ] Measure seconds per image, peak GPU memory, disk space and restart behaviour. Estimate full-run cost from the pilot.

| Grade | Permitted use |
|---|---|
| A | Layout and dimensional fitting where scale is supported |
| B | Family classification and partial fitting |
| C | Individual details, finishes and modifications |
| D | Exclude from automatic analysis and retain rejection reason |

**Exit check** All 500 photos have a recorded outcome, including zero usable walls. Publish contact sheets, quality counts, association precision and a list of corrections needed before scaling.

### M3 — Discover architectural families

- [x] Run a resumable single-view experiment at element, assembly, rhythm, design and family levels. Inspect and edit the synthesis in 3D.
- [ ] Validate low-rise discovery, learned field attribution, foreground exclusions and family transfer on independently reviewed buildings.

- [ ] Describe massing, roof, storeys, bays, repetition, symmetry, staircase, ground floor, balcony depth cues, components, materials and resident modifications. Store confidence and evidence per attribute.
- [ ] Separate original building design from alterations such as enclosed loggias, replacement windows, partial insulation, extra floors and commercial conversions.
- [ ] Benchmark local visual embeddings against simple descriptors and structural attributes on reviewed pairs. Compare whole buildings, typical floors, entrances, roofs and details separately.
- [ ] Start with similarity weights of 35% layout, 25% massing, 20% visual features, 15% components and 5% finishes. Adjust using development examples.
- [ ] Compare hierarchical clustering and HDBSCAN. Review typical cases, borderline cases and outliers. Preserve singletons for the uniqueness backlog.
- [ ] Produce a family register with representative observation IDs, independent building counts, geographic distribution and unresolved distinctions.

**Exit check** Reviewers can find related architecture across different paint schemes and distinguish different structures with similar finishes. Document misgroupings and uncertain labels.

### M4 — Make the atlas reviewable

- [ ] Start with contact sheets and a searchable table. Add an explorer to the existing application once the observation fields stabilise.
- [ ] Provide survey, cluster, real-versus-render, gap backlog and geographic views.
- [ ] Link each observation to its source, other views, closest recipes and review history. Support corrections, merge/split decisions and exporting a modelling task.

**Exit check** Trace one discovered feature from a photograph to an OSM wall, its cluster, a comparison render and a saved review decision. Verify corrections persist after reprocessing.

### M5 — Measure current library coverage

- [ ] Freeze the library revision. Use the 171 entries from the [family catalogue](../backend/grammar/families.py) including the 17 learned presets. Four sizes × five angles × two states now gives 6,840 first-pass renders instead of 93,640. Benchmark a small representative set and lazily render variants only when retrieval needs them.
- [ ] Include neutral geometry, depth, normals and semantic masks where available. Retrieve 10–20 candidates per wall, adapt dimensions and compare only visible regions in the original camera.
- [ ] Compare the best automatic fit with a manually adjusted fit on a reviewed subset. Inspect repeated unexplained patches and group failures by cause.
- [ ] Record baseline metrics before authoring new designs. Maintain two queues, one ranked by independent buildings improved and one by architectural distinctiveness. Start with a 70/30 effort split.

| Observed mismatch | Action |
|---|---|
| Pose, OSM, occlusion or weak evidence | Repair input or defer judgement |
| Existing model works with manual adjustment | Improve retrieval, fitting or parameter ranges |
| Existing elements in an unfamiliar pattern | Add a composition rule or assembly |
| Missing physical component | Add a reusable element |
| Missing floor or bay organisation | Add a facade grammar |
| Missing volume, circulation or setback system | Add a building archetype |
| Individually distinctive landmark | Create a dedicated OSM-linked model |

**Exit check** Publish baseline results, reviewed gap examples and ten prioritised modelling tasks. Each task must explain why existing controls are insufficient.

### M6 — Expand and scale

- [ ] Implement the first ten improvements using the smallest reusable change that explains the evidence. Include rare architecture alongside common patterns.
- [ ] For each addition record reference IDs, dimensions, parameter limits, corner and roof behaviour, ground floor, finishes, modification options, level of detail, limitations and geometry tests.
- [ ] Render before and after examples on development buildings. Test narrow, wide, low, tall and corner cases where applicable. Check intersections and performance.
- [ ] Resolve pilot failures, confirm resource estimates and run the frozen pipeline over all 11,273 images in resumable batches. Keep evaluation results sealed until M7.
- [ ] Rebuild the development family register and both queues. Repeat modelling in batches. Record neighbourhood distributions with sample counts and uncertainty.

**Exit check** Every input has a processing outcome. Each accepted addition has a tested implementation, evidence links and before/after comparison. Unresolved observations remain searchable.

### M7 — Validate and release

- [ ] Freeze candidates before scoring the reserved blocks. Run baseline and candidate versions on identical inputs. For independent view prediction, withhold a distinct camera position from both fits and require overlapping visible wall area.
- [ ] Evaluate single-view cases separately using reviewed visible attributes. Report denominators, unknowns, rejected views and uncertainty by building or block.
- [ ] Record automatic selection, best achievable fit, geometry cost, triangle counts, generation time and rendering performance. Review regressions by family and district.
- [ ] Publish the release report, remaining gaps and next priorities. If evaluation examples guide future changes, reserve fresh independent examples for the next release.

**Exit check** Every reported change can be traced to a versioned comparison. Report missed targets and regressions explicitly.

## Scorecard

These are provisional long-term goals. Set acceptance thresholds after the pilot. Fill in the baseline at M5 and independent results at M7. Use one vote per eligible building for prevalence, and report wall-level results separately. Exclude unknown attributes from their metric and publish the excluded count.

| Metric | Baseline | Latest | Proposed goal |
|---|---|---|---:|
| Usable facades assigned a reviewed family | Pending | — | ≥95% |
| Broad massing representable | Pending | — | ≥95% |
| Main facade organisation representable | Pending | — | ≥90% |
| Major balcony and projection systems representable | Pending | — | ≥90% |
| Recognisable components representable | Pending | — | ≥85% |
| Ground-floor organisation representable | Pending | — | ≥85% |
| High-priority unique buildings individually reviewed and addressed | Pending | — | 100% |
| Unexplained share of visible wall area | Pending | — | <10% |

Define the visible-area metric before using it. Divide reviewed unexplained wall pixels by valid visible wall pixels after masking. Separate alignment errors from genuine missing architecture. Never count hidden or borrowed geometry as observed coverage.

## Tracking conventions

Proposed locations, to be created during implementation:

- `photogrammetry/` — this plan, versioned run summaries, decisions, family register and modelling backlog.
- `backend/facade_atlas/` — reproducible processing and review code.
- `cache/facade_atlas/` — SQLite index, crops, masks, embeddings, renders and comparisons. Export human review decisions to durable storage after each review session.
- `backend/grammar/data/surveyed/` — accepted designs and provenance, separate from synthetic variants.

Keep source imagery local by default and separate from distributable geometry. Review applicable permissions before sharing imagery, sending it to external services or using it for training.

### Modelling backlog

Use one row per gap. Count distinct buildings, keep the source observation IDs, and link the change and verification evidence before closing a row.

| Gap ID | Queue | Observation IDs / OSM IDs | Missing feature and closest recipe | Buildings affected | Owner / state | Change and verification |
|---|---|---|---|---:|---|---|
| — | — | — | Awaiting pilot comparisons | — | — | — |

### Progress log

Append a row after each run or design decision. Keep earlier results so changes can be traced.

| Date | Milestone | Outcome and evidence | Next action |
|---|---|---|---|
| 2026-12-17 | M0 | Audited manifest, plan and camera metadata. See source baseline above. No usable-yield or coverage estimate yet. | M1 — freeze inputs and select the pilot |
| 2026-12-17 | Documentation | Expanded the development handbook with source examples, integration constraints, modelling decisions and evaluation procedures. No processing milestone advanced. | M1 — start the reproducible inventory |
| 2026-12-17 | Architecture | Recorded RTX and multicore requirements, checked the launcher and preview workers, and verified a PyTorch CUDA calculation. The Atlas tab and concurrent workload benchmark remain proposed. | M1 — first build above |
| 2026-12-17 | M1/M2/M4 prototype | [Runs 2–7](PILOT_20261217.md) exercised CUDA, browser inspection, forced interruption, manual pause, cancel and recovery. 324 provisional crops, 176 review flags. | Audit split leakage and target assignments before any matching |
| 2026-12-17 | Library prerequisite | 200 treatments became 40 briefs and 2,025 combinations became 15 plans. All 2,324 procedural recipe specifications matched the original resolved catalogue. | Evaluate family retrieval and configuration refinement separately |
| 2026-12-17 | 2A | Runs 8–9 added scene depth, ownership, incidental walls, masks, inspection and reversible review decisions. | Inspect the changed assignments |
| 2026-12-17 | 2B and discovery trial | Run 11 reused 500 masks with no errors, accepted 11 pose adjustments and 124 automatic height changes, and returned 273 candidates and 227 review frames. An isolated shared edit on frames 187 and 689 reused 498 results. Reset reused all 500. Frame 187 wall label 30 compared 135 layouts and produced four draft levels. | Validate changes against frozen audit and confirm repeatability before promoting any draft |
| 2026-12-17 | 2B partial | Run 10 added automatic target roofline estimates and image/plan drag controls. An isolated database copy verified one edited view reused 499 results and removing the override reused all 500. No test interventions were applied to the live survey. | Audit roofline and camera errors before multi-view fitting |
| 2026-12-17 | M3/M4 · archived run 13 | Five-level rules, worker, API and Grammar studio. Tested interrupted discovery, resume, transfer, edit and review publication in isolation. Real survey results are recorded above. | Evaluate the low-rise fallback and independent transfer. |
| 2026-12-17 | M2/M4 · fresh start | Added foreground filtering, evidence badges and compact Atlas inspection. Verified two filtered frames on CUDA and two cache hits on repeat in an isolated database. Archived runs 1–13 under `work/facade_atlas_archive_20261217_runs_01-13` with checkpoints and two manual adjustments. Live database verified empty. | Operator starts the 64-frame baseline with the filter off. |
| 2026-12-17 | M2 · joint registration | Isolated 64-frame rerun, zero failures, 64 reused on repeat. Browser checked minimum, trial preview, undo, resizing, rotation and filters. | Review corrections before expanding scope. Cross-building refits are proposed only. |
| 2026-12-17 | M3/M4 · isolated pilot pass 14 | Evaluated stacked balconies and recessed runs in 275 eligible walls. Seven alternatives, six accepted by camera comparison. The only paired setbacks proposed were in development frame #5022. | Audit other buildings before treating setbacks as reusable measurements. |

Regression commands used with the project virtual environment

```powershell
.venv\Scripts\python.exe -m unittest tests.grammar.test_urban_fit tests.grammar.test_studio tests.grammar.test_expansion tests.test_architecture tests.test_facade_atlas tests.test_grammar_studio
.venv\Scripts\python.exe -m unittest tests.test_atlas_geometry tests.test_atlas_foreground tests.test_facade_atlas tests.test_grammar_studio tests.test_architecture
```

## Development handbook

This section preserves the reasoning behind the milestones. The inventory above reports measurements. The designs, thresholds, examples and estimates below are proposals unless a link identifies existing behaviour. When a proposal changes, append a decision record with evidence and update the active guidance. Keep the earlier reasoning accessible.

### 1. What the survey is for

Most streets will be recognised through ordinary details repeated across many buildings. A garage under a raised dwelling, an exposed slab above an unfinished floor or different generations of glazing in a single balcony stack can tell us more about a street than its average wall colour. At the same time, a single unmistakable corner building can identify a whole intersection. Frequency and local identity deserve separate review.

The atlas should answer four questions for any visible feature.

1. **What did we see?** Show the source region, other views, visibility, uncertainty and alternative interpretations.
2. **How common is it?** Count independent buildings and blocks. Show where examples occur and where we have too little evidence.
3. **Can we build it today?** Show the closest existing recipe, the best legal parameter changes and the first feature that cannot be reproduced.
4. **Did the change work?** Show a before/after pair, a second building where the rule transfers when available, a counterexample and the performance impact.

There are two downstream uses. Reconstruction should preserve observed exceptions, even where a neighbourhood prior disagrees. Generation for a building with little evidence should draw compatible combinations from similar nearby buildings. A prior may fill an unseen side. It must never erase a clearly observed blank wall.

#### Evidence flow

```text
Manifest + capture plan + frozen OSM scene
  -> camera and source inventory -> split assignment
  -> visible candidate walls -> association and quality review
  -> perspective crops + masked wall planes + region observations
  -> architectural attributes + visual neighbours + family register
  -> existing library candidates -> constrained fit -> manual best fit
       | supported       -> record ranges and observed frequency
       | uncertain       -> correct evidence or request another view
       | fitter failure  -> recognition, search or parameter task
       | geometry gap    -> assembly, grammar, volume or landmark task
  -> versioned library change -> development checks -> sealed evaluation
  -> accepted design + provenance + remaining gaps
```

A photograph, a camera position, a wall, a physical building and a recipe are different units. One image can contain four walls. One wall can occur in four images. Several OSM outlines may describe one complex. Keep all relationships and explicitly record any grouping used for statistics.

### 2. M1 field guide — reconstruct the sampling history

#### Why the first pilot is mixed

The 200 random photographs estimate how often the capture pipeline produces useful evidence. The 300 targeted photographs deliberately increase the chance of seeing difficult geometry. A pooled success percentage across all 500 answers a different question. For example, an overrepresentation of towers could make rooftop truncation look more common than it is. Report yield for each group and the random group separately.

The original 0.5 selection probability applies before capture success. There are 1,592 planned views without a manifest match by count and 697 sampled IDs with no successful target image. Establish the exact missing indices by joining the plan to the manifest. Do not assign a cause without logs. Compare missingness across neighbourhoods, size, building use and road accessibility. The other 9,990 considered IDs without a direct capture include unsampled buildings. Some may already appear incidentally.

#### First implementation sequence

1. Read the source files without changing them. Record relative paths, file sizes, checksums and decoder results. An existing JPEG can still be black, corrupt, a transition frame or an interface screenshot.
2. Join on capture-run ID and integer `idx`. Preserve zero-padded filenames. The manifest is not sorted by capture index. Assert unique keys, report duplicate images separately and check planned versus recorded `osm_building_id`.
3. Preserve `facade_mid`, `facade_index`, span number, span count, planned width, building height, requested distance and crop warning. Record the original plan seed exactly as a decimal string when passing it to JavaScript. It exceeds the safe integer range.
4. Recover the OSM scene and record coordinate origin, units, footprint ordering, height source and version. If the original snapshot is missing, label the replacement and measure footprint drift before trusting planned wall indices. Match endpoints and normal as well as index.
5. Extract panorama identity where available. Group repeated panorama crops, exact image hashes, near-duplicate frames and overlapping views of the same physical building. Coordinates alone can merge different years or split nearly identical viewpoints.
6. Assign blocks to development or evaluation with a fixed seed. Use stable road-bounded areas or documented grid cells when block geometry is unavailable. Stratify by geography and broad building size. Audit the resulting building counts. Keep an entire repeated estate together for a separate transfer test where feasible.
7. For frames straddling a split, exclude the conflicting observation or quarantine the frame when pixels remain shared. Recheck after incidental discovery. Keep evaluation pixels out of embedding calibration, contact sheets, local priors and recipe authoring. Record any previously seen examples and exclude them from blind claims.
8. Define the pilot strata using available tags and development-set quantiles. For example, use the lower and upper residential footprint quartiles, a high height percentile with verified height provenance, and low footprint-to-convex-hull area or many meaningful corners for unusual plans. Simplify tiny digitisation edges first. Keep unknown use separate. Log thresholds and every fallback.
9. Draw without replacement in the documented order. Save the random seed, sorting rule, selected rows, excluded IDs, duplicate groups and actual quota counts. Keep the random photo draw intact even if it repeats buildings. Prefer new buildings in the targeted groups.
10. Freeze a split report before fitting. If a leakage issue appears later, version the affected split and recompute affected comparisons. Do not silently substitute easier cases.

**First development handoff** should contain a source manifest summary, an unmatched-index table, a split table, the 500 selected rows, a map of coverage and a repeatability test. These are future outputs. A developer should be able to regenerate the same IDs without GPU inference.

### 3. M2 field guide — turn scenes into wall observations

#### Concrete source examples for development

These are visual prompts from the initial thumbnail inspection. Their filenames identify the intended target. Confirm actual building identity and wall assignment geometrically before using them as labelled examples.

| Source | What to inspect | Failure this should expose |
|---|---|---|
| [3705](../captures/skopje_region_20261216_233524_038476/3705_osm_244829341.jpg) | Repeated residential modules, slab lines, projecting sections, trees at the base | A strong upper-floor fit can hide a weak entrance estimate |
| [9523](../captures/skopje_region_20261216_233524_038476/9523_osm_992013032.jpg) | Left apartment frontage, shops, smaller central building, foreground vehicles | A single target label would merge unrelated architecture |
| [9377](../captures/skopje_region_20261216_233524_038476/9377_osm_589209075.jpg) | Narrow street, exterior stair, near walls on opposite sides | A frontal warp of the entire image distorts multiple planes |
| [7129](../captures/skopje_region_20261216_233524_038476/7129_osm_409278501.jpg) | Low-rise frontage, roof features, fence and gates | Boundary walls can be mistaken for building plinths |
| [6080](../captures/skopje_region_20261216_233524_038476/6080_osm_136175232.jpg) | Dense foliage and parked vehicles | Accurate aim can yield almost no usable wall |
| [11604](../captures/skopje_region_20261216_233524_038476/11604_osm_1005543940.jpg) | Vegetation, gate and partial side view | An obscured entrance should remain unknown |

#### Camera and geometry sequence

- Start from [manifest_loader.py](../backend/manifest_loader.py). It can resolve the final URL, check image pose, convert screenshot FOV to horizontal FOV and mark requested-pose fallbacks. Preserve raw values alongside effective intrinsics. Avoid applying FOV conversion twice. Flag fallback poses for review.
- Use the existing East X, Up Y, North Z convention. Check compass heading, pitch sign and image dimensions by projecting corners into the original image. Save an overlay before attempting any visibility correction.
- Build a spatial index over the frozen scene. Include occluding neighbours outside the sampled targets and beyond tile boundaries. Use a scene margin and keep one owner for each output wall to avoid duplicates.
- Cull back-facing and out-of-frame walls, clip polygons crossing the near plane, then calculate depth ownership. A semantic building mask cannot distinguish two buildings touching in the image. Compare the projected owner with rooflines, corners and visible gaps.
- Intersect ownership, valid image pixels and semantic evidence. Keep separate masks for foreground occlusion, other buildings, out-of-frame areas and uncertain borders. A window or recessed loggia can be missed by segmentation. Review these holes before calling them absent.
- Refine pose only against independent cues. If adjacent buildings all lean or shift together, revisit camera calibration. If one roof alone disagrees, check its height, footprint age or added storey. Never bend a building to compensate for a bad camera.
- Rectify each wall separately. Retain the transform and inverse so every extracted feature can be drawn back on the photograph. Test round trips on corners and interior points. Keep the perspective crop for projections, side returns, recesses and roof overhangs.
- Record native pixels per metre before resampling. Enlarging a small crop cannot recover railing detail. A protruding balcony need not align with the back wall under a planar transform. Split supported planes or preserve a depth hypothesis.

#### Integration constraints from current code

[Evidence collection](../backend/grammar/evidence.py) restores a saved session, reads fitted heights, calls the existing wall sampler and writes per-building arrays. Its current defaults include 12 wall pixels per metre, up to six views per wall and a visible sample fraction above 0.08 during collection. These are compatibility settings for the existing fitter. Retain higher-resolution crops for hardware and partial details even when a wall does not meet the fitting filter.

The existing `View(camera, rgb, weight)` uses zero weight for unseen pixels. Preserve that invariant. Its per-view normalisation can obscure absolute quality, so store the original quality measurements alongside the adapter output. Run a parity check on a saved area before processing the new collection. Do not require the city survey to become one huge saved studio session.

#### Review rubric

| Question | Record | Consequence |
|---|---|---|
| Is this the right wall? | Confirmed, probable, unassociated, rejected plus alternatives | Only verified assignments support building-specific claims |
| How much of the wall is in frame? | Projected area in frame divided by total projected area where defined | A cropped tower can still show a repeat module |
| How much of the framed wall is visible? | Valid owned pixels divided by in-frame projected wall pixels | Distinguishes vegetation from camera cropping |
| Can dimensions be trusted? | Incidence angle, scale source, local resolution, alignment uncertainty | Allow metric fitting only with sufficient support |
| Which regions are usable? | Roof, upper floors, core, corner, base, entrance, detail grades | An A-grade upper wall can coexist with a D-grade base |
| Is the wall actually blank? | Visible blank, occupied, hidden, indeterminate | Only visible blanks constrain placement |

For the first 100 manual checks, sample across grades, oblique versus frontal views, tall versus small buildings and target versus incidental detections. Review complete source frames as well as crops to catch missing buildings. Report counts for correct, incorrect and undecidable associations. Estimate precision from decidable predictions and report the undecidable share alongside it. Measure missed walls against a manually enumerated set of eligible walls in the same frames. Retain disagreement examples for regression tests.

The earlier 6,000–10,000 useful-observation estimate was a capacity scenario. Replace it with observed yields per image after the random pilot. Report unique buildings after merging repeated walls. Never infer that every image contributes one facade.

### 4. M3 field guide — describe architecture before grouping it

A whole-image similarity search may return the same tree canopy, sky or paint colour. A useful neighbour should help a modeller decide how the building was assembled. Preserve several independent descriptions and let the reviewer see why a match was proposed.

#### Attribute dictionary

| Layer | Fields to capture | Architectural question |
|---|---|---|
| A. Mass and silhouette | Storeys above grade, raised base, width/height, attached sides, wings, tower/slab, plan shape, pilotis, recesses, setbacks, attic, penthouse, roof ridge and parapet, exterior circulation, corner returns | Can the same volumetric generator produce the envelope? |
| B. Organisation | Bay centres and width distribution, floor heights, opening fraction, aligned rows and stacks, symmetry, repeating and alternating sequences, blank ends, core position, ground-floor role, terminal bays | Can the same rule lay out the openings and solid wall? |
| C. Relief | Projecting and recessed stacks, continuous slabs, balcony returns, loggias, vertical fins, frames, inset glazing, canopies, external stairs, approximate depth and its evidence | Which features need actual depth to read correctly from the street? |
| D. Components | Window subdivisions, proportions, shutters, balustrades, gates, entrances, shopfronts, garages, stair glazing, panels, cornices, columns, roof edges and cladding joints | Is the missing item a mesh, an assembly or a placement constraint? |
| E. Materials | Render, exposed concrete, brick or infill, stone plinth, ceramics, sheet metal, glass, insulation bands, staining and weathering | Does a finish change explain the difference without changing the construction? |
| F. Alterations | Individual balcony enclosures, PVC replacement windows, mixed joinery, AC units, dishes, awnings, insulation patches, storage, added floors, incomplete work, converted shops | Which edits vary by dwelling, stack, entire building or neighbouring complex? |

Use metric units for supported measurements and normalised positions for uncertain scale. Store a value, evidence region, method, confidence, reviewer and uncertainty for each claim. Unknown, hidden, explicitly absent and inapplicable have different meanings. Avoid assigning a construction date, material or structural system from visual resemblance alone.

#### Worked fingerprint

This fictional observation illustrates the intended level of detail. It is not a measured Skopje building or a schema already consumed by the application.

```json
{
  "observation_id": "example-wall-01",
  "family_candidate": "residential_slab",
  "storeys_visible": 7,
  "storeys_total": null,
  "bays": 12,
  "typical_floor": {
    "module": ["window", "loggia", "window"],
    "repeat": 4,
    "stack_alignment": "vertical"
  },
  "base": {"state": "occluded", "role": null},
  "roof": {"state": "cropped", "profile": null},
  "loggia": {
    "side_dividers": true,
    "continuous_slab_edges": true,
    "depth_m": null,
    "depth_evidence": "single_frontal_view"
  },
  "finish_candidates": ["painted_render", "concrete"],
  "alterations": {
    "enclosed_loggias": 7,
    "decidable_loggias": 20,
    "enclosure_fraction": 0.35
  }
}
```

Here the model can repeat a three-bay module four times. Seven visible levels give a lower bound. Seven enclosures among twenty decidable positions inform a modification rate. If the renderer needs a provisional depth, store its default separately as generated geometry. Confirm the recess from side returns or a second viewpoint before promoting a measured depth.

#### Starting family register

Use these as search prompts. Retire, split or merge them based on reviewed examples. A use, architectural period and renovation state may coexist on a building. Keep these axes separate in storage.

| Candidate family or context | Distinguishing evidence to seek |
|---|---|
| Traditional urban houses | Overhanging upper rooms, timber expression, relation to enclosed courts |
| Older masonry houses | Axial openings, surrounds, plaster ornament, tiled roof and plinth |
| Post-war detached houses | Compact volumes, raised living level, repeated window proportions |
| Incremental family houses | Exposed structural frame, brick infill, unfinished upper floors |
| Multi-generation houses | Separate landings and entrances, stacked terraces and exterior stairs |
| Socialist apartment slabs | Repeating residential modules, recessed bays, long continuous bands |
| Prefabricated housing candidates | Expressed panel grid, joints and repeat dimensions. Verify construction separately |
| Residential towers | Core position, vertical projections, alternating stacks and corner rhythm |
| Brutalist buildings | Deep structural relief, expressed concrete frames, sculptural crowns |
| Terraced apartment blocks | Successive volume setbacks, occupied terraces and stepped party walls |
| Perimeter blocks | Continuous frontage, courtyard access, corner transitions and blank joins |
| Later infill apartments | Constrained plots, projecting bays, mixed material bands and irregular top floors |
| Contemporary apartments | Framed terraces, glass guards, deep reveals, stepped penthouses |
| Renovated older blocks | Insulation and repainting over a recoverable original rhythm |
| Commercial conversions | Shopfront divisions cutting across older residential bay lines |
| Office buildings | Ribbon glazing, curtain-wall subdivisions, expressed service cores |
| Industrial buildings | Long spans, sawtooth or pitched roof runs, loading bays, clerestories |
| Institutional buildings | Classroom or ward repetition, entrance hierarchy, connected wings |
| Religious and monumental buildings | Distinctive roof profiles, ceremonial entrances and specialised volumes |
| Auxiliary and informal structures | Workshops, garage rows, annexes and irregular rooftop additions |

#### Similarity experiment and review loop

1. Build reviewed positive pairs with similar geometry but different paint, weather, glazing or vegetation. Add hard negatives with similar colours and different articulation. Include close and distant neighbourhoods. Keep these examples in development.
2. Benchmark simple edge and repetition descriptors, the local `mobileclip2_b.ts` model after checking its preprocessing, and optionally DINOv2 or an equivalent visual encoder. Record encoder version, input size, mask treatment and feature normalisation.
3. Compute separate representations for whole mass, rectified face, typical floor, entrance, roof and individual components. Keep unmasked context available to the reviewer. Measure whether masking helps retrieval.
4. Compare structural sequences under translation, compatible repetition counts and mirroring. Preserve handedness when stairs, entrances and corner returns make a reflection materially different.
5. Apply the M3 weights only to comparable, normalised distances. Renormalise over observed attributes and record the fraction of supporting evidence. If only colour survives, return insufficient evidence. Never reward a missing attribute as a match.
6. Measure how often a reviewer-approved family appears in the first 1, 5 and 10 neighbours. Compare errors for renovated blocks, partial facades and visually similar roofs. Keep the simplest method that meets the agreed review target.
7. Trial hierarchical clustering for nested families and HDBSCAN for dense groups and outliers. Check stability when seeds, available features or thresholds change. A density outlier is a review candidate, not proof of rare architecture.
8. For each group show a central real example, diverse members, boundary cases, the nearest other group and geographic spread. Look for large groups dominated by a single estate. Split groups whose construction rules differ. Merge groups distinguished only by weather or camera viewpoint.
9. Use a vision-language model selectively for ambiguous representatives and candidate descriptions if permitted. Require visible supporting regions, an unknown option and reviewer correction. Geometry determines metric dimensions. Human review decides whether to author a new architectural rule.
10. Keep family IDs stable across clustering runs. Log splits, merges, previous IDs, evidence and rationale. Review a random sample of propagated labels, including low-confidence cases, before using them to establish priors.

### 5. M4 field guide — make every decision inspectable

Start with contact sheets and CSV exports. A viewer becomes useful as soon as the team needs to correct assignments, compare versions and carry decisions forward. Integrate with the existing studio and Building Library to share camera controls, model generation and rendering.

```text
Survey | Families | Compare | Missing features | Map | Run history
Filters          Source image + projected walls        Selected wall
Area / family    Perspective crop | Rectified wall      Associations
Grade / use      Best render | Manual fit | Residual   Missing features
Review status    Similar real examples and outliers    Save decision
                 Other cameras | OSM footprint | Previous revision
```

| View | Developer workflow and reason |
|---|---|
| Survey | Filter by location, use, floors, visibility, role, family, rarity and review state. Review full frames beside crops so missed neighbouring walls remain visible. |
| Families | Navigate representative examples, unusual members and nearby families. Split, merge or flag a mixed group while retaining old labels. |
| Compare | Lock the camera, toggle source, neutral geometry, semantic overlays, mask, automatic fit and manual fit. Show parameter edits and the selected recipe revision. |
| Missing features | Order by independent buildings, affected visible area, district spread, confidence or uniqueness. Open evidence and negative examples before creating a modelling task. |
| Map | Distinguish unsampled, missing, obscured, unassociated, observed, representable and unresolved buildings. Display the denominator with each neighbourhood rate. |
| Run history | Compare changed classifications and renders against a fixed earlier run. Preserve reviewer corrections and show conflicts after recomputation. |

**Review actions** should include confirm, reassign wall, split crop, reject with reason, mark unknown, nominate landmark, link existing design, request fitter fix, propose geometry and accept or reopen a task. Save the original machine suggestion with the reviewer change. Allow a decision to be reversed without losing its history.

### 6. M5 field guide — diagnose the actual gap

#### Audit both the explorer and the fitter

The existing inventory describes 800 element categories with ten variants each, 34 roof profile bases, 25 additional roof assemblies, 146 modification rules and 160 neighbourhood combinations. These counts describe available design options. They say little about which combinations can be generated, recognised, placed or exported correctly. Reconcile the documented inventory with the pinned code revision.

Build a capability matrix for each recipe or part. Record its explorer ID, data source, allowed role, dimension constraints, supported edits, generator entry point, fitter availability, export path and level of detail. Test generating it from code. A choice visible in the explorer but unreachable by `preset_faces` or the fitting path is an integration issue. A decorative overlay that occupies the same space as a window may need a geometry correction.

#### Render and retrieve

1. Use a small representative set first. Verify identical geometry IDs and camera conventions between the library and atlas before rendering thousands of views.
2. Vary width, storeys and bay counts within each recipe's legal range. Include narrow and wide examples, frontal and opposing oblique views, and both clean and modified forms. Log invalid parameter combinations and deduplicate equivalent geometry.
3. Store the recipe revision, seed, camera intrinsics and extrinsics, dimensions, material settings and semantic IDs with each output. Neutral renders expose relief. Realistic finishes test whether appearance improves retrieval. Diagnostic depth, normals and masks require explicit renderer support.
4. Use footprint and height as soft constraints when measurements are uncertain. Shortlist structurally diverse candidates so multiple colour variants cannot consume every slot. Compare shortlist recall to a broader search on a small development subset.
5. Fit mass and floor count first, then bay pattern and core, then depth, openings and ground floor, finally materials and alterations. Bound pose changes consistently for all candidates. Show unmatched areas even if the global score is high.
6. Compare the raw photo reading, current delivered fit, best retrieved recipe, manually adjusted existing recipe and proposed change. Record if the reviewer had to edit code or create geometry. That disqualifies the result as an existing-parameter fit.
7. Compare projected edges, reviewed openings, bay rhythm, visible silhouette, depth cues and material regions separately. An aligned texture can conceal incorrect geometry. Check an oblique view and neutral geometry before accepting a relief improvement.

#### Trace the existing residual pipeline

[The fitter](../backend/grammar/fitter.py) supports preset proposals, a free wall reading, refinement, unexplained patches and borrowing for unseen faces. Inspect the proposal before patching or borrowing. A good final image may depend on a patch that conceals a library gap. Retain the delivered result too, since that is what the user sees.

[unexplained.py](../backend/grammar/unexplained.py) currently reads saved `--reading` fits, describes 12×12 patches using brightness pattern, colour, physical size and proximity to ground, then groups them by average linkage. It reports recurring groups across at least three buildings. Use that as a baseline for local details. A missing stair core or stepped volume can span many patches. Group residuals by bay, stack and whole silhouette as well. Keep one-off landmark features visible even when the frequency threshold excludes them.

Full pairwise hierarchical distances grow quadratically. Measure the number of patches before scaling. Partition by role and coarse geometry or retrieve neighbours first if memory becomes limiting. Keep source coordinates and original crops so a reviewer can see what a low-resolution patch represents.

#### Diagnosis examples

| Symptom | Discriminating check | First task |
|---|---|---|
| All stacks drift sideways with height | Inspect adjacent walls and vertical tracks | Pose or plane calibration |
| Fit has too few levels | Check ground line, roof crop and OSM height origin | Height or floor inference |
| Correct model absent from top candidates | Force the known recipe and compare | Retrieval or eligibility |
| Right recipe, wrong bay pitch | Manually adjust legal parameters | Parameter search |
| Component exists but cannot be placed on the intended parent | Inspect allowed slots and generated placements | Composition or integration |
| Frontal fit looks accurate but balcony vanishes at an angle | Inspect slab, side return and occlusion in a second view | Relief or geometry |
| Repeated errors follow parked cars or foliage | Inspect visibility ownership | Masking |
| Only one recognisable building needs the feature | Review landmark significance and evidence | Dedicated model or documented exception |

### 7. M6 field guide — model at the right level

| Design level | Reuse decision | Example |
|---|---|---|
| 1. Primitive or material | A basic profile, shape or surface treatment is missing | Slab edge, metal section, render finish |
| 2. Element | A single independently placeable component is missing | Window, shutter, guard panel |
| 3. Assembly | Several pieces must preserve their spatial relationship | Stair core, balcony stack, entrance portal |
| 4. Facade grammar | Repetition, interruptions, floor roles or corner behaviour define the appearance | Alternating loggias around a glazed core |
| 5. Building archetype | Multiple facades and volumes depend on one construction rule | Terraced block, external stair house |
| 6. Dedicated building | Distinctive identity depends on a specific composition and site | A unique public complex tied to verified OSM entities |

These are authoring decisions. Map them onto the existing [node hierarchy](../backend/grammar/node.py) rather than introducing six incompatible node types. Node dimensions use metres, local X points right, Y points up and positive depth projects out of the wall. Existing layout choices include rows, columns and layers with fixed, scaled or repeated children. Use the existing provenance values observed, inferred, borrowed and generated. Store detailed review states in atlas records.

[Library definitions](../backend/grammar/library.py) describe composition, weighted alternatives and relations such as requires and excludes. Verify parent compatibility and loading of any proposed surveyed subdirectory. A file on disk alone does not register a design. Test the generator, explorer, fitter and export path separately.

#### Four worked modelling decisions

**A. Balcony assembly shared across buildings.** Suppose a slab projects past the wall, two heavy end walls enclose it, and the front combines an opaque lower panel with a metal railing. Some dwellings have independently added glazing.

1. Find frontal and side examples. Trace the slab edge and returns. Check whether the opening is actually behind the main wall plane.
2. Try existing slabs, dividers and railings with legal parameters. Record the first relationship they cannot express.
3. Build the minimum reusable assembly. Expose projection, clear width, end wall thickness, panel height, guard spacing and glazing state. Share the slab across adjacent bays where evidence supports continuity.
4. Keep glazing as a dwelling-level alteration. Test open, enclosed and mixed stacks. Avoid duplicate side walls between adjoining units and prevent glass intersecting the railing.
5. Check on a second compatible recipe and on a recessed loggia where the projecting assembly should be rejected. Render obliquely to verify the distinction.

**B. Repeating apartment block.** Imagine eight levels, alternating recessed and projecting bays, a central glazed staircase, continuous beams, a recessed entrance and a projecting roof cap. First determine which rules survive a width change. Reserve the core and terminal bays, repeat compatible pairs on each side and define the odd-bay fallback. Treat the ground floor and cap as exceptions. Test mirrored and asymmetric plots. If a legal width cannot preserve the core, reject the arrangement or use a reviewed variant. Avoid stretching stair glazing across the whole centre.

**C. Multi-generation house.** A garage at grade, a raised dwelling, an exterior concrete stair to another entrance, wraparound balconies and unfinished brick under an asymmetric roof suggest a volume and circulation problem. Model level offsets, stair landings, door positions, corner returns and roof clearance together. Confirm the stair reaches the intended landing and the door opens onto support. Keep the unobserved rear and inferred construction sequence explicitly uncertain. A visible stair alone does not establish household occupancy.

**D. Landmark.** For a sculptural public building, verify the footprint group and silhouette from independent evidence. Identify reusable parts, then author the site-specific volume, crown and principal entrance. Bind the override to a versioned identity with a fallback if the footprint changes. Ensure it cannot be selected randomly for ordinary neighbouring buildings. Validate recognisability at street level and skyline distance. Document unseen elevations.

#### Backlog and acceptance

Prioritise the coverage queue by independent affected buildings, visible area, spread across blocks, confidence, expected improvement and implementation effort. Rank the uniqueness queue by recognisability, rarity, significance to the street or skyline, and evidence quality. Keep effort and uncertainty visible instead of hiding them in one score. The provisional 70/30 split concerns modelling time. One difficult landmark can consume several simple assembly tasks.

If fewer than ten genuine gaps emerge, document that finding and broaden the development sample before filling the queue with superficial variations. After each batch, rerun affected matches and inspect whether the next ten tasks are still needed.

Each accepted recipe needs a stable ID and name, surveyed or synthetic status, family and revision, source regions, OSM associations, known districts, supported floor count, widths and depths, module rules, corner and side behaviour, ground floor, roof compatibility, palette, alteration rules, seed policy, level of detail, limitations, test cases and before/after renders.

Test minimum, typical and maximum legal sizes, just-outside limits, odd and even repeat counts, short return walls, mirrored corners, sloped or raised bases where supported, neighbouring volumes and missing views. Check opening collisions, floating parts, duplicate faces, invalid dimensions, roof penetration, blocked entrances and repeatability. Measure triangles, draw calls, generation time and memory in the same scene. At distance retain silhouette and major recesses before small hardware.

#### Generating unseen buildings responsibly

Select plausible families using footprint, reliable height, attachment, street role and broad location. Estimate distributions from independent observed buildings with known sampling context. The enriched discovery sample and incidental crops cannot provide an unbiased city census. Compare local rates with wider-area rates and fall back to broader compatible groups when local support is weak.

Sample whole compatible configurations. A stair core, bay pitch and roof often constrain one another. Apply correlated alterations at estate, building, stack and dwelling scales. Use stable building seeds so neighbouring generation requests produce consistent results. Store the selected family, alternatives, prior version, supported evidence and inferred regions. A later real observation should override conflicting guesses without destroying reviewed work.

### 8. M7 field guide — design a fair comparison

#### Three evaluations with different meanings

| Evaluation | Allowed evidence | What it answers |
|---|---|---|
| Library capacity | Reviewer may inspect visible target regions and adjust existing documented controls | Can the current library express the architecture? |
| Automatic reconstruction | Frozen algorithm receives the same designated inputs for both versions | Can the fitter find and adapt a suitable design? |
| Independent view prediction | Withhold a distinct camera position and all derivatives from fitting both versions | Does the recovered geometry explain another view? |

A geographic holdout protects against tuning the library to evaluation buildings. A withheld camera tests a different property within a building. Both can coexist. Only 2,037 target IDs have multiple recorded camera coordinates. That is an upper bound for direct-target multi-position testing before checking visibility, wall overlap, duplicate imagery and baseline separation. Do not extrapolate multi-view results to all small houses.

#### Prior results worth remembering

The [earlier progress report](../docs/grammar/PROGRESS.md) recorded final scores of 0.172 for edges, 0.319 for openings and 0.479 for colour, compared with 0.187, 0.329 and 0.505 for v1. Only 19 photos from eight buildings changed. The previous baseline saw the held-back photos and some delivered terrace geometry was absent from evaluation. These values document a testing risk. They are not atlas baseline scores.

The [existing evaluator](../backend/grammar/holdout.py) uses a darkness heuristic for openings. Shadows, deep recesses and glass can all trigger it. Its `explained` function measures attribution across tree surfaces including hidden ones. Retain both diagnostics but use reviewed opening labels and visibility masks for claims about actual coverage.

#### Metric definitions to freeze before release

- **Intake yield** equals decoded usable frames divided by manifest rows. Also report frames with at least one A/B wall, observations per frame, unique observed buildings and reasons for rejection.
- **Association precision** equals verified correct assignments divided by decidable reviewed assignments. Report uncertain cases and missed eligible walls separately. Use stratified estimates when review sampling is unequal.
- **Family coverage** equals eligible walls with an accepted family divided by all eligible walls. Keep unclassified eligible cases in the denominator.
- **Representability** scores each visible criterion as supported, partial, missing or undecidable. Publish complete and partial shares separately. Require all defining features for complete support. Distinguish an unavailable feature from a hidden one.
- **Selection and search** report approved-family recall at K, top-choice correctness and cases rescued through manual settings. A large manual-versus-automatic gap directs effort to search and recognition.
- **Exposed-wall residual** uses the union of valid observed regions in a common wall plane. Count a pixel once across cameras. Divide reviewed unexplained valid area by valid visible area. Separate pose, mask and geometry errors. Use a separate perspective review for projecting surfaces that overlap in the wall plane.
- **Aggregation** report wall-level rates, the mean of per-building rates and an area-weighted result. Include district, family, quality and single-view breakdowns. Report sample sizes and a paired uncertainty interval by resampling buildings or blocks. Never resample individual pixels as independent buildings.
- **Performance** pin hardware, resolution, level of detail, scene and seed. Separate cold generation, cached regeneration and steady viewing. Compare median and slow-tail timings, peak memory, triangles and draw calls.

**Worked denominator example.** Two cameras see 60 m² and 50 m² of one wall, with 30 m² in common. The observed union is 80 m². If 8 m² remain genuinely unsupported, the residual is 10%. A hidden 20 m² and a borrowed rear face do not change this result. A 10% result misses a strict below-10% target.

Freeze thresholds and regression tolerances on development data. If a change improves the overall average while degrading a rare family, show the affected buildings before approval. Publish failed cases and inconclusive results. Repeatedly adjusting thresholds after viewing the final split invalidates its independent status.

### 9. Implementation map and durable records

The proposed module names are planning aids. First inspect existing functions and keep one authoritative path for projection, semantic masking and grammar generation.

| Proposed module under `backend/facade_atlas/` | Responsibility | Main output |
|---|---|---|
| `ingest.py` | Inventory, validation, hashes, source joins, splits | Reproducible image and camera records |
| `association.py` and `visibility.py` | Candidate OSM walls, ownership, occlusion | Ranked associations and overlays |
| `extraction.py` and `quality.py` | Warps, crops, regional evidence quality | Observation records and masks |
| `fingerprints.py` and `embeddings.py` | Structured features and local visual descriptors | Versioned feature sets |
| `clustering.py` | Neighbours, groups and outliers | Reviewable family proposals |
| `synthetic.py` and `matching.py` | Reference rendering, retrieval and fitting | Candidate rankings and adapted renders |
| `coverage.py` and `discoveries.py` | Residuals, repeated gaps, rare cases | Scorecard and prioritised tasks |
| `review.py` and `api.py` | Versioned corrections and explorer access | Durable decision history |
| `benchmark.py` | Split checks, paired evaluation, summaries | Reproducible release report |

#### Minimum relationships for the atlas database

| Record | Identity and links to retain |
|---|---|
| Run | Run ID, parent run, input hashes, code revision or source digest, config, model weights, seed, device, timing, outcome |
| Frame | Capture ID and index, source path, image hash, dimensions, panorama group, planned and effective pose, target ID, split |
| Building and wall | OSM snapshot and entity, physical grouping, endpoints, normal, local origin, dimensions and source |
| Observation | Stable observation ID, frame, wall candidates, role, mask and transform references, quality metrics, review state |
| Attribute | Observation, region, field, value, units, uncertainty, source, confidence and revision |
| Family membership | Family ID, observation, method, similarity evidence, reviewer corrections, parent group history |
| Fit | Observation set, library revision, recipe, parameters, seed, camera, masks, scores, render paths and diagnostic result |
| Gap | Stable task ID, feature, evidence links, negative examples, affected buildings, cause, priority and state |
| Change | Gap IDs, design revision, authoring level, before/after fits, tests, performance and acceptance decision |

Proposed durable exports under `photogrammetry/runs/<run-id>/` include `run.json`, `inventory.csv`, `splits.csv`, `pilot.csv`, `quality.csv`, `families.csv`, `gaps.csv` and `report.md` as applicable. Keep image-heavy derivatives under the cache. Persist review events and manual corrections separately from generated rows and verify a restore from the exports. Do not commit raw imagery, large binary caches or unnecessary panorama URLs with the documentation.

#### Restart and invalidation rules

- Hash inputs, relevant configuration and implementation versions per stage. Write results to temporary files, validate them, then publish completed records. Record retries and permanent failures explicitly.
- A pose or footprint correction invalidates affected projections, crops and downstream features. A mask update invalidates affected wall evidence. A new encoder invalidates embeddings and related matches. A new recipe should reuse prior camera work.
- Changing a recipe can affect buildings beyond its former winners. Refresh the retrieval index, re-evaluate affected shortlists and run a fixed regression sample. Preserve old winners and scores for comparison.
- Start with a small batch, then increase worker count while observing GPU and host memory. Use bounded queues and serialised database writes where necessary. Test forced interruption and restart on a copy of the pilot cache.
- Estimate storage from measured bytes per frame, per wall and per render. Estimate unattended runtime from measured throughput at the intended concurrency. Include retry rates and check available disk space before the full run.

#### Tests to add or extend

Begin with [capture planning](../tests/test_capture_plan.py), [facade evidence](../tests/test_facade_evidence.py), [pose](../tests/test_facade_pose.py), [layout](../tests/test_facade_layout.py) and [grammar tests](../tests/grammar/). Add small synthetic fixtures for known wall positions, two overlapping buildings, a blank visible wall, a fully hidden wall, repeated panorama crops, an out-of-frame roof, mirrored bays and a changed footprint. Check that unseen pixels contribute zero, cross-split duplicates fail validation, borrowed geometry earns no visibility credit and replaying the same run creates no duplicate observations.

### 10. Development sequence and decision history

The pilot should exercise a complete path before investing in the full explorer or city-wide rendering. Work through M1 and M2, then build a small M3–M5 comparison on a handful of contrasting cases. Review the first genuine gaps, prototype one reusable change, and verify that the before/after decision can be reproduced. Expand to the first ten tasks only after this path works. The milestone numbers describe deliverables and allow overlapping work.

**Planning horizon.** The original 8–16 week estimate assumes reuse, overlapping tasks and one developer with coding assistance. The milestone ranges total 43–89 working days if executed sequentially with five-day weeks and no additional overhead. Re-estimate after the pilot using actual review minutes, usable observations, implementation effort per gap and processing throughput. Exhaustive landmark modelling is open-ended.

The earlier scale scenarios were 40–80 families, 150–350 surveyed archetypes, 100–250 reusable facade grammars, 200–500 specialised assemblies and 50–200 or more dedicated buildings. They illustrate possible inventory size and the potential for many thousands of variations. They are not observed counts, quotas or a requirement to create redundant models. Replace them with discovery curves showing new supported families and unresolved features per batch of independent buildings.

#### Initial decisions and conditions for revisiting them

| ID | Working decision | Reason | Revisit when |
|---|---|---|---|
| D01 | Preserve perspective and rectified evidence | Relief and repetition need different views | Storage measurements justify regenerating one representation on demand |
| D02 | Separate original architecture and later modifications | Similar buildings can have very different glazing and finishes | A modification changes the envelope or circulation sufficiently to require a volume rule |
| D03 | Maintain coverage and uniqueness queues | Frequency alone suppresses landmarks | Common gaps stabilise or the distinctive backlog grows |
| D04 | Evaluate manual capability separately from automatic selection | Adding recipes cannot solve a retrieval failure | Both scores converge across families and quality grades |
| D05 | Reserve independent geography and camera groups | Neighbouring copies and shared panoramas inflate apparent generalisation | New captures or identified leakage require a new benchmark version |
| D06 | Keep review decisions independent of cache files | Reprocessing should preserve human work | A tested replacement storage and restore path exists |
| D07 | One vote per family. Score the default, then refine axes within the strongest three candidates. | Repeating a plan 135 times biases shortlists and neighbourhood sampling. | Measure recall against wider searches. A poor default or coupled axes can hide a good configuration. |

Use `representatives()` for the 154 procedural family representatives plus the separately stored 17 v1 presets. `recipes()` remains an exhaustive, lazily resolved compatibility view for legacy references and validation. Persist the family ID and exact configuration separately. For Beacon, the plan is the family, Oriel or Buttress determines bay rhythm, and Crest or Vault selects a section bundle. The legacy section bundle also affects the core, ground floor, roof and side patterns. Preserve these relationships when reproducing an old design. A configuration is never an additional observation in atlas statistics.

#### Copyable modelling task

```markdown
#### GAP-____ — short architectural description
- Status, owner, queue, priority and date
- Observation IDs, OSM groups, areas and independent building count
- Visible evidence, unknowns, alternate explanations and counterexample
- Closest current recipe, parameters tried, best render and precise failure
- Proposed authoring level, rationale and alternatives considered
- Supported dimensions, relationships, exceptions and fallback
- Expected improvement, acceptance test and performance allowance
- Code or data revision, before/after evidence and regression tests
- Review decision, remaining limitations and conditions for reopening
```

#### End-of-session handoff

For each development session, append a dated log entry. Include the run identifier, changed files, commands actually executed, outputs, denominators, unexpected failures, decisions and first unfinished action. Update the milestone state and check only verified tasks. If a new decision supersedes an earlier one, link both IDs and explain the evidence. Keep failed experiments that prevent future developers from repeating an unproductive approach.


## Pilot pass 14 — balconies and recesses

**17 December 2026 · M3 and M4 partial.** The 500-image pilot uses its own database at `work/learning-500/atlas.sqlite`. Pilot survey 1, learning passes 12–14 and search 4 are distinct from the main survey and its archived runs. No main survey edits or automatic publication. Development frame #5022 is in-sample.

### What changed and why

The previous camera metric gave a smooth façade a low error because a misplaced dark window incurs an error both where it appears and where the window should have been. It compared channels at each pixel before averaging the errors. A wall-wide colour average was never the objective. PSNR would preserve the positional sensitivity of pixel comparisons.

- Rectified screening now compares signed contrast, missing edges and extra edges in batches on CUDA. A CPU worker pool prepares layouts. This inexpensive score ranks candidates. Compare camera scores only with camera scores from the same revision, wall, camera and support mask.
- The 400-pixel-wide WebGL camera check renders colour and displacement from the local façade plane. It measures tolerant horizontal and vertical edge agreement, geometric edge agreement and local signed contrast correlation at 8 and 16 pixels. Both missing and unsupported structure count. A fine grating can still match too many edges.
- Lower camera error is better. With strong edge support, structural error contributes 78% and capped per-pixel RGB error contributes 22%. Structural error is `100 - 35 × edge F1 - 38 × relief F1 - 27 × local correlation`. The structural weight tapers to zero on weak evidence. Missing rendered coverage costs another 60 times the missing fraction. Higher edge and relief matches are better. The pixel heat map is a local approximation, not an additive decomposition of the final score.
- The detector estimates floor spacing, separates the lower frontage, pools repeated guard, fascia and window evidence across visible levels and verifies individual positions. It builds recessed apertures, slabs, guard assemblies and strips of masonry at different depths. The competing regular layout remains available. When both layouts exist the new one must improve masked camera error by more than 0.25 before selection.
- Within sufficiently supported repeated façades, the inset search looks for adjacent narrow runs with independently aligned edges and a shorter local floor repeat. It assumes equal physical storey height across the two planes. Approximate setback to the guard front equals `camera distance × (main pitch / local pitch − 1)`. The back wall is farther away by the deck projection. The opening spans both the projected front and back intervals so the return wall does not hide an observed stack. There is no frame ID, prescribed center location or number of levels in the detector.
- Per-station planes and vertical exceptions survive grammar synthesis. Full-family resizing drops local relief. Cross-building refits remain review candidates. The renderer models offsets of the fitted face, without rewriting the OSM polygon, solving the unseen wings or deriving the roof.

### Reproduce and inspect

1. Launch `start_library_rtx.bat`. Open **Facade Atlas → Saved surveys → 500-image pilot**, select survey 1 and #5022, then **Fit & propose**. The previously calculated search is for wall label 17, face 3 of OSM 284497927.
2. Select **Learned · cross-building refit**, **Photo** and **Balconies**. Green outlines are projections of the actual slab and guard fronts. Select **Model**, **Blend** or **Orbit** to inspect the returns. Click a narrow opening in a recessed bay. **Bay setback (m)** moves its wall and all linked openings. **Depth** controls an individual balcony projection. Edits autosave to the review copy. Use Undo to restore the prior value.
3. For an isolated repeat, use the same pilot and **Learn & refit**. The normal worker checkpoints each wall and hashes the detector, rule and camera code. Local tests used the FastAPI test client with `SKOPJE_ATLAS_PILOT=500`, POST `/atlas/learning/1?mode=start`, then POST `/atlas/search/1/5022/17?mode=wall`. The 109-layout comparison used the original compatible candidate list, rescored separately through the same viewer, beyond the saved short list.
4. Review [the interactive comparison](../work/learning-500/frame-5022/geometry-5022.html), [placement close-up](../work/learning-500/frame-5022/balconies-5022.png) and [109 scores](../work/learning-500/frame-5022/final-scores.json). The overlay slider and Space key compare a render to its source.

### Evidence and remaining work

- Pilot pass 13 stopped on mismatched CUDA tensor precision for seven alternatives. Fixed rectangle tensor precision to match the raster. Pass 14 completed on an RTX 4070 Laptop with zero failed walls. Of 500 images, 275 walls entered the learning queue. Of those, 84 had detailed discoveries and 191 had weak evidence. Seven had competing stacked layouts. Six passed, while #8072 retained its previous layout. Only #5022 produced paired setbacks. This is insufficient to establish generalization.
- Across 2,803 trials, 54 camera checks vetoed 15 proposals. Final outcomes were 16 improved by the metric, 22 review, 1 provisional, 46 retained and 190 unsupported. The held subset had 59 walls with two improved and 46 unsupported. These are algorithm decisions, not human accuracy labels.
- #5022 under the new metric, lower is better. Former flat winner 60.82, previous learned graph 58.95, previous refit 55.94, best built-in of 109 layouts 40.65, new learned graph 38.75, refit 38.21. The refit borrowed a window assembly from #8825. Direct architectural preview 38.20 is a separate editable reconstruction. The earlier 22.49 used a different formula.
- The discovery projects 20 broad balcony candidates and 19 narrow ones, including ten in the deep central recess. The estimated central back plane is 5.68 m behind the façade and the other inset is 2.05 m. Neither distance is measured. Shifting every balcony down 0.94 m worsened discovery error to 42.36. Removing balcony geometry in favor of recessed windows gave 40.17. Zeroing the two negative planes gave 38.69, effectively tied. Treat depth as unresolved. Do not select or promote a depth solely from this score.
- **Next audit** Label individual guard fronts, visible returns and ambiguous openings on independent low-rise and high-rise examples. Include flat façades, shadows, partially enclosed balconies, mixed storey heights and cropped roofs. Measure projected overlap, missed levels, false balcony counts and return alignment separately. Validate central and side recesses with independent geometry where available. #5022 still misses the left narrow pair and uppermost features, approximates the roof and shopfronts and leaves the poorly supported left edge blank. The inset search currently depends on a strong main floor repeat and a supported outer balcony layout.

Implementation spans `backend/facade_atlas/{architecture,relief,setbacks,rules,grammar_worker,fit_review,camera_check,learning_worker,cross,refit,refit_cpu}.py`, `backend/grammar/{discovery,structural_score}.py` and `frontend/grammar/{architecture,fit_scene,fit3d}.js`. Verification ran `.venv\Scripts\python.exe -m unittest tests.test_cross_learning tests.test_atlas_geometry tests.test_atlas_foreground tests.test_facade_atlas tests.test_grammar_studio tests.test_architecture` with 47 passing tests. The browser check used real pilot reads and intercepted writes. Setting 3.75 m moved ten linked openings, and Undo restored 5.68 m. Logs are in `work/learning-500/{stack-pass,stack-ui2,structure-tests,ablate,final109,geometry-report}.txt`.

## Pilot passes 15–17 — building massing and a continuous roof finish

**18 December 2026 · M3 and M4 remain partial.** Survey 1 in the isolated 500-image pilot. Pass 17 is the current comparison. No changes to the main survey, original captures, OSM or published library. #5022 is a development example. It cannot establish independent accuracy.

### Why pass 14 needed another geometry test

Shifting all balcony fronts was expensive under the old metric, yet flattening both inferred recesses barely changed it. A correct-looking outline and a row of dark openings can still be on the wrong side of a wall. The new comparison freezes the photo evidence before testing any model. Evaluate identical rays through the same camera. Do not select different photo pixels according to which features a candidate generated.

1. `backend/facade_atlas/massing.py` extends the rectified sample above the assumed OSM top. It measures the visible sky boundary independently of openings and computes a robust column profile of relative inverse depth. Remove linear perspective drift using inliers. Missing sky or invalid ownership provides no positive support. The local depth model runs on CUDA and uses cached predictions independently of the optional foreground exclusion switch. That switch stays off by default. Relative contrast can indicate which plane is farther away. Absolute metres still depend on camera and floor-height assumptions.
2. `architecture.py`, `relief.py` and `setbacks.py` retain the main storey repeat and test separate shorter image repeats in recessed bays. Require nearby corroborating tracks, ownership and local rail evidence before extending a partial stack. Handle a weak upper guard by checking for a similar transition in the adjacent stack. A repeated pair alone does not justify filling every floor. The front opening and its return must admit the ray to the inset. Project apertures back to the source before sampling profiles.
3. `roof_skin.py` separates the skyline, the shallow cladding edge and the lower hem around punched openings. Align columns to the skyline before looking for directional ribs, head and sill edges, and a similar surface below the opening. Pass 15 approximated stepped roof heights. Pass 16 found the four long panels on #5022 but interrupted the material at each balcony. The plain caps and locally sampled glare looked like separate finishes. Pass 17 clips only the deep skirt at terraces. It follows the shorter measured edge over open bays and folds the sheet into the setbacks. Store direct and inferred support separately. A short gap may be linked from nearby supported edges. Do not continue across a long unseen span. One connected run shares finish, seam spacing and outward run per metre of drop. A sufficiently large colour break or unsupported gap starts another run. Seam spacing and slope default to editable priors of 0.205 m and 0.17 m/m.
4. `rules.py` carries strips, roof sections, panel openings and shared finish references through synthesis, scaling and mirroring. `frontend/grammar/architecture.js` slices the OSM polygon at corners and wall changes. The surveyed front has stepped returns, physically recessed roof windows, jambs, sills, ribs, folded cheeks and soffits. The rest of the roof transitions toward an assumed common rear deck. This is a single-view estimate of the visible envelope. No evidence certifies the back, hidden roof planes or exact cladding product.
5. `frontend/grammar/fit_scene.js` compares rendered depth differences between paired rays, silhouette occupancy above and below the skyline, and brightness and edge errors across measured roof bands. With sufficient evidence, weights are 32% relative depth, 18% skyline and 8% roof band. The remainder is the existing per-pixel appearance and structure term. Missing evidence returns its weight to appearance. Add 60 times the missing sample fraction. **Lower camera error is better.** This is a selection loss, with no interpretation as percent accuracy, PSNR or measured geometric error. Compare within each camera using the same metric revision.
6. `camera_check.py` uses the actual viewer renderer and tests alternatives including shallow, flush, level, unskinned and plain variants where applicable. A challenger needs over 0.2 improvement to replace the proposal. Gaps under 0.4 between the two best tested alternatives are marked ambiguous. These bounded trials cover a subset of possible combinations. `grammar_worker.py`, `learning_worker.py`, `search.py`, `fit_review.py` and `learning_api.py` preserve the distinction between the discovery, a separately fitted architectural preview and a proposed cross-building transfer. The discovery remains selectable if the camera vetoes transfer.
7. GPU image sampling and batched comparisons, multicore track analysis, a reused WebGL renderer and SQLite checkpoints limit repeat work. A scene, wall label, evidence revision and device identify each cached observation. Discovery and refit versions also depend on code and renderer sources. Repeating an unchanged pass reuses completed work. Updating the metric requires rescoring. In a long batch, monitor phase, current frame, counts and failures, pause at checkpoints and resume against the same source revision.

### What the pilot actually established

- NVIDIA RTX 4070 Laptop GPU, learning pass 17 completed with zero failed walls. Of 500 images, 275 walls were eligible. 84 yielded detailed discoveries and 191 had weak evidence. Of the 84, 64 retained fitted roof sections, eight had estimated massing planes, four had short roof covering and only #5022 had punched cladding. Do not promote this roof pattern as a citywide default.
- In the same camera metric on all 84 matched discoveries, 65 improved over pass 14 by more than 0.2, 19 tied, none worsened. Median reduction 2.31. Ten of 13 detailed discoveries from the transfer holdout improved. This test reuses the scoring objective used in selection. It cannot measure true reconstruction accuracy. The holdout separates prototype donors and targets, without protecting against all development bias.
- In a separate comparison against the new discoveries, cross-building refitting tried 2,619 alternatives, ran 43 camera checks and vetoed 11. Final counts were 13 improved, 19 for review, 52 retained and 191 unsupported. Of 59 held-out walls, two improved, five require review, six retained their discovery and 46 were unsupported.
- #5022, discovery 1460, wall label 17. Pass 14 rescored at 37.74 and pass 17 at 26.40. The transfer scored 26.61 and was rejected. The independently fitted architectural preview scores about 25.24. Early numbers in the previous log use a different metric. The discovery has 59 balcony candidates, including the upper left pair, with 11 in the central recess. Three setback estimates are 1.60, 4.09 and 1.48 m. One finish connects 32 covered wall strips and four long panels with eight estimated openings. These 32 strips subdivide the mesh and share underlying evidence.
- Controlled changes to the pass 17 discovery, **lower error is better**. Removing only the short covering raises error to 27.02. Removing only the long panels gives 26.83. Removing all roof variation gives 35.01. Flattening the wall planes gives 38.54. Reversing the recesses gives 43.44. Shifting balconies down 0.94 m gives 27.85. Reducing the shared slope to zero gives 26.43, effectively tied. Retain uncertainty on slope. The left transition is too gradual and the edge overhangs are incomplete.
- Other checks expose remaining failures. On #8037 adding a spurious 2.5 m recess raises error from 36.46 to 52.68, yet the entrance glazing is still missed. #786 lacks a far-left balcony stack. #5855 still has broad blank surfaces, a poorly resolved roof silhouette and weak support for the short covering. On #3352 lowering all balconies improves the error from 20.95 to 20.29. The corresponding change on #8825 is a near tie. A lower score cannot certify correct rail placement.

### Reproduce and inspect

Launch `start_library_rtx.bat`, open **Facade Atlas → Saved surveys → 500-image pilot**, select #5022 and Fit & propose. Choose **Learned · single-view discovery** for the rendered example. In Edit parts, select a roof section to adjust edge drop, shared run/drop, seam spacing and finish. Select a window panel to edit its local drop and opening count. Select a recessed opening to adjust its linked setback. The browser check used real pilot reads and intercepted writes. Moving the centre to 3.75 m moved 11 linked openings. Undo restored the prior position, shared pitch and seam spacing.

The pilot driver used the local FastAPI test client with `SKOPJE_ATLAS_PILOT=500`, POST `/atlas/learning/1?mode=start`, then individual wall searches for #5022, #786, #5855 and #8037. Search runs 15–18 completed. Verification ran `.venv\Scripts\python.exe -m unittest tests.test_cross_learning tests.test_atlas_geometry tests.test_atlas_foreground tests.test_facade_atlas tests.test_grammar_studio tests.test_architecture tests.test_atlas_massing` with 55 passing tests. Logs in `work/learning-500/` include `crownpilot.txt`, `score-crown.txt`, `score-all-crown.txt`, `ui-crown.txt` and `massing-tests.txt`.

[Roof comparison](../work/learning-500/massing/roof-5022.png) · [Balcony overlay](../work/learning-500/massing/placement-5022.png) · [Other buildings](../work/learning-500/massing/other-buildings.png) · [Nine interactive comparisons](../work/learning-500/massing/compare.html) · [84 paired scores](../work/learning-500/massing/discovery-scores.json) · [Local report script](../work/learning-500/massing/report.py). The report script needs the pilot database, original photos, pass 17 renderer and archived pass 16 screenshot. Run from the repository root with the repository on PYTHONPATH.

**First unfinished action** Annotate the upper and lower cladding boundaries, turns, rail boxes and unknown spans on independent examples, including flat parapets and cropped rooflines. Score projected alignment by feature, test false roof material assignments on #5005, #5855 and #6301, then investigate alternate side-return lengths, upper terrace overhangs and per-stack phase. Confirm metric depth and slope with independent observations where available before promoting reusable geometry.

## 18 December 2026 · M3 and M4 · Local facade geometry and roof returns (partial)

### Reason for the change

The nine street photos exposed systematic errors. A projected window mask can include a balcony, an enclosed terrace can interrupt an otherwise regular run and a single plane can include a neighbouring wing. A continuous metal finish can have several eave heights. Inspect the rectified pixels, ownership, part labels, camera render and oblique geometry together. A single aggregate error can hide a roof that is too short or balconies on the wrong floors.

### Implementation and failure checks

- Reuse the locally cached Xpitfire/segformer-finetuned-segments-cmp-facade safetensors model for optional CUDA part labels. Store the compressed map with the wall evidence. The wall mask gates these labels. A missing checkpoint leaves the prior detector available. Cache identity includes the model paths, evidence implementation, discovery code and renderer at their respective stages. No automatic download, new external service or change to the foreground filter default.
- In articulation.py, measure vertical seams, opening tracks, local floor edges and groups of guards. Test wider divided windows, paired apertures, exterior terraces, inset loggias, fins, material courses, ground glazing, projecting floors, panel joints and roof details. Contrast across an upright and a different opening density can quarantine a suspected adjacent wing. This remains a hypothesis, especially where OSM spans several volumes. Use local colour samples outside opening masks for the opaque wall sections.
- Recover a separate repeat period on a wing when strong jambs, repeated transverse edges and a setback or contrasting return support it. Save its pitch relative to the design pitch. The first implementation detected separate floors and then overwrote them when rounding to global floor numbers. A synthetic test checks that both stacks survive rule inference and reconstruction, with a masked floor and ordinary windows as controls. Individual slab edges alone do not prove a railing exists.
- Follow the sky silhouette beyond each terminal terrace. Construct ribbed sheets around exterior corners and across interior steps, sharing finish and spacing with the upper covering. Bound the return of a masked extension by transverse footprint depth. The side length, exact slope, hidden rear and inferred floors remain estimates. Copy roof values independently on each material subdivision. Shared mutable roof records previously applied one height change several times. Fold over a narrow terminal pier so it cannot hide part of a return.
- Fit and render the original and enriched discoveries independently. Revert to the original if the additional detail raises camera error by more than 0.4. Keep a separate direct architectural preview for review. A near tie is allowed to keep geometry. These scores are internal selection measurements. The same image supplies the evidence and evaluates the proposal. Independent feature annotations are still needed before treating a discovery as reusable.
- The existing background processes, CUDA work, multicore candidate evaluation, WebGL camera checks and per-wall transactions remain in use. The progress log identifies local fitting and the camera comparison. The pilot lives in work/learning-500. No publication to the production library.

### Review workflow

Launch `start_library_rtx.bat`, open **Facade Atlas → Saved surveys → 500-image pilot**, select a frame and choose Fit & propose. **Learned · single-view discovery** shows the retained discovery. **Preview · architectural details** (or **My model · architectural details** after editing) shows a separate editable proposal. In Edit parts use Side return for drop, flare and length, Estimated detail for placement, size, depth, finish or removal, and Wall materials for a strip's projection and finish. The browser checks used real pilot reads with writes intercepted. They exercised linked setback edits, finish, return length, detail depth, projection and undo.

[Interactive comparison of nine walls](../work/learning-500/revision/compare.html) · [#5022 roof and obliques](../work/learning-500/revision/roof-5022.png) · [#786, #3352, #4875](../work/learning-500/revision/group-786.png) · [#5855, #7421, #8037](../work/learning-500/revision/group-5855.png) · [#8646, #8825](../work/learning-500/revision/group-8646.png) · [Paired checks](../work/learning-500/revision/detail-checks.json).

### Pilot verification

- The isolated 500-frame pilot ran via `SKOPJE_ATLAS_PILOT=500` and the FastAPI test client at POST `/atlas/learning/1?mode=start`. Passes 18–21 tested successive changes. Individual searches 19–27 completed for all nine. Pass 21 finished all 275 selected walls with zero failures. 84 supported a discovery and 191 remained weak. 76 produced paired detailed checks. 66 reduced error by more than 0.4 points, four were within 0.4 and six were rejected. Outside these nine, 61 of 67 improved, two were close and four were rejected. Ten paired holdout checks improved. This does not measure citywide coverage or physical accuracy.
- Separately, the cross-building pass tried 1,403 alternatives and ran 45 camera comparisons with 26 vetoes. Seven transfer improvements, 12 for review, 65 retained discoveries and 191 unsupported. Of 59 held-out walls only one improved by transfer, three warrant review, nine retained and 46 were unsupported. One merge and eight retests produced no additional wins. The renderer reported an NVIDIA GeForce RTX 4070 Laptop GPU.
- 62 tests passed with `.venv\Scripts\python.exe -m unittest tests.test_cross_learning tests.test_atlas_geometry tests.test_atlas_foreground tests.test_facade_atlas tests.test_grammar_studio tests.test_architecture tests.test_atlas_massing tests.test_atlas_articulation`. See work/learning-500/shape21.txt, articulation-tests.txt, report21.txt and the browser tests. To regenerate from the repository root, set `$env:PYTHONPATH="."`, run `.venv\Scripts\python.exe work/learning-500/revision/checks.py` and `.venv\Scripts\python.exe work/learning-500/revision/report.py`. The latter requires the matching current discoveries, original captures, pass 17 baseline, saved evidence and prior panel renders. It checks all nine HTML selections after rendering.

### Visual audit

Camera error ↓ lower is better. Compare within a row. Scores in the review use pass 17 and the currently displayed model under the same camera. The two preview comparisons below are separate from discovery acceptance.

| Frame | Camera error | What the render shows and what remains open |
|---|---|---|
| #5022 | 26.34 → 25.95 | Ribbed returns on both outer ends, down past the top terraces and into the setbacks. 59 balcony candidates. Estimated outer drop 3.92 m and assumed side run 3.33 m. The centre setback is approximately 4.09 m. The hem and left transition still differ from the photo. The score is a near tie. |
| #786 | 26.94 → 27.02 | Six balcony stacks and 46 balcony openings. The ground level, far ends and roof profile need work. Slightly worse error. |
| #3352 | 20.95 → 16.68 | Paired windows, two roof hoods and repeated balcony candidates on the selected left tower. Some of the 28 candidates are extrapolated below occlusion. |
| #4875 | 21.93 → 16.72 | White fins, middle recess and horizontal courses. Their profiles and continuity remain approximate. Reversing the recess improves the metric to 15.65, so the orientation needs independent checking. |
| #5855 | 35.27 → 28.52 | Two independently phased central stacks and contrasting brick, concrete and pale strips. 21 balcony candidates in total. The right wing is incomplete, some glazed windows are still read as balconies and the footprint needs separation. |
| #7421 | 34.97 → 35.92 preview | Discovery at 35.96 rejected. The preview includes a mansard, four dormers, awning, stair glazing and tapered entrance cover. Terrace dormers are still interpreted as windows. Adjacent windows merge. |
| #8037 | 36.46 → 22.93 | Panel grid, upper windows, lower glazing, entrance openings, projecting canopy. The material and door details are approximate. |
| #8646 | 29.70 → 21.94 | Painted vertical fields, central loggias, outer terraces and a framed glazed roof. The rear penthouse extent and terrace depths remain uncertain. |
| #8825 | 37.30 → 35.05 preview | Discovery at 39.44 rejected. The direct preview has multiple unequal projecting stacks, upper overhang, shopfronts and brown piers. The upper enclosures, end widths, neighbouring wall and colour boundaries need review. |

**First unfinished action** Compare labelled opening boxes, terrace edges, dormer classes, return silhouettes and equivalent flat controls on additional buildings. Test whether depth reversal or flattening can win by improving unrelated pixels. On #5022 flattening raises error to 37.88, removing the variable roof to 34.12 and reversing the recesses to 43.02. On #786, #7421, #8646 and #8825 flattening improves the metric. Investigate the alignment of the depth evidence and local projection before promoting any of these as reliable 3D exemplars. Separate adjacent volumes and classify enclosed terraces, roof terraces and windows before large-scale training.

## 18 December 2026 · M3 and M4 · Geometry scoring and camera trials, pass 22

### Why and how

The old scorer compared median rendered depths across a wall column, including railings, openings and glass, with relative depth from one photo. This confounded the support plane with objects in front of it. It sampled five distances from the skyline and had no explicit term for balcony placement. Its scores cannot be compared numerically with this revision.

The shared WebGL pass now encodes visible local depth and surface class for walls, glazing, slabs and guards. Both the offline camera check and Fit & propose use `frontend/grammar/geometry_score.js` through `fit_scene.js`. The fitted parts carry the class of visible geometry. The same source photo, ownership mask, camera and evidence are used for each trial.

- Use the wall surface when it is visible. Compare the signed ordering of depths at several separations, tolerate noise and reduce the depth weight on weak evidence. Projection and recession are opposite signs. The score still penalizes large unsupported jumps on nominally flat walls.
- Compare visible openings with the image segmentation in both directions. Compare projected guards and slab edges with coherent horizontal and slanted image edges. Scale the contribution from sparse balcony labels with their coverage. A first replay gave too much influence to a handful of labelled pixels. A neutral term with no rail evidence is not a measurement.
- Compare distinct projected pixels on both sides of the measured roof contour, integrate overreach and missing silhouette, and check changes between nearby columns. Skip cropped tops. Sample the covering break inside owned pixels. Appearance still contributes contrast, local correlation and colour. Component errors are displayed separately. **Lower camera and component errors are better.** They are not percentages of architectural correctness.
- After testing roof and setback alternatives, move eligible repeated balcony stacks up and down by 8% or 16% of the pitch, capped at 0.64 m. Reject shifts leaving the envelope, clipping roofs, overlapping stationary openings or losing a floor. Require more than 0.35 points of improvement. The same rules support graph offsets and direct editable parts. No frame or building identifiers in the scorer or selection logic. The worker reports the comparison and commits each completed wall. The new scoring module participates in cache versioning.

### Reproducible tests and pilot

The isolated survey has 500 frames. Pass 22 completed 275 eligible walls without errors. Of these, 84 had a supported discovery and 191 remained weak. 76 supported a paired test of the simple and enriched layouts inside the new run. 70 enriched layouts reduced error by more than 0.4, three were close and three were rejected. 25 retained discoveries selected a balcony shift. The separate cross-building stage tried 1,260 alternatives, ran 41 camera checks and vetoed 24. Six cross-building improvements, 11 for review, 67 retained and 191 unsupported. Of 59 held-out walls, none improved from transfer, two warrant review, 11 retained and 46 were unsupported. No production publication.

For an equal comparison, rescore the saved pass 21 discoveries under the new metric, then compare to pass 22. Of 84 paired models, 29 improved by more than 0.20, 55 were within 0.20 and none regressed by more than 0.20. Outside the nine examples, 23 of 75 improved and 52 were close. Of 13 supported transfer holdouts, three improved by this comparison. The transfer split does not provide an independent validation of scoring. These models are evaluated on the same images used to fit them.

**Sensitivity checks.** Each cell gives the number of cases in which the change raised camera error by more than 0.20, divided by applicable walls. The first two columns use identical pass 21 models. The last column also changes the fits. The original model is not ground truth.

| Controlled change | Old score | New score | New score after refit |
|---|---:|---:|---:|
| Lower balconies by 0.94 m | 27/46 | 27/46 | 36/46 |
| Raise balconies by 0.94 m | 29/46 | 27/46 | 33/46 |
| Replace balconies with windows | 22/46 | 45/46 | 45/46 |
| Flatten wall strips and opening planes | 37/59 | 43/59 | 45/62 |
| Reverse recesses beyond 0.45 m to 40% projection | 7/10 | 6/10 | 7/10 |
| Remove stepped strip roofs and skins | 59/63 | 57/63 | 56/62 |
| Raise strip roof by 1.35 m | 63/63 | 63/63 | 62/62 |

The same-model replay improves sensitivity to removing balconies and flattening walls. It does not consistently improve the ranking of vertical shifts, recess reversal or removing the roof profile. After refitting, ten flattened controls and three reversed controls scored better by more than 0.20. Many flattened controls remove small piers and trim, not deep setbacks. All three winning reversals concern unverified tower insets. One has no supported relative-depth samples. Do not select a projection automatically from this result. The roof control preserves separate fixtures. #7421 and #8825 retained enriched layouts this time. Their earlier review images were direct architectural previews, separate from the retained pass 21 discoveries shown here.

- [Interactive camera comparisons](../work/learning-500/geometry-score/compare.html) · [#5022](../work/learning-500/geometry-score/roof-5022.png) · [#786 / #3352 / #4875](../work/learning-500/geometry-score/group-786.png) · [#5855 / #7421 / #8037](../work/learning-500/geometry-score/group-5855.png) · [#8646 / #8825](../work/learning-500/geometry-score/group-8646.png)
- [Camera controls](../work/learning-500/geometry-score/audit.json) · [Discovery decisions](../work/learning-500/geometry-score/detail-checks.json) · [Pilot log](../work/learning-500/geometry-score/pilot.txt). Arrays in audit.json list total, improved, worse, near tie, median difference. For perturbations, positive differences mean the reference scored better. The three arrays per perturbation follow the table columns above.
- Run from the repository root with `$env:PYTHONPATH="."` and the repository Python interpreter. Scripts under `work/learning-500/geometry-score/` include `probe.py after 21`, `probe.py refitted 22`, `report.py`, `checks.py` and `audit.py`. The before-probe file was frozen before editing the renderer. The report needs the saved discoveries, current version, local captures and archived render images. The pilot used SKOPJE_ATLAS_PILOT=500 and the local learning endpoint. The GPU reported an RTX 4070 Laptop GPU. The prior 62 tests plus six in tests.test_atlas_camera_score passed. Analytic projection controls check positive and negative depth, a flat wall, shifted and missing balconies, ordinary windows, missing part labels, roof shape and cropping. The interactive report checked all nine frame selections and available shape variants. Viewer reads used the pilot database and intercepted writes to test edits and undo.

**First unfinished action** Independently annotate projected slab edges, roof steps, supported depth signs and ambiguous strips on unseen walls and flat controls. Include hard cases where no depth samples survive. Compare signed ordering and placement error against those labels before expanding training. Investigate small offsets on #786 and #8646, the two wings on #5855, roof terraces on #7421 and upper enclosures on #8825. A better score cannot recover geometry missing from the proposal set.

## Pass 24 and partial facades

**18 December 2026 · M3–M4 · Hold expansion.** Use [start_library_rtx.bat](../start_library_rtx.bat) for both the Library and Facade Atlas. One fitter, one RTX window and one local server. **Saved surveys** selects the storage location. **Frames** only sets the size of a new survey. The main 64-frame run and the 500-image pilot both have survey ID 1, so changing surveys reloads the same window and scopes requests, worker logs and saved decisions to the selected database. Save edits before switching. Existing pilot data stays in work/learning-500. No duplicate data import is required.

### Inspect the latest fit

1. Select **Facade Atlas → Saved surveys → 500-image pilot → Learn & refit → Wall review**. Choose **All walls**, then **#8825**. Check for **Pass 24** above the review. Opening saved work requires no new learning pass.
2. **Retained** means the discovery won against the attempted transfer. For #8825 the proposed cross-building revision raised the projected camera error from 34.21 to 34.30 (lower is better). The original discovery therefore remains the displayed fit. The camera score and the rectified image score use different scales.
3. For individual edits, open **Inspect in Atlas → Fit & propose**. Select the learned single-view result. Switch between **Without fill**, **Completed** and **Inferred in amber**. Inspect the inferred part count to cycle through estimates, the reason and visible coverage. Existing saved edits take precedence. Check the original photograph before accepting an edit. A projected match can support alignment without recovering metric depth.
4. [Review all nine](../work/learning-500/completion/review.html) or [open the comparison sheet](../work/learning-500/completion/review.png). Each row uses one camera and the same pass 24 discovery. The columns isolate completion. They do not compare two training passes. The models represent selected walls and can omit attached wings. [#8825](../work/learning-500/completion/wall-8825.png) adds three repeated openings, two display units and one terrace as hypotheses. Only 18 of 24 slabs could be checked, and none of four proposed depth changes matched. Asymmetric projecting terraces, upper enclosures and the ground-floor structure are unresolved.

### Evidence and completion

- Extract long upright edges, ownership boundaries, horizontal image evidence and relative depth changes before scoring candidates. Exclude boundary pixels where a foreground contour could otherwise support a false slab. Compare each predicted wall transition against the location and direction of a depth change. Compare projected slab edges and guard positions separately. Little usable evidence means unknown. The input masks and monocular depth remain fallible.
- Fit a local stack height offset only when at least three supported repetitions agree, reject collisions and roof crossings, and retain an adjustment only after the masked camera check. Record the initial per-slab match (higher is better), support and depth evidence. A checkable slab is not automatically a correct slab.
- Fill missing spans only after fitting. Estimate visibility on the projected surface, continue supported vertical rhythms, bridge missing bands and test repeated groups or mirror correspondences across a hidden bay. Ground-floor uses are provisional. Leave visible empty surfaces alone and abstain when context is insufficient. Keep the estimates separate from training and scoring to avoid rewarding predictions with their own guesses. No frame-specific rules.
- The RTX renderer and cached depth feed the fitting checks. Per-wall edge analysis and context completion use CPU array operations. The learning worker checkpoints completed walls. Completion is computed for review from saved observations, so revising these heuristics does not require rerunning the expensive discovery stage.

### Checks and remaining risk

The 500-image pilot finished 275 eligible walls with zero worker errors, 84 detailed discoveries and 191 unsupported cases. Five transfers improved the fit, none on the holdout. Of 593 slab proposals, 556 had enough coverage to score. Only 18 of 139 tested depth transitions agreed in location and direction. Four local stack moves survived. These counts do not measure independently verified accuracy.

[Masking test](../work/learning-500/completion/validation.py) and [per-wall results](../work/learning-500/completion/validation.json) use six CPU threads. Of 84 detailed walls, 69 received estimates. Withhold previously supported openings and mask the same area, retaining camera, envelope, pitch and donor labels. Match one-to-one by location and guard type. Recovered 537/672 lower openings (80%), 603/726 across horizontal gaps (83%) and 82/820 across fully hidden vertical strips (10%). These are consistency checks against previous fits. They cannot establish precision, street-level use, or blind reconstruction accuracy. The whole-column case remains weak. In particular #8825 recovered 0/19 hidden vertical targets.

**Next gate** Annotate true slab ends, signed wall transitions, roof returns, neighbouring wings and foreground boundaries on unseen images and flat controls. Measure both false additions and missed openings by visibility, rerun from masked photographs and compare alternatives against independent labels. Prioritize projected plane placement and upper-storey overhangs before expanding learning. Keep guessed storefronts and hidden columns out of the donor set.

## Multi-wall geometry review

18 December 2026 · [Numbered JPEGs](Facade_Review/) · [Local comparison](Facade_Review/Compare.html) · [Per-wall audit](Facade_Review/audit/walls.csv) · [Version hashes](Facade_Review/audit/versions.csv)

### Scope and replay

1. Open **start_library_rtx.bat → Facade Atlas → Saved surveys → 500-image pilot**. Open a frame such as **4875** and choose **Grammar studio**. Use **Discoveries** to switch between walls 7, 5 and 6. The studio shows the current editable discovery for each wall. **All walls in photo** processes one photograph. **All survey walls** expands across the selected survey. Existing compatible checkpoints skip completed work.
2. **Learn & refit → Wall review** retains the historical cross-building run. Geometry trials 00–06 are separate discovery versions inside the same fitter. No new pilot-wide vocabulary was promoted. Do not compare a pass 24 transfer with a new discovery as if both used the same evidence.
3. Saved multi-wall results are keyed by frame and wall within a run. Reuse depends on the scene and detector version. Prior single-wall runs remain accessible through the combined results view. A stale pin requires review. Frame exclusion affects every wall. Pinned walls have priority while usable neighbours remain in the queue. Negative detections are saved too.
4. The local comparison page reads the original captures and saved render files in this checkout. Select an image by number, change passes with 0–6, compare with the street photo or an earlier model, zoom and drag to inspect both panes. The JPEGs work independently of the project. Each photo is on the left with its camera-matched 3D scene on the right. Multiple successful walls share a depth buffer.

### Evaluation design

Freeze 102 distinct primary buildings from pilot pass 24. Include the two requested frames plus 100 chosen for visual complexity and diversity using scale, edge density, visibility, incidence, colour and contrast. Include cases without a successful original discovery. Reserve 20 for later inspection. This is a deliberately difficult review set. The reserved subset was seen during iteration and is unsuitable for an unbiased accuracy claim.

Scan 449 observations, of which 294 have enough evidence to attempt a fit. The same wall list and calibrated cameras are used for every version, including 00. This separates better recovery from simply adding more neighbours. The RTX worker checkpoints each wall. A failed geometry hypothesis must not become an inferred library vote. Local-only models stay available for inspection and are excluded from cross-building voting.

The JPEGs are a visibility filter for review. Require a fitted wall with at least four observations, 18,000 owned pixels, 20% coverage, 38% semantic support, incidence of 0.24 or better, and at least 68 pixels in each projected dimension. Exclude 13 hand-reviewed nuisance frames from consideration, including canopies, vegetation and fragments behind nearer roofs. Manual exclusions affect only the gallery. Keep difficult visible failures and every observation in the audit. Review files are under `work/learning-500/complex`, including the frozen selection, per-pass manifests, intermediate renders, camera costs and visibility reasons.

### What changed

| Step | Question tested | Walls modelled | Gallery photos | Mean camera error ↓ |
|---|---|---:|---:|---:|
| 00 | Original geometry across the same multi-wall selection | 145 | 50 | 39.156 |
| 01 | Can independently spaced local runs recover ribbon windows and incomplete grids? | 158 | 56 | 38.281 |
| 02 | Can shadowed returns, white fins and horizontal courses explain relief? | 158 | 56 | 38.280 |
| 03 | Can isolated openings and partially hidden wings be recovered without forcing a global pitch? | 181 | 63 | 38.208 |
| 04 | Can camera checks reject false detail and correct window heads and sills? | 181 | 63 | 38.164 |
| 05 | Do converging floor edges support a wall turn and do paired jambs support skipped openings? | 181 | 63 | 38.122 |
| 06 | Do spandrels and continuous mullions support glazing in place of false projecting slabs? | 181 | 63 | 38.116 |

Score only the same 145 baseline walls with comparable results, using the original camera and valid pixels before adding inferred details. Lower error is better. A change above 0.10 counts as material for this audit. Five walls worsened at step 02. Keeping the original hypothesis available for camera comparison eliminated those material regressions relative to 00. The score is a selection signal used by the fitter itself. It cannot certify true metric depth, balcony use or unseen entrances.

### Visual review and decision

- **5855** has a red side return between two balcony stacks. The dark glazed stack on the left should stay flush. A repeated bright band above and below, window support and continuous vertical frame edges distinguish it from a projecting balcony. Keep the two balcony stacks. Check the right-hand window pairs, closed terraces, partly hidden lower level and roof before approving the building.
- **4875** contains two towers. Compare the projecting wing on wall 5, slab placement on wall 6, and paired fins plus repeated bands on wall 7. A single depth value cannot capture every return on the near tower. Trees obscure the bottom of the far tower. Treat its completed storeys as hypotheses.
- **832, 3096 and 5452** illustrate ribbon glazing, a previously unsupported elevation, and six fitted faces around a courtyard. Check railing detail and gaps between independently recovered faces. **1067, 11265 and 10443** still need better ownership, scale or curved wall recovery. **3611 and 4042** show why repetitive curtain-wall grids need their own evidence. **7421 and 8037** still need roof interruptions and entrance canopies checked separately.
- Stop extending hand-built heuristics when a candidate changes one ambiguous stack only. Before increasing learning volume, annotate independent landmarks for returns, slab ends, glazing boundaries and roof breaks across unseen sites. Compare projected feature locations and occlusion ordering against those labels. Require an alternative depth explanation when one viewpoint cannot disambiguate a recess and an extrusion.

### Run record

The RTX 4070 Laptop GPU and four workers completed the last discovery pass with zero processing errors. There were 155 weak observations, 113 usable attempts without sufficient evidence for a repeat and 181 models across 91 photographs. Of those models 36 are local-only. There are 44 photos with more than one model. The final gallery contains 63 photographs with 139 fitted walls. The remainder stay in the ledger.

Across 145 common walls, 48 improved by over 0.10 and none worsened by more than 0.10 from the baseline. In the 25 comparable walls on the reserved photos the mean went from 43.612 to 42.864, with four material improvements. Frame 5855 wall 3 went from 29.97 to 26.02. On 4875, walls 5, 6 and 7 moved from 32.79, 39.21 and 16.23 to 29.98, 31.89 and 15.59. The final glazing test changed just one stack in this set. Treat its generality as unverified.

85 targeted tests passed. A separate two-run checkpoint test on a temporary five-photo database reused the same 12 wall result IDs. The browser test opened all three 4875 discoveries independently. The seven 6400 × 4000 JPEGs and the 477 photo and render references in the comparison page were checked locally.

## Camera registration search 007–106

[Interactive review](Facade_Review/Review%20106.html) · [100 JPEGs and CSV records](Facade_Review/Search%20007-106/)

These are 100 ordered geometry search trials inside one fitter revision. They start from the saved 06 geometry. All 181 modeled walls in the same 102-photo selection are included. The 155 weak observations and 113 unsuccessful fits have no opening stacks to register. Gallery inclusion stays fixed at 63 photographs so every comparison uses the same camera and crop.

The original global width and phase search could move the correct bays together with the incorrect ones. The added CUDA search tests four scales of signed motion along five axes, then 60 joint low-discrepancy perturbations. Each stack can keep its own winner. Project front edges with perspective, sample masked gradients at both jambs, head and sill, emphasize projected slab lips, compare inside and outside semantic support and penalize movement. Reject new collisions or disappearing openings. Replay finalists with the GPU viewer. Retain the best camera result as the sequence progresses. Checkpoints for this review are in work/learning-500/complex/rounds. The app saves the final discovery per wall under the current version. This is a geometry experiment and no cross-building learning pass was run.

Of 100 trials, 64 improved at least one wall and 58 changed a visible gallery scene. The rest keep the last accepted scene. Across all 181 walls, mean camera error fell from 39.698 to 39.493, with 95 improvements and 73 exceeding 0.10. This differs from the earlier 145-wall denominator. A separate audit compares the union of projected opening rectangles to visible segmented window and balcony pixels, excluding inferred details. On 172 measurable walls mean recall rose from 47.00% to 47.51% and mean intersection over union from 31.88% to 32.29%. Seven lost more than one point of overlap despite better camera scores. These predictions are noisy, use the same source imagery and are not independent reference labels.

The largest camera gain on 6730 wall 6 involved only two observations. It still misses most of the elevation. The grid on 4042 has 28% coverage. On 4875 wall 6 overlap declined from 25.10% to 22.70%. On 5855 the camera change was only 26.02 to 25.95. Do not promote these as verified donors. The next experiment should introduce missing wall planes and openings from unexplained image regions, score those against independently marked landmarks, and test competing structural layouts before tuning individual bays again.

## Structural revisions 107 onward

The prior search is a baseline. Each new number represents a distinct reconstruction or scoring method with a rendered gallery and visual review. See [the running review](Facade_Review/Structural%20107-206/Review.md) and [evaluation procedure](STRUCTURAL_REVIEW.md). The first four revisions challenge the existing 181 modelled walls. The 110 pilot discovery checkpoint keeps the new residual stacks, enclosed apertures and transom-supported curtain walls. The rejected 109 experiment remains visible for comparison. Compare original photos against the geometry even when both numeric scores improve. The next 100 photos stay outside development until the first set shows convincing recovery.

Revisions 111–115 introduced alternative whole-floor layouts, pane grids within mixed elevations, and a boundary below recurring glazed panels. Revision 112 was rejected after visual inspection. Pilot 115 retains 181 fitted walls from 294 eligible observations with mean camera error 39.06. All 87 targeted tests passed. Keep the next cohort sealed. Review depth changes at turns, the base of recessed colonnades and the unresolved curved terraces before widening learning.

Revisions 116–123 tested curved terraces and ground glazing. Superseded 116 and 121 after inspecting false geometry. Pilot 123 has 181 models, with mean camera error 39.014. On 5779 the error fell from 38.41 to 29.62, but nearly all retained changes came from this one wall. The cohort has not established generality. 89 tests passed, including repeated arc support and independent storefront heads. All eight 6400 × 4000 JPEGs verified. Focus the next iterations on multiple-building recovery, especially 5855, 4875 and neighbouring wall ownership. The second cohort remains untouched.

Revisions 124-132 compared repeated bays, slab gaps, window envelopes, pier planes and recessed terraces. Superseded 129-131 after crop review and an occlusion regression. Pilot 132 resumed after interruption using 100 saved walls. Verified nine 6400 x 4000 JPEGs and 91 passing tests. Mean camera error fell from 39.014 to 38.640 across 181 fitted walls, lower is better. The 113 eligible observations without models are still outside this metric. No assets promoted. Next investigate ownership of angled neighbouring walls, projecting stacks and the missing courses on the near tower of 4875. The second cohort stays sealed.

Revisions 133-142 tested return joints, converging slab edges, terrace continuation, intersection repair, missing window rows and shutters. From 134 the review renderer preserves facade details on buildings with several fitted walls. Earlier composites can hide those details. All ten JPEGs verified. Pilot 141 retains 181 fitted walls of 294 with mean camera error 38.585, lower is better. All 93 targeted tests passed. Rejected 142 and restored 141. Use PARENT=141 for 143. Next investigate depth and facade ownership around the retail sign on 8269, the side wall on 11262, missing courses and the second balcony run on 4875. Keep the second cohort sealed.

Revisions 143-152 addressed sign contamination, alternating projecting terraces and the second parallel stack on 4875. The major changes came from 8269 and 4875. Broader reliability remains unproven. All ten JPEGs verified and 96 tests passed. Pilot 150 has 181 models from 294 eligible observations with mean camera error 38.567. Rejected 151 and 152. Resume 153 from PARENT=150. Prioritise incorrectly oriented and stretched planes on 11262 and 6325, blank ground floors and unsupported observations. Keep the second cohort sealed.

Revisions 153-162 added raised surrounds, opening assignment across floors, competing track selection, floor alignment and projecting slab geometry. All ten JPEGs verified. Pilot 162 has 181 models from 294 eligible observations with mean camera error 38.198, lower is better. All 99 targeted tests passed. The 12 m crop on several distant buildings in 6325 excludes upper storeys from the observations. Graph changes alone cannot recover their true extent. Next investigate upstream height and ownership evidence without modifying the frozen observations or overriding manual edits. Test against the same cohort and preserve a separate audit of coverage. Keep the second cohort sealed.

### Structural review through 172

Revisions 163–172 compared raised casing topology, paired windows and missing cells in projected stacks. The active pilot follows 167 directly to 172. All ten full 6400 × 4000 JPEGs verified. The 101 tests passed. Pilot publication retained 181 modeled observations among 294 eligible, with mean camera error 38.177 versus 38.198 at 162, lower is better. The broader search at 168 scored better numerically but invented a rooftop window on 5855. Visual inspection overruled it. No assets promoted.

Next start at 173. Prioritize structural planes and balcony returns over further window filling. Inspect the bare brown return and side balconies of 4875, the central mass and roof of 5855 and missing corner terraces of 11262. Adjacent blocks in 6325 and 11262 appear truncated at default heights. Revisit neighbour ownership and height with a separate frozen observation replay before changing any masks or comparing scores across different crops. Do not mix altered wall geometry into the current frozen observations. The first cohort remains unsolved.

### Structural review through 182

The active chain from 172 continues with 175, 177, 178, 180, 181 and 182. Reviewed ten verified 6400 × 4000 mosaics. All 103 tests passed. Pilot publication retains 181 modeled observations among 294 eligible, mean camera error 38.161, lower is better. The second return on 4875 and roof notch on 5855 are visible improvements. The diagonal course score and hidden continuation are evidence and prior respectively. Neither confirms absolute depth. No learned assets promoted.

Start 183 with the triangular side face above the right eave on 5855. Check adjacent wall ownership and the multiwall renderer, including shared roof corners, before drawing conclusions about the fit. Compare the projected end heights in world coordinates. Retain all measured strips. Renderer changes need a complete gallery replay. Revisit missing planes at 11262 and the height and ownership of neighbouring blocks. Continue on this cohort, which remains unreliable.

### Structural review through 194

Active chain after 182 uses 184–187 and 190–194. Verified twelve 6400 × 4000 mosaics and 105 tests. One renderer now supports inferred rear eaves with editable geometry scaling and reflection. The return profile removed the false roof spike on 5855. On 11262 the two adjacent walls now include receding balcony geometry. The strongest evidence is in the local render. These changes have limited reach across the cohort. Mean camera error fell from 38.161 to 38.114 across the same 181 modeled observations. Lower is better. The 113 eligible observations without models remain excluded from this average. No learned assets promoted.

Resume at 195. Twelve revisions remain before the mandatory first-cohort assessment at 206. Check current gallery against originals for unresolved major errors across styles. Prioritize multiwall ownership, truncation and structural planes. In particular 11262 and 6325 have short neighbouring buildings and 4875 still has incomplete balcony runs. Preserve the frozen comparison if testing upstream changes. Do not start a second cohort unless the first is convincingly solved. If unresolved at 206, stop, disable the heartbeat and report the remaining issues.

### Structural review through 205

Active chain after 194 skips 195 and includes 196–205. Verified all eleven new JPEGs. Revisions 204 and 205 passed 108 tests and were published to the local pilot. The mean original-crop error is 38.078, lower is better. New upper evidence comes from extending the original warp into unclaimed semantic building pixels and checking visible sky and floor repetition. No observation or manual edit was replaced. These are local graph proposals. Camera loss on the frozen crop cannot verify the upper extensions. Several use feature counts as a prior. Depth and ownership above 12 m are still uncertain. Inspect 6325 and 11262 against the original photos in work/learning-500/complex/orig6325.jpg and orig11262.jpg. The neighbour of 3352 is much sparser than the photo.

Resume at 206, the last experiment on this cohort. Consider independent validation of upper geometry using projected exterior edges against displaced negative controls or multiwall height agreement. Then review the complete cohort and 100 numbered JPEGs, verify source and tests, publish the validated pilot and report. If recovery is still unreliable disable the automation at 206. Do not start the next cohort or promote learned assets in that case.

## Structural review closed at 206

The 107–206 series is complete. Recovery remains unreliable. Stop here before selecting any new cohort or promoting learned assets. The pilot produced 181 models from 294 eligible wall observations. Mean camera error fell from 39.49 to 38.08 (lower is better). The original mask does not score newly inferred upper floors. Revision 206 passed 109 tests. All 100 mosaics and the 63-view comparison were checked. See the [assessment](Facade_Review/Structural%20107-206/Assessment.md), [interactive comparison](Facade_Review/Structural%20107-206/Compare.html) and [review log](Facade_Review/Structural%20107-206/Review.md). Earlier resume instructions below or in the development history are superseded.

## Full facade competition and game previews

From cycle 212 every eligible wall can be rebuilt independently. See [current protocol](PAIRED_REVIEW.md) and [paired results](Facade_Review/Structural%20207-306/Review.md). Preserve earlier geometry as a reversible candidate. Independently validate camera support, silhouettes, depth, roof bands, openings, balconies and physical edges. Allow controlled secondary trade-offs only with corroborated structural improvement and visual inspection. Track inferred geometry separately. Game release requires checking the full envelope, distant and near detail, materials and engine integration. Format-valid review meshes are intermediate outputs.

## Multi-view building reconstruction · decision before resuming 216

The reconstruction series is paused. 215 is the last approved paired checkpoint. The provisional 216 rerender retained three proposed changes after eight visual vetoes. Final comparisons, mesh validation and approval are pending. Keep the same RTX application and single fitter. Preserve the single-view pathway for every wall.

### What can be inspected now

Open Facade Atlas → choose a workspace and run → Survey 3D. The read-only viewer loads the run's frozen Skopje OSM snapshot. Grey shells provide context, blue indicates observations and teal indicates saved fits at overview scale. Geometry workers triangulate spatial tiles. The viewer streams detail for the selected building and up to 31 others nearby. The box indicates the selected model extent. Sight lines connect saved camera positions to nominal OSM edge midpoints. These lines show associations only. They are not visibility checks or triangulation constraints.

Use an OSM ID or #photo, click a building, choose Nearby, then click a wall repeatedly to cycle its photos. Use Inspect in Atlas to check source evidence. Compare with 3D fits toggled off. Each observation gets an available saved revision in priority order, manual edits, approved pilot result, improved refit, discovery, then lowest-error search recipe. Across observations the default prefers source priority and stored wall quality, then projected size. This is a display heuristic. We have no calibrated cross-view winner yet. Show one chosen model per building until a shared envelope replaces conflicting proxy geometry.

Read-only inventory at implementation, counting unique frame IDs per OSM way and per (way, face) after exclusions

| Run | Buildings observed | Multiple photos | Multiple walls | Wall IDs | Wall IDs with multiple photos |
|---|---:|---:|---:|---:|---:|
| Main 5 | 7 | 7 | 4 | 18 | 17 |
| Pilot 1 | 1494 | 197 | 682 | 2461 | 177 |
| Pilot 1, each observation ≥15,000 pixels | 626 | 50 | 145 | 796 | 46 |

These counts include incidental views. The size cut is a diagnostic only. Adjacent panorama crops may represent the same camera. Repaired OSM outlines can also change edge numbering. Recheck physical viewpoint diversity and wall identity before claiming overlap. The dense main survey is ideal for a read-only overlap audit. Use isolated pilot outputs for algorithm development. No writes to main fits or library promotion.

### Evidence contract

Never blend, average, stitch, reproject into a common raster or pool pixels, masks, segmentation probabilities, image features or depth maps across views. Each photograph can use its own image evidence locally. The only exchange is through discrete architectural observations, uncertain metric constraints, visibility intervals and per-view evaluation results. A candidate may be rendered independently into each source camera and graded there. Only scalar scores and typed structural residuals leave that evaluator.

1. **Identity and provenance first.** Version a building record by dataset, survey revision and physical footprint. Give walls persistent references based on oriented edge endpoints, normal, adjacency and overlap in the local footprint. Handle split edges, merged edges, reversed rings, adjacent OSM parts and manual corrections. Maintain alternatives when ambiguous. Never merge by address or visual similarity alone. Allow manual split, link, exclusion and locking with undo. Test that opposite sides of a block remain distinct.
2. **Make every observation self-contained.** Export separate hypotheses for massing breaks, floor bands, bays, slab extents, window groups, recesses, railings, roofline segments, ground uses and finishes. Include wall-local horizontal position, height relative to grade, depth interval, uncertainty, source frame, camera revision, supported extent, truncation, occlusion and independent confidence by attribute. Keep structural relationships such as above, aligned, repeated and adjacent. A cropped roof gives a lower bound. Hidden regions abstain. A window absence counts against a proposal only with clear visibility at adequate resolution. Keep inferred completion out of observed evidence.
3. **Register observations with uncertainty.** Use floor order, shared corners, continuous slab lines, distinctive bay sequences and stable ground references as anchors. Solve bounded per-camera pose and scale corrections together with a small set of footprint and height hypotheses. Match ordered bay sequences with gaps, shared anchors and monotonic alignment. Keep competing alignments for repeated windows shifted by one bay. Group near-identical panorama positions and cap their combined weight. Without parallax, retain an interval for projection depth. Never force OSM or a single high-confidence segmentation to be correct.
4. **Solve one wall before joining walls.** Generate independent full-wall proposals from each strong view, the incumbent, and compatible combinations of graph sections. Recover sparse strips from another view only after correspondence checks. Test alternate floor counts, offset floor grids, balconies versus windows, continuous versus broken slabs and roof heights. Score individual components in every eligible view. Weight robust residuals by visibility, foreshortening, effective resolution, registration uncertainty and observation independence. Penalize unsupported complexity and contradictions on clear evidence. Preserve runners-up, source IDs and reasons. A close crop can dominate railing details while a distant view constrains the whole silhouette.
5. **Assemble one building.** Solve a shared ground datum, stepped floor grids, envelope, corner returns, wings, podium, roof planes and material palette. Permit split levels and distinct commercial bases. Reconcile adjacent wall widths, slab ends and roof junctions. Keep entrance locations, window sequences, balconies, fire walls and later renovations face-specific. Emit exactly one shell. Do not stack independently extruded wall buildings. Re-evaluate neighboring buildings together for line-of-sight occlusion and interpenetration. Keep separately owned buildings separate.
6. **Retrieve context by proximity and shape together.** Build a spatial index and candidate descriptors from oriented footprint dimensions, normalized edge turns and lengths, aspect, area, compactness, setbacks, wing layout, party walls, orientation to street, storeys and use. Expand from the immediate block to district only when the local pool is thin. Test rotated and reflected alignments with metric scale checks. Compare only corresponding wall roles and supported structural rhythms. Require compatible geometry even at zero distance. A neighboring school is a poor donor for an apartment block. A repeated slab block down the street may be a strong donor. Show why neighbors qualify and allow exclusion. Use several independent buildings to estimate distributions over pitch, bay modules, rails, finishes and roof types. Transfer candidate rules, never absolute aperture positions. Gate distinctive doors, signs, rooftop equipment and renovations on direct evidence. Evidence from a clear local observation outranks all neighbor votes.
7. **Separate evidence from completion.** Tag every parameter as measured, corroborated, inferred from the same building, suggested by a neighbor, generic fallback or manually locked. Retain uncertainty, alternative and source chain. Prevent circular reinforcement by freezing the donor snapshot, excluding self and near duplicates, and forbidding inferred details from becoming observations. For an unseen back wall produce an editable low-confidence completion, with a conservative alternative. Include a switch for evidence only and a donor overlay showing the source building and matched axes.
8. **Validate and deploy incrementally.** First build a read-only overlap report with actual independent camera counts, baselines, coverage gaps and wall ambiguities. Next benchmark same-wall registration with held-out cameras, then cross-wall assembly, then neighbor priors. Compare single view, multi-view, building constraints and neighborhood context separately. Hold out entire buildings and blocks when evaluating transfer. Report per-view and worst-view structural error ↓, visible support ↑, bay precision/recall ↑, roof and slab displacement ↓, depth error ↓ where observable, contradiction rate ↓ and unsupported completion rate ↓. Include near-duplicate cameras, occluded street levels, mirrored twins and dissimilar adjacent buildings. Reject geometry that improves averages by damaging a well-supported wall. Revert per building. Require visual review of source, alternatives, final multi-angle renders and neighborhood. Validate watertight envelope, normals, openings, material assignments, UVs, LODs, collisions and GLB before labeling game-ready.

### Execution and UI

Parallelize observation extraction, correspondence search, spatial indexing and mesh preparation across bounded CPU workers. Batch candidate-by-camera rendering and independent scoring on RTX. Cache by photograph, camera, wall, building and donor snapshot. Atomically checkpoint completed units and dependency hashes. Editing one camera invalidates its evidence and dependent buildings only. Show stage totals, current building, competing solutions, contributing views, rejected constraints, device, throughput, retries and resumable failures. A manual lock constrains the solve, never silently overwrites earlier winners. Provide separate review queues for uncertain identity, contradictory evidence and near ties. Keep automatic operation as the default.

First deliverable after approval is the overlap and correspondence audit with an evidence graph for one repeatedly observed building plus its surrounding candidates. Do not restart the numerical cycle series or run 10k while the pause is in effect.

## Multi-view pilot · paired balcony towers · 2026-12-18

Tested on the frozen neighborhood surveys 5 and 6. The same 124 wall observations from seven buildings occur in each. Treat this as one neighborhood, not independent test sets. Open the RTX library → Facade Atlas → Main surveys → Survey 3D → Combined buildings. Find osm_38004600. Use Nearby and toggle OSM context for an unobstructed view. Switch to Wall evidence and Saved single views for comparison. Build / resume launches the single local application’s detached multi-view stage. Pause stops at a checkpoint. Edit building draft changes levels and pitch, and wall span, core width, loggia depth and brick treatment. Reset building clears those overrides. Single-view edits and accepted assets remain separate.

### Measured results

The RTX 4070 Laptop GPU ran CUDA floor and envelope searches and rendered the results via ANGLE. Six CPU workers measured cameras independently. No images, masks or segmentation outputs are merged across frames. Observation files are keyed by scene and code. Per-building floor grids, a validation solution, a separate production solution and versioned assets are checkpointed. Identical resumes skip completed grids, solutions and exports. The review version is 07b195aa0ddda4bcd691bc0b.

* osm_38004600 used 11 distinct wall and camera observations from 10 frames. The inferred main grid has 17 levels with a 2.85 m repeat and the short sides have 16. Wall 0 borrows from the opposite elevation. Walls 1 and 2 have corroborated measurements. Wall 3 has one camera group.
* osm_38004601 used nine wall observations and a 12-level grid with a 2.94 m repeat. It provides the spatially and geometrically matched wall hypothesis for wall 1 of osm_38004599.
* osm_38004599 used three wall observations. It has a 14-level hypothesis and a 2.79 m repeat. Wall 3 remains an unverified blank return. There were too few independent cameras to reserve a validation view.
* Four other buildings did not meet the paired tower conditions. Their existing single-view or OSM context is preserved.

The solver evaluated 4,096 footprint, orientation, location and bay-span candidates per building. The held-out check compares the unadjusted starting footprint with the selected registration on independently extracted bay boundaries and repeat intervals. Error is the mean absolute projected left, centre and right discrepancy capped at 4 m each, plus twice the absolute pitch discrepancy capped at 1 m before doubling. Lower is better. These are local rectification units. The metric does not certify surveyed accuracy, apertures, depth, camera calibration or roof geometry. #16 dropped from 2.036 to 1.063 and #35 from 4.049 to 0.916. Both shots were included again in the final solve. The initial solution and the reserved-camera renders remain available separately. No independent validation of transfer across geographic blocks yet.

### Visual review and limitations

Compared the source views, withheld projections, production renders and the neighborhood orbit. The stepped tops, paired balcony fields and contrasting central cores are plausible. The oblique projections still show displacement at the shoulders, roof details and base. Enclosure changes, glazing, sun shades, individual railings and commercial doors need additional evidence. The viewer's provenance colours describe wall-level support. They do not prove every component is measured. Some roof, balcony and ground details are procedural. The shared assembly consists of overlapping cuboids. The GLBs have indexed triangles, normals, metre-repeat UVs and vertex colours, two detail levels and a separate collision proxy. All nine passed glTF validation. Watertight union, collision behavior and in-game material quality remain unverified.

An isolated 500-image screening checked 715 observations from 197 buildings with more than one photograph. A repeating window wall on osm_1563465694 produced spurious balcony wings. Inspected #4703 and #4654 and added independent repeated ledge requirements on both outer spans. Zero external buildings passed the revised tower gate. No pilot assets were promoted. This narrow solver cannot establish generalization across Skopje. Next priorities are competing non-balcony designs, independent camera pose refinement, physical edge matching across split outlines, finer per-element evidence, verification against the incumbent in every visible camera, held-out block tests and mesh union. Keep the 207–306 automation paused.

Review images and packaged models are under photogrammetry/Facade_Review/Multi-view 01. The local GLB origin is the centre of each building at grade. Place the building using (center[0],0,-center[1]) and rotate about positive Y by angle radians from the matching JSON. The files are drafts.


### Apartment ring transfer experiment, survey 7

Dataset `skopje_region_20261214_113617_177425`. Use Survey 3D > Combined buildings or Wall evidence. Search for `osm_127325229`. Checkpoints and draft GLBs live under `work/facade_atlas/multi/7`. Review images and the peer prediction table live in `work/ring`.

* 97 frames, 54 camera positions and 292 candidate wall observations. Closely repeated viewpoints count once per donor. The five long outer apartment blocks supply 33 usable building-camera pairs. Two squarer blocks remain outside this family.
* The procedural family is hand-authored. CUDA scores competing module counts, balcony spans and pier widths against independent per-view edge and repetition measurements. Only scores and architectural descriptors cross cameras. The fitted envelope approximates chamfered footprints with rectangles. The count of floors comes from OSM levels. The vertical scale blends a bounded pitch estimate with a prior.
* Drafts for 127325217, 127325231, 127325225 and 127325229 have no reliable direct long-wall support. Require at least two directly supported nearby parallel apartment blocks with compatible depths, lengths and rhythms. Keep each target's floor count and refit the number of whole horizontal modules. Never propagate a context draft as evidence. Orange denotes inference. Green indicates support for wall rhythm only. Palette choices, rear layouts, glazing, entrances, roof details and balcony depths remain hypotheses.
* Leaving each outer block out of its own neighbor prediction matched all five fitted module counts. Fixed 15.5 m spacing also matched five. Mean absolute spacing disagreement was 0.70 m for neighbors and 0.56 m for fixed spacing, lower is better. The fitted counts share the same spacing prior. This measures consistency only. Obtain independent counts, balcony positions and roof traces for masked evaluation before trusting inferred features for training.
* Camera comparisons show overly regular balcony stacks, missing local roof steps and registration errors. Next compare against independently labeled visible blocks, allow uneven modules and require a gain over the fixed-spacing baseline before promoting automatic transfer. Keep these assets as review drafts.



### Blind building validation and learned apartment sections, job 7

Revision `404313a700d5712164c21f32`. The current model splits a frontage into sections of different widths. Each camera contributes roof landmarks, sloping eaves, relative depth changes and ledge rhythm. The family learner clusters these descriptors and learns sequence transitions. Building groups depend on composition and adjacency. Group numbers are local to a run. The geometry vocabulary is procedural. Recess depth and inferred floor drops remain ambiguous. Rear walls mirror the dominant elevation.

Survey 3D > Hide selected building’s photos requests a separate read-only reconstruction of the selection. Each fold removes the target and camera stations with a recorded observation of it, reclusters peers and uses the target OSM geometry and level count. The other models shown around that building are ordinary drafts. For isolated evaluation run `python -m tools.atlas_apartment_review 7 work/ring/review`. The run writes per-view errors and comparisons. The two building groups and ten section prototypes in the full run are independent of the grouping rebuilt inside each fold.

Metric is median absolute projected roofline deviation in a 1280 by 720 render at valid sky landmarks per camera, averaged within each building and then equally across buildings. Lower is better. Across 33 building-camera pairs the initial donor chain scored 37.0 px, consensus 32.9 px, and the final family-weighted prediction 33.2 px. The regular baseline at the same predicted pitch scored 31.2 px. The direct fit after projected eave adjustment scored 8.2 px on its own evidence. The same five buildings guided iteration, so a separate untouched neighborhood is needed for generalization. These automatic landmarks are not independently labeled ground truth.

Keep blind proposals in review. Do not promote the inferred inner buildings as measured examples. Remaining work includes independent wing and core grouping, balcony depth and enclosure checks, roof ridges and intersection topology, registration uncertainty, and independent rear layouts. Compare position and depth as well as silhouette. Neighbor context did not beat the regular baseline overall.



### Hierarchical wing search and repeated blind evaluation

Survey 7 revision `7eab0b272dc6bf252ea98405`. Use Survey 3D > Combined buildings or Hide selected building’s photos. The architectural hypothesis selector previews three ranked drafts. The displayed error is an internal cost, lower is better within that building and mode. Hypothesis 1 is exported. Other alternatives are read-only.

The apartment solver partitions contiguous sections into connected wings with candidate stair cores, recessed links, connectors, stacked openings and balconies. Roof alternatives include inclined, stepped, ridged and flat systems. CUDA scores structural deviations and camera-local eave projection. A bounded search joins wings and retains alternatives. Direct fits refine height against the visible envelope of the connected eaves. Blind estimates combine donor repetition with donor roof bounds and exclude recorded target stations. A stair headhouse is shared across the two modeled sides. Room layouts, rear elevations, roof equipment and exact construction details remain unverified.

Reproduce with `python -m tools.atlas_apartment_review 7 work/ring/wings_final`. Five targets and 33 building-camera pairs. Mean projected roofline errors in pixels, lower is better. Direct fits changed from 8.2 to 7.8. Blind drafts changed from 33.2 to 33.7. The regular baseline remained at 31.2. The blind 127325222 misses the split mass and has 51.3 px error. The same examples guided development. No claim of independent generalization or accurate balcony placement. Keep inferred models in review. Next evaluate recess boundaries, wing widths and slab positions independently and compare alternative full-building candidates on an untouched estate.



### Structural recovery, survey 7 revision a5d122b6f5f0abebcc9fff4a

The solver now extracts persistent uprights, repeated slab fronts and vertical bar evidence within each camera. CUDA tests parallax consistency of candidate edges. Compare bay range differences within a camera before fitting a piecewise wall profile across the building. A per-camera absolute depth offset cancels in the pair differences. Matching mirrored and translated groups supply weak priors with explicit exceptions. Glazing is classified per storey with at least two votes. The geometry defaults to an open railing for unknown cases. Roof intersections use slope signs and edge heights. The viewer exposes the supporting counts under Structural evidence.

Reproduce with `python -m tools.atlas_apartment_review 7 work/ring/structure_3` and `python -m tools.atlas_relief_review 7 7eab0b272dc6bf252ea98405 8e69eb298e6d7e work/ring/structure_3`. Both metrics are lower-is-better. Five outer blocks and 33 building-camera pairs. Each blind fold removes the target and camera stations with a recorded observation of it. Raw photos and masks stay camera-local.

* Direct relative-depth disagreement fell from 0.982 to 0.803 and roof error from 7.83 to 7.30 px. Blind depth changed from 1.245 to 1.241 and roof error from 33.66 to 33.93 px. Regular baseline roof error was 31.15 px. Relative-depth disagreement is the median absolute deviation of projected wall offsets from monocular range estimates after removing each camera's median residual. Neither that measure nor the skyline landmarks are independent ground truth. Treat direct results as fitting diagnostics.
* The five buildings guided iteration. No building-specific rules. Verify on a separate estate before relying on blind assignments. The hidden roof predictions are too flat and #102 still misses the detailed wing junction. Independent ground-truth mass boundaries, slab labels, roof topology and rear views remain outstanding.


### Diverse neighborhood / full-survey coverage and reuse

Survey skopje_region_20261218_120750_345353 was evaluated separately from the active workspace. The 1,066 captures include 821 distinct image files by content and 403 panorama locations. Of 91 planned IDs, 61 were new to the prior Atlas inventories. See [the review](../work/diverse_8/expanded/index.html) and [combined scene](../work/diverse_8/expanded/neighborhood.html).

* Atlas now offers All · no holdout for deliberate whole-survey reconstruction. Keep the existing development split for tuning. Shared camera chains can otherwise reserve an entire neighborhood. Never treat a full survey as a held-out evaluation by default.
* A failed family match routes to wall runs. Color cannot reject structural evidence. The wall bank keeps independent camera measurements, candidate bay spacing, repeated ledges, phase, support and source IDs. CUDA evaluates candidate rhythms. Only measured records with independent views and sufficient strength can supply patterns within this run. Borrowed and assumed geometry cannot train the bank.
* Coverage went from 17 specialist drafts to 16 directly fitted specialist drafts, 46 partial fits, 24 neighbor completions and 5 assumed layouts. The five lack usable projected evidence and compatible donors. Two have no assigned observation and the other three have fewer than 3,350 projected pixels in their largest observation.
* On 11 apartment holdouts with 70 views, equal-building mean projected roofline errors in pixels were 31.04 hidden, 8.99 direct and 31.99 regular. Lower is better. The direct pass uses its input photos. Hidden beat regular on five buildings. For 46 partial fits, hiding the whole building yielded 41 neighbor predictions and five prior-only layouts. These are visual comparisons without ground-truth depth.
* The remaining geometry gap includes mixed balcony and window stacks, roof transitions, entrances and wide projecting wings. Check the actual projected positions against independent landmarks before promoting a wall prototype across surveys. Survey-local reuse is experimental. Do not equate complete export coverage with validated reconstructions.

### Cross-survey architectural discovery and reuse / Skopje-91

Open Library → Facade Atlas → 3D reviews → Skopje-91. The read-only snapshot includes combined, previous, evidence and selected-building blind layers. Select a building and choose Compare renders. [Photo plates](../work/diverse_8/reuse/index.html) · [Per-building metrics](../work/diverse_8/reuse/coverage.csv) · [Offline 3D](../work/diverse_8/reuse/neighborhood.html).

The measured wall library uses the latest earlier complete job per distinct dataset in the same workspace. Cached source partitions are keyed by file revisions, frame results and decisions. The isolated test imported frozen measurements from main surveys 1, 6 and 7. Of 80 previous wall records, 13 qualified, all from jobs 6 and 7. The test survey provided 178 wall records, 86 eligible. The bank retains source cameras, hashes, OSM IDs, measured sections, floor events, repeat relationships, materials, skyline and plane proposals. Reuse requires two independent cameras, repeat strength and a transferable bay count. Direct observations take precedence. Inferred geometry is never added back to measured training data.

All 1,066 frames were processed previously and their evidence was reused. The new pass tested flat, projected and stepped planes. Single-view estimates remain ambiguous. Of 68 general wall-run models, 56 changed on 190 walls versus using direct evidence alone. 84 drew on another wall of the same building, 106 on other buildings including four walls from earlier surveys. The 23 specialist drafts use their separate existing within-survey fitting paths.

The 91 blind folds used a common wall-run predictor with target ID, observed and planned camera positions, panoramas and exact photo duplicates removed across the source surveys. 81 found donors, including 12 using previous surveys, and 10 used assumptions only. This differs from the earlier specialist-only hidden test. There were 68 usable photo plates and 23 orbit-only plates. The 60 buildings with usable skyline landmarks covered 163 comparisons. Mean of building-level mean median absolute projected roofline errors at 1280 × 720, lower is better, was 44.26 px blind, 32.10 px previous and 30.86 px combined. 27 improved, 16 regressed and 17 tied. Direct results are in-sample, and aggregate gains cannot be attributed to cross-survey transfer alone.

Keep previous revisions. Prioritize individual projection checks before automatic replacement. #1239 is a regression. #1031 recovers the red volume but misses the glazed entrance. #1125 recovers some balcony geometry while losing material fidelity. No proof of reliable full-building reconstruction, particularly under occlusion. Current discovery builds new combinations of observed structural parts within a bounded grammar. It does not infer arbitrary new element semantics.

### Skopje-91-Detail / color, entrances and geometry

[All comparisons and photo contact sheets](../work/diverse_8/detail/index.html) · [Diagnostics](../work/diverse_8/detail/coverage.csv) · [Mosaic](../work/diverse_8/detail/all91.jpg). In the RTX app open Library → Facade Atlas → 3D reviews → Skopje-91-Detail. Compare renders shows the source, hidden result, Skopje-91 baseline and new draft. Use Isolate building for occluded selections. Section swatches distinguish direct and borrowed paint.

* Review of the 1,066-photo survey showed saturated red, ochre, brick, olive, concrete and blue-gray cladding, sometimes in the same building. A view contributes individual visible material swatches. Use smooth, valid regions and choose real paint clusters rather than averaging colors across views. Estimate glass tint, lintel and parapet bands separately. Color evidence can remain biased by shade, foliage, reflections or incorrect ownership.
* The general wall program now considers floor-specific ledges, enclosed decks, recessed side returns, upper setbacks and glazed entry candidates. Only three new doorway candidates across two buildings met the ground-level visibility and edge tests. Other entry geometry may be assumed. No automatic transfer of a measured door position to another building.
* Compare projected box edges for all wings against camera-specific skyline landmarks on CUDA. Compete over pitch correction, roof variation and relief. Penalize bad individual views. This is a fit diagnostic, not independent validation. Height error can absorb camera or OSM error and flatten real roof detail.
* Same 91 blind and direct attempts, 68 photo comparisons and 23 orbit-only plates. On the fixed 163 camera comparisons for 60 buildings, roofline error averaged 44.14 px hidden, 30.86 px previous and 16.72 px direct. Lower is better. 42 improved, 17 tied and osm_127317975 regressed by 2.44 px. All 16 earlier regressions improved, 10 fully recovered. Mean a* and b* distance in overlapping projected wall regions decreased from 9.61 to 8.64 on 65 comparisons. 55 improved, 10 worsened. This excludes lightness and does not measure geometry.
* Keep previous drafts accessible. No per-ID exceptions. Test transfer on a separate estate before relying on blind assignments. Remaining concerns include overextended paint, missed entrances, floor-specific enclosure decisions, deep recess alignment and missing ridges.

### Skopje-91-Verified | Individual photo checks and paired roof slabs

The review for skopje_region_20261218_120750_345353 uses the frozen Skopje-91-Detail wall bank and 91 drafts. The production multi-view fitter now checks proposed physical boxes against the visible region of each camera independently. Workers prepare observations and CUDA evaluates projected edges and alternative offsets. Repeated support is required to move a component or suppress an unsupported opening. Preserve unobserved completions as hypotheses. Test paint boundary moves against both the existing openings and material edges. Compare split roof planes with a level cap and check the height against independent skylines. Resume from per-building versioned checkpoints.

* Open Skopje-91-Verified in the Atlas 3D reviews. See [gallery](../work/diverse_8/verified/index.html), [per-camera skyline errors](../work/diverse_8/verified/camera-errors.csv), [component checks](../work/diverse_8/verified/elements.csv) and [coverage by class](../work/diverse_8/verified/parts.csv). The 91 hidden predictions use 81 borrowed models and 10 priors. Hidden predictions exclude target evidence and do not receive direct corrections. This is a repeat diagnostic on a familiar survey.
* 68 camera comparisons and 23 orbit-only models. Across 60 buildings and 163 matched views, mean of building roofline errors in pixels (lower is better) was 44.14 blind, 16.72 previous and 15.46 direct. 18 improved, 42 tied. By camera, 40 improved, 114 tied and 9 worsened. Review #275, #181, #472 and #590. The stepped roof on #259 improved from 26.86 to 3.08 but #275 worsened from 5.61 to 23.74. Verify wall ownership and the extent of the roof along the side before extending it.
* Mean projected support (higher is better) changed from .2700 to .2780 for windows, .4048 to .4281 for balconies, .3530 to .3571 for entrance or storefront candidates and .5448 to .5362 for material edges. Counts vary between drafts. Only seven buildings had measurable entry candidates. The metric measures edge support for modeled components and cannot count missed objects. Review pier boundaries and the depth of the central glazed stack on #259.
* Mean chroma distance (lower is better) went from 8.647 to 8.605 over 65 visible comparisons. 34 improved and 30 worsened. Audit larger color errors separately from lightness. Before wider reuse, label independent views for opening recall, material boundaries and entrance identity. Keep inferred completions out of measured training targets.

### Skopje-91-Vertical | Competing assemblies

Run the assembly pass after the first element check. Keep manual models intact. A candidate is a complete bay program with a supporting plane, openings, floor-by-floor decks, returns, ground treatment, finishes and termination. The wall-run generator emits the same geometry for scoring and export. Convert each proposal from the fitted footprint into the original camera's wall coordinates. The two rings can differ by metres. Do not mix their origins or combine pixels from different views.

* The CPU prepares independent station descriptors. CUDA samples the projected alternatives. Require repeated gains and penalize contradictory visible evidence. Recheck the whole wall after assembly selection and compare silhouettes in the library renderer. Evaluate actual edge support separately from the proposal score. The latter is a ranking signal and cannot establish correctness.
* Retain a protected incumbent for unobserved, manual and specialist buildings. A valid blind fold cannot use the target's images to choose an assembly. Do not promote these changes into the donor bank until validated on new buildings. Use roof-only OSM footprints as open canopies in both passes. The support layout is estimated.
* Each building has a versioned checkpoint. In Atlas 3D reviews open Skopje-91-Vertical, choose an observed wall and expand Photo checks. Use [the review](../work/diverse_8/vertical/index.html) and [bay decisions](../work/diverse_8/vertical/assemblies.csv) for the frozen test set. Reproduce the isolated review from the previous verified solution with work/diverse_8/vertical_refine.py and vertical_review.py. The project app still launches with start_library_rtx.bat.

* The run 1d9460ab9447b9b1df6a58f2 used 5,015 comparisons on 460 verticals with recorded decisions across 35 buildings. 17 changed across 12 buildings, comprising 11 opening configurations, four balcony elevations and two balcony depths. 68 finishes were adjusted. Entrances did not improve. Photo #1430 now shows an open canopy. Check canopy supports against future observations.
* The 91 direct and 91 hidden drafts were compared with the verified snapshot. For the 60 buildings with usable skyline probes, mean error in pixels (lower is better) was 44.141 hidden, 15.462 previous and 15.453 direct. Three of 163 camera comparisons improved and 160 tied. Nine older camera losses relative to Skopje-91-Detail remain, including #275. The current ranking cannot reconcile those with other stations using the present envelopes.
* Chroma distance on common visible pixels decreased from 8.594 to 8.232 across 65 comparisons. 39 improved and 25 worsened. Mean support for modeled windows, balconies, entrances and material transitions was .2797, .4297, .3571 and .5376 respectively (higher is better). Opening recall and true depth remain unmeasured. Next address the spacing between stacks, the joint location of neighbouring piers and the width of interrupted balcony runs. Review #757 and #259 before transferring these assemblies.

### Skopje-91-Partition | Whole facade partitions and locally registered roofs

* The RTX worker in the library now searches wall intervals with shared endpoints. The graph includes existing bays, shifted transitions, splits, mergers, opening counts and changes in depth. The best complete paths compete with the previous layout, including an alternative preserving the upper storey. Require gains in multiple cameras, recheck component support and compare rendered silhouettes. Keep manually constrained models intact. A lower projecting volume must stop behind a recessed entrance.
* At native tile resolution, measure outline response over the local roof neighborhood. Use a robust, height-dependent lean consensus and compare the closer neighbors. Where the two disagree, reduce confidence or suppress the satellite vote. The remaining displacement is a single translation limited to 1.35 m per roof. Preserve the OSM ground footprint. A roof edge can support a change in facade depth but cannot by itself prove a recess. The blind folds exclude the target's street views and do not receive satellite fitting.
* Estimate pitches on candidate interior breaks from opposite strips of approximately matched material in linear RGB. With direct sunlight plus diffuse illumination and symmetrical slopes, the normalized intensity difference estimates the tangent of pitch times the across-ridge sun component divided by the effective vertical illumination. Sun direction and elevation are the project's existing shadow calibration. Reject unreliable color matches, near-parallel illumination and inconsistent signs. Pitch ranges vary the diffuse fraction and observed contrast. These are sensitivity ranges, not confidence intervals. Check projected silhouettes wherever street evidence exists and join short, aligned interruptions only within the footprint. A material edge or cast shadow can still look like a ridge.
* Open [the comparison gallery](../work/diverse_8/partition/index.html), [layout decisions](../work/diverse_8/partition/layouts.csv) or [lighting-derived pitch estimates](../work/diverse_8/partition/pitch.csv). In the library, use Atlas 3D reviews → Skopje-91-Partition → Photo checks → Compare satellite and roof from above. Gold traces the footprint after the roof shift. Cyan marks the accepted candidate ridges. Uncertain crops remain available as references.

* Run e86dadb108b22a66204af6ef. The 91 blind folds used 81 borrowed layouts and 10 priors. For direct fitting, 64 eligible wall programs evaluated 25,817 candidate spans. 17 walls on 15 buildings changed, six with fewer intervals. 38 overhead registrations cleared the gate. Fourteen pitch estimates on eight buildings survived, including two joined ridges. 91 overhead comparisons are available. Fourteen changed meshes were rerendered after the ground-floor and ridge continuity fixes.
* Across 60 buildings and 163 camera views, mean skyline error in pixels (lower is better) was 44.14 blind, 15.45 previous and 14.97 direct. Five camera comparisons improved, 158 tied. The nine older losses against Detail remain. Mean chroma distance on overlap decreased from 8.236 to 8.203. Component support rose for material edges (.5376 to .5667) and windows (.2797 to .2827). Balcony alignment barely changed (.4297 to .4299), entry support stayed at .3571. These measures cannot verify missed objects or roof pitch.
* In the overhead review the remaining roof geometry is too simple, particularly on #259. Continue with connected roof planes, transitions, rooftop rooms and explicit separation of seams from ridges. On the street side, check occlusion by adjoining wings and avoid interpreting enclosed balconies as rows of windows. The fitted 2.7 m projection on #259 is a hypothesis.


### Connected roof trial across two districts, December 18, 2026

**Goal.** Check whether a continuous roof is supported by its upper walls and the available aerial and street evidence. Keep the two surveys in one experiment. Preserve the earlier 91 building camera list so the change can be measured. A visually plausible inference on a hidden face is still a hypothesis.

* District A is `skopje_region_20261218_120750_345353` with 1,066 photographs and 91 targets. District B is `skopje_region_20261218_152913_324959` with 1,237 photographs and 103 planned targets. Both jobs are in the isolated evaluation workspace. The joint review uses distinct survey keys for equal photo numbers. The viewer accepts A #259 and B #17. Originals, manual work and the running survey retain their own paths.
* Hold the earlier A solution and a fresh B solution through the partition stage as baselines. B can borrow A prototypes. Check roof variants with observations from both surveys for matching OSM IDs. Street camera evidence stays in each camera's own projection. The comparison uses a joint donor pool for blind reconstruction. The original A wall fit was frozen before B was available. This is a roof experiment, not a simultaneous bundle adjustment.
* For each hidden target, use its OSM shape, use and height. Exclude its own wall records and block donors sharing a source photograph, capture station or panorama with it. Only use lighting from eligible neighbors for the blind pitch prior. No target street or aerial samples go into the blind mesh. Baseline direct and blind scores share the reference camera. Display missing evidence explicitly and use a separate orbit when there is no suitable image.
* Compute an upper bearing outline from supported walls, projected returns and structural masses. Split stepped roof levels and subtract higher projections before triangulating lower decks. Generate hips and valleys by straight skeleton and test alternative elevations, slopes and a level cover. Test measured ridges in place with individual pitches, continuous endpoints and an adjoining deck. Infer roof rooms from enclosed contours with a shadow edge. Illumination does not uniquely identify pitch. Keep the previous local shift limit and treat ambiguous light breaks conservatively.
* Project the geometry at 1280 × 720 using the library's WebGL mesh. Reject proposed roofs that harm the screened skyline cameras. Try a connected deck behind existing details if replacing the old crown fails, including paired sloping slabs. Estimate local parapet corrections from signed projected residuals with another per-camera veto. Preserve manual models. A deck by itself does not establish a new slope or imply detailed recognition of rooftop features.
* All emitted roof skins require two incident triangles per edge and nonzero triangle area. The skin test applies to each roof section. Full buildings are assemblies of intersecting wall, trim and roof components. The same geometry is available in the Three.js renderer, detailed and simplified GLBs, and collision proxies. The skeleton solver is serial because its library owns process-global IDs. CUDA evidence, GPU projection, parallel profile extraction and threaded asset export remain separate stages. Resume per building from the versioned survey output.

**Measured results.** The joint set contains 7,485 wall observations. Six A targets also appear in B and three B targets also appear in A. In the blind run 176 models borrowed wall patterns and 18 used only priors. Sixteen blind targets drew a wall prototype from the other active district. The direct fit logs one cross-district transfer. Similarity and visibility constraints still limit reuse.

| Group | Planned buildings | With reference photo | With scored skyline | Camera comparisons | Blind | Previous | Direct | Improved / unchanged / worse |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 91 | 68 | 60 | 163 | 40.68 | 15.00 | 14.78 | 17 / 146 / 0 |
| B | 103 | 88 | 65 | 177 | 43.39 | 19.75 | 19.45 | 20 / 157 / 0 |
| Combined | 194 | 156 | 125 | 340 | 42.09 | 17.47 | 17.21 | 37 / 303 / 0 |

Errors are the mean of per-view median absolute skyline differences in pixels at 1280 × 720, lower is better. The baseline for A comes from the actual archived camera rows. They reproduce exactly and average 14.99595, correcting the old written summary. The final direct median across all views is 9.91 px, down from 10.41. Camera checks influence proposal selection, so these are fit diagnostics. The blind test withholds the target's photos and roof samples. Neither test independently measures true roof heights, pitch, window recall or exact architectural accuracy. The roster includes two plan-only B IDs. Keep 38 orbit-only rows and 31 further reference rows without scored skylines outside the camera average.

Of 159 accepted connected surfaces, 127 are decks behind existing details, 15 are pitched and 17 are other level solutions. Thirty-five retain the preceding roof. The 12 localized ridge solutions use 19 ridge segments. Three solutions use stepped bearing elevations. The fitter proposed 150 rooftop enclosures on 38 buildings and corrected 22 parapets in the final set. Validate these enclosures as hypotheses, especially where a shadow could be a dormer, equipment, or an adjacent wing. All checked skins had paired edges and finite nondegenerate triangles. The GLB validator found zero errors and zero warnings in 582 final exports. Chrome reported the NVIDIA RTX 4070 Laptop GPU. The focused unit suite passed 57 tests.

**Regressions and next checks.** The first candidate for A #971 worsened by 6 px even though another view improved. A #89 changed by 0.01 px. Both smaller walls fell below the original screening area. The new primary-camera check includes smaller high-incidence observations and final material rendering. Retain the prior meshes and save the rejected alternatives under `work/connected/review/rejected`. The current result still has nine older per-camera losses against Detail, including A #590, #1034, #52, #181, #275, #286, #553, #330 and #472. Whole-building reversal also loses improved views. Test independent wings and competing camera poses before accepting further roof changes.

A #259 keeps the paired end slabs and tests seven roof features. Its 3.08 px front error coexists with a 23.24 px side error on A #275. The aerial crop still shows larger changes in height and material than the current continuous deck. The B #1236 brick end wall is reconstructed with too many balconies. B #1047 has tall glazed verticals that are currently read as horizontal rows. These should be independent facade evidence checks. Keep context-derived geometry editable and distinguish it visibly from observed geometry.

Review through `start_library_rtx.bat` → Facade Atlas → 3D reviews → `Skopje-194-Connected`. The local comparison index, camera CSV and overview live in `work/connected/review`. The three GLB variants per direct asset live in `work/connected/trial/new`. The evaluation uses isolated checkpoints and does not promote blind drafts to the architectural catalogue.


**Visual audit.** All 194 photo/orbit and overhead pairs were reviewed as contact sheets, with selected examples enlarged and 17 oblique comparisons. Registration was accepted for 38 A and 47 B targets. For the other 109 the overhead panel is an uncertain reference. Thirty-four blind drafts received a donor pitch proposal. On osm_38003256, three localized ridges still leave a continuous surface across what appear to be distinct adjoining roofs with different materials. Next test independent roof sections along street wall seams, including a separate hypothesis that the footprint represents more than one building. The 16:10 street mosaics contain 42 and 35 higher-visibility cases. The full gallery retains all 194.


## Two-district review and reconstruction loop · 18 December 2026

The fixed development set is the union of skopje_region_20261218_120750_345353 (A, 91 buildings) and skopje_region_20261218_152913_324959 (B, 103). There are 194 building records. Keep survey letters with frame numbers and OSM IDs with all notes. Frame numbers alone collide. Do not use any of these examples to claim accuracy on an unseen neighbourhood.

### Camera and part evidence

- Keep a source contact sheet for every OSM ID. The 5,603 building and frame associations include weak lines of sight. They are not independent photographs. The 7,443 face observations include multiple walls per photograph. The first run computed tiled predictions for 5,077 eligible wall observations and independent geometric readings for 816 selections. A camera is allowed to be evidence for one face and inconclusive for another.
- A frame or manifest entry alone never establishes visibility. The automated survey filters support, footprint orientation and projected area and ranks the usable stations independently. A face can have more source angles than shape proposals. Do not average RGB values, depths or segmentation masks across stations. Overlap blending is restricted to patches from one camera. Store all camera references for review.
- Use the locally cached Xpitfire SegFormer CMP model on CUDA. Keep 512 square inputs, 480 content scaled without stretching, broad context plus overlapping tiles on large crops, FP16 inference, and bounded concurrent CPU preparation. Reduce batches on memory pressure. Single-wall and survey segmentation share the tile preparation and aggregation.
- [Ten-facade comparison](../work/volumes/bench/index.html) and [point probes](../work/volumes/bench/point-results.csv) guided this choice. Tiled labels agreed at 146 of 200 sampled points against 130 for native inference. Balcony fronts remained difficult. A low probability can nominate a slab for projection checks but cannot establish it alone. These are exploratory probes on the same scenes used to choose the method.
- Checkpoints separate part predictions, geometric readings, wall candidate trials, projected validation and material votes. Cache keys should change when inference or scoring changes. Reusing the same segmentation for a geometry experiment avoids confounding that comparison with a new mask.

### Review protocol

1. [First inspection](FACADE_REVIEW_194.md) records each primary photo beside a same-camera isolated render, with alternate angles where available. 156 buildings had a review reference in the quantitative pipeline. For the other 38, use weak or nearby views to explain what prevents confirmation. Never interpret a nearby obstruction as an observed facade.
2. [Second inspection](FACADE_REVIEW_194_ROUND_02.md) compares retained geometric priors, blank returns, commercial glazing, canopy exclusions, narrow frame bars, repeated balcony supports and inferred small-chapel geometry. Recheck each candidate against the preceding exported mesh. A specialised assembly may be visually more plausible yet fail skyline validation. Case 165 illustrates the conflict and remains unresolved in the published models.
3. [Third inspection](FACADE_REVIEW_194_ROUND_03.md) revisits all 194 records with competing masonry, service-wall and mullioned infill. Check individual slabs for vertical alignment and projected gain. Replay the accepted comparison whenever the geometry is identical. Re-render and inspect differences, including second views. Treat a clipped candidate and a rejected candidate as different cases.
4. Keep a frozen blind control separate from the direct refit. Never transfer a target observation into its hidden test. Record when a previous blind mesh, observed mask or camera is reused. Repeating the test on these examples measures consistency. Future geographic validation must hold out the entire neighbourhood before selecting parameters.
5. [Component comparison](../work/volumes/round3/comparison.json) uses the union of affected face indices with comparable projected elements, averaged by wall after within-wall station checks. Material error is masked absolute RGB discrepancy. Window, balcony and entrance losses are smoothed overlap errors. All four are lower-is-better proxies derived from the same observation model. Do not interpret them as independently annotated accuracy. Frame divisions and depth can change without affecting these proxies.
6. Keep the 340 fixed skyline measurements across 125 buildings separate. Error is measured in image pixels at 1280 × 720, lower is better. A skyline tie says nothing about wall geometry. Do not promote a mesh solely because the silhouette is unchanged.

### Next failure classes

Prioritise target identity and depth before detail. In the review, a near shed can supply a blue wall to a white high-rise, a farther block can project onto the wrong roof, and a courtyard can disappear between two wings. Collect independent checks for these failures. Track sparse vents on blank ends, entrances under cantilevers, mixed opaque and glazed bays, shuttered windows, dark mansard wraps and changes of height within one plan. A reviewer should be able to pin a source, mark an occlusion or reject a specific assembly without deleting successful evidence elsewhere.


### Fourth experiment and final checks

[Review results, measurements and completion trials](FACADE_REVIEW_194_RESULTS.md) record the fixed-camera comparison. Evaluate a row continuation only with four similar aligned openings and a consistent pitch. For vertical continuation, require a repeated axis and plausible level spacing. Reject intersections, edge overflows, large losses in any one retained observation or a nonpositive mean improvement. Keep inferred openings explicitly identified in the wall program. The fourth experiment examines only the six eligible commercial walls and does not change the read-only third-pass survey. It accepts 13 provisional openings across three buildings. Nine fixed skyline checks tied. The remaining coverage gaps are most conspicuous at the base of 121 and in the tall glazing on 152.
