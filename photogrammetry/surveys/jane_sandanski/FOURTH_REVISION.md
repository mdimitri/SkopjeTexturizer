# Fourth inspection-driven revision | Jane Sandanski

> Publication update. The 49 approved packages were published in 65458e9. Review status below records the earlier checkpoint. See [the next batch](CLUSTERS_G_H_I.md).

Scope is the 52 sites already modelled in this district. Of 40 approved exports, 37 have new local candidates. The [paired sites](PAIRED_TOWERS.md) at 45, 49 and 53 had already reached stage 5 from stage 0. No new replacement was made for those three. Twelve more sites remain in review. The register keeps the approval status separate from the revision number.

A baseline does not count as an improvement. The fourth revision is stage 4 for sequences beginning at zero and stage 5 for those beginning at one. Some families have additional preliminary studies. The pre-existing stage numbers and build defaults were preserved. Inspect the new stage explicitly. Geometry based on neighbouring buildings is an inference. Comparing rendered frames cannot establish the true layout behind trees, confirm exact slopes or certify unseen sides. Each inspection used selected views including a top view. Rendering every assigned camera does not mean that every view has useful evidence.

## Review records

- [Families 14 to 17](REVISION_D_14_17.md) cover the 113A assembly, long brick blocks, towers and inner court. The party walls of 113A should be assessed together.
- [Families 11 to 13 and 18](REVISION_E_11_13_18.md) cover ten residential sites including the four brick towers at ASNOM 62, 58, 50 and 54.
- [Brick, core, gallery, frame and family 19](REVISION_F_legacy.md) record twelve sites. ASNOM 68, 70 and 72 required two additional cycles as their first stored study is stage 1.
- The twelve entries below compare stage 3 with stage 4. In the local gallery their sheets show a source or alternate view, then the approved study and the candidate. Survey cameras keep the original per-family pose adjustments. The alternate and overhead cameras use the same poses for both models.

## Individual stage 3 to 4 observations

| Jane Sandanski | Observation and action | Result and limit |
|---|---|---|
| 71A | Camera 11 showed large vertical framed display areas and the model showed thick horizontal red stripes. Replaced the stripes with segmented recessed display glazing, paired coloured reveals and door hardware. Added support for the screen rail and joints across the blank roof deck. | The main front now has darker framed fields. No advertising was reproduced. The service deck still lacks some equipment and its exact routes are unknown. |
| 111 | The oblique facade was too uniformly grey and the roof study lacked the strong parapet perimeter and service traces. Added bronze variation by bay, cap returns and branches off the service run. | The high glazing now varies between bays and the flat roof has a clearer edge. The equipment routing is inferred. |
| 109A | Camera 12 showed finer vertical articulation in the curved glass wall. The roof plan lacked small volumes near the round towers. Added projected jambs following the changing normals, floor edges and louvred enclosures. | The curve has more distinct framing. Apparent glass colour is illumination dependent. The boxes are a plausible reading of the tile. |
| 113 | The central pale roof lantern was almost a solid rectangle in plan. Added raised cross ribs, sill rails, perimeter drainage and a metal edge. | The white strips now read individually from above. Trees still mask the base of the street elevation. |
| 65 | Camera 7 showed differing upper closures and shading. The ground grille and pulls had gaps in their mounts. Added transoms to closed balconies, open side rails and selective fabric covers. Recessed the grille and lengthened the door connections. | The open and enclosed units have distinct profiles. The lower cladding appears brighter in the model than in the shaded capture. |
| 63 | Camera 2 showed a pale, repetitive return. The previous window rows were almost identical and unshaded. Added varying shutter drops, roof seams and a flush intercom mount. | More variation on the side. Actual shutter state and rear balcony alterations cannot be resolved. |
| 61 | The red stepped roofs blended together despite visible outlines in the tile. Added flashing at the high and low ends of each slope, raised seams and revised handgrip contact. | The stepped profile reads better from above. Trees and flare limit the ground-floor comparison. |
| 27 | The right balcony stack lacked the dark interruptions in camera 0. Added two dark split guard inserts, a small shade and segmented enclosure transoms. Extended the garden door pull fixings. | A more varied open stack is visible. The hedge still hides the garden frontage. |
| 29 | The orange screen in camera 1 had no roller housing. The centre of the side roof was too plain. Added the housing, opposite shades and a shallow service cap. Corrected pull depth. | The shade now has a visible head. The cap's function and the precise glass subdivisions are estimates. |
| 15 | The void behind the green roof area appeared too narrow. Widened the slot to 13.3 percent of native depth, shortened the eastern link, added a gutter and local shaft. | The separation is clearer from above. The dark slot is interpreted as open and has no facing windows. |
| 17 | Camera 0 showed individual dark interruptions on the pale end. The roof plan had a narrow dark strip between offsets. Added end sills, shutters, drainage, a staggered link and the widest central opening of these three. | The end no longer has identical window rows. The exact widths behind the front bar remain unknown. |
| 19 | Camera 4 showed a narrow green end with irregular dark openings. The tiled roof has more separation on the red side. Adjusted the link lengths, opened the centre, added a vent and varied the end blinds. | Red roof fields are separated. Backlighting makes paint saturation uncertain. |

At 15, 17 and 19 the prior ground-floor balcony window offset left a gap to the supporting wall. Seated those frames on the wall and added brackets for condensers. At 27 and 29 the garden handle gap was about 22 mm. Hardware corrections were checked again at native size. The box connectivity test does not check every possible collision.

## Local reproduction

From the repository root with the archived survey, satellite cache, project Python and Chrome available, run the following PowerShell commands. Only local review files are produced. Older contact sheets must be present for toggling prior stages.

```powershell
.venv/Scripts/python -m tools.jane_fourth
foreach ($group in "core","gallery","frame","brick") { .venv/Scripts/python -m tools.review_legacy_f $group 4 }
.venv/Scripts/python -m tools.review_legacy_f brick 5
foreach ($fid in 11..19) { .venv/Scripts/python -m tools.family_cycle $fid 5 }
.venv/Scripts/python -c "from tools.family_review import audit; [audit(f,5) for f in range(11,20)]"
.venv/Scripts/python -m tools.jane_revision_review
.venv/Scripts/python -m tools.jane_clusters next12 5
foreach ($fid in 17..19) { .venv/Scripts/python -m tools.jane_roof_check $fid 5 }
.venv/Scripts/python -m tools.jane_revision_gallery
```

Open `overfittedExports/renders/jane_sandanski/revision_four.html`. The stage 5 checks are stored as `family{number}_stage5_checks.json` and the earlier generator checks in `older_revision_checks.json`. The 16 extreme combinations for each candidate exercise the endpoint width, depth, storey and alteration ranges. They validate export and lighting. They do not measure photographic fidelity. The approved data under 3D_data has not been overwritten.
