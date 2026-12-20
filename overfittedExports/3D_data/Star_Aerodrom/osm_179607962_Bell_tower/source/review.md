# Star Aerodrom 145 • inspection notebook

The international labels are descriptive. No advertisements, names or lettering are on the models. The row numbers are zero-based. The key view and local footprint checks are important because a nearer neighbouring object dominates several frames.

- 39301459 Vangel Todorovski 5. View 9 is near the normal to the +X gable. View 3 includes a nearer gable to its left at 39301458, Vangel 3. View 7 includes 39301460, Vangel 7, behind trees. Both provide contextual evidence on the side gallery and low pitch. The marked end in 9 has a single narrow opening.
- 1338095385 Saint Stephen. Views 2 and 7 show the covered walk and pale wall through foliage. Farther west in 6 the raised white lantern, red cover and cross appear in a gap. The overhead is partly shadowed, limiting plan recovery.
- 179607962 Bell tower. Views 6 and 7 show a narrow tower left of the domed church, isolated on the rotated overhead. The dome dominating 2 belongs to 179607964, offset roughly +11 m X and +7 m Z. Only the bell tower is modelled here.
- 647029284 Park service building. View 4 shows the pale wall, weathered painted decoration and red roof. The small white cabinet at close range in 2 does not have the roof shown on the parcel. View 7 is blocked. Occupancy is unknown.
- 1316984208 Kindergarten. Views 0, 2 and 8 give complementary views of the green portal, stepped white face, blue wing and steel-framed gallery on the +X side. Views 10 and 12 point across to separate buildings. The low red shed to the right in 8 appears detached from the white building.

## What changed after each inspection

| Subject | Control 1 to 2 | 2 to 3 | 3 to 4 |
|---|---|---|---|
| Vangel 5 | Regular apertures across the flat-topped gable gave the wrong street silhouette. Changed to a shallow gable with an isolated small window offset left. | Pale triangle and no red canopy on the right. Added timber lining and a supported lower cover. | Blank roof and no doors. Staggered vents across the two slopes and introduced doors in groups under the cover. |
| Saint Stephen | The control lacked the two distinct red levels and the cross. Used a stepped pair of pitched volumes. | Solid base lacks the deep walk, upper square block too heavy. Recessed the porch behind posts and built an octagonal lantern. | Bare lower walls and rectangular upper openings. Added arch-headed glazing, jambs and a central arched door. |
| Bell tower | House windows over the top of the control miss the open belfry. Separated masonry shaft and column-supported crown. | Four posts leave a rectangular void. Replaced with eight columns and a low faceted spire. | No rounded openings and no vertical triplet in the stage below the crown. Added open arch rings and a taller central light flanked by two shorter lights. |
| Park service building | Incorrect residential windows and flat roof. Removed the pane grid and built the steep two-tone roof silhouette with a service door. | Missing ridge dot and flat long face. Added one short stack and closed shutter bays. | One bay overlapped the door and the gable lacked any surface divisions. Reserved door clearance, added jambs, a step, base band and two patches of contrasting render. |
| Kindergarten | Unbroken slab misses the four roof fields. Split out rear bar, long classroom wing and inset lower wing. | Flat front, identical glazing and missing colour. Set the corner back, wrapped the main entrance with a green portal and added a blue panel below the side gallery. | Raised doors have no stairs, no safety rails and rear is blank. Installed two stepped approaches, gallery steelwork, rear and west windows, connected lower roofs and supported the green pier to grade. |

## Last inspection and remaining uncertainty

- Vangel 5. Pass 4 had uniform glazing and a bare triangle at the end. Added horizontal ties, kingpost, gutters, rainwater pipes, transoms and selective brown blinds. Pass 5 now picks up the dark triangular trim and small isolated end opening. The covered walkway runs the full length by inference. The fence hides the bottom of the end wall.
- Saint Stephen. Pass 4 had a flat brown portal and blank rear. Added panels and pulls, porch step, post feet and capitals, lantern pilasters, narrow cornice and rear openings. The post rhythm now frames a recessed double door. The octagon is a plausible reading of a distant view. Hidden walls, door ornament and actual orientation of the entrance are uncertain.
- Bell tower. The pass 4 arches looked like detached strips above unadorned piers and the triplet lacked its surrounding arch. Added solid spandrels above the belfry openings, bases, capitals, a suspended bell, corner trim, pediment and common arch. In pass 5 the three narrow lights read as one group. The open upper stage and bell show against sky. Height, bell shape, exact section and unobserved side openings remain inferred. The standard plan camera is too close to include the full crown. Use the extra elevations or local frames 16 and 17.
- Park building. Closed bays looked like featureless rectangles and the end lacked any suggestion of the colour seen in 4. Added slats, lintel and latch, rainwater goods and abstract faded colour patches on the gable. These are placeholders for an indistinct mural. The service use and door position remain tentative. There are no independent illuminated panes.
- Kindergarten. Pass 4 showed thin unframed doors, bare stairs and no raised service head. Added basement glazing, transoms, handles, supports, rails, equipment, service head and vents. In pass 5 the lateral transoms visibly drifted off the panes. Corrected the bay count to match the panes, returned the green canopy, moved the condenser above the pier, added a sloped side approach, sloped handrails and wrapped the roof perimeters. In pass 6 all seven side transoms now stay with their respective windows. The rear fenestration and low internal connector are hypotheses. The walk is visual geometry and its gradient has not been validated against accessibility requirements.

## Reproduction and checks

Use `.venv/Scripts/python -m tools.family_cycle 145 5` for all subjects. Select stage 6 on 1316984208. Local sheets use `overfittedExports/renders/star_aerodrom/family145_<osm_number>_<stage>.jpg`. Alterations 0–4 affect the Vangel 5 blinds. Nonresidential features are fixed for the same dimensions and stage.

| Site | Pass | Native metres × levels | Allowed width / depth / levels | Triangles | Pane rows |
|---|---:|---|---|---:|---:|
| Vangel 5 | 5 | 35.24 × 9.95 × 2 | 24–52 / 8–16 / 1–3 | 5094 | 49 |
| Saint Stephen | 5 | 9.23 × 10.90 × 2 | 8–14 / 9–17 / 2–3 | 3542 | 19 |
| Bell tower | 5 | 5.62 × 4.34 × 4 | 5–8 / 4–6 / 3–5 | 5546 | 16 |
| Park | 5 | 14.95 × 7.55 × 1 | 10–26 / 6–12 / 1–2 | 788 | 0 |
| Kindergarten | 6 | 23.21 × 30.49 × 2 | 19–36 / 25–49 / 2–3 | 5664 | 35 |

The detail proximity and positive area tests for custom triangles passed for the five pass 5 models and the pass 6 kindergarten at default dimensions with changes 2, simultaneous minima with changes 0 and simultaneous maxima with changes 4. Regenerated the 20 earlier stage 1–4 GLBs and the superseded pass 5 kindergarten and verified byte identity against local review outputs. These checks cover sampled settings and cannot certify watertightness, all intermediate settings or photographic accuracy.
