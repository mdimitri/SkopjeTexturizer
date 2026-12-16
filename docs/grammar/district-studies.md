# Skopje district and building studies

## Reproduce the studies

Open Building Library, choose a building and expand **Large district**. Start with **Simple district**. The first plan places pairs of the selected type at the north and south ends of a green, school and basketball axis. **Full district** builds the openings and assemblies. The selected building is the residential module even if the selection is itself a civic building. Use a residential type for a mixed estate. Street plan in **Neighbourhood** replaces all residential group patterns. Clear it to recover the authored mix. The plot editor reads north up. Changing district discards plot overrides. Save the design before switching.

In **Roof and facade**, select one of the sections from Lisice folded hood to suspended canopy. In **Ground and public space**, the outdoor use overrides garden plots in districts. In single-building mode it adds a yard south of the envelope. A full-size sports ground needs far more room than a house. Return to one building clears the two site modes.

## Reading the evidence

These are 40 original design studies derived from published plans, photographs and comparative research. A study name refers to an experiment. It does not identify a cadastral boundary or certify the design as built. The regional screen included the following groups. Evidence quality varies considerably.

* [Aerodrom competition, 1974](https://marh.mk/konkurs_aerodrom_1974/) describes nurseries, elementary schools and recreation in shared green areas, with community centres drawing people from the boulevard toward the river. That relationship between functions matters more than a random percentage of greenery. [Star Aerodrom](https://marh.mk/stanbeni-kuli-star-aerodrom/) supplies the paired tower and entrance precedent. [Novo Lisiče K3–K5](https://marh.mk/stanbeni-kuli-k3-k4-k5-novo-lisiche-skopje/) and [the tower gallery](https://marh.mk/stanbeni-kuli-novo-lisiche-skopje-fotogalerija/) inform the skyline.
* The [New Belgrade central zone study](https://www.mdpi.com/2073-445X/13/7/906) compares blocks 21, 23, 28 and 30. The [open commons study](https://www.sciencedirect.com/science/article/pii/S2095263522001091) supplies the framework for looking at shared space. Test enclosure, visibility across corners, orientation and the sequence from public pavement to internal green.
* The [City of Zagreb spatial analysis](https://www.zagreb.hr/userdocsimages/arhiva/strategijsko_planiranje/Prostorna%20analiza%20-%20Park%20Novi%20Zagreb%202017.pdf) maps neighbourhoods around the park system, including Kajzerica, Središće, Zapruđe, Siget, Sopot, Trnsko, Savski gaj, Sveta Klara, Sloboština, Travno, Utrina, Jakuševec, Dugave and Hrelić. Use its green corridors and urban edges as comparisons. The map alone says little about individual roofs.
* [Ljubljana’s post-war estate comparison](https://www.mdpi.com/2073-445X/14/9/1707) identifies BS3, BS7, Nove Fužine, Nove Jarše, Savsko naselje, Šiška, Štepanjsko naselje, Koseze, Litostrojski bloki, Prule, Trnovo, Viški gaj, Viško polje, Brilejeva, Kunaverjeva, Draveljska gmajna and Polje. This is a sample frame for comparing housing settings, with economic clustering. It cannot establish specific geometries. [Split 3](https://architectuul.com/architecture/split-3) is the pedestrian street reference.
* [Volkovo kindergarten](https://marh.mk/detska-gradinka-vo-volkovo-koneski-spasevska/), [UKIM](https://marh.mk/univerzitet-sv-kiril-i-metodij-skopje-fotogalerija/) and [Universal Hall](https://marh.mk/univerzalna-sala-stankovi/) motivate sheltered outdoor teaching, strong concrete frames and a rounded assembly space. [Skopjanka](https://marh.mk/stanbeno-deloven-kompleks-skopjanka-fotogalerija/) motivates the contrast between masonry and a dark folded attic. See also the [photo register](photo-index.csv). The roof heights, rib pitch and equipment positions are design variables. A street photograph does not establish a hidden roof build-up.

## Forty experiments

The executable maps are in [districts.py](../../backend/grammar/districts.py). Each row below pairs two tests of the same question. For meaningful comparisons keep the seed, building type, dimensions and street widths fixed, and leave the street plan override blank.

| Design A | Design B | Compare |
|---|---|---|
| Lisice green axis | Aerodrom pairs | Central school between paired towers or terraces |
| School spine | Twin nurseries | One shared school or two smaller local destinations |
| Central sports | Park fingers | Continuous pitches or green gaps in a long edge |
| Tower gates | Civic belt | Landmark pairs or a band of public uses |
| Boulevard schools | Garden courts | Exposure to through traffic and shelter around play |
| Perimeter islands | Corner towers | Enclosed green and diagonal sight lines |
| Open commons | Stepped edges | Cross-block visibility and changing height |
| Parallel frames | Court chain | Repeated long edges and staggered enclosure |
| Gateway square | Civic corners | Retail on the axis or public buildings at corners |
| Split forum | Shared threshold | Faculty forecourt and mixed market approach |
| Linear park | Orchard edge | Green centre and planted perimeter |
| Sports green | Diagonal gardens | Concentrated recreation and distributed green |
| School meadow | Transit grove | Neighbouring schools and planted commercial front |
| Long green | Market green | Depth of green route and distance to retail |
| Field chain | Protected play | Linked pitches and enclosed play space |
| Campus walk | Library axis | Elevated crossing and ground-level public room |
| Workshop row | Garden steps | Active workshop edge and terraced garden |
| Hill courts | Arcade lane | Stepped enclosure and open shop walk |
| Courts and decks | Terrace market | Grade separation and commerce at street level |
| Crossing park | Faculty green | Deck over shared space and deck near teaching |

## Geometry contract and limits

The [split grammar and occlusion work](https://www.peterwonka.net/Publications/pdfs/2006.SG.Mueller.ProceduralModelingOfBuildings.final.pdf) motivates rebuilding façades from resulting edges. The [National Model Design Code guidance](https://www.gov.uk/government/publications/national-model-design-code/national-model-design-code-part-2-guidance-notes-html-accessible-version) is a street hierarchy comparison only. Dimensions in this tool are visual heuristics. No code, accessibility, structural or seismic compliance is implied.

* Reject self intersections and detached cuts. Try shorter depths first. A fit record reports missed interventions. Volumes that leave edited area uncovered can fall back to a continuous envelope. Compact returns have a small panel register. Intentional blind service walls can remain blind.
* Keep the chosen roof free from randomized roof additions. The five section layers are envelope, lights, ribs, flashing and seams. Tiny roofs reduce the number of spans. A concave roof uses an inscribed equipment zone. Inspect party-wall coping and transitions between different heights in perspective.
* Ground detail proceeds from surface to programme, equipment, seating and small fittings. Some programmes have fewer intermediate changes. The deck has opposing stairs and a lower crossing. Pilotis are real geometry with an open strip between supports. Verify supports on thin or curved footprints, entrance access, collision and navigation separately. This prototype does not simulate pedestrians.
* Export uses metres in local XY, positive Z up. Building façade coordinates stay local to each wall. Apply summary.site.base_m once to all prisms when present and extrude an 18 cm soffit immediately below. Site furniture stays at the exported absolute elevation. Each furniture row contains x, y, angle in radians, length, width, height, bottom elevation and preview RGB integer. The matching parts row gives the role and material key. Materials are swatches. The material_intent.by_model_id table gives inferred semantic surface roles such as folded metal, glazing and architectural trim. These are editable defaults. Existing building elements retain model IDs, families and RGB values. Road, grass and walk polygons have an outer ring followed by holes. No textures are baked.
* Tree placement and road clearance use footprints. Furniture, projections and assemblies may still conflict across adjacent plots. A large full district with repeated groups can consume substantial memory. Use simplified mode when adjusting the plan. There is no streamed district export yet.


## Layout families and export

The [Aerodrom competition](https://marh.mk/konkurs_aerodrom_1974/) suggests placing schools and sport between housing groups. The [Karpoš park proposal](https://marh.mk/park-vo-karposh-brsakoska-daskalov-ilievski/) gives a second edge condition where a public path follows the river. Compare the relationship between housing and public ground in [Split](https://hrcak.srce.hr/index.php/en/clanak/154214). These precedents informed the programme sequences and promenade. The shapes, road geometries, garage dimensions and building studies are procedural design hypotheses. They have no surveyed geographic coordinates.

* Try **Shared green ring crest** in Neighbourhood, then choose **Court east** in Streets and shared space. Start with a 16 m shared court radius, three footpath neighbours and twelve parking spaces. The radius is a maximum. The centre moves into available space. High parking requests can exceed the available frontage. Unplaced items appear in the fit notice.
* Try **River ring** in Large district. Clear the neighbourhood street plan to use the district mix. Numbers on the diagram identify the plot selectors. Change a plot to a school, set the outer boundary to river and adjust the district height gradient. Curvature bends the centres, so the orientation and spacing of individual groups still matter. The ridge option orients a boundary to its development. All ground remains flat.
* The 40 original grids are available for comparison. An access network or shared-space override switches to a perimeter road. The 432 new plans distribute eight programme sequences on 54 shapes. The neighbourhood uses those shapes with three skylines and ten spacing presets alongside 160 earlier layouts. Six road families combine with ten entry treatments. A bypass follows the protected envelope of buildings and yards. Verify access, street crossings and turning space by eye. The garages show decks, cores and supports. They have no vehicle circulation simulation.
* **Roof and facade** lets you attach an assembly, select its section and skip bays. Unavailable positions and original observed cells are protected. The 120 operations share a fitting routine. Each combines a host family and a fabrication system. The 896 additional resident choices use eight profiles on 112 compatible assemblies. Sampling chooses a host before a profile so larger inventories do not flood every wall.
* **Save and export** saves a versioned workspace file. Loading regenerates the design from its controls and seed, restores the view and selection, and uses the installed library version. Retain the geometry separately to preserve a fixed design across generator updates. The PNG selector sets the longer edge in pixels and keeps the view ratio. Hardware and browser limits apply.
* Click visible volumes to select or deselect them. Empty ground clears the selection. Binary PLY exports triangles in metres with Y up and RGB vertex colours. Whole scene includes trees, furniture, surfaces and building meshes. Camera, lighting, helper lines, editing history and material semantics are outside PLY. Keep the geometry JSON for model identifiers and material intent. Use full façades before export when those details matter.
