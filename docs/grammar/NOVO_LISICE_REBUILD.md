# Novo Lisice survey checkpoint

The 93 address folders in `overfittedExports/3D_data` are the release. Each contains a vertex-coloured GLB, CAD linework, fitted geometry JSON, provenance and a source snapshot. Placement lives in each manifest entry under `site` and `projection`. The GLB contains the independent lighting controls. Each directory includes its own `library.json` and `recipe.json`. The 52 picker families group individual addresses without replacing them.

## Reproduce the release

Use Python 3.12 in a virtual environment. The reference build used NumPy 2.5.5 and Shapely 2.2.0. Run the following in the repository root with the environment active.

```powershell
python -m pip install -r requirements.txt
python -m tools.index_novo
python -m tools.compile_novo_recipes
python -m tools.novo_lighting
python -m tools.check_novo
python -m tools.check_novo_recipes
node tests/grammar/novo_layout.mjs
```

The first two commands after installation regenerate the address catalog and editable recipes. The first check regenerates each model in temporary storage, compares its original geometry and GLB bytes, and exercises the storey limits. The second runs structural and facade variations. The optional Node.js test checks the resize layout. For a single model, run the archived rebuild script from the repository root with an empty destination directory.

```powershell
python overfittedExports/3D_data/osm_38004420_ASNOM_40_156/source/rebuild.py rebuilt
```

The compressed input is JSON containing fitted parameters and pre-detail geometry. Archived research scripts and historical manifests may refer to local photographs and review boards. Those are optional for the release rebuild. Starting a new fit from raw imagery requires separate capture data. Roof finish samples used by the live generators are stored as colour values in each building’s `library.json`. The library can render thumbnails locally. The survey viewer uses a plain ground plane when local maps are absent.

## Editing

Run `start_library_rtx.bat` and choose **Library → Learned from photographed buildings → Novo Lisice**. In Full view, changing width or depth redistributes surveyed openings and adjusts railing counts in the mesh worker. The backing masses follow the plan. Storeys use the address generator within its supported range. Each `recipe.json` records its floor generator and pitch, opening cadence on both axes, balcony spacing, roof parts and local intervention rules. The worker repeats or removes adjacent balcony units with their rails and glazing. Structural edits retain the survey mesh and cut recesses in plot coordinates. New edges, annexes and explicitly replaced elevations use the address grammar. These edits are procedural approximations. Inspect joins, especially where a stepped roof crosses an edited wall. The shipped GLB remains the original fixed model. The status at the bottom identifies the active representation.

Use `python -m tools.novo_lighting --bake` to rebuild from the fitted boxes and refresh the GLB hash, sizes, light counts and standalone exporter. Without the flag the command checks the release without writing files. Local renders and map layers belong in `overfittedExports/renders` and are excluded from Git.
