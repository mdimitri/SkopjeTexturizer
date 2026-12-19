# Jane Sandanski 45 | osm_127328368

Three address-specific rounds following the shared 00 envelope and 01 split-wing review. Native dimensions are 20.60 by 22.70 metres, eleven levels, 2.86 m pitch. Local +Z faces the boulevard. Review only.

## Sources and interpretation

- Assigned camera 2 shows the two upper fronts, the ascending left edge, the horizontal overhang on the right, pale frames and repeated shutters. The trees mask most of the lower wall.
- Camera 1 shows the green stripe, projecting balcony stacks and a rust-coloured shade near the top. The glazed business to the right belongs to a different property. Camera 11 constrains the opposite edge of the side balconies.
- There are 21 assigned frames and six distinct camera locations. Several rows repeat. The rear elevation, actual use of the entrance and number of enclosed balconies cannot be established from the available views. The tile in local axes shows four main roof surfaces, narrow central gaps, an offset central service volume and small dark rooftop shapes interpreted as vent stacks. Height and pitch estimates are hypotheses.

## Rounds

1. Pass 02 replaced the two rectangular caps with four independent solids and sloped polygonal tops, gave the central landing stack real setback and railings, and narrowed and framed the vertical window fields. Inspection showed blank slab-like side parapets, an inaccessible ground-level railing, plain windows and a conspicuous green cross on the roof.
2. Pass 03 rebuilt the outside balcony geometry. Depth remains bounded while long wings gain additional bays. Glazed cells have front and return panes. Open cells use a short apron and rails. The upper right shade follows camera 1. Landing entrances, sills, mullions, condenser grilles and roller boxes replaced the empty ground and plain strips. Reinspection showed repetitive rails and green side elevation panels, a very plain entrance, an oversized flat green roof link and missing rooftop vents.
3. Pass 04 introduced a raised L-shaped service room, metal caps and coping, six vent stacks, an increased left pitch, projecting eaves, separate stair landing guards, planters and subdivided enclosures. The inferred entrance has handles, paired handrails, a fixture and transom. Resident additions decrease with the changes parameter. The central slot faces solid party walls.

## Reproduce

Run python -m tools.pair_cycle 45 2, then repeat for 3 and 4 after the shared passes have been rendered. Local review sheets are cycle45_2.jpg through cycle45_4.jpg under overfittedExports/renders/jane_sandanski. Tested positive solid dimensions and roof-mesh presence at every combination of widths 16/29/30/48, depths 18/40, levels 5/25 and alterations 0/4 for each of the three passes. At 30 m width a second pair is created and side balconies remain on exposed edges. Native sizes received visual inspection. Extreme variants were checked by code only.

Final review of pass 04 confirmed the dark slot, sloping left front, upper rust blind and green side stripe read in the camera comparisons. The roof remains more regular than the tile, especially the rear-left wing. There is no direct confirmation of the central machinery, entrance placement or individual shutters concealed by trees. The native mesh has 31,524 triangles and 340 lighting channels. No production export.

## Pass 05 | Current review

Run python -m tools.pair_cycle 45 5 for cycle45_5.jpg. The address-specific generator now defaults to this pass. The local review GLB contains 36,264 triangles and 334 lighting channels.

The two left roof fields now step down at their inner corners around the service room, following the darker notches on the rotated tile. The front right field steps down at its rear to accommodate a low hatch. Each field has its own seams, perimeter and curb. The left slope toward the landing remains visible in camera 2. The hatch and seam layout are interpretations.

The balcony rows now use separate depths by face, side handrails, corbels, additional glazing bars, condensers and roller shades. Camera 1 constrains the top rust-coloured shade. Added physical shade rollers after the attachment check detected gaps. The recessed entrance gained canopy supports, stone jambs, sidelights, an approach and handrail infill. Trees obscure most of this entrance, so the fittings and actual door layout remain estimates.

Inspected the camera comparisons, roof, ground and side detail. Compared the native rows of stages 2-4 to the previous generator for exact equality. Tested stage 5 at 108 combinations of widths 16/29/30/48, depths 18/default/40, levels 5/default/25 and alterations 0/2/4 for positive dimensions and finite coordinates including the roof mesh. All passed. The attachment screen returned no flagged fixtures at native dimensions for changes 0, 2 and 4.
