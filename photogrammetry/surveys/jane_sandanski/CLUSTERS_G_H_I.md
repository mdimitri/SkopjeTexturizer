# Jane Sandanski and ASNOM | G, H and I

The previous 49 approved packages were published in 65458e9 under overfittedExports/3D_data/Jane_Sandanski. They replace 37 earlier packages and add 12. Three previously published buildings bring the district total to 52. Run `python -B -m tools.publish_jane_revision --verify` to check the approved set. Omitting --verify republishes those 49 packages.

These next twelve are review builds only. The register also has 35 pending sites, two needing context and two shared records. See the building notes for decisions between successive renders.

* [G, family 20](FAMILY20.md) covers 25, 23, 21 and 35. Do not copy the neighboring towers into 23 and 21. Their actual elevations are obscured.
* [H, family 21](FAMILY21.md) covers 83, 81, 79 and 79A. The recipe uses 790 internally for 79A. Its two sides require separate commercial and residential treatments.
* [I, family 22](FAMILY22.md) covers ASNOM 104, 106, 108 and 114. At 106 the footprint conflicts with the overhead evidence. At 108 the estimated eleven levels disagree with five mapped levels. The tower aligns with the footprint from cameras 1 and 6. Trees hide most of 114.

## Reproduce the review locally

Use the repository virtual environment, original survey data, local satellite tiles and RTX viewer. In PowerShell from the repository root run

```powershell
foreach ($stage in 1..6) {
    foreach ($family in 20,21,22) {
        .venv/Scripts/python -m tools.family_cycle $family $stage
        if ($LASTEXITCODE) { throw "Render failed for $family stage $stage" }
    }
}
.venv/Scripts/python -m tools.family_review 20 21 22
.venv/Scripts/python -m tools.jane_clusters GHI 6
foreach ($family in 20,21,22) { .venv/Scripts/python -m tools.jane_roof_check $family 6 }
```

Stage 1 is the baseline. Stages 2 through 5 are the four revisions. Stage 6 is the additional supervised refinement of all twelve. The 259 camera assignments include repeated views and obstructed sightlines. Individual review sheets select three views per address. The audit checks native builds against local render inputs and exercises 16 edited configurations per building. Those checks cannot establish whether a hidden elevation is correct.

Local boards are under overfittedExports/renders/jane_sandanski. Open groups_GHI_6_street.jpg and groups_GHI_6_roof.jpg for the final comparisons and groups_GHI_6_rounds.jpg and groups_GHI_6_roof_rounds.jpg for progression. The footprint sheets place geometry at the mapped anchor. Roof overhangs, height parallax and image offsets affect apparent alignment. Do not interpret the overlays as surveyed ground outlines.
