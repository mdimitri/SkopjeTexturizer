# Parallel review of Jane Sandanski buildings

One worker owns one family module and its evidence notes. Use separate processes because the review renderer holds the active site and output path in module variables. Workers can inspect imagery and revise geometry while a different worker has the GPU. The OS file lock serializes browser renders per building. The 4070 Laptop GPU was detected via ANGLE. There is no measured throughput multiplier.

|Review|Addresses|Evidence|Width, depth in metres and storey limits|
|---|---|---|---|
|10|53, 49, 45|[Paired towers](PAIRED_TOWERS.md)|16-48, 18-40, 5-25|
|11|107, 77|[Twin towers and links](FAMILY11.md)|48-140, 16-36, 5-25|
|12|51, 47|[Low blocks](FAMILY12.md)|14-48, 14-40, 3-18|
|13|101, 103|[Stair towers](FAMILY13.md)|16-70, 14-45, 4-30|

Use the project Python environment from the repository root with local survey photos, satellite tiles, inventory and Chrome. For families 11-13 run one worker per number, starting with `python -m tools.family_cycle 11 1`. Change the first argument per worker. Inspect the resulting sheets individually, record discrepancies, revise the recipe and rerun with the second argument 2, then 3. The first two passes select three source cameras and eight diagnostic views. The last pass renders all inventory rows and the same diagnostics. Rows may be repeated or obscured. Compare visible portions separately. Preserve camera corrections in review space. Rerun earlier passes if a shared edit changes their output. Matching frame signatures allow resumption.

Run `python -m tools.family_review 11 12 13` for the four-thread audit and combined boards. It compares all 18 native GLBs with fresh builds, checks for distinct payloads across passes per address, and validates lighting on those plus 96 variants combining the table limits with 0 or 4 resident changes. Check familyNN_checks.json and review_11_12_13_{street,above,rounds}.jpg in overfittedExports/renders/jane_sandanski. Satellite and model panels use local orientation and independent image scales. All six final passes together cover 105 camera rows and 48 diagnostic views.

Review files stay local. Keep production packages unchanged pending family approval. A successful export and lighting check does not demonstrate physical clearance or establish which details are hidden behind trees.
