# Jane Sandanski · family review 01

[Procedure and prior audit](../novo_lisice/README.md) · [103 entries](register.md) · [Source coordinates and frame data](inventory.json) · [Review package](review/osm_279717410_Jane_Sandanski_71A/)

## Population and sampling

Use the saved jane-sandanski-full polygon with latitude first. Match closed building ways by centroid. A second extraction of building areas with PyOsmium from work/learning-500/macedonia.osm.pbf returned the identical 103 IDs. This is coverage of that map snapshot. Later construction, untagged structures and subdivisions remain unverified. © OpenStreetMap contributors, https://www.openstreetmap.org/copyright

The 103 include 88 apartments, three commercial, three offices, three generic buildings, two kindergartens, a retail building, a roof, a church and a school. Keep the two existing Lukoil IDs 410925002 and 410925021 linked across districts. Do not duplicate them. Jane Sandanski 43 and ASNOM 88 have no direct street target. Check adjacent cameras and overhead evidence before contextual inference. Keep both in the survey.

The inventory counts only existing files with a true street flag and matching target. It contains 1,237 records from 20261218_152913_324959, 165 from 20261214_121548_925670, 123 from 20261216_233524_038476, 48 from 20261214_101518_010593 and two from 20261216_161423_050548. View rows give the local filename, camera latitude, longitude, bearing from centroid to camera, panorama heading, pitch and FOV in degrees. Planned coordinates substitute for missing panorama fields. Rank by occupied 45-degree sectors, then frame count. Multiple frames at a position can be nearly identical. Target counts do not measure usable wall area. No indirect sightings from other targets have been adjudicated yet.

## Capitol Mall · Jane Sandanski 71A · osm_279717410

The only tagged retail object is first with seven sectors, 36 frames and 19 distinct recorded coordinates. Its pair of wings flanking a commercial atrium warrants an independent recipe. Preserve the observed retail organization instead of applying the nearby residential sections. The local X axis follows the long frontage towards the southeast. Positive Z faces the boulevard. The OSM rectangle is approximately 74 by 56 metres. Eight tagged levels anchor the hypothesis. Width, depth and storeys are parameters. Window counts, wings, service apron and upper bands are regenerated.

### Review log

- Pass 00 established two full-depth wings, the core and the lower level break. The planned footprint alone overstates the tall volume. It lacks service setbacks, panel changes and signs.
- Pass 01 separated the stepped rear service run and main blocks, added portal frames, alternating cladding, upper railings, storefronts and sign panels. The comparison showed a blank loading wall and roof, a flat side entrance and excessive near-side magnification.
- Pass 02 introduced loading bays, the rear terrace and canopy, roof parapets, equipment, ducts, skylight grid, panel refinements, screens and entry joinery. The west lane camera hypothesis moves six metres outward and four along the building for close views. This is a visual approximation without surveyed control. The upper roof corners clipped in the inspection camera. Side portals still lacked depth.
- Pass 03 removed a 1.5 m strip behind the portal openings, rebuilt the headers and side returns, recessed glazing, added entrance posts and canopy, continued the central deck and moved the overhead camera. The roof comparison is oblique against a north-up source. The raw local L0 crop uses 512 pixel tiles, projection metadata and a 510 pixel window. No image fusion or texture baking.

### Frame observations

- 01, 05, 14 and 16 show the front corner and both levels of the glazed band. The stepped blocks read correctly. The side shop-return joint and dark fascia remain simplified.
- 06, 09, 11, 19, 20, 29, 32 and 34 establish the entrance, twin frames and upper loggias. The sign panels are abstract, the real shop entrances are less uniform and the canopy details are incomplete. The central recess and upper windows need a closer material review. The right edge of 11 is sensitive to camera pose.
- 02, 03, 04, 07, 12, 23, 28, 30, 31 and 35 constrain the portal, corner piers, staggered narrow dark strips and glazed upper band. Vegetation hides much of the ground floor. The portal depth is a hypothesis. The stagger is more regular than in the photos and the rendering lacks reflections.
- 00, 10, 13, 17, 21, 22, 24, 25, 26 and 33 show the opposite corner from the ramp. The structure in the foreground is excluded from the mall envelope. The right wall screen, ramp interface and awning need further review. The lower return reads too uniformly.
- 08, 15, 18 and 27 constrain the low service volume. The rear terrace is under-detailed. Three shutter positions are inferred. Vegetation and trucks obstruct the exact openings. The aerial view supports the roof split, elongated central glazing and two mechanical groups. Vent counts, duct routing, slopes and service heights are estimates. Equipment distribution is too symmetric.

### Verification and decision

The [generator](capitol.py) and [package settings](review/osm_279717410_Jane_Sandanski_71A/recipe.json) define the candidate. A separate process rebuilt the GLB and matched its bytes. 30,636 triangles and 392 glazing targets passed structural and lighting checks. [Sixteen combinations](review/osm_279717410_Jane_Sandanski_71A/checks.json) exercised 54/128 m width, 44/88 m depth, 6/15 levels and 0/4 equipment settings. These are export and channel integrity tests. The DXF contains unculled box outlines in metres on PLAN, FRONT and SIDE layers. It is a study drawing. No live catalog integration, full structural intervention matrix, night appearance sign-off or district release yet. The user approved Capitol visually. The approved Capitol GLB is now published as Jane Sandanski 71A.

```powershell
python -m tools.jane_inventory
python -m tools.review_capitol 0 1 2 3
python -m tools.package_capitol
```

The first two commands use local OSM and image files. Views render with Chrome WebGL on the verified RTX 4070 Laptop GPU. Per-view stamps permit resume on unchanged camera, renderer and GLB. The package checks use three worker threads. For a standalone rebuild run source/rebuild.py in the candidate folder with Python and NumPy. Keep all photos, maps and rendered sheets local in overfittedExports/renders/jane_sandanski. After review, reassess the adjacent ASNOM 68, 70 and 72 apartment buildings for architectural compatibility before grouping them.

## Published building contract

Each approved Jane Sandanski package lives under overfittedExports/3D_data/Jane_Sandanski/osm_<way>_<street>_<number>/. Keep these paths stable across refinements. Use the same stem for its GLB, DXF and fitted JSON. Discover packages via the single-entry manifest.json in each folder. Use the manifest name field for the GLB and osm for identity. Geometry is local Y-up in metres. Convert site.mapped [east, north, yaw] to Three.js position [east, 0, -north] and rotation.y = yaw. Load all primitives with their individual index offsets and materials. The nightLighting mesh extras describe the channel attribute. Zero is unlit. Each other channel is switchable per instance. Source, recipe and checks travel with each package. Exclude review assets and imagery from discovery.

Facade Atlas > Jane Sandanski 3D reads this folder directly and currently uses plain ground and optional footprint outlines. The original Novo Lisice viewer reads only the 93 first-level packages. The two districts share a renderer. The Jane Sandanski button is for published meshes and does not register them as procedural library menu items.
