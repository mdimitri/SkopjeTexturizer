# V2 constants audit

Scope: numeric literals and thresholds in `backend/facade_fitter_v2.py` (about 780 lines containing
non-trivial literals), `facade_detail_v2.py` (107), `facade_volumetrics_v2.py` (138),
`facade_context_v2.py` (85), `facade_shell_v2.py` (58), `facade_validity_v2.py` (19).
Line numbers refer to the tree at the time of writing; they drift as other workers edit these files, so the
function name is given as well. The scan was produced by an AST walk (floats and ints >= 3 per line)
and then read by hand; trivial constants (array indices, 0/1/2, kernel sizes of 3x3, `np.clip` to
[0,255], epsilon guards such as `1e-4`, `max(1.0, ...)` divide guards) are not itemised.
Entries group literals that belong to one decision, so one row can cover several literals.

Classes:

- **A. Physical / architectural bound.** A statement about building geometry that is true across cities
  (storey height range, parapet height, rectilinear walls, minimum door width). Safe to keep.
- **B. Image-dependent threshold.** A gate on pixel statistics (colour distance, edge strength, LSD
  length, activity, visibility ratio). Its right value depends on camera, exposure, resolution and
  facade material, so it is the main generalisation risk and the first target for per-image
  normalisation (percentile based) rather than absolute values.
- **C. Tuned shortcut.** A value chosen by looking at the 11 saved work areas (or one building in
  them): default storey, fixed colour fallbacks, hand-set blend weights, hard-coded fractions of a
  window. These are overfitting candidates; the hold-out tool perturbs a subset of them
  (`tools/holdout_v2.py`, section "Sensitivity").

`tools/holdout_v2.py` can perturb any literal by +/-20% without editing logic files: its `TUNABLES` table names
(module, function, literal) triples and `backend/facade_generalization_v2.literal_overrides` rewrites the named
function's AST at run time, so inline constants need no refactoring. Twelve are registered (see the hold-out report
for the ones that were run).

## 1. Class A: physical / architectural bounds

| Where | Constant | Meaning |
|---|---|---|
| fitter 351-353 `_infer_levels_v2` | 2.2 <= storey pitch <= 4.8 m; levels clamp 1..32 | Plausible storey height; OSM level count is trusted only inside this range |
| fitter 364-365 | levels in [h/4.2, h/2.5], max 24 | Same bound as search range for a periodic floor signal |
| fitter 403-404 `_solve_floor_bounds_v2` | span 0.82..1.42 (top storey 1.18) x nominal | Floors are within ~20-40% of the mean storey |
| fitter 2950-2957 | parapet 0.24 m below roof, thickness 0.46 x 0.14; coping 0.08 m | Parapet 0.9-1.2 m class is realised by `parapet` piece; value is an architectural plausible default (A, with C tint) |
| fitter 2872, 1043, 1478, 3507 | panes by width: <0.9 -> 1, <1.85/1.95 -> 2, <2.75/2.95 -> 3, else 4 | Window module; sash width ~0.5-0.9 m |
| fitter 2864-2867 | window w >= 0.72 m, h >= 0.70 m, aspect 0.45..3.6, h <= 0.88 storey | Smallest believable opening and its aspect |
| fitter 1036-1038 | door: w <= 1.7 m and h >= 1.65 m on ground; storefront w >= 1.4 m | Door/shopfront dimensions |
| fitter 1759-1773, 3491-3507 | door height 2.25-2.30 m, w 1.15-1.65 m; window 1.35 x 1.45 m defaults | Door sizes (A); the default window size is C |
| fitter 2992-3004 | pilaster width 0.28..1.80 m, depth 0.22, cap width 0.55 | Structural pier proportions |
| fitter 2273 | roof/parts length 6.5 m | Max uninterrupted span before a seam |
| fitter 3110-3125 | gap between balcony slabs <= 0.85 m, offset difference <= 0.30 m | Continuous balcony band geometry |
| fitter 2181-2240 `_emit_opening_elements` | frame depth 0.075-0.115 m, balcony projection 0.82-1.15 m, 0.86 default projection, slab thickness 0.088 h | Frame / balcony proportions (A, scaled by element) |
| detail 336-345 `extract_terraces_and_voids` | projection clip 0.55-1.85 m, recess 0.35-0.85 m, parapet fraction 0.22-0.52, thickness 0.14 m | Balcony projection range and parapet |
| detail 203 | balcony projection clip 0.45-1.8 m | Same, from 3D evidence |
| detail 374 | niche recess 0.85-2.2 m, through-void when ground and w >= 2.2 m | Passage / niche depth |
| volumetrics 206-209 `_quantize_offset_m` | step 0.25 m, |max| 3.25 m, dead zone 0.32 m | Relief quantisation (rectilinear walls, ignore sub-0.3 m noise) |
| volumetrics 391, 447, 456, 505 | clamps 3.5 / 2.75 / 1.5 / 1.25 m | Setback and ground-floor recess range |
| volumetrics 303, 587 | sweep offsets -3.5..3.5 m (local sweep -8..5 m) step 0.5 m | Search range for depth |
| volumetrics 619 | quarter-metre snap of offsets | Rectilinear walls |
| shell 42-50 | roof band snap to whole storeys, up to +2.5 storeys, 0.25 m merge | Roof levels quantised by storey |
| shell 241, 264 | recess clip 0.25-2.5 m; opening depth min(1.6, 0.38 w) / min(0.75, 0.22 w) | Depth proportional to width |
| shell 286-287 | tessellation at 6 m x 4 m | Mesh size only |
| validity 14-16 | EPS 1 mm overlap, GAP 12 mm, KEEP 0.40 | Depth-buffer resolution and minimum retained face |
| context 119, 123, 125 (`_sibling_score`) | storey count ratio and height ratio within 0.68..1.48 | Sibling must be similar in size (physical plausibility, A/C) |
| context 223-229 `_transplant_face` | width ratio 0.72..1.38; new element width clamp 0.45..4.5 m | Donor must scale to the target wall |

## 2. Class B: image-dependent thresholds

| Where | Constants | Role |
|---|---|---|
| fitter 171, 183, 192, 195, 291 `_estimate_shift_uv` | min overlap 48/36/32 px, max shift 0.55 m x px/m horizontally and 0.40 m vertically, NCC >= 0.24 and zero+0.03 | View alignment gating |
| fitter 297-299 `_align_and_fuse_views` | per-view gain clip 0.72..1.38; veg weight 0.05; robust rel 42 | Exposure matching between views (image) |
| fitter 359-377 `_infer_levels_v2` | visibility 0.08/0.25, correlation 0.22, lag margin 6 | Floor periodicity gate |
| fitter 396-430 `_solve_floor_bounds_v2` | tol 0.22, edge bonus 16, drift weights 8 and 16, upper span CV 0.16 | DP floor placement weights |
| fitter 449-487 `_estimate_local_wall_background` | luminance percentiles 42/90/45/92, window 1.8 m, step <= 14 px | Wall colour estimate |
| fitter 510-532 `_compute_wall_cue_maps` | CLAHE when median < 95; Sobel scale 0.25; dark cue cap 95; chroma 1.25/0.55; cue mix 0.68/0.32; 0.85 cue weight; foreground gate 0.15 | Opening cue; the mixing weights are C |
| fitter 553-566, 597-605 | greenness 16 / 14 (2G-R-B), luminance percentiles 75/80/20, thresholds 175/158/62/130 | Vegetation and bright/dark frame detection |
| fitter 665-688 `_extract_lsd_profiles` | min line length 5 px or 0.45 m, verticality 0.10, blur 5 | LSD support |
| fitter 746-788 `_fit_clean_wall_materials` | percentiles 18/92, warm gate R-B >= 22 and R-G >= 10, fraction 0.28, neutral 0.38, crown delta 20-28, blue-metal B-R >= 18 | Colour classes (also C: the warm/blue categories) |
| fitter 827-868 | wing delta E 18, wing width 1.8 m, snap radius 0.40 m, symmetry tolerance 0.14 | Vertical colour strips |
| fitter 981-1000 `_detect_irregular_semantic_openings` | opening_prob >= 0.30, min size 0.55 m, fill 0.32 | Semantic gate |
| fitter 1029-1043 | conf clamp 0.30..0.96, confidence floor 0.28, class ratios 0.75 | Opening type decision |
| fitter 1127-1136 | low-texture gate: p92-p8 < 20, grad p90 < 5.5, activity p95 < 14 | Skip bay discovery in featureless regions |
| fitter 1197-1198 | hysteresis hi = max(10.5, min(26, p12 + 0.36 (p85-p12))), lo = max(6.2, min(17.5, p12 + 0.16 (p85-p12))) | Bay signal thresholds (part percentile-adaptive, part absolute) |
| fitter 1216-1286 `_discover_vertical_bays` | mullion gap 0.18 m, min bay 0.42/0.50 m, max single bay 4.5 m, nominal 2.55 m, pier 0.18 m | Bay discovery (mixed A/B) |
| fitter 1367-1409 `_analyze_bay_vertical_profile` | peak activity 12, edge amplitude 4.5, opening mask 8.5 / 0.44 peak, y clip 0.08..0.36 / +0.34..0.92 | Vertical profile |
| fitter 1461-1469 | balcony probability 0.21 / 0.65, parapet lum step 18, ptp >= 32 | Balcony vs window |
| fitter 1537-1640 `_instantiate_bay_openings` | cell visibility 0.45, activity 9, std 14, parapet pixel 0.25, 108 brightness, 130+28 transom, shutter 0.40, run-length filling at 0.40/0.50 observations | Per-floor presence test |
| fitter 1707-1749 | cell visibility 0.85 / std 7.5 for inferred floors; ground floor vis 0.42 | Inference gates |
| fitter 1828-1869 | symmetry correlation 0.42, mirror coverage 0.65, activity 8 | Symmetry |
| fitter 1890-1960 | module y tolerance 0.14, width CV 0.28, gap multiple (k-0.25..k+0.35), coverage 0.62, activity 8.5 | Rhythm regularisation |
| fitter 2106-2121 `_arch_rise` | dark fraction 0.55, contrast 30, rise 0.2..0.85 h, fit 0.07 h | Arched head detection |
| fitter 2282, 2288 | support 0.34, colour disagreement 22 | Piece colour |
| fitter 2343-2364 `_transfer_unobserved_facades` | donor coverage 0.42/0.35/+0.20, fitted 0.26/0.14, ratio windows 0.78-1.28 (opposite) and 0.82-1.22 (adjacent), dot < -0.90 | Donor choice (geometry A, coverage B) |
| fitter 2554-2560 `_skyline_spans` | bg_prob 0.8, fit 0.48, span spread 0.85 | Skyline |
| fitter 2711, 2730, 2773-2786 | vis 0.08, LSD weight 18, opening prob 0.38, IoU 0.28 / 0.38 | Irregular-facade mode switch |
| fitter 2833-2884 | residual opening prob 0.42, min size 0.55 / 0.60 m, pad 0.20 / 0.18 | Residual openings |
| fitter 2906-2934 | clean wall lum 55..238, wall_prob 0.45, opening_prob 0.25, bg 0.65 | Wall material |
| fitter 3036-3095 | spandrel 18, blue edge 0.24, LSD hit 0.08, cornice prob 0.12 | Accents |
| fitter 3248-3314 | coverage 0.40 / 0.45, colour distances 12-65, 18, 22, 24/20 | Colour reconciliation across faces |
| detail 24-52 `divisions` | width >= 14, height >= 10, radius 0.055 w, mid band h/6, score |grad| > 20, LSD dx <= max(1.5, 0.08 dy), dy >= 0.52 h, find_peaks height 0.60 and distance 0.20 w, accept 0.17..0.83 w | Mullion / transom detection (LSD support) |
| detail 166-219 `refine` | ROI coverage 0.62, line match 0.065, gradient 12, glass candidate mean 25..155 and ptp 65 | Per-opening refinement |
| detail 229-237 `material` | pixel count 80/48, brightness 40..248, gain clip 0.86..1.14, percentile 60 | Material sampling |
| detail 262-283 | colour distance 20 for crown | Palette |
| volumetrics 83-108, 126-156 | min 24 px, hole inpaint 3, depth percentiles 4/96, plane fit with MAD floor 0.025 m | Monocular depth normalisation |
| volumetrics 170-190 `_snap_vertical_seams` | min zone 2.4 m, blur 0.35 m, edge score 1 + 1.4 LSD, threshold percentile 86 or mean + 1.15 sd | Seam detection |
| volumetrics 242-260 | visibility 0.14, struct count 96 / 64, bg < 0.45 | Valid evidence |
| volumetrics 317-344 | stereo confidence 0.30, ptp 0.05 / 0.45, mono scale clip 1.5..14, span >= 0.24, 1.6 + 2.8 (span - 0.24) clip 1.6..3.0 | Mono scale to metres (the last is C) |
| volumetrics 380-388, 455, 504 | corr >= 0.72, 1.05 m step, 0.75 m step, 0.70 m | Pyramid / upper setback / ground recess evidence |
| volumetrics 427 | stereo weight (conf - 0.20) / 0.45 clip 0.35..0.85 | Mono vs stereo blend (C) |
| volumetrics 557-619 `local_sweep` | residual scale 0.012, 0.25 / 0.6 clips, bad if 0.48 peak, 0.1 margin, parallax 0.09 rad, sums 40, den 800 | Photometric sweep |
| volumetrics 645 | face pixel count 16000..120000 | Batch GPU size limit |
| context 130-134, 137-144 `_sibling_score` | wall colour dE <= 32, colour penalty 1.1 dE, coverage 0.25 / 0.30, aspect 0.72-1.38 bonus 18, distance 380 m (0.14 per m), 38 per log height | Sibling similarity score (weights are C) |
| context 166 | hidden-region test sample mean < 0.18 | |
| context 305 | colour consensus 45 | |
| context 381-421 | coverage 0.97/0.55, ratio 0.35..3 (score 100 cov - 45 |1-ratio| + 18), relief 0.50 | Donor choice for relief |
| context 449-490 | colour thresholds 20/16/14..55/0.38/0.45/0.55/0.40/18 | Colour harmonisation |
| shell 59, 81 | facade coverage > 0.35 | Roof evidence |
| shell 109 | roof axis alignment < 0.28 | |

## 3. Class C: tuned shortcuts (overfitting candidates)

| Where | Constant | Why it is a shortcut |
|---|---|---|
| fitter 353, 3403, 3413, 2600; context 51; shell 37, 41 | **3.1 m default storey** (`height / 3.1`) when levels unknown | Fixed typology prior, appears 7 times. Should be one module constant, ideally a prior inferred from the building group (section 5) |
| fitter 2928-2930 (`concrete_accent`), 3041; detail 255 | wall tones 0.72/0.76 darkening (`recessed_wall = body * 0.76`, plinth `baseline * 0.72`, shell 246-270 `* 0.72 / 0.58 / 0.74 / 0.82`) | Darkening factors for recesses; physically plausible direction, magnitude tuned |
| fitter 593, 609-620, 632-647, 713, 3226, 3426, 3434; detail 16-17 | fallback colours (218,215,206), (224,221,214), (226,223,216), (196,193,186), (64,68,74), (52,62,74), (205,200,192), (186,182,174); sanitised glass clip 24..148 | Palette defaults used when no evidence. Neutral beige/blue-grey is a regional taste |
| fitter 2181-2240 | all `add_box` depth fractions and heights (0.075, 0.115, 0.82, 0.86, 0.90, 0.92, 0.088, ...) | Hand-made modelling of frame, sash, balcony slab |
| fitter 3040, 3084, 3143-3157 | concrete accent mix 0.45/0.55 with (210,207,200), rib colour 0.80, rib spacing 1.15 m, 28 max | Style assumptions for pilasters, ribs, slabs |
| fitter 3142-3165 | crown ribs when `wall_levels >= 6` and length >= 8 m | Typology-triggered feature (tall tower with crown) |
| fitter 2949-2975 | parapet/coping/planter/trim presence at `wall_levels >= 4`, length >= 9, coverage >= 0.32 | Typology gating by size |
| fitter 3016-3029 | plinth `min(0.15, 0.18 / h)`, ground cornice | Typology |
| fitter 2420-2422 | consensus wall blend 0.75 / 0.25 | |
| fitter 3262-3263 | washed gray blend 0.68 / 0.55 | |
| fitter 1872, 1962 | mirrored / interpolated bay score x0.72 and x0.70 | Hand set discount |
| fitter 1043 | pane count rule | |
| fitter 420-430 | upper span CV 0.16 | |
| fitter 3482 | bay pitch `max(window + 1.15, 2.6)` m used when context fills unseen walls | Region taste |
| fitter 2273 | 6.5 m | |
| context 144 | score weights 100, 0.14, 38, 15 | |
| context 207, 291 | inferred element confidence 0.35 / 0.42 | |
| detail 79-129 `solve_vertical_styles_dp` | transition costs 0.36 / 0.20 / 0.28, emission 0.55/0.60/0.20/0.15/0.05, penalties 0.60, 0.90, 0.95, 0.35 | Hand-set HMM; uses opening class priors |
| volumetrics 342 | 1.6 + 2.8 (span - 0.24) m | Mono scale prior |
| volumetrics 427 | 0.35..0.85 | |
| shell 144 | confidence `min(0.95, 0.55 + 0.40 coverage)` | |

## 4. Observations

1. The class C list is dominated by three groups: (i) the 3.1 m storey, (ii) colour fallbacks and
   darkening factors, (iii) size-gated typology triggers (`wall_levels >= 4/6`, `length >= 8/9 m`).
   None of them reference a building name or id.
2. Class B constants are almost all absolute values on 0-255 or gradient magnitude scales. Where the code
   already uses percentiles (hysteresis at fitter 1197-1198, wall luminance at 449-487) it is
   robust to exposure; the low-texture gate at 1136 (`p92 - p8 < 20`, `grad_p90 < 5.5`,
   `act_p95 < 14`) and the opening-probability gates (0.30, 0.38, 0.42) are not.
3. Several of the same gate values are repeated in three places (storey 3.1, `0.58 <= v0 <= 0.94` crown
   band at fitter 3277/3288, context 68/449, `cornerpil` ptp thresholds 20/22/24). A single named
   constant would make threshold sensitivity measurable.

## 5. Recommendations (not applied; logic files are owned by other workers)

- Hoist `3.1` into one `DEFAULT_STOREY_M`, and the crown band `(0.58, 0.94)` into `CROWN_V_BAND`.
- Replace absolute gates at fitter 1136 and the opening probability thresholds with percentile ratios.
- Derive the storey prior from OSM `building:levels` of the neighbouring buildings in the same region
  instead of a constant.
- Registered `TUNABLES` in `tools/holdout_v2.py` are keyed by function and literal value, so hoisting a constant
  requires only updating its entry.
