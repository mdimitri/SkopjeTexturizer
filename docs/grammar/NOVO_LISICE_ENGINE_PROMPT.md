# Prompt for the game engine team

Implement an importer for the Novo Lisice R03 building set from the SkopjeTexturizer repository. Use the existing engine’s glTF loader, world-coordinate conversion, asset cache, streaming, collision and lighting systems. Deliver working code, tests and a playable validation scene. Preserve the architectural mesh, colours, handedness, scale and orientation of the source buildings.

## Discover assets

1. Read `overfittedExports/Novo_Lisice_3D/index.json` once. Iterate `sites`. Treat each `id` as a string and use `osm_ + id` as the stable building key. Keep `name`, `revision`, `description`, `uncertainty` and `ring`. Replace or hide the corresponding generated OSM shell to avoid duplicates.
2. Resolve `overfittedExports/<stem>/<stem>.glb` using the exact `site.stem`. Never reconstruct names from the address. The GLB is self-contained for static rendering.
3. For validation and metadata, read `overfittedExports/<stem>/manifest.json` as an array. Find the entry whose `name` matches the GLB filename. Check `bytes`, `sha256` and `triangles` at build time. Keep `osm`, `address`, `survey`, `frames`, `method`, `revision`, `description`, `uncertainty` and `attribution` with the asset. Do not execute source scripts at runtime.

## Place each model once

Geometry is local, right-handed, Y-up, in metres. The GLB pivot is intentional. Use unit scale. Do not centre by bounds, fit to the footprint, rotate to the longest edge or normalize the mesh.

Use `site.mapped` as the default world pose. Fall back to `[site.x,site.north,site.angle]` only when mapped is absent or the user requests the saved survey fit. Six R03 buildings have different mapped and saved poses. Do not combine the transforms.

For a right-handed world with +X east, +Y up, −Z north, the reference viewer transform is

```js
const [east,north,yaw] = site.mapped ?? [site.x,site.north,site.angle];
model.position.set(east, groundY, -north);
model.rotation.y = yaw; // radians
model.scale.set(1,1,1);
```

The reference uses groundY = 0. For terrain, derive a single foundation elevation per building. Keep floors horizontal. Add a foundation skirt where needed. For a different coordinate system, first compute the ENU location of any original GLB vertex (x,y,z) using

```text
E = east  + cos(yaw)*x + sin(yaw)*z
N = north + sin(yaw)*x - cos(yaw)*z
U = groundY + y
```

Convert this result through the engine’s normal coordinate mapping. Account for any basis conversion already performed by the glTF importer. Apply unit conversion exactly once. Preserve winding, normals and tangent handedness when changing basis. Use an origin-relative world transform for large environments. The site ring already contains surveyed world east/north metres. Do not rotate or translate it again.

The project uses a local equirectangular projection with origin 42.0° N, 21.43° E and R = 6378137 m. If the engine uses another georeference, convert positions through the following WGS84 coordinates and derive local east and north axes in the destination projection.

```text
latitude  = 42.0  + degrees(N / R)
longitude = 21.43 + degrees(E / (R * cos(radians(42.0))))
```

## Render faithfully

- Import indexed triangles, POSITION, NORMAL, COLOR_0 and TEXCOORD_0. Preserve 32-bit indices and hard-edge normals. Keep vertices split across colour and normal seams.
- Use the supplied opaque metallic-roughness material. Base colour is white multiplied by linear RGB vertex colours. Metallic is 0 and roughness is 0.85. Avoid a second sRGB decode. Ensure the shader actually reads vertex colours in every LOD. The files have no external textures or embedded photographs.
- Keep near-field detail including thin railings, reveals, roof seams and balcony slabs. Stream by distance, cache by asset hash, cull per building, and generate simplified far LODs offline with colour and silhouette preservation. Provide a progress count and an explicit per-building error log.
- Use the world-space ring for coarse collision and minimap outlines. For pedestrian collision at entrances or under overhangs, author simplified proxies. Avoid full triangle collision by default.
- Static GLBs have no baked night windows or procedural controls. If night occupancy is required, use the matching `<stem>.json` boxes as optional tagged local geometry during asset preprocessing. Match glazing tags against `frontend/grammar/novo_mesh.js`. Create a separate emissive mask or material channel for selected glazing and canopy lights. Use deterministic room occupancy and a day/night blend. Never infer all windows from dark paint. Do not draw the full box model on top of the GLB.
- For procedural edits use the address recipes and generators offline, then re-export. Arbitrary mesh scaling distorts bays. CAD, source snapshots, rendered previews, photographs and satellite tiles are unnecessary for ordinary static loading.

## Acceptance checks

Load 93 distinct OSM IDs and 4,950,380 original triangles before optimization. Ensure the renderer has no missing colour attributes or duplicate shells. Test a known anchor, Tehnomarket (`1174836237`), at position (3614.858663, 0, 1509.970969) with yaw 1.323904293 radians in the reference world. Check the asymmetric red entrance portal against the viewer. Overlay transformed footprints and inspect from above and street level. Report missing files, bad checksums, coordinate discrepancies, triangle count, draw calls, GPU memory and loading time.

Use `frontend/grammar/novo_lisice.js` as the placement reference, `backend/geometry.py` for the projection and `backend/facade_atlas/tower_asset.py` for the mesh layout.
