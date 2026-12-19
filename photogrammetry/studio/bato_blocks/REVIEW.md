# Vidoe Smilevski Bato · eight-block review

Supervised study. No approved geometry export. The 18 December 120750 survey provides the two calibration views per building. All eight address assignments come from the cached OSM way tags. The two other 18 December manifests have no direct targets for these IDs.

The rotated tile crops are 8 display pixels per metre. Roof runs and housings were visually traced. OSM sets the local axes. The fit shares a floor spacing prior and cladding inset, and estimates a constrained translation, width scale, height and camera corrections. Individual runs include manual offsets. Satellite colours are approximate and may include shadows. The upper roof falls and equipment heights are assumed. Rear views use structural symmetry.

## Calibration and visual checks

Median error in pixels on the hand-marked fitting points after conversion to 1280 × 720, lower is better. These are calibration errors only.

- **11** · osm_38004471 · 4 picks · 16.3 px. Tree cover limits lower bays. Horizontal shift hit the bound. [Street](11.jpg) · [Satellite](top11.jpg) · [Both sides](orbit11.jpg)
- **13** · osm_38004472 · 7 picks · 3.7 px. Red storefront is approximate. Ground recess and canopy need refinement. [Street](13.jpg) · [Satellite](top13.jpg) · [Both sides](orbit13.jpg)
- **15** · osm_76449228 · 9 picks · 10.0 px. Roof and paired banks align better than the lower glazing. [Street](15.jpg) · [Satellite](top15.jpg) · [Both sides](orbit15.jpg)
- **17** · osm_76449223 · 9 picks · 14.6 px. Depth shift hit the bound. Satellite and street setback disagree. [Street](17.jpg) · [Satellite](top17.jpg) · [Both sides](orbit17.jpg)
- **19** · osm_76449655 · 11 picks · 5.3 px. Four roof sections are visible. Canopies and screens remain too uniform. [Street](19.jpg) · [Satellite](top19.jpg) · [Both sides](orbit19.jpg)
- **21** · osm_76449221 · 8 picks · 6.0 px. Ochre balconies and red corner strips are supported. Side recess and terrace returns need work. [Street](21.jpg) · [Satellite](top21.jpg) · [Both sides](orbit21.jpg)
- **35** · osm_38004473 · 10 picks · 4.6 px. Check the stepped end and differing attic windows. Width scale nearly reached the bound. [Street](35.jpg) · [Satellite](top35.jpg) · [Both sides](orbit35.jpg)
- **37** · osm_38004470 · 12 picks · 11.9 px. Lower right section is visible. Recess depth and weathered tile pattern remain approximate. [Street](37.jpg) · [Satellite](top37.jpg) · [Both sides](orbit37.jpg)

## Replay

Run review.py in the project virtual environment from the repository root with the repository on PYTHONPATH. This uses the saved fits, local survey, satellite crops and RTX viewer. To recalculate upstream inputs, run tops.py then fit.py before review.py.