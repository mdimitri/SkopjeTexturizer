# Geometry checks for Skopje façades

## What the fitter can infer

Each wall has its own horizontal axis and a vertical axis in metres. A right angle in these coordinates usually looks oblique in a camera image. Inspect geometry using the local wall coordinates or a frontal orthographic view.

1. The existing camera and visibility stages supply rectified, weighted samples. Visibility masks must exclude other buildings and foreground objects. Rejecting a view is safer than treating missing samples as black paint.
2. The layout pass respects supplied storey counts. Where absent, a reviewed pitch can seed the count. Otherwise the automatic detector compares signed horizontal edges at the same horizontal position across three storeys. It requires support in at least three of six strips and a clear winner over competing periods. Weak evidence retains the height estimate. The floor boundary solver limits abrupt changes in storey height but allows a taller ground floor.
3. Keep floor boundaries separate from the pieces created by recesses, projections and changes in paint. Within floors, group nearby centers of compatible elements. Across floors, also require similar width and a common plane. Limit the total spread of each group to avoid chaining unrelated openings. Raster candidates retain fractional coordinates after detection.
4. The optional reviewed path estimates dimensions from opposing edges. It keeps folded bands and strongly clipped shapes. Measured window rows can straddle provisional floor boundaries. Only closely matching heights vote together. A shutter can follow its parent window.
5. In hidden bays, use matching rows and columns when they are well supported. Reviewed copies can use a local storey pitch when two or more gaps agree. Inferences retain their provenance. A visible blank wall is useful negative evidence.

## Why local constraints

[Müller et al.](https://peterwonka.net/Publications/pdfs/2007.SG.Mueller.ImagebasedProceduralModelingOfFacades.print.pdf) describe hierarchical subdivision into floors, tiles and elements. [Riemenschneider et al.](https://www.varcity.ethz.ch/paper/cvpr2012_riemenschneider_lattice.pdf) use irregular lattices to accommodate different spacings. [Koziński et al.](https://openaccess.thecvf.com/content_cvpr_2015/papers/Kozinski_A_MRF_Shape_2015_CVPR_paper.pdf) model two-dimensional alignment, occlusions and irregular boundaries jointly. The implementation uses bounded local groups and masked evidence. It does not implement the papers' full optimization procedures.

## Extending beyond apartment blocks

* **Camera and plane errors.** If many stacks lean in the same direction before correction, compare the underlying image lines and feature tracks across cameras. Test a shared pose or wall-normal update on independent tracks. A locally straight window cannot validate the camera or the absolute depth.
* **Recognition.** Automatic color rectangles are weak class labels. Evaluate a semantic proposal model on local examples before allowing it to drive geometry. The [high-resolution façade dataset](https://www.sciencedirect.com/science/article/pii/S2352340925006742) covers windows, doors and foreground classes. Balconies, shutters, air conditioners and shopfronts need additional local examples. Feed proposals as polygons with class, confidence, camera ID and occlusion mask upstream of plane intersection. Require agreement across views before treating a shape as a recess.
* **Building types.** Separate commercial ground floors, stair cores and roof setbacks from apartment stacks. For halls, historic arches, glass curtain walls or irregular houses, preserve ambiguity. Do not extrapolate a residential grid from a single opening. Curved walls need separate surface models.
* **Validation.** Reserve entire buildings and neighborhoods before tuning. Score floor counts, sill and lintel elevations, stack drift in centimetres, edge angle error in degrees, depth errors, corner crossings and duplicate openings. Hide known regions to measure completion separately from visible detections. Report results by building type, incidence angle, distance and occlusion. Record the fraction that falls back to simple walls. A low angle error measures regularity only. Surveyed dimensions or independent views are needed to establish physical accuracy.

Run `.venv/Scripts/python.exe -m unittest discover -s tests` for the synthetic geometry regressions. Use a fresh reconstruction to populate `floor_edges_v` on older saved buildings.
