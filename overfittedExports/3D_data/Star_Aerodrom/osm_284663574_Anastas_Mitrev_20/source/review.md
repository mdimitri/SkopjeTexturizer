# Star Aerodrom | family 134

Run .venv/Scripts/python -m tools.family_cycle 134 STAGE for each stage 1 through 5. Per-building sheets are retained at overfittedExports/renders/star_aerodrom/family134_ID_STAGE.jpg. Rows are local inventory views. Counts are inferred, including podiums and attic tiers where applicable. No advertising or labels are modelled on the buildings.

## 1 to 2 | silhouettes and footprint ownership

* Anastas Mitrev 20 / 284663574 / 6, 8, 3. Changed the flat block to a light cream building over a two-tier pink base with red roof slopes. The garages are separate.
* Courtyard / 284742326 / 0, 11, 3. The box covered open yard. Used the eight rotated footprint vertices as three spans with unequal wing depths, preserving the offset from the inventory centre. Added brown hips.
* Venijamin Macukovski 8 / 236535216 / 3, 2, 6. The distant gable was missing. Introduced a red roof over a pale sand wall, excluding the construction site on the opposite side.
* Anastas Mitrev 22 / 284663575 / 2, 11, 1. The single slab missed both the setback and height change. Split into offset wings with individual roofs. The overhead data contains smaller tiled volumes than the inventory rectangle. This is a hypothesis reconciling the two.
* Anastas Mitrev 23 / 284663581 / 2, 5, 0. Added a warm base to match the first two levels and a pitched red cover.
* Petar Acev 22 / 284663585 / 1, 2, 0. Kept the three-tier green and white building distinct from taller neighbours. Introduced the long grey hip.
* Kuzman Josifovski Pitu 22 / 284497923 / 1, 10, 8. Replaced flat roof with a red hip and changed the wall to buff.
* Kuzman Josifovski Pitu 24 / 38060369 / 1, 2, 6. The tree-screened upper tiers and overhead view support a similar buff shell and tiled hip. Row 13 is near the other block so it is excluded.

## 2 to 3 | volumes and facade modules

* Mitrev 20 had an even grid over the podium. Introduced upper projections with alternating terrace bays, two lower tiers and entry hoods.
* 326 had residential windows across the street doors. Added service doors and broader windows on the wings.
* Macukovski 8 had too many openings at the end. Changed to three columns on the gable, entrance and terrace bays on the long returns.
* Mitrev 22 lacked the vertical glass stairwell. Added tall stair lights over covered entries, with decks at the outside corners of each wing.
* Mitrev 23 had windows across the closed podium end. Inserted the blank double-height bays, central access, open corners and a projecting pale upper mass.
* Acev 22 had windows in the blind end. Left half the end solid and added the green balcony stack, glazed entrances and green side panels.
* Pitu 22 lacked a high glazed base. Introduced two commercial tiers divided by piers and set upper balconies in groups.
* Pitu 24 used the same coarse grid despite its deep upper bays. Organized these into two six-bay sections with deck stacks, grouped stair openings at the ends and glazing below.

## 3 to 4 | roof junctions and deep openings

* Mitrev 20 had an uninterrupted ridge and no attic articulation. Added groups of small projecting dormers and extended the main roof across the bays.
* 326 lacked a projecting shelter on the short end. Added a post-supported service awning separate from the entrance hoods.
* Macukovski 8 had a uniformly red roof where the overhead shows pale replacement panels. Split the sheets by section and added the raised ridge.
* Mitrev 22 lacked the visible upper roof structures. Added recessed service volumes to each unequal hip, an interpretation of the higher roofline in the street image.
* Mitrev 23 had decks outside the roof projection and no beam at the base transition. Extended the roof and added the belt below the first projecting tier.
* Acev 22 had exposed decks projecting past the short wall. Extended the hip and framed both ends of each loggia stack in green.
* Pitu 22 had rectangular glazing through the arches. Built segmented solid spandrels over it, enlarged the hip and added two offset, dark-capped stair volumes.
* Pitu 24 lacked the visible rooftop squares. Mirrored the stair volume offset to the opposite slope following the aerial tile. Repeated the arch construction under selected bays.

## 4 to 5 | openings, fixtures and roof details

* Mitrev 20 had uniformly closed opaque fronts unlike the combination of glazed extensions and railings in the street photo. Added variable glass enclosures, pickets, podium ribs, blinds, condenser supports, flues and flashing. The upper bays now alternate but the attic dormers simplify the steep metal cladding and the base lacks the deep through opening.
* 326 had unshaded window strips next to a single canopy. Added green shades, transoms, gutters and capped vents. The end shelter reads separately from the roof. Inner-facing short walls and detailed valley geometry are poorly constrained.
* Macukovski 8 needed more articulation in the lower end wall and terrace sides. Added vertical masonry strips, varied terrace infill, blinds and roof vents. Both ends are based on the visible gable rhythm with low confidence on the tree-obscured east end.
* Mitrev 22 lacked the grid in the stair glazing. Added transoms and jambs, varied balcony closures and roof stacks. The stepped wings remain distinct. The footprint relationship to the older roof imagery remains the largest unresolved issue.
* Mitrev 23 still had flat centre windows and identical balcony guards. Added segmented bow windows, variable railings, selective glazing and roof stacks. The projecting centre is faceted. Corner deck curves and rear infill are approximate.
* Acev 22 had an undivided stairway and no rooftop services. Added crosspieces, glazing frames, terrace infill variation and flues. The green corner stacks remain distinct. The loggias project rather than being fully carved from the registered footprint.
* Pitu 22 lacked the horizontal white divisions, storefront doors and individual balcony changes. Added white returns and belts, door jambs, pulls, threshold and some glazing changes, eaves and flues. The arched lower tiers remain visible but the real storefront recess is deeper.
* Pitu 24 needed a higher share of enclosed upper decks in the boulevard view. Increased the enclosure share independently, added white framing, doors and roof fittings. The opposite side borrows the architecture of 22. Trees prevent verification of individual shops.

## Verification

Reviewed all eight sites over five stages on street, elevated and aerial comparison sheets. Thumbnail comparisons indicate proportions and main rhythm rather than exact photographic alignment. The earlier saved generators match their respective native outputs and each successive stage changes the generated rows. Native plus four width/depth extremes with height coupled to depth were checked per building. All 40 final variants have positive dimensions, finite nondegenerate mesh triangles and no isolated fixtures detected by the shared script after reducing the standoff on the storefront handles. These tests do not establish watertight solids, exact parcel clearance or measured facade accuracy.

## Targeted stage 6 | Pitu 22 and 24

Call build(284497923, stage=6) or build(38060369, stage=6). Other sites remain at 5. Renders use tools.family_cycle.render_models with these two IDs only.

* 22. In rows 1 and 10 the piers stand clear of the glass, and the exposed end has two glazed tiers wrapping the corner. Stage 5 put almost all of the arcade against the facade. Replaced the lower two storeys with an inset shop core, perimeter walkway, corner and side piers, shoes, side beams and an overhead slab. Placed doors and glazing independently from the arch spacing. The nominal wall setback is 1.48 m. Oblique views now show a continuous covered corner and shadowed glazing. The precise setback and shop partitions are estimates. The end belt is simpler than the photographed exterior.
* 24. The arch is partly visible through foliage in row 6. The prior base was too shallow compared with 22. Used the related construction with 1.39 m nominal shop setback, inferring the corner return from 22. The resulting arcade remains visible in the tree-free render. There is little direct evidence for the rear storefront layout.
* Satellites show two dark squares reaching the street-opposite eaves on 22 and the opposite slope on 24. Moved their centres away from the ridge and sized them to approximately 6.4 m across at native size, leaving a 0.43 m nominal margin to the roof edge before cap trim. The hipped planes meet the raised heads and the squares now reach the outer edge visually. The tops are modelled as opaque caps. Their material, exact height and purpose remain inferred.
* Inspected both stage 6 sheets. All ten stage 6 native and extreme cases passed the dimension, triangle and isolated fixture checks. Earlier native rows through stage 5 reproduced exactly across all eight sites.
