# Bato tower osm_38004600 · 02 · supervised candidate

Keep 01 intact. For every subsequent cycle inspect the back, both corners, far end and roof from above before review. Include inferred views beside observed comparisons, distinguishing structural symmetry from unknown finishes and apartment alterations.

## Construction and calibration

A single stepped core carries concrete corner returns, recessed loggias, separate slabs, soffits, parapets, rails, glazing, utility strips and shades. The two deep slots beside the stair spine run back about 3.2 m from the outside fins. This is a model estimate. The initial 14-level end put the concrete shoulders too high against the balcony blades. Continuing all 15 residential levels onto the end improved the eave alignment in 384 and 398.

59 manual feature picks across ten images constrain a robust shared shape and bounded individual pose and FOV adjustments. Front reach, end half-width, height and the pitch correction in 382 hit bounds. Depth and absolute scale remain uncertain. Median pixel distance (lower is better) over the 38 picked fin tops extracted from both models was 9.24 on original 01, 6.67 on 01 with adjusted cameras and 2.30 on 02 with adjusted cameras. This is in-sample calibration. The 1216 outer corner still misses by about 40 px and needs a correspondence check.

## Visual review

- [382, 386, 390](02/front.jpg) show the offset between stair glazing and balconies. Concrete now meets the returns. The open decks still read too dark, glazing too uniform and the central slots need more visible utility detail.
- [1213, 385](02/corners.jpg) show the folded blank shoulder. Its width and roof termination still need checking, particularly on the left. The base is mostly hidden.
- [398, 384, 392](02/side.jpg) support the narrow brick core and paired banks. The upper closures are more convincing than the lower ones. The middle white balcony fronts are too muted.
- [388, 1216, 396](02/side2.jpg) reveal the limits of the oblique registration. In 396 the tower behind the nearer building is the target. Its saved camera remains unadjusted.
- [371, 402, 1210](02/partial.jpg) retain original poses. Trees hide most doors and plinth. Do not treat the dark base or glazed bays as established.
- [Orbit](02/orbit.jpg) shows continuous slab lines and returns. Rear and far end use opposite-face structure and hypothetical neutral enclosure sequences. The repetition is obvious. Roof access, parapets and equipment remain uncertain.

22 saved camera solutions rendered. 383, 387 and 391 have no saved wall camera. Duplicate or poorly visible views are omitted from the main sheets. Both model columns use identical cameras and lighting.

## Replay

From the repository root use .venv Python to run register02.py, review02.py, sheets02.py and audit02.py in this folder in order. Skip the first command to retain the saved registration exactly. Preserve the local survey paths in views.json and application renderer dependencies. The archive includes the baseline source snapshot and previous comparison model. Original survey files and environment are external. The exported GLB passed validation with zero errors and warnings. Rebuilding the model reproduced the saved JSON structure.
