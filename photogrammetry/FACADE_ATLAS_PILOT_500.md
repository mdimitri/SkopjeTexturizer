# Skopje Atlas · review of the 500-image pilot

**Verdict.** Keep these as editable candidates. No full model was independently approved or published. A rule can be locally useful on a building that is still missing much of its architecture.

From 500 frames, 275 walls qualified and 84 had detailed discoveries. Of those, 15 met the stronger improvement gate, 23 are review only and 46 kept the original. Another 191 walls had insufficient repeated structure and no convincing family replacement. The 15 were selected for gains over the original discovery. This is a diagnostic comparison on that selected subset. Do not extrapolate it to all buildings.

**Comparing the 15.** The refit beat the existing architectural preview on **2/15**, the best returned library layout on **0/15**, and all returned alternatives on **0/15**. The baseline uses the original unedited source models. No iterative manual optimisation was included.

All numbers are 3D camera error on the same supported pixels at 400 px image width. **Lower is better.** Bold marks the smallest value in a row before rounding. The viewer can prefer a deeper geometry tier over a flat model with a smaller colour error. The Library column is the best of the shortlisted library layouts returned by Fit & propose. Free reading and Hybrid are the other two immutable search outputs. Architecture is the architectural reconstruction preview. Refit applies cross-building rules to the original discovery.

| Frame | Discovery | Library | Free reading | Hybrid | Architecture | Refit |
|---|---:|---:|---:|---:|---:|---:|
| [#6730](../work/learning-500/comparison-1.png) | 39.18 | 26.07 | 24.37 | **23.75** | 33.19 | 37.83 |
| [#7363](../work/learning-500/comparison-1.png) | 36.84 | 30.01 | **25.92** | 27.37 | 35.38 | 35.51 |
| [#5022](../work/learning-500/comparison-1.png) | 33.20 | 23.58 | **21.94** | 22.06 | 29.13 | 32.30 |
| [#4473](../work/learning-500/comparison-2.png) | 28.96 | 22.05 | **20.88** | 24.11 | 27.89 | 28.32 |
| [#8825](../work/learning-500/comparison-2.png) | 38.40 | 28.79 | **25.01** | 25.76 | 37.90 | 37.84 |
| [#7421](../work/learning-500/comparison-2.png) | 35.47 | 29.58 | **25.65** | 27.42 | 33.44 | 35.35 |
| [#7957](../work/learning-500/comparison-3.png) | 30.92 | 20.80 | **18.91** | 21.19 | 28.85 | 30.41 |
| [#8685](../work/learning-500/comparison-3.png) | 37.84 | 34.98 | **31.60** | 39.81 | 37.79 | 37.53 |
| [#4936](../work/learning-500/comparison-3.png) | 43.60 | 24.79 | 23.85 | **23.84** | 40.96 | 42.87 |
| [#5779](../work/learning-500/comparison-4.png) | 20.49 | 14.21 | **12.73** | 12.88 | 19.74 | 20.19 |
| [#8160](../work/learning-500/comparison-4.png) | 30.53 | 21.96 | 20.93 | **20.83** | 27.31 | 30.25 |
| [#5362](../work/learning-500/comparison-4.png) | 29.93 | 17.45 | **15.33** | 16.20 | 27.31 | 29.62 |
| [#11257](../work/learning-500/comparison-5.png) | 38.02 | 19.53 | **17.62** | 17.81 | 34.78 | 37.90 |
| [#8646](../work/learning-500/comparison-5.png) | 27.59 | 20.57 | **18.06** | 19.83 | 26.45 | 27.42 |
| [#11265](../work/learning-500/comparison-5.png) | 37.01 | 29.19 | **25.16** | 29.56 | 33.87 | 36.45 |
| Mean | 33.86 | 24.24 | 21.86 | 23.50 | 31.60 | 33.32 |

## Visual findings

These observations come from comparing the photograph and the two camera-aligned renders. They are review prompts. Other walls, the rear of the building and occluded areas remain unknown.

### [Comparison sheet 1](../work/learning-500/comparison-1.png)

- **#6730** The unfinished frame looks like stacked finished balconies. Do not treat this example as evidence of railings.
- **#7363** The refit changes two central openings. Much of the visible middle elevation is still blank.
- **#5022** Window proportions change. Check the balcony stacks, missing ground-floor shops and rooftop masses.

### [Comparison sheet 2](../work/learning-500/comparison-2.png)

- **#4473** The tree hides some bays. The right edge and shopfronts are still poorly explained.
- **#8825** Check the multiple recessed balcony stacks. The mass appears to extend across the neighbouring building.
- **#7421** An entrance and steps look like a broad glazed shopfront. The dormers and roof pitch are missing.

### [Comparison sheet 3](../work/learning-500/comparison-3.png)

- **#7957** Only a narrow face carries openings. Check the camera and wall assignment before assuming the rest is blank.
- **#8685** The horizontal bands and projecting upper storey need an independent structural model.
- **#4936** Several buildings overlap. Recheck ownership before judging the regular openings.

### [Comparison sheet 4](../work/learning-500/comparison-4.png)

- **#5779** Most visible structure is absent, including the arched sides and central vertical band. A low absolute error hides this.
- **#8160** Most bays are represented by windows. Projecting balconies and the contrasting cladding are largely missing.
- **#5362** The left side is hidden by a tree. The exposed red balcony band reads mainly as flat windows.

### [Comparison sheet 5](../work/learning-500/comparison-5.png)

- **#11257** Deep recessed balcony stacks and the projecting top edge are missing. Window widths change only slightly.
- **#8646** The central balcony stack and rooftop frame need separate geometry. The blue van obscures the base.
- **#11265** The right-hand building has strong projecting balconies and coloured surrounds. Only some repeats survived.

### Review-only examples

[Open three weak cases](../work/learning-500/comparison-6.png). Frame 4840 has a poor footprint-to-photo match, 3228 has little geometric support, and 5105 is heavily occluded. Confirm projection and visibility before making any of these a source.

## Revisit a frame

Open [the RTX Library](../start_library_rtx.bat), choose **Facade Atlas → Saved surveys → 500-image pilot**, select **Learn & refit**, then use **Wall review**. Select the frame, switch between Original and Refit and check camera alignment with Overlay. Save feedback separately from geometry edits. **Reject refit** hides the learned result in later searches. **Exclude as source** prevents the raw observation from voting in a new pass. A verdict does not publish an asset.

The 15 wall reviews also show unedited benchmark scores for these alternatives. Use **Inspect in Atlas → Fit & propose → Compare all** to view the other models. To recompute stored comparisons after a new pilot pass, run `.venv\Scripts\python.exe -m tools.atlas_benchmark` after the normal searches finish. The pilot has searches cached for these 15 walls. The [machine-readable comparison](../work/learning-500/comparison.json) and [implementation plan](FACADE_ATLAS_PLAN.md) retain the numbers and the evaluation limits. Only 2 of 13 detailed held-out walls passed the stronger gate. This pilot is unsuitable as an independent release benchmark because the examples were inspected during development.
