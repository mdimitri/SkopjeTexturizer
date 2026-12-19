# District layouts and parking

Open the RTX library and choose **Districts**, then generate a simplified plan before adding full facades. Under **Large district**, adaptive placement tries rotations on the local street axes, paired placement mirrors opposite groups, and aligned placement follows the plan direction. Repeating rows adds facing bands in plan. It does not place one building on another roof. Reflection changes the plot centres and headings before facade composition so joinery stays readable. The skyline menu changes the relative heights of towers, perimeter blocks and lower courts. A fixed front direction takes precedence over automatic group rotation.

Choose **Streets and shared space → Parking spaces per resident**. The default 0.25 is a modelling choice. It requests one surface space per four estimated residents. Zero requests none. Results count individual bays, including parallel bays and spaces in shared lots. Garage decks are separate. **Inspect street and parking plan** displays the actual north-up rings and markings used by the renderer. Toggle layers to inspect conflicts. Large district statistics use the site including roads and public space as the coverage denominator.

## Population and demand

The [2021 State Statistical Office census, city totals](https://www.stat.gov.mk/publikacii/2022/POPIS_DZS_web_EN.pdf#page=13) reports 526,502 residents and 171,171 households. [Table 22](https://www.stat.gov.mk/publikacii/2022/POPIS_DZS_web_EN.pdf#page=217) gives 14,005,920 m² of useful space in 154,550 occupied dwellings for the City of Skopje. Occupied dwellings and households are different counts. Dividing by households gives 81.82 m² of usable space per household and 3.076 residents per household. These are modern citywide proxies for generated housing. They do not reconstruct historic occupancy.

Sum the union of footprints for each storey band. Exclude district civic and outdoor plots. Treat standalone neighbourhoods and housing plots as residential envelopes, including any mixed-use floor area. Assume 80% of gross area is usable. Estimate households from that area, use the unrounded estimate for population, then round the population to whole people. Round requested surface spaces up. The ratio affects demand while holding the site boundary fixed. Earlier API clients may still request a fixed count with parking when parking_ratio is omitted.

Parallel bays occupy 6 by 2.45 m. Courtyard lots use two rows of 5 by 2.6 m spaces with a 6 m aisle. The allocator samples street edges, alternates among building groups, checks space against protected geometry, and adds pavement around the new bays. Plazas, pedestrian links and building footprints constrain capacity. A reported shortfall is intentional. This is a geometric study model without vehicle swept paths, accessibility certification or legal parking minima.

## Design evidence and verification

[Jane Sandanski / Aerodrom](https://repositorio.iscte-iul.pt/server/api/core/bitstreams/1c24712f-0c0a-4735-a951-9c64f5a02746/content#page=42) informs the emphasis on pedestrian streets, planted courts and traffic separation. Local cached OSM footprints gave a 5.15 m median nearest gap among buildings over 220 m² in 300 m cells above 22% coverage, conditioning on gaps above 1 m and neighbours over 60 m². This is a design reference, sensitive to cadastral segmentation and the selected sample. The 55 m crossing spacing heuristic and the skyline multipliers are design choices.

The RTX launcher enables batched CUDA scoring when available. Worker threads compose independent cells. Polygon distance checks on the CPU decide final clearance. The preview reports generation stages and honours cancellation. Preview generation is interactive and does not checkpoint a partial district. Save a workspace to keep parameters and seed.

Run `.venv\Scripts\python.exe -m unittest tests.grammar.test_urban_fit tests.grammar.test_districts tests.grammar.test_expansion.ExpansionTests.test_street_clearance` to check overlapping floor bands, parking counts, reserved space, street clearance, transformations, and district plan compatibility.


## Angled bays and building selection

Straight access roads can widen to take 45° bays along one side or in a central row. Each 5.0 × 2.6 m bay takes about 3.68 m of kerb length after the first bay. The model reserves a 5.6 m parking strip plus at least 6 m of roadway for side parking, or two 4.5 m aisles around a central row. These are geometric design assumptions, not a local engineering approval. Central rows are attempted first, followed by diagonal side rows, parallel bays and paved lots. If clear land and a straight approach are unavailable the generator can skip a layout.

Single-building previews include access roads and parking by default. To isolate the building, clear **Include an access road and parking for a single building** under Streets and shared space. The viewer then displays potential demand and zero fitted spaces. Click a building to replace the selection, Shift-click to toggle members, and click the ground to clear. The bottom-right panel groups stepped volumes and annexes by building. Gross floor area sums the union of footprints for each floor band. Residential population and demand use largest-remainder rounding so selecting every building reproduces the site totals. Each marked bay is assigned once to the nearest housing footprint with outstanding demand. This is an estimate based on distance, without reserved ownership or walking-route constraints.
