# Bato towers · osm_38004600 · supervised cycle 01

**Draft for review.** The current target is the tall tower with a concrete centre facing camera A 382. The other Bato towers remain unchanged. The Datasets and source hashes are in [surveys.json](surveys.json). [Camera registry](views.json) · [Contact sheet](angles.jpg) · [Working GLB](01/tower.glb) · [Generation code and per-floor settings](design01.py)

## Selection and evidence

The existing bato_kuli assets establish the group. In the first two surveys, wall observations with more than 12,000 pixels and incidence above 0.35 give 20 observations from 10 positions for 38004600, 17 from 10 for 38004601 and 11 from 6 for 38004599. The third survey has 4,771 manifest rows and no matching tower targets. Its cameras have not been independently projected. A target name alone cannot establish visibility. This is a joint manifest index, not a reconstruction of the new district.

The 25 candidate frames comprise targeted captures and projections onto this footprint. I rendered 22 with camera records. A 383, 387 and 391 have no associated wall camera in the saved solution. Several frames repeat a station. The contact sheet shows all candidates. [Oblique and context checks](sides.jpg) include A 398, 1216, 385, 392, 371 and 396 in order. In 398 the tower is at right. In 1216 the low shop tower is in front and 38004600 is farther right. The central shop in 396 is also a poor guide to this elevation.

## Reading the long elevation

A 382, 386 and 390 show the same rust upper corner, drooping dark screen, green screens, blue drape and uneven series of enclosed balconies. I counted 15 courses above the base in [separate rectifications](rectified.jpg). The inherited 17-level grid has one extra balcony course. The elevation has a central stair shaft flanked by two shadow slots, a pair of terrace banks, narrow brick utility strips and wide concrete returns. The open and enclosed units change independently on each side.

I replaced the front with its own structural generator. The rear and short facades keep the existing box geometry, scaled vertically as an interim approximation. The new front has 15 individually specified bays per side, deep slabs, fins, separate stair lights, brick service reveals, metal rails, selected condensers, shutters and folded screens. Colours and dimensions are visual estimates. Lower left elements concealed by trees are inferred. Colours are baked into the mesh. The GLB is a geometry draft, without finished concrete textures, weathering or confirmed roof equipment. The frozen upstream metadata describes the input fit. Use the studio field and generated boxes for this revision.

## Visual review

Each strip reads left to right as photograph, frozen baseline and cycle 01. The camera and crop are fixed.

- **A 382**. The mixed materials register better. The two shafts appear as small holes because the recess returns are too bright. The concrete ends widen too far towards grade. The model extends below the photographed entrance.

  ![Front comparison](01/382-crop.jpg)

- **A 390**. The right balcony ordering is recognisable. Modelled balcony undersides hide too much recessed glazing and the blue fabric is too regular. The stair blade should stand proud of deeper, continuous dark slots. The utility strip and the side wall currently read as two separate seams.

  ![Oblique comparison](01/390-crop.jpg)

- **A 386**. The left band needs more differentiation between open railings, half-height parapets and fully enclosed glazing. Its silhouette starts too far left near the base.

  ![Left comparison](01/386-crop.jpg)

- **A 1213**. The broad blank end wall should turn continuously around the corner. The roof edge and vertical fins have different terminations. The side stack is inherited and has not been fitted individually.

  ![Corner comparison](01/1213-crop.jpg)

## Next supervised change

Fit one shared 3D cross-section to the observed outer corners, stair fins and slab ends in the three strongest photographs. Check the camera pitch and ground datum before accepting a height correction. Rebuild the inside returns and service wall as a single folded concrete assembly. Check the angular views before committing the concealed portions. Keep the two siblings out of this edit.

## Reproduction

From the repository root run the following in PowerShell. These commands produce the two render folders from the saved model, image registry and camera settings. The input photographs stay in the local captures directory. The working environment requires Python, the listed packages and local Chrome with GPU acceleration. Use the frozen source archive in a separate directory if the shared viewer changes. The executable geometry definition is design01.py. The inputs are baseline.json and views.json. The renderer is render.py with viewer.js. Browser and GPU differences can affect image pixels.

```powershell
.venv\Scripts\python.exe photogrammetry/studio/osm_38004600/render.py
.venv\Scripts\python.exe photogrammetry/studio/osm_38004600/render.py 01
```
