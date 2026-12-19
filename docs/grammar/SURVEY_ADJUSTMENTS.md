# Editable survey models

A fitted GLB is the fixed reference. An editable library member also needs an address-specific generator and recipe. Keep the original survey data and the fitted GLB unchanged.

## Before adding a survey member

1. Register an independent source and a supported generator in the survey catalog. Keep the OSM identity, address, original dimensions and floor count. Each family member needs its own recipe. Set `spec.neighbourhood` in the building's `library.json` and use distinct family and member keys across surveys. The legacy index compiler is scoped to Novo Lisice. The shared recipe compiler and reviewer discover members from the individual library files.
2. Identify enclosing masses, party walls, access cores, building sections, roof systems, service gaps, and repeatable sections in local metres. Keep source indices distinct from output positions. Source indices select equipment, colours, floor offsets and balcony patterns. Output positions determine exposed ends, adjacency and joints.
3. Choose a section policy. Linear blocks repeat interior sections. Portals preserve the central link between end masses when there is room. A protected core preserves a single landmark or circulation core and changes its bays. Provide a new policy when these cannot represent the building. A survey with a new geometry vocabulary requires generator and component mapping work.
4. Measure the floor pitch, eaves, irreducible dimensions, balcony depth and normal, opening cadence, roof finish and allowed height range. A canopy must retain its open sides. A dome must retain its round section. Record these constraints in the source compiler so recompiling retains the decisions.
5. Compile and validate the rules before registration. The library reads the per-building recipe and rejects missing or invalid adjustment rules. The schema check cannot assess visual quality.

## Edit order

Choose sections before generating the shell. Rebuild the footprint from those sections before editing its edges. Generate storeys and exposed ends from the chosen sources. In the viewer, redistribute bays and balcony assemblies within the remaining width. Slabs, returns, rails and outer glazing share a bearing. Keep projections in metres. Clamp edits which would collapse the core. Preserve the existing roof above unchanged walls, close sections at recesses, and remove host projections inside a joining volume up to its actual height.

When facing walls have a clear line of sight across a narrow slot, suppress openings or balconies on the edited returns. The current starting thresholds are 4.5 m for windows and 8 m for terraces. These are adjustable design heuristics. They do not establish habitability, daylight, structural adequacy or regulatory compliance.

## Release checks

Run the following checks from the repository root in the project environment.

```powershell
python -m tools.compile_novo_recipes
python -m tools.check_novo
python -m tools.check_novo_recipes
python -m unittest tests.grammar.test_survey_sections
node tests/grammar/novo_layout.mjs
python -m tools.review_survey_recipes candidate01
```

The optional visual runner uses Playwright with Chrome and the library's WebGL mesh builder. It saves one JPEG per case in a local revision folder. Use a new label after a code change. Reuse a label after interruption to skip files already written with the same recipe and settings. For a focused comparison add `--only nl_attic --case compound`. Run against a clean baseline label before editing the generator.

Check the exact original mesh and both storey limits. Exercise reduced and expanded spans around section transitions. Include combined edits with resident alterations, kits, trim, altered elevations, setbacks, joins and roof replacements. Check the preview and the final mesh. Inspect each building visually, including its rear, roofs, exposed party walls and tight courts. Compare against the same requested edits on the previous revision. Keep render files local under `overfittedExports/renders`. Track failures with a small deterministic regression case. Passing these cases is evidence for the sampled configurations only.
