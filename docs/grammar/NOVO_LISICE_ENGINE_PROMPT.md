# Prompt for the game engine team

Implement an importer for the Novo Lisice R03 building set from the SkopjeTexturizer repository. Use the existing engine’s glTF loader, world-coordinate conversion, asset cache, streaming, collision and lighting systems. Deliver working code, tests and a playable validation scene. Preserve the architectural mesh, colours, handedness, scale and orientation of the source buildings.

## Discover assets

1. Enumerate `overfittedExports/3D_data/osm_*/manifest.json` at import time. Each folder stands alone. No district index or network service is required. If the engine cannot enumerate packaged files, generate its asset registry during the build.
2. Each manifest is an array containing one asset. Set `asset = manifest[0]` and `site = asset.site`. Load the sibling file named by `asset.name`. Use the string `asset.osm` as the building key. Keep `address`, `revision`, `survey`, `frames`, `method`, `description`, `uncertainty` and `attribution`. Validate `bytes`, `sha256` and `triangles` at import time. Replace the corresponding OSM shell to avoid duplicates.
3. Use `asset.projection` and `site.mapped` for georeferencing. The GLB alone is sufficient for local mesh rendering and independent light control. The manifest supplies placement. The sibling fitted JSON, library data, recipe, DXF and source are optional for runtime. Never execute source scripts in the game.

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
- For procedural edits use the address recipes and generators offline, then re-export. Arbitrary mesh scaling distorts bays. CAD, source snapshots, rendered previews, photographs and satellite tiles are unnecessary for ordinary static loading.

## Switch individual windows at runtime

Use the single indexed GLB mesh. Preserve its custom scalar attribute at import. Ordinary glTF viewers display the daytime appearance. Implement emission in the game shader. Do not generate individual point lights, separate materials or separate draw calls for every opening.

1. Read `info = gltf.meshes[0].extras.nightLighting` from the GLB before engine conversion. Version 1 has a single control channel named by `info.attribute`, normally `_WINDOW_ID`. The two open filling-station canopies use `_FIXTURE_ID` for lamps. Read `primitive.attributes[info.attribute]` as an accessor index, including index 0 if encountered. Some loaders lowercase custom names.
2. Each vertex has one non-normalized float32 SCALAR with an exact integer value. Zero is permanently dark. IDs 1 through `info.count` are local to this building. Every triangle has a single shared ID across its three vertices. Keep the ID when splitting or welding vertices and preserve channel boundaries in LODs. Never interpolate different IDs. If the importer drops custom attributes, copy them into an unused mesh stream before optimization.
3. `info.targets[id-1]` is `[firstVertex, tag, x, y, z]` in local GLB metres. The matching original 24 vertices belong to this opening, as given by `info.verticesPerTarget`. The range is only valid before vertex reordering. Use the centre for gameplay selection or read a hit triangle's attribute. A switch controls one modeled opening, which may contain several panes. These are not verified apartment or room IDs.
4. Allocate a per-instance state buffer of `count+1` entries, initially zero. Key saved state by building instance, OSM ID, GLB hash and light ID. Store brightness per ID in a GPU buffer or a nearest-filtered, linear R8 texture. Use an instance-specific base offset if sharing a buffer. Allow deterministic occupancy plus manual overrides. The following illustrates a shader using normalized brightness.

```glsl
// Vertex shader
flatLightId = uint(round(inLightChannel)); // flat uint varying
// Fragment shader
float on = flatLightId == 0u ? 0.0 : brightness[instanceBase + flatLightId];
emissiveLinear += nightBlend * intensity * emissionLinear * on;
```

Read `emissionLinear` from the mesh lighting metadata. Add emission in linear space before tone mapping. Preserve original vertex colours and normals. Set nightBlend to 0 for daytime and 1 for full night. Expose `setLight(instance, id, brightness)`, validate the index, and update just the relevant state entry. A single ID toggle must not affect other openings or other instances. Use the project survey viewer's `lightMaterial` in `frontend/grammar/novo_lisice.js` as a working example.

## Acceptance checks

Verify 20,341 glazing controls across 91 buildings and 20 lamp controls across 2 canopies. Toggle two neighbouring IDs independently, verify ID zero remains dark, and check two instances of one building can have different lighting. Confirm daylight matches the original.


Load 93 distinct OSM IDs and 4,950,380 original triangles before optimization. Ensure the renderer has no missing colour attributes or duplicate shells. Test a known anchor, Tehnomarket (`1174836237`), at position (3614.858663, 0, 1509.970969) with yaw 1.323904293 radians in the reference world. Check the asymmetric red entrance portal against the viewer. Overlay transformed footprints and inspect from above and street level. Report missing files, bad checksums, coordinate discrepancies, triangle count, draw calls, GPU memory and loading time.

Use `frontend/grammar/novo_lisice.js` as the placement reference, `backend/geometry.py` for the projection and `backend/facade_atlas/tower_asset.py` for the mesh layout.
