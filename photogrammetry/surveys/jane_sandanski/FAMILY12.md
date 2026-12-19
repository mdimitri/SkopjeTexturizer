# Jane Sandanski 51 and 47

Family 12 is a review candidate. The two lower six-storey blocks sit between the taller green-trimmed towers. Positions follow the inventory centre. The dimensions are OSM edge estimates. Heights use a 3.28 m base plus five 2.86 m residential floors. Local +Z faces the street.

|Number|ID|Width x depth in metres|Heading|Street rows inspected in comparison sheets|Final triangles|
|---|---|---|---|---|---|
|51|osm_127328366|18.16 x 17.66|34 degrees|22, 3, 0|7860|
|47|osm_127328370|17.13 x 19.44|34.8 degrees|0, 8, 5|8088|

## Evidence

- 51 is best exposed in rows 22 and 3. The light upper-right two-storey face projects beyond the lower floors. The green lip dips over a narrower centre with small windows and open guards. The left balcony run reaches out farther. The blank right wall ends in a side balcony stack. Row 0 shows dark railings, roller shades and a glimpse of a glazed base. Trees hide the entry.
- 47 has a pale striped upper-right sunshade and two-storey oriel, seen in rows 0 and 8. The broad bare return ends at projecting side platforms. The centre is almost completely leaf-covered. The obscured arrangement borrows from 51. The glazed brick premises at image right belong to the neighbouring frontage and are excluded.
- Both rotated overhead crops show two pale fields, a dark joint and a narrower rear cap. Shadows cover much of the right side. The roof break direction, precise gradients, valley drainage, vent positions and rear walls remain interpretations. The projected tile is offset from the OSM centre.
- The 25 and 20 inventory rows include duplicates, off-target frames and occluded views. I screened the two source grids, enlarged selected crops, reviewed roof tiles and inspected the two comparison sheets at each pass. The last run also rendered every inventory row plus eight additional inspection angles per building. The review uses isolated buildings without tree or neighbour occlusion. Camera alignment remains approximate.

## Geometry decisions and review

1. From stage 0's basic block I added projecting upper wings, offset balcony stacks with distinct depths, a stepped green fascia and open metal guards. Street silhouettes began to agree. The roof was uniformly green and the rear lacked structure.
2. I divided the roof into two sloping planes with a transverse rear field and raised stair cap. Added vents, the projecting rear core, side shelter, framed openings and varying roller shades. Reviewing both streets showed overly pronounced high eaves and plain entrances. Closed balcony returns needed side walls.
3. I reduced the exposed roof edges, added valley flashing, drainage, central guards, service grilles and a covered glazed entrance with steps. Added cheek walls to enclosures and the striped canvas shade on 47. The final review also prompted bounding door and terrace width, distributing deep side stacks clear of front windows and removing redundant balcony lintels. Both sheets were rendered and inspected again. The upper silhouette and shade read better. The lower frontage, rear rhythm and rooftop equipment still require independent confirmation. The side walls remain intentionally sparse where little is visible.

## Reproduce

Run `.venv/Scripts/python -m tools.family_cycle 12 1` from the repository root, then repeat with 2 and 3. The local sheets are `overfittedExports/renders/jane_sandanski/family12_{number}_{stage}.jpg`. Individual views are in `family12/{number}/` below the same renders root. The final run used ANGLE on the NVIDIA GeForce RTX 4070 Laptop GPU.

Use `family12.build(number, width=None, depth=None, levels=None, changes=2, stage=3)`. Width 14 to 48 m adds complete entrance and wing pairs at 28 and 42 m. Depth 14 to 40 m distributes side balcony stacks. Levels 3 to 18 preserve the projecting top pair. Changes 0 to 4 control deterministic shutter, enclosure, awning and condenser variation. Tested stage 3 for each address over the Cartesian product of widths 14, 27.99, 28, 48, depths 14, 21.5, 40, floors 3 and 18 and changes 0 and 4. All 96 builds produced finite box coordinates and positive box dimensions. This check does not establish collision-free geometry or validate the plausibility of every altered layout.
