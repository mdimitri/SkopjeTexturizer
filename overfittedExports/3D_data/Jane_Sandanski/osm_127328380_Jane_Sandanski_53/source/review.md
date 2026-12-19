# Jane Sandanski 53 | osm_127328380

The input rows in inventory.json give 29 camera records at 13 positions. Model coordinates are in metres, with positive Z toward the boulevard. Local heading adjustment is 35.6 degrees. Review pose changes in tools/review_paired_towers.py apply only to camera positions. Each source row is compared independently. The 20.8 by 23.1 metre parcel envelope and eleven levels set the default proportions.

## Three building-specific cycles

1. **02 | Massing.** In 0179 (camera 3), the left cap rises toward the central recess while the opposite shoulder is nearly flat. Replace the first twin prisms with two fronts, two rear wings, a recessed circulation link and independently pitched surfaces. In the first render the recess still ended too low, the return showed evenly scattered windows, and two near-identical deep green parapets disagreed with the unequal balcony stacks in 0177 (camera 1).
2. **03 | Recess and apartment openings.** Bring the gallery forward within the recess, project the light inner piers and place narrow shutters along each front ribbon. Use the approximate lowered fractions in 0179, bracketed exterior units and visible rail divisions. The return now has a wider projecting stack, a narrower stack in the green zone, staggered closures and small openings alongside. Reinspection showed the two pale roof sections still visually merged, a very narrow head over the core, no visible service stacks and a missing covered ground approach.
3. **04 | Roof and access.** Fit a wider central service room, perpendicular green upper strip ending in a covered terrace over the return, standing seams and stepped vents. The central pedestrian approach in 0179 has a pale curved canopy. Model its arc in segments with landing, door, posts and shallow steps. Use the small unlabelled commercial opening under the left wing in 0188 (camera 12), and the side vestibule under the green bay in 0177. The exact canopy attachment and entrance arrangements are inferred. No shop lettering is carried into the building.

Roof finishes follow the local satellite patch. Pitch, vent heights and service-room use are hypotheses. Trees conceal sections of the right-hand return. The rear and partially observed left elevation draw on the paired building structure, and individual closures there are inferred. No assumption of exact roof surveying or a watertight solid.

## Reproduction

Run python -m tools.pair_cycle 53 2, then repeat for 3 and 4 after the family baselines. Review the cycle53 sheets in the local Jane Sandanski render folder. Compare with 0177, 0179, 0183 and 0188 in skopje_region_20261214_121548_925670. The generator repeats whole pairs for greater widths and adds extra return windows for deep plans. Sixteen extremal combinations (width 16 or 48, depth 18 or 40, levels 5 or 25, changes 0 or 4) passed generation and channel validation with tools.package_capitol.variant in four worker threads. These tests check generation and GLB channel integrity. Native proportions received the visual checks. Production export awaits approval.

## 05 | Junction and resident review

Stage 5 is the review default. Run python -m tools.pair_cycle 53 5 to reproduce the 39 local views. Stage 4 showed the tall left fascia crossing the lift cap when viewed from above. Its head now clears the roof height computed from each wing width. The revised overhead view shows a clear central cap, relocated vent stacks, three small hoods along the green roof edge and a seamed transverse canopy. The precise function of the three tile features is uncertain.

Compare the ribbed entrance with 0179 and the two side stacks with 0177. The side entrance now has projecting cheeks and a fanlight. Enclosed balconies gain separate heads, sashes and attached shades. Open balconies keep their low screens. Unit hangers, trough bases and shade housings hold the small fittings. The facade remains lighter and cleaner than the street photographs, and the blind positions behind trees are illustrative.

The 29,940-triangle review asset has 309 night channels. The native output passed the attachment screen in tools.check_jane_attachments after adding the six shade housings. Sixteen dimension and alteration variants passed generation and channel validation. Native primitive lists for stages 2, 3 and 4 matched the saved earlier generator exactly. The fixture check uses box proximity and cannot certify a watertight mesh. No production export.
