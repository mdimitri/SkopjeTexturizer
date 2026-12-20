# Star Aerodrom 121 • Kosta Novakovic

I inspected 58 assigned views as thumbnails, enlarged the three rows below per address and compared each overhead tile in its local frame. Indices start at zero. The low buildings next to each other on this street have different openings, roofs and circulation. Number 14 is a separate apartment block.

| Way | No. | Rows | Interpretation |
|---|---:|---|---|
|39301482|14|3,6,2|White residential L with two-tone grey and muted red fields, dark rails, red loggia backs, a ribbed base inside the elbow and a tall glazed plinth along two roads. Row 3 includes a descending garage ramp below the left wing.|
|35821860|4|0,9,4|Two-storey block, gable with white render and a recessed centre strip below a brown timber triangle. Row 0 faces a glazed link to the white building on the left. Rows 1–3 show trees and the next building.|
|35821840|2|3,9,1|Hip roof, grey walls, metal escape flights on both ends, entry with a red canopy on the east. The gable at the left of row 1 belongs to number 6.|
|35821853|6|3,4,8|Paired beige panels around a narrow red-brown centre and a timber gable. The adjacent block dominates the left of row 4. Row 8 is mostly vegetation.|
|39301483|12|1,8,7|A paler bottom half at the west gable, central gated opening, exposed downpipe, separate parking-side door at the east. A longer window sequence is visible through vegetation in row 1.|

## Baseline inspection and pass 2

- 14. The baseline erased the courtyard in row 3. I traced the two arms from the local footprint, built six exposed wall faces, separated the street glazing and placed projecting grey and red fields on the street.
- 4. The full row of five windows on the end contradicted row 9. I reduced the gable openings to one central strip with a white surrounding finish and closer spaced long-side openings.
- 2. Both ends had five window bays instead of stair doors. I introduced a pair of solid door positions, a floor belt, and a sparser rhythm on the longer sides.
- 6. The west end needed very large blank fields around a slender red-brown vertical, so I rebuilt the opening and panel grouping around that strip.
- 12. The end render missed the light lower wall and small high slot in row 7. I separated the two finishes and shortened the upper opening at that end.

## Pass 2 inspection and pass 3

- 14. The L now read in row 3, but none of the windows projected into terraces. I assigned open balcony slabs, low rails, red back walls and tall sliding panels to the ends, inside faces and street. Entrances interrupt the glazing and inner base.
- 4. The end opening reads, but the space at left in row 0 was entirely empty. The nearest wall of osm_35821909 is approximately 18.18 m north in local plan coordinates. I filled most of the gap with a single-storey glazed cross link and suppressed windows behind it. The exact length of the joint is uncertain.
- 2. Upper doors were stranded. I connected both to exposed stepped flights with three levels of horizontal rails and separate landings. The east entrance is offset beside the stair.
- 6. The west infill was closer but no route into the building appeared. I inserted a long-side entrance and a secondary east door, inferred from the neighbouring typology because of dense vegetation.
- 12. The parking-side end lacked the brown door visible in row 8. I introduced an opening to the left of the central strip and a second glazed access on the long side.

## Pass 3 inspection and pass 4

- 14. The stacks now bracket white and grey fields but the roof was featureless. The overhead has a shaded outer strip turning at the outer corner and light inset rooms. I added two connected slope fields, short hipped returns, three landing enclosures, staggered flues and perimeter curbs.
- 4. Row 0 gained the glazed connector. Row 9 still lacked a vertical timber panel beneath a low gable. I added a brown fascia, a dark pitched roof with continuous gutters and a projecting timber gable end.
- 2. The landings were visible on both sides, but row 3 lacked the projecting roof and tiled entrance cap. I modelled the red hip, deeper eaves, off-centre flue and a small hip over the side entry.
- 6. The west end was still square. I raised a pale gable above the two-panel end and added a deep timber strip above the centre slot.
- 12. The outline at the parking end still cut off abruptly. I used a shallower ridge than number 6 and warmer brown material on both gables.

## Pass 4 inspection and pass 5

- 14. The L-shaped cap was visible but the inner arm still closed the garage in row 3. I split the ground mass, set a shutter behind the facade, added cheek walls, beam and hazard stripes, scored the inner base and added transoms to the two street faces. Balcony enclosures, planter boxes, awnings, shades and wall equipment now vary with the alterations setting.
- 4. Row 9 showed an unusually dark, partly open upper slot and visible timber lines. I built a deeper dark lining with only half the slot glazed and divided the timber surface vertically. The long wall gained mullions, sills, shades and drainage.
- 2. In row 3 the inclined rails were nearly invisible. I gave them finite width on both sides, raised the bottom tread, included an external connecting walk for the optional added level, and attached wall units and drainage beside the stair door.
- 6. The centre strip looked smooth compared with row 3. I placed bars over the lower opening and added a cross-wall joint, drainage and vertical boards under the gable.
- 12. The west end in row 7 lacked the tall gridded gate, low service hatches and downpipe. I added all three, outlined the sloped gable and divided the side lights into narrower leaves.

## Pass 5 inspection and two targeted revisions

- 14. The enlarged row 3 showed the new shutter but the two stacks on the arm still sat one window too far in, and their side guards read as solid black. I moved them to the two edges, separated them with a tall narrow central opening and smaller windows and fitted blue glazing at selected levels. I replaced solid side guards with pickets and modelled the paired louvred openings on the other arm. The pass 6 detail shows the two outer stacks, centre and louvres together. Grade remains flat. The shutter models a recessed opening without excavating the ramp or a basement. The top-level glazing pattern, exact height, rooftop equipment and number of retail divisions remain uncertain.
- 4. In row 9 the west strip is dark like the photo and the link appears at the left of the block in row 0. Heavy vegetation conceals almost the entire opposite end, where I continued the west-end grammar. The connector belongs to this recipe only, spans toward osm_35821909 and ends short of the adjoining footprint. It needs a site-specific clearance check if the building dimensions change.
- 2. In the enlarged pass 5 east view the top rail ended just above several posts. I lowered the rails to meet the landing, lengthened the posts, added a landing support and upper door pull. The enlarged pass 6 comparison shows the connection. Ground steps, metal thickness and exact opening widths are estimates. The opposite flight uses the same dimensions, mirrored. The added third level and its access are hypothetical.
- 6. The west end retains the broad solids around the barred opening and the timber outline. The side windows repeat more regularly than can be verified through vegetation. The colour is based mainly on the west end.
- 12. The opening at the west end now has a grille and the east profile resembles the parking-side shot. Cars hide the lower portion of the east entrance. The exact height of the light finish and all equipment on the far side are estimates.

## Reproduction and limits

Use `.venv/Scripts/python -m tools.family_cycle 121 5` for the five pass 5 comparisons. For 14 and 2, select `stage=6` for the corrected geometry. The baseline uses the site dimensions and a rectangular block for each site. Lower storeys, material colours and pitches are estimated from photographs, shadows and overhead evidence. No advertising or commercial labels are present. Alterations from 0 to 4 affect deterministic fixture variations on the latest passes.

| No. | Native W × D metres, levels, yaw | Permitted W, D, levels | Pass | Triangles | Pane rows |
|---|---|---|---:|---:|---:|
|14|29.02 × 29.06, 9, 31.61°|22–48, 22–49, 4–15|5|43814|370|
|14|Same|Same|6|60470|372|
|4|32.01 × 15.29, 2, 31.99°|19–52, 11–19, 1–4|5|5428|49|
|2|31.76 × 14.33, 2, 31.89°|21–49, 12–23, 2–3|5|3372|29|
|2|Same|Same|6|3420|29|
|6|30.24 × 14.29, 2, 31.98°|19–50, 11–21, 1–4|5|4756|36|
|12|31.21 × 14.52, 2, 31.91°|21–55, 11–21, 1–4|5|5044|37|

The 20 earlier passes 1–4 regenerated byte for byte, as did pass 5 for the two targeted revisions. The detailed fixture proximity and custom triangle area checks passed for all five pass 5 and both pass 6 builds at native dimensions, joint minimum with alterations 0 and joint maximum with alterations 4. These checks do not exclude every collision or prove watertight topology. No production packages were created.
