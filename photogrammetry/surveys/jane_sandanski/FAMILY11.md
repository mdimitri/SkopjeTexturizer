# Jane Sandanski 107 and 77 | Twin towers and lower infill

Review only. Use family11.build(number, width=None, depth=None, levels=None, changes=2, stage=4).
Lengths in metres, origin at survey centre, +Z boulevard. The level count includes the entrance.
Each OSM polygon encloses two towers, a smaller intermediate wing and a lower connection.
Treating the polygon as a single long residential slab would erase the main silhouette.

|Address|OSM|Width x depth|Local angle|Camera indices reviewed in detail|
|---|---|---|---|---|
|107|osm_1545139495|73.35 x 22.35|35.8 degrees|2, 18, 17|
|77|osm_1545139494|76.95 x 23.85|37.45 degrees|1, 13, 9|

The indices refer to each building's zero-based inventory views. Screened contact sheets of
23 and 19 images respectively, including duplicates and vegetation. The selected photos
and local satellite tiles are compared to three passes in the review sheets. The camera
helper corrects local framing for inspection only. It leaves the export transform unchanged.

## 107

1. Camera 2 resolves the narrow, off-centre vertical stair glazing between two brick uprights,
   loggias on their outsides and shorter pale shoulders. Camera 18 shows both towers.
   I count ten window rows above the ground at the taller section. The first reconstruction
   split the mass, placed the stair and inserted loggias. Comparing the render with camera 17
   showed missing overhangs and an undifferentiated gable. The red roofs were too uniform.
2. Added independent sloped roof solids over the uprights, loggias and stepped outer ends.
   The tile places the strongest red strip on the right half of the western tower. The
   eastern tower roofs are mostly grey. Cut central end-wall slots for terraces and blades,
   using 77 as evidence for geometry hidden at 107. The side view now exposed a missing
   closure below the elevated side cap. Camera 2 still showed too little stair headroom,
   no real doorway and identical balconies.
3. Closed the top slot, added a stepped stair housing, diversely screened and enclosed
   balconies, blinds, stepped glazed entrances and variable bays on the six-level wing.
   Camera 18 still cannot resolve most of the wing behind foliage. The low connection and
   doorway sequence are interpretations. The final review also caught missing windows beside
   this link, restored on the exposed cheeks. Final local review mesh has 35,004 triangles.

## 77

1. Camera 1 supports two towers of the same family. Camera 13 shows the left-biased stair
   glazing, brick bands and alternating enclosures. The first side view was too plain
   against camera 9, which clearly shows the dark central slot between pale flanks.
2. Added the slit balconies, boundary blades and side roof. In this tile both towers
   have a strong red western roof strip. Added independent roof colouring, flues,
   gutters and descending outer slopes. Comparison with camera 9 exposed an open end
   below the top hood. Camera 1 showed too little articulation at ground level.
3. Continued the return wall into the hood, capped the side shaft and added its top window.
   Added recessed lower-wing volumes, rear loggias, glazed vestibules, steps, canopy
   lights, AC units and deterministic balcony screens. Corrected inner-facing window
   placement beside the low junction. Final local review mesh has 35,484 triangles.

## Checks and limitations

Run the following from the repository root to regenerate the sheets under
overfittedExports/renders/jane_sandanski/family11_<number>_<stage>.jpg.

    .venv/Scripts/python -m tools.family_cycle 11 1
    .venv/Scripts/python -m tools.family_cycle 11 2
    .venv/Scripts/python -m tools.family_cycle 11 3
    .venv/Scripts/python -m tools.family_cycle 11 4

Stage 0 is an optional unarticulated loggia control. The default stage was tested
for both numbers at all combinations of default/min/max width (48 to 140),
depth (16 to 36), levels (5 to 25) and changes (0, 2, 4). All 162 cases had finite
coordinates, positive box dimensions and matching triangle and colour counts.
These are structural sanity checks. They do not prove clearance or watertightness.

The two towers retain bounded loggia depths and capped widths. Width changes add
infill and link bays. Deep edits introduce further end windows. Floors repeat by
storey and reduce the infill height proportionally. Pitches, entry detail, rear
openings and individual resident alterations are estimates. Vegetation hides much
of the frontage. The side camera at 77 and the central view at 107 retain perspective
differences. The tile also shows more small roof breaks and patchwork than resolved.
No neighbouring towers outside each OSM object appear in its isolated review render.
No commercial names or signage were added.

## Pass 04 | Roof junctions and resident details

The end-wall slot previously ran under a continuous sloping shoulder roof. That roof
cut through the upper opening. It now stops on both sides of the slot and returns behind
the upper terrace. The separate cap above the terrace remains. Removed the overlapping
rear loggia hood by carrying its roof plane above the rear balcony. Roof seams end at
the edges of their individual sheets after inspection showed excess length in the aerial view.

- 107 has red repairs on the western tower's right rear field and smaller reddish
  strips on the boulevard side. Camera 2 suggests a darker green canopy and a glazed
  entrance below the left brick band. The colour, depth and small fittings are estimates.
  Final local review has 59,832 triangles. Inspect cameras 2, 18 and 17 and close views 31-33.
- 77 has red sections on the western roof bands of both towers with a different
  transition point. Camera 1 suggests a red projecting entrance canopy. Camera 9
  constrains the upper end terrace. Its enclosure and shade state are inferred.
  Final local review has 60,168 triangles. Inspect cameras 1, 13 and 9 and close views 27-29.

Both use separate door leaves and side windows behind railings, varying opaque panels,
return guards and glazing. The additional entrance geometry includes sidelights, transom,
metal canopy cantilevers, step guards and intercom. A roller and two supports now tie each
sun screen to a wall. The attachment screening in tools.check_jane_attachments.isolated
returned no flagged fixtures at native dimensions with changes 0, 2 and 4. Repeated the
162 dimension and mesh checks and compared native stages 0-3 with the previous generator
for exact row equality. All passed. These checks do not certify concealed construction.
