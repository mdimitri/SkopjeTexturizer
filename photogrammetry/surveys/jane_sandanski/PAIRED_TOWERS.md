# Jane Sandanski / family 10 / review

|Address|OSM|Selected camera indices|Final triangles|Window controls|Evidence and changes|
|---|---|---|---|---|---|
|53|127328380|3, 1, 7|27180|307|[Arched approach and green roof return](PAIR53.md)|
|49|127328372|11, 8, 2|32436|333|[Glazed commercial base and stepped metal roof](PAIR49.md)|
|45|127328368|2, 1, 11|31524|340|[Asymmetric cornice and shaded balcony](PAIR45.md)|

Each address represents one building with paired masses. Cameras use the inventory order, starting at zero. Local review pose offsets live in tools/review_paired_towers.py. They do not change survey coordinates. The renderer isolates the subject, so trees and foreground structures visible in the photographs disappear. Check the visible roof edges and bay counts before interpreting the exposed lower floors. The trees at 45 hide most of the front. The exact rear enclosures, depths, service equipment and roof slopes remain estimates. At 53 inspect the raised seam on top of the lift room. At 49 check the shop depth and its end return. There is no commercial lettering.

## Local review

Run from the repository root with the project environment, Chrome, local inventory, captures and satellite cache.

1. Run `python -m tools.review_paired_towers 0 1` for the shared studies.
2. Run `python -m tools.pair_cycle 53 2` and inspect cycle53_2.jpg. Repeat for passes 3 and 4, then repeat for 49 and 45. The paired_towers module routes the three later passes to the individual address recipes.
3. Run `python -m tools.review_paired_towers 2 3 4` to assemble the group sheets. Cached frames are reused when camera, scene and GLB match.
4. Run `python -m tools.verify_paired_towers` to compare each of 15 native builds byte for byte with the review GLB and check distinct geometry payloads per stage. The other 48 checks combine both limits for width, depth, storeys and resident changes. Inspect paired_towers_checks.json under overfittedExports/renders/jane_sandanski.
5. The checks cover GLB generation and lighting channel consistency. They cannot establish accuracy of inferred elevations or rule out every intersection. Keep review GLBs local until family approval.
