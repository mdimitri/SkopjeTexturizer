# Jane Sandanski / reviews 14 to 16

The previous nine approvals are in overfittedExports/3D_data/Jane_Sandanski. Use `python -m tools.package_capitol --jane 53 49 45 107 77 51 47 101 103` to reproduce those nine packages only. The explicit switch avoids an address-number collision with ASNOM. Package snapshots include the generator, export code, recipe, inventory evidence, and review notes as they stood before publication. The production manifest records the approval. The GLB node is renamed for its address. All other GLB data matched the reviewed assets at publication.

## Current candidates

|Group|Review|Primary evidence and limits|
|---|---|---|
|A|[113A and adjoining sections](FAMILY14.md)|Four OSM ways form one continuous facade. Compare together before judging their party walls. The interior front and rear sections have different storey counts. Unnumbered sections retain their OSM IDs.|
|B|[ASNOM 32, 34, 36](FAMILY15.md)|The brick gable at 32 and satellite roof divisions supply most of the structure. Trees and tall neighbours conceal 34 and 36. A bright brick facade in camera 12 assigned to 34 belongs to another building.|
|C|[ASNOM 116, 112 and 110](FAMILY16.md)|The towers flanking the lower 110 section in frame 0741 are 108 and 112. Address 116 is farther along the street. Compare the lower building at 110 with its adjoining views. Its five-level hypothesis conflicts with the eleven-level OSM value and the original cluster proposal.|

## Reproduce the local review

With the project environment, Chrome, local captures and satellite cache, run `python -m tools.family_cycle 14 1` from the repository root. Inspect each sheet, then repeat for stages 2 and 3. Use the other two workers for 15 and 16 following the same sequence. Models have independent review directories. Resume by rerunning the same stage. Camera, model or renderer changes invalidate the corresponding cached render signature.

Family 14 also renders the whole assembly on every pass using the original OSM centres and a common bearing. Its twelve matched rows are the selected views of the four sections, repeated in context. The first rendering in each row of the street sheet is the assembled site. The second isolates the section. Small differences between camera positions and survey centres affect registration. No pixels from different views are fused.

Family 16 uses extra rows from nearby camera assignments. The family_cycle site_record helper appends those rows to a local copy. The original inventory stays intact. The ten individual final renders cover 120 camera rows including neighbouring assignments and 80 inspection views. These counts include repeated camera positions.

Run `python -m tools.family_review 14 15 16` to compare each of 30 saved GLBs byte for byte with a fresh build and validate GLB lighting across 160 width, depth, storey and resident variants. Run `python -m unittest tests.grammar.test_jane_clusters` for fixture proximity, validity and grouping checks. These are geometry screens. They cannot establish accuracy of occluded details or all intersection clearances.

Run `python -m tools.jane_clusters` to generate street, roof, three-pass and detail sheets in overfittedExports/renders/jane_sandanski. Keep all images local. The ten candidates remain in review.
