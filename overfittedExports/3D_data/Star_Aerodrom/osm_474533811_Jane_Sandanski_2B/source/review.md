# Star Aerodrom 151 • reconstruction notebook

## Evidence and ownership

I reviewed all assigned street thumbnails and rotated overhead crops. Row numbers are zero-based. The first pass is an intentionally plain rectangular control. For 647499874 even its walls are incorrect and serve only to highlight the open roof classification.

- 474533811 and 474533812, Jane Sandanski 2B and 2A. Rows 7,1,0 and 1,0,3 look towards the same retail corner. The 2A centre lies about 8.1 m to local −X and 12 m to +Z from 2B. I interpret the left-hand recessed shop as 2B and the right-hand corner as 2A. Individual leases and sign boundaries cannot be established. The parking columns in other frames belong to a different building. I kept all advertising off the assets.
- 475231121. The prominent blind gable in 2 and 3 belongs to 475231120 farther along local −Z. Rows 1,0,4 show the opposite street, with a glazed lean-to, a one-sided high roof and narrow windows partly obscured by trees. The shop name and painted wall text are omitted.
- 647499873 and 647499874. The kiosk centred 8.6 m to local −X from the open canopy has a separate OSM ID. Both use −7.26° in plan. Kiosk 4,1,2 and canopy 1,2,4 are overlapping observations of the forecourt. The access gap, roof supports and dispenser island are assigned to the canopy, while the glazed front and fascia belong to the kiosk.
- 242205061, Vladimir Komarov 18A. Rows 6,1,4 show two sides of the cream apartment corner, its roofline, dark red upper band and ground retail. The other arm in the distance belongs to a neighbour.
- 38003582, ASNOM 10. **Context reconstruction only.** Views 0,2 are about 70 m from the mapped centre. ASNOM 12 at local (+11.4,−39.3) masks the target. View 3 is dominated by ASNOM 8. Nearby assigned cameras also see the same foreground slabs. I use the repeated brick, pale core and balcony vocabulary of 12 for a much shorter single-core footprint, with 10's own overhead roof pattern. These comparisons cannot validate the hidden elevations or floor count.

## Baseline through pass 3

| Subject | What prompted pass 2 | What prompted pass 3 |
|---|---|---|
| 2B | Generic residential windows missed the continuous retail front. Built dark-framed lower glazing and a terracotta hip. | Missing deep upper shade. Added a metal fascia on the two public edges, corner posts and a lower central glazed door. |
| 2A | Plain low block did not match the broader hip. Increased pitch, changed glass spacing and limited storefronts to the public edges. | Missing right-hand overhang. Added longer canopy and taller facing, a separate glazed entry and reserved the offset side facing 2B. |
| 475231121 | Flat lid and lights on every wall miss the red tiled form and nearly blind sides. Used a shallow hip and limited the openings. | No recess at the main door. Added projecting low glazed room, sloping cover and asymmetric raised end field. |
| Kiosk | Control has evenly spaced domestic windows. Set in two large panes and a blue-framed door under a thick projecting fascia. | Blank short sides and solid blue roof. Added high vents represented by short glazed lights, sill courses, front step and light roof skin. |
| Canopy | Control completely blocks the forecourt. Removed all enclosure, added four posts and thin overhead metal deck. | Missing equipment and steelwork. Added under-deck girders and transverse members, raised island and three meter bodies. |
| Komarov 18A | Rectangular control missing both offset wings and stores. Traced the footprint and upper red band, with full-height lower glazing. | Bare upper walls. Inserted stacks at the forward right corner, central narrow bay and lateral returns. |
| ASNOM 10 | Generic control ignores the red and pale division of its neighbour. Assigned a light central band with narrow lights, closed most of the ends. | Still flush with no rhythm. Inserted deep brick blades, dark reveals and balcony pairs either side of the light core. |

## Passes 4 and 5, plus targeted corrections

- 2B. The two canopy strips did not meet. Filled the corner, returned the fascia, split it into muted facing panels, added a short roof stack and side service door. The windows still looked like one continuous surface. Added transoms, a darker base, handles, soffit lamps, service latch and two rear vents. The central double door now reads separately. Rear servicing and exact glass pitch remain inferred.
- 2A. The detached canopy edges and straight flat soffit omitted the second layer of shade. Wrapped the corner and placed a shallow sloped cover on two front supports, along with plain ochre panels. The rear was blank. Added a sheltered rear door and ventilation grilles, finished the front framing, threshold trim and lamps. The angled roof and second shade are visible together. The umbrellas and advertising in the photograph are excluded.
- 475231121. The tree-side elevation was bare and the annex lacked a separate shelter at the door. Added high narrow windows, chimney and a secondary canopy. After another review added tile relief, metal drainage, transoms, pulls and steps. The first door still overlapped the projection. Pass 6 moved it clear, framed it and added the barred end light and outer fascia. The doorway is now unobstructed. Roof depth, wing connections and the concealed back are tentative.
- Kiosk. Missing vertical texture on the fascia and edge details on the light roof. Added profiled blue ribs, a drainage line, roof edge bars and a small equipment cover. In the next review the continuous dark glazing lacked the photographed blue sill and door divisions. Added transoms, threshold, kick plate, handles, apron and small red service items. The close-up shows the divided entry and rib spacing. Equipment type and side-window count remain estimates.
- Canopy. The underside in pass 3 was a smooth slab with identical plain pumps. Added corrugation, six under-deck fixtures and edged meter faces. The strongest missing silhouette was then the loop from the top of the pump. Added a swept hose, upper arm and holster to each unit, steel post feet and red end boxes. Three dispensers and hose loops are distinct in close-up. The canopy intentionally has no window panes. Column offsets and roof clearance are visual estimates.
- Komarov 18A. Flat lid in pass 3 missed the connected pitched system. Installed longitudinal roofs, raised junction cap and flues. Added rounded upper parapets, glazing variations, shop steps, smaller cover and residential details. The west crown and glazed cover still lacked depth. Pass 6 adds a pediment with arched inset, upper overhang, side returns and glazed rain cover. A follow-up check showed too many left return windows. I retained one vertical and rerendered. The reveal now reads as a predominantly blank wall like row 6. The model still estimates bay counts, equipment and the hidden rear.
- ASNOM 10. The uniform flat roof in pass 3 missed the red centre strip and two darker rectangular forms. I split the roof, added service stacks and projecting caps. The entrance was still missing. Added a central covered door on the inferred approach, selective enclosures and blinds and thin horizontal ties. The two end fields and contrasting centre now read separately from above. Its contextual elevations are hypotheses.

## Reproduction and tests

Use `.venv/Scripts/python -m tools.family_cycle 151 5` for the group. Request stage 6 on 475231121 and 242205061. Local review sheets are `overfittedExports/renders/star_aerodrom/family151_<osm_number>_<stage>.jpg`. Alterations 0–4 affect the residential assets. Nonresidential features are fixed for the same dimensions and stage.

| Subject | Pass | Native metres × levels | Allowed width / depth / levels | Triangles | Pane rows |
|---|---:|---|---|---:|---:|
| Jane 2B | 5 | 11 × 9.81 × 1 | 9–17 / 8–15 / 1 | 1146 | 9 |
| Jane 2A | 5 | 12.74 × 12.14 × 1 | 10–20 / 9–17 / 1 | 1050 | 7 |
| 475231121 | 6 | 17.33 × 12.57 × 1 | 14–28 / 10–22 / 1–2 | 1494 | 19 |
| Kiosk | 5 | 7.85 × 12.30 × 1 | 6–11 / 10–17 / 1 | 3336 | 9 |
| Canopy | 5 | 9.35 × 14.99 × 1 | 8–14 / 12–22 / 1 | 1632 | 0 |
| Komarov 18A | 6 | 23.33 × 32.07 × 8 | 19–36 / 26–48 / 5–13 | 19707 | 286 |
| ASNOM 10 | 5 | 25.14 × 10.44 × 8 | 21–41 / 9–17 / 4–13 | 14448 | 171 |

I checked detail proximity and positive area for custom triangles on all seven pass 5 models and the two final pass 6 revisions. Native dimensions with changes 2, simultaneous minima with changes 0 and simultaneous maxima with changes 4 showed no flagged fixtures. I regenerated and verified byte identity for the 28 earlier GLBs at stages 1–4 and the two superseded pass 5 models. Sampling does not certify every intermediate setting, watertightness, cross-parcel clearances after scaling or the hidden elevations.
