# Parallel review of Jane Sandanski buildings

One worker owns one family module and its evidence notes. Use separate processes because the review renderer holds the active site and output path in module variables. Workers can inspect imagery and revise geometry while a different worker has the GPU. The OS file lock serializes browser renders per building. The 4070 Laptop GPU was detected via ANGLE. There is no measured throughput multiplier.

|Review|Addresses|Evidence|Width, depth in metres and storey limits|
|---|---|---|---|
|10|53, 49, 45|[Paired towers](PAIRED_TOWERS.md)|16-48, 18-40, 5-25|
|11|107, 77|[Twin towers and links](FAMILY11.md)|48-140, 16-36, 5-25|
|12|51, 47|[Low blocks](FAMILY12.md)|14-48, 14-40, 3-18|
|13|101, 103|[Stair towers](FAMILY13.md)|16-70, 14-45, 4-30|

Use the project Python environment from the repository root with local survey photos, satellite tiles, inventory and Chrome. For families 11-13 run one worker per number, starting with `python -m tools.family_cycle 11 1`. Change the first argument per worker. Inspect the resulting sheets individually, record discrepancies, revise the recipe and rerun with the second argument 2, then 3 and 4. The first two passes select three source cameras and eight diagnostic views. The third and fourth passes render all inventory rows. The fourth adds three close-ups per address. Rows may be repeated or obscured. Compare visible portions separately. Preserve camera corrections in review space. Rerun earlier passes if a shared edit changes their output. Matching frame signatures allow resumption.

Run `python -m tools.family_review 11 12 13` for the four-thread audit and combined boards. It compares all 24 native GLBs with fresh builds, checks for distinct payloads across passes per address, and validates lighting on those plus 96 variants combining the table limits with 0 or 4 resident changes. Check familyNN_checks.json and refined_11_12_13_{street,above,rounds}.jpg in overfittedExports/renders/jane_sandanski. Satellite and model panels use local orientation and independent image scales. All six final passes together cover 105 camera rows and 66 diagnostic views.

Review files stay local. Keep production packages unchanged pending family approval. A successful export and lighting check does not demonstrate physical clearance or establish which details are hidden behind trees.

## Coordinated refinement before export

Use the paired towers instructions for stage 5 and the other three family modules for stage 4. Run `python -m tools.jane_refinement` after rendering all nine buildings. It writes jane_nine_street, side, roof, changes and detail JPEGs locally. Street and side panels use the same camera for the prior and revised stages. Vegetation, vehicles, ground context and neighbouring buildings are omitted in the model panels. Check the separate close-ups for changes hidden at street distance.

Run `python -m tools.check_jane_attachments` to screen for isolated fixture groups. The first screen identified detached shades on 53, 45, 107 and 77, and pulls on 51, 47, 101 and 103. After support corrections the screen returned no flags on all nine at native settings and at simultaneous minimum and maximum dimensions with changes set to 4. It uses bounding boxes with 15 mm tolerance and conservative bounds for rotated parts. It excludes custom roof triangles and does not establish collision-free or watertight geometry. The lighting and export audit is separate.

The individual family notes distinguish photographic evidence from inferred details. Prioritize review of the roof breaks above the linked towers, concealed shop and entry depths, and the largely inferred lower floors at 103. No production package was changed for this review.
