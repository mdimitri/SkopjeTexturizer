# Skopje · two-district reconstruction results

[First visual audit](FACADE_REVIEW_194.md) · [Second audit](FACADE_REVIEW_194_ROUND_02.md) · [Third audit](FACADE_REVIEW_194_ROUND_03.md) · [Street and overhead gallery](../work/volumes/round3/review/index.html) · [Per-building CSV](../work/volumes/round3/review/measurements.csv)

Open **start_library_rtx.bat → Facade Atlas** and select **Skopje-194-Infill** in saved reviews for the third pass. Skopje-194-Volumes and Skopje-194-Surfaces preserve earlier states. The three are read-only snapshots. The fourth experiment below is separate.

## What changed

I inspected 194 buildings across the two districts. Each entry has a same-camera comparison and links to the original photo and angle sheet. I reviewed available angles as contact sheets and used selected angles at larger size. I did not examine each source at full resolution. 38 buildings have weak or unverified street evidence. Occlusion, sparse coverage and incorrect association remain important failure modes.

The first pass tested local 3D wall volumes and refitted materials from camera-specific evidence. The second compared new glazing systems, blank returns, railings and frame divisions. The third tested masonry frames, separated shop and window openings, short service walls and stricter balcony placement. Its 13 changed meshes received a new inspection. The other 181 inherit the preceding observations because the published geometry was identical. Earlier meshes remained eligible to improve.

### Fixed comparisons

Lower error is better for every measure. The first four are model-based diagnostic errors, averaged equally over 84 affected walls on 57 buildings using 324 wall and station observations. The wall list is the union of faces with surface edits in either later pass and comparable elements. The comparison includes retained geometry and frames that do not directly change the overlap mask. It excludes most buildings. These are development results with the same segmentation used to propose and evaluate changes.

| Measure | First | Second | Third |
| --- | ---: | ---: | ---: |
| Observed wall colour error | 0.1562 | 0.1576 | 0.1528 |
| Window overlap loss | 0.7361 | 0.7182 | 0.7078 |
| Balcony overlap loss | 0.6753 | 0.6351 | 0.6186 |
| Entrance overlap loss | 0.4618 | 0.4603 | 0.4529 |
| Mean skyline error across 340 views, px | 17.38 | 17.38 | 17.38 |

[Per-face measurements](../work/volumes/round3/comparison.json) list loss vectors in table order, excluding skyline. From pass two to three the balcony measure improved on five walls and worsened on six. The larger gains outweighed the smaller losses. The average hides real mistakes such as missing balcony columns on 051 and 060. Three walls have worse window overlap and six have worse colour than the first pass, counting changes greater than 0.0001.

The skyline test covers 125 buildings with sufficiently reliable landmarks. The frozen blind predictions averaged 42.00 px. The direct reconstruction had access to the target images. Some checks are reused when geometry is identical. The direct skyline tied on every fixed view after rejection. There is no measured improvement in skyline from these changes. Earlier historical comparisons use a different starting point. The direct meshes for 165 and 176 still have serious problems despite passing that test. The rejected alternatives remain available for [the chapel](../work/volumes/round3/review/rejected/osm_488874782.jpg) and [the brick stair end](../work/volumes/round3/review/rejected/osm_79989357.jpg).

## Fourth experiment · completing occluded commercial bays

I tested all six walls assigned separated commercial glazing in the third pass. Four buildings were eligible. Repetition generated proposals on three. The narrow occupied frontage on 117 did not support a stable extrapolation. Here the panels show the photo, the third mesh, then the completion trial. All new openings are marked as inferred in the model data. The separate comparison avoids silently rewriting the third audit.

All nine [fixed skyline checks](../work/volumes/round4/trial/checks.json) tied the third pass. For 151 the three errors remain 58–65 pixels. The better window rhythm is compatible with a substantial height or camera error. Treat these as review assets. The completion rule is included in future survey fits. The saved third-pass snapshot is unchanged.

- **121 · osm_279717410 · B #1504**  
  One inferred opening passed on a side wall using five camera stations. Eight proposed openings on the main wall failed the projection check. The long entrance glazing and alternating silver cladding still need structural recovery. The side view shows that a large glass panel has replaced the shop sign area.

  ![Mall, third pass and completion trial](facade_review_194_round_04/121.jpg)

  [Second angle](facade_review_194_round_04/121-alt.jpg) · [All angles](facade_review_194/121-angles.jpg) · [Trial GLB](../work/volumes/round4/trial/new/osm_279717410-LOD0.glb)

- **151 · osm_38004666 · B #1045**  
  Eleven inferred openings carry the upper ribbon and two rows of separate windows to the left edge. The improvement is clearest in B #279. The small extra low windows may be misplaced. The sheltered storefronts and projecting canopy still require a distinct ground-floor assembly.

  ![Office, third pass and completion trial from B 279](facade_review_194_round_04/151-alt.jpg)

  [Original reference angle](facade_review_194_round_04/151.jpg) · [All angles](facade_review_194/151-angles.jpg) · [Trial GLB](../work/volumes/round4/trial/new/osm_38004666-LOD0.glb)

- **152 · osm_38004667 · B #1047**  
  One additional opening passes the check across eight stations. It makes little visible difference. The long panes should be joined into projecting glazed shafts, including the angled corner. Tiny disconnected rectangles remain on the solid panels.

  ![Tall glazing, third pass and completion trial](facade_review_194_round_04/152.jpg)

  [Second angle](facade_review_194_round_04/152-alt.jpg) · [All angles](facade_review_194/152-angles.jpg) · [Trial GLB](../work/volumes/round4/trial/new/osm_38004667-LOD0.glb)

## Remaining priorities

1. Correct target ownership and height before accepting more detail. Audit the foreground hut on 156 and the overly tall shed on 109.
2. Fit the void between wings and the return depth jointly with balcony support. Cases 030, 032, 051, 060 and 102 show where isolated rails cannot recover the mass.
3. Fit tall curtain-wall shafts, masonry infill and entrance canopies as connected assemblies. Re-evaluate the blank gaps and unsupported edges on 117, 121 and 152.
4. Reconcile the chapel and brick tower roof profiles with the building use and projected height. Retain the ability to review a rejected type even when the original has better silhouette scores.
5. Freeze these rules before evaluating an untouched third district. Require independent labels for a sample of windows, railings, entrances and wall materials before reporting accuracy.
