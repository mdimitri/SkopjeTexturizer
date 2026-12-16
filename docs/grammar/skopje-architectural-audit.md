# Would a Skopje resident know this building?

Architectural and reconstruction audit · 16 December 2026 · checkout b57ee24

**Keep the grammar. Change the next milestone to recovering a particular address from incomplete views.** A repeatable bay, an editable hierarchy, provenance and a generic escape hatch are valuable. The weak link is deciding which parts belong at this address, especially around the corner. Increasing the candidate count alone gives the matcher more ways to be confidently wrong.

I would pitch this internally as a procedural authoring system with a promising apartment-block fitter. I would decline to promise unattended reconstruction of arbitrary Skopje buildings. A hidden courtyard cannot be uniquely recovered from a street photograph. A system that can represent any building should let an artist correct any part, including a one-off mesh, without losing the automatically recovered parts.

## What actually reached the saved models

I inspected the grammar, resolved the 79 recipes including inheritance, counted the existing fit trees and recognition rankings, and reviewed the [22-building comparison](../../cache/grammar/22-grammar.jpg). This is a snapshot of local cached results, not a fresh city survey or a rerun of fitting. Cache links require this workspace. The [CSV](city-recipe-audit.csv) lists every new recipe. The older 17 are outside its scope.

| Question | Finding | Consequence |
|---|---|---|
| What does 96 mean? | 17 v1-derived presets and 79 authored recipes. The [recipe file](../../backend/grammar/data/80_city_presets.json) identifies only 18 and 19 as seen in the local photos among the new recipes. | Each recipe is a hypothesis until matched to examples. A preview proves that it draws. |
| What can compete? | 43 of 79 pass the [clean fitter](../../backend/grammar/fitter.py) housing class check before floor and layout constraints. The city candidate path suppresses volumes. 15 recipes define volumes. | A good preview of a podium or setback does not establish that the fitter recovers it. Separate massing selection from wall scoring. |
| How complete are elevations? | 58 have side rules. Only the gallery slab and petrol canopy have back rules. [Composition](../../backend/grammar/compose.py) defaults missing roles to front. | 77 recipes fall back at the rear. Even adding 77 backs would leave the separate unseen-wall borrowing path unchanged. |
| What won? | Of 70 [cached fits](../../cache/grammar/fit), 61 took the v1 recognition path, five used terraces and four were redesigned. Across all trees I found three explicit `from_preset` tags, all older families. **Zero tags named a new city recipe.** | This measures traceable use in this run. It cannot rule out indirect influence or predict performance elsewhere. |
| Does retrieval discriminate? | In [41 separate rankings](../../cache/grammar/recognise.json) the median first–second gap was 0.013 using stored rounded scores. 16 gaps were ≤0.010. New recipes led 13 times, including three department stores and two palaces. | Scores are not probabilities. This broad diagnostic differs from production filtering. Do not remove the filter globally. |
| What does the studio expose? | The [grammar routes](../../backend/grammar/api.py) provide catalog and preview. The [batch runner](../../backend/grammar/run.py) works on saved buildings. | The missing workflow is selecting a real footprint, comparing alternatives against its photos, locking edits, saving and verifying the game export. |

CSV method — for each resolved recipe, check class membership in HOUSING, presence of role specifications and plan, count explicit volume entries, count first places in the separate ranking and recursively count matching preset tags in saved trees. A blank plan uses the default. Class eligibility is not a successful fit.

### A metric that can mislead you

In the saved redesign for **Aerodrom 38003209**, one wall was assigned a preset and three were borrowed. The log still says 1.0 library. [explained()](../../backend/grammar/holdout.py) excludes borrowed cells from its denominator and examines the first volume. A generic untagged cell can count as read. **Do not present this as observed coverage.** Report exposed surface area across all volumes, remove internal contacts, then split it into observed, inferred, borrowed, generated and unresolved. Track photo visibility separately from design source. A manually selected preset can be well observed.

The [recorded evaluation](PROGRESS.md) on 127 photos of 53 buildings gives the following results. Higher is better.

| Output | Edges | Openings | Colour |
|---|---:|---:|---:|
| v1 | .187 | .329 | .505 |
| Raw reading | .209 | .370 | .482 |
| Tidied everywhere | .174 | .289 | .478 |
| Final | .172 | .319 | .479 |

The strongest signal worth preserving is the raw opening layout. Tidying loses 0.081 on that proxy. Compare proposed regularization against high-confidence opening centres and reject changes that erase strong evidence. The final result trails v1, but v1 saw held-back images, thresholds were tuned locally, 108 photos were unchanged and the delivered terraces were not tested as terraces. This cannot establish a fair winner. The [other cached experiment](../../cache/grammar/holdout_3.txt) recovered the exact floor count on 14 of 32 when hidden, within one on 27. One missing floor can shift an entire stack. Keep competing counts until the roof and ground are located.

### Three visual tests to keep in the studio

* **Novo Lisiče 127317977** — the long mass, upper interruptions and repeated bays already carry identity. Preserve this as a regression control. Check whether a local can distinguish it from the next similar block using entrance spacing and roof breaks.
* **Tri Biseri 44660204** — the rectified photo shows curved openings, strong horizontal signage and an open-looking base. The kept design shows a regular dark grid on a pale box. Trace the arch profile, depth, sign rectangles and pedestrian opening before spending time on surface noise. Verify the photo-to-footprint association first. The area name alone does not identify a tower.
* **Vlae 134206392** — the new mass steps down, a genuine improvement. The photograph reads as white horizontal ledges interrupted by a deep central vertical cut. The result reads as vertical grey strips and smaller punched openings. Lock the cut, continuous slab edges and return depth across volume boundaries. Compare from the actual camera and both oblique approaches.

## Architectural evidence translated into library work

The following are proposed modelling rules. The links document examples and historical context. They do not establish citywide frequencies. Priorities reflect expected recognition value and gaps in this sample.

### 1 · Estates and their alterations

**Star Aerodrom.** [MARH’s tower study](https://marh.mk/stanbeni-kuli-star-aerodrom/) includes a ground plan and entrance views. It describes grouped towers as orientation points, shared green space and double-height entrance porches framed by concrete columns. The library has many tower faces and surroundings. Add an estate record with sibling footprints, relative rotation, shared approach, porch void and column spacing. Transfer the underlying grid between verified siblings while keeping glazing, paint and shop changes individual. Check [Tri Biseri tower photographs](https://marh.mk/stanbeni-kuli-tri-biseri-aerodrom-skopje-fotogalerija/) separately before assuming a common family.

**City Wall / Градски ѕид.** Compare the [slab](https://northmacedonia.architectuul.com/work/city-wall-slab/) with [tower B](https://northmacedonia.architectuul.com/work/city-wall-tower-type-b/). The archive distinguishes 24 m horizontal blocks and 45 m B and M towers. Use those as reference scales, never hard-coded parcel heights. Split the curved mega-slab concept into a chain of real segments, separate B and M plans, end joints, commercial edges and pedestrian gaps. Fit the skyline sequence along the drive. Verify each built base against photographs before adopting features of the original proposal.

**Karpoš IV and additions.** [The Skopje–Tbilisi field comparison, especially figure 4](https://www.researchgate.net/publication/227575567_A_Socially_Resilient_Urban_Transition_The_Contested_Landscapes_of_Apartment_Building_Extensions_in_Two_Post-communist_Cities) shows extensions at different scales including balcony-width and long framed additions. The existing 146 modifications are a good vocabulary. Add a shared structural extension spanning selected bays and floors, then per-flat infill, open gaps, enclosure frames and later repainting. One support frame should survive variation above it. Measure the joint against the original wall.

**Vlae.** [MARH on Porta Vlae](https://marh.mk/порта-влае-скопје/) connects the silhouette to the flats and shared spaces. Use this as a district comparison, without equating it to every saved Piramidi footprint. Model circulation cuts, inhabited terraces, planter edges and roofs independently. Where a step is uncertain, store two sections and use an oblique view to choose.

### 2 · The low-rise city is the largest blind spot in the evidence

**Post-earthquake prefabs / бараки.** [TU Wien’s PRE/FABRIC](https://repositum.tuwien.at/handle/20.500.12708/176098) traces imported houses including Finnish, Mexican and US examples. A [50-year field study](https://www.jstage.jst.go.jp/article/jusokenronbun/40/0/40_1206/_article/-char/en) documents enlargement, sun protection and secondary roofs. A prefab panel slab is a different building system. Add a low original core with a measured module, porch, roof-over-roof, enclosed porch, side wing, replacement masonry, garage and plot boundary. Test in Taftalidže and Kozle after confirming surviving examples. Do not infer donor country from paint.

**Debar Maalo and infill.** [UKIM researchers on low-rise housing](https://seejad.eu/index.php/seejad/article/view/seejad.2019.10045) describe yard houses and villas giving way to multifamily construction. [Biro Brut’s Briselska project](https://marh.mk/stanbeno_deloven_objekt_briselska_biro_brut/) documents differing street and courtyard room orientations in a contemporary example. Encode narrow plots, surviving side paths, blind lot lines, garage ramps, projecting upper floors, top setbacks and a separate courtyard rhythm. A new block against a surviving house needs a partly exposed party wall above its neighbour. This is a useful stress test for height-aware contact masking.

**Interwar everyday architecture.** [The Dutov study, 1921–40](https://eprints.ugd.edu.mk/34625/) draws attention to modest commissions alongside public work. Existing rounded corners and elaborate townhouses leave room for restrained plaster houses with asymmetric doors, shallow relief, plinth windows, hipped roofs and later extra storeys. Build variants by tracing actual elevations. Avoid applying ornate trim to every interwar proposal.

**Peripheral and hillside plots.** [Namičev’s Skopje-region typology](https://js.ugd.edu.mk/index.php/PAL/article/view/4770) distinguishes porch, čardak, tower and compound forms, with service spaces below living rooms. Extend the existing čardak and detached-house families with slope-dependent exposed basements, outside stairs, retaining walls, outbuildings and stacked family access. Survey modern partial finishes and additional floors separately. The historical typology alone cannot predict a present-day street.

### 3 · Retail and public space

**Old Bazaar / Стара чаршија.** The [field typology of shop units](https://www.jstage.jst.go.jp/article/aija/77/678/77_1881/_article/-char/en) identifies three authentic types and four subtype variations and documents rebuilding. One shop-row recipe is a start. Author the survey types from its figures, retaining their labels. Split continuous frontages into parcels with independent eaves, stall widths, shutters, display depth, thresholds, upper rooms, sign fascia and renovation dates. Fit the lane as a sequence. Preserve gates and routes into courtyards. Model an inn court, bath dome cluster and religious complex as distinct assemblies.

**GTC and local centres.** [The GTC archive](https://northmacedonia.architectuul.com/work/city-shopping-center/) pairs a ground plan, façade and axonometry with contemporary photographs. Trace walkable voids before shop cells. Build open decks, stairs, ramps, bridges and deep shadow lines, then fit individual leases. Compare with [Mavrovka](https://northmacedonia.architectuul.com/work/trade-centre-mavrovka/). For a driving game, a visible passage sealed by a collision box destroys the illusion immediately. Use separate render and collision tests.

**Industrial and roadside.** [SPIM Studio’s Skopje production and administration project](https://marh.mk/spim-studio-administrativna-zgrada/) is a useful recent example of mixed functions. Expand the single shed approach into office head plus production hall, loading apron, service side and gate. Survey sawtooth and monitor roofs, workshops with roll-up doors, tyre shops, fuel forecourts and roadside yards on actual routes. These are survey targets, not claims about that specific project.

### 4 · Time and singular buildings

**Recladding.** [BIRN’s Government House record](https://skopje2014.prizma.birn.eu.com/en/Fa%C3%A7ade-of-Government-House) documents a transformed modernist building. Keep a dated structural shell, replacement skin and current tenant layer. Select a game year. Never average conflicting cornices or shops from different years. The existing re-cladding recipe becomes much more useful when attached to a persistent building identity.

**Landmarks.** Preserve an explicit override path for the Post Office, Transport Centre, university ensembles, stadium, religious landmarks and distinctive civic roofs. Start from [Transport Centre documentation](https://northmacedonia.architectuul.com/work/transportation-center-skopje/) and the [City Archive](https://northmacedonia.architectuul.com/work/archive-of-the-city-of-skopje/). Store a traced silhouette, custom geometry for the defining feature, procedural secondary bays, protected openings and hand-reviewed collision. The decision to hand-author should depend on visual uniqueness and route exposure.

**Regional comparisons.** Use [New Belgrade Block 23](https://architectuul.com/architecture/residential-complex-block-23) to test whether concrete relief, brick and deep openings can coexist without flattening. Use [Split 3](https://architectuul.com/architecture/split-3) to test connected housing, service and pedestrian networks. Treat both as external challenges. Neither establishes the dimensions of a Skopje block. [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category%3ABuildings_in_Skopje) is useful for independent angles and dates. Record author, date, location, permission and intended use before incorporating media. This audit references sources and supplies no third-party textures.

## How I would build the next version

1. **Make evidence visible.** Show the selected footprint, real camera overlay and a rotatable model together. Colour each surface by evidence source. Let the artist fix the front, split a building, mark a blind wall, drag a floor line, lock a bay, trace a passage or attach a custom part. Refit only unlocked dependencies. Save the decision with camera IDs, dates and the recipe version. Verify after reloading and exporting.
2. **Solve exposure before style.** Intersect neighbouring footprints and heights with each wall. Distinguish shared, partially exposed, courtyard, service, gable, entrance, retail and public return surfaces. Use road and path adjacency, visible doors, terrain and view direction. [Current roles](../../backend/grammar/presets.py) group opposite normals using an absolute dot product. [Repair](../../backend/grammar/finish.py) can choose by length and paint count. Neither establishes that two walls serve the same purpose. Keep paint diversity as a quality warning only.
3. **Propose several structures.** Rank floor counts, wings, cores, roof edges and entrances before scoring decorative detail. Use footprint and neighbour geometry, then local siblings, then district and period as soft evidence. Include an unknown option. Compare the best few candidates in image space with occlusion masks, penalizing missing recesses and invented openings on demonstrably solid walls. Do not penalize a window hidden by a tree. Keep the unregularized solution as a competitor.
4. **Complete unseen parts conservatively.** Continue a visible band around a confirmed corner. Prefer a verified sibling's corresponding elevation, then the family rear or side rule, then a simple editable fallback. A fully shared wall gets no exposed details. A courtyard can have windows without inheriting street shops. A hidden entrance or passage that affects play needs review. When uncertainty would change the silhouette or street route, suggest the next camera with the greatest useful visibility.
5. **Add an evidence record to each family.** Keep as-designed drawings, dated as-built photos, present changes, measured dimensions with ranges, fitting examples, independent test addresses, common confusions and a failure example. Track which features are locked across a group and which vary by flat. Promote a family from draft to tested only after it transfers to a separate building. Aim for overlapping coverage of parts and transformations while keeping the shortlist small.
6. **Check the game asset at three distances.** At roughly 150 m preserve skyline, tower spacing and roof steps. At 40 m preserve bay rhythm, deep shadows, colour masses and corners. At 5 m preserve doors, sign proportions, railings, plinths and access. Bake minor relief at distance. Keep visible voids open in every level of detail. Check streaming transitions from a moving vehicle.

## A benchmark that answers the game question

Proposed pilot, not a statistically representative sample. Freeze a target year and pick 12 short routes with ten addresses each before fitting. Include ordinary buildings between landmarks. Record missing imagery as an outcome.

| Route sample | Deliberate challenge |
|---|---|
| Star Aerodrom, Novo Lisiče, Karpoš IV, Vlae | Sibling towers, slab identity, additions, stepped sections |
| Taftalidže, Debar Maalo, Čair outside the Bazaar, a Kisela Voda hillside street | Expanded prefabs, infill, tight plots, grade changes |
| Old Bazaar, City Wall and GTC, an industrial approach in Gazi Baba, a mixed-use stretch in Gjorče Petrov | Shop divisions, passages, sheds, ordinary roadside transitions |

* Split entire estates and addresses across development and test. Run a second, explicitly labelled sibling-transfer test. Keep test cameras out of v1, masks, presets, thresholds and fitting. Evaluate the final exported mesh including terraces. Repeat with only the front available, then reveal a withheld corner or rear. Mark genuinely unverifiable surfaces unknown.
* Compare v1, raw, current final and proposed output using identical cameras. Report floor error, silhouette overlap, bay and entrance position, visible opening precision and recall, false openings on blind walls, exposed surface coverage by evidence, artist minutes and catastrophic failures per route. Compare observed surfaces separately from hidden predictions. Aggregate by building and route so camera-rich sites do not dominate.
* Recruit residents familiar with each district. First show an unlabeled moving render and ask where it is and which cue gave it away. Then ask them to pick the corresponding real building from four similar nearby candidates, with an unsure option. Randomize candidates and balance versions across participants. Run once without lettering or unique landmarks and once in full street context. Keep exact-address, street and district recognition separate. Four-choice guessing is 25% when forced. Report uncertainty and confusion pairs.
* Ship a change when it improves recognition on unseen routes without increasing blocked passages, false entrances or artist time beyond the team's budget. Choose numeric targets after the pilot. A citywide completeness percentage would be unjustified today.

**First implementation order:** fix coverage reporting and real-footprint editing, then role-aware hidden walls, then the three visual regression cases above. In parallel with collecting low-rise evidence, document one complete estate and one altered prefab street. Expand the catalogue from recurring failures. If a family looks correct only from its training camera, keep it in draft.
