# Star Aerodrom 153 | individual reconstruction record

Use `.venv/Scripts/python -m tools.family_cycle 153 S` for integer S from 1 through 5. The local sheets are `overfittedExports/renders/star_aerodrom/family153_<OSM ID>_<S>.jpg`. PLANS stores metric plan extents, assumed or tagged levels and local bearing. VIEWS contains zero-based camera indices. Camera rows sometimes repeat. I checked the rotated overhead imagery and neighboring street frames in addition to the direct sheets. Directions below use the local frame with negative Z toward the top of the rotated tile.

## Passes 1 and 2 | reconstruction of the building envelopes

- **1148476089 | Jane Sandanski 66** - The first cube missed the shorter part at the left of camera 0. I split the northern mass and made the main block one level taller with an inset service center. Eight levels is an estimate based on nearby heights and visible rows. Row 3 includes a different block.
- **127517716 | Angel Dimovski 6** - A single strip did not reproduce the projections on the top edge of the roof image. Split it into four groups at native width with alternating forward and recessed sides. Height is inferred from 2 and 40 in family 129.
- **489593265 | Jane Sandanski 50** - The four-storey slab ignored a short offset at the west. A three-storey end and smaller connection now lead into the repeated main block. Kept the separate return 489593266 outside this model. Cameras face past the taller block 30, which occupies much of row 2.
- **136174336 | Jane Sandanski 88** - The default tile crop truncates the long footprint. I checked a 1024-pixel local mosaic at about 4.51 pixels per metre. The roof appears displaced from the mapped footprint and shorter on the west side. Preserved the site origin, pulled the western termination inward and formed a cranked link from the low end to the longer roof groups. The centerline remains uncertain.
- **136172826 | Jane Sandanski 40** - The generic matrix missed the two pairs of projecting brick wings separated by lower-depth cores. Adapted the layout from 38 in family 141, using the local crop and tagged eight levels. Rows 0 and 4 mainly capture 38 itself.
- **1499931512 | bakery pavilion** - The initial low residential grid lacked the indented back end. Added a narrow service volume, deeper central case and slightly set-back front inside the plaza of 189887862 from family 114.
- **1576221216 | retail pavilion** - Row 2 shows the dark-fronted companion across the stair. Divided its longer footprint into a wider service end, a long middle volume and narrower shop face. The tall glazed background and flanking red balcony belong to the center.
- **489593263 | Jane Sandanski 48** - Used the reversed terminal position relative to 50. The lower eastern group joins the separately mapped 489593264 at the south. The taller slab 32 masks most of the intended site in row 3.

## Pass 3 | face assemblies

- **66** - A flat red grid in row 0 missed concrete beams, narrow lights, the blank field on the lower block and the pair of projecting boxes. Introduced continuous pale bands, two deep solid-sided balcony stacks and separate glazed ground bays. The glazing use is inferred from the neighboring commercial fronts.
- **6** - Camera 4 includes an unpierced brick end strip beside a gray balcony enclosure. Put a projecting enclosure on the terminal bay, framed brick panels beside it and mixed decks on the longer elevation using family 129 as a reference.
- **50** - The second pass gave every face the same square opening. Separated the stair windows, paired bedroom lights and open railings on the longer bays. The contact face of the lowered wing is left plain.
- **88** - The long repeated matrix ignored the vertical ochre color visible in the small end through the trees in row 6. Added paired balconies and narrow stairs in the main range. Their cadence is contextual. The short end still looks blank because it falls below the threshold used for the side wall details.
- **40** - The outer walls were punctured everywhere in pass 2. Brought across the brick shields with inset lighter fields, concrete bands and side balconies of 38. Their positions on 40 are inferred.
- **Bakery** - The residential windows missed the full-height glazed case visible in camera 2. Added an entry in the short face, warm bronze uprights, transoms and closely spaced side panes.
- **Retail** - Separate dark framing and larger panels now distinguish the darker unit in the same view. The side walls remain too straight relative to the covered retail lane.
- **48** - Put solid balcony fronts on selected northern groups, with a second series facing the interior. This differs from the open rails at 50. The photographs cannot establish the exact arrangement.

## Pass 4 | roof hypotheses

- **66** - The large horizontal top in pass 3 missed the low gable over both balcony stacks. Built a pair of wing covers, a central service head, and a lower crosswise fold. The shorter wing now terminates one level below the main cover. The number of flues is inferred.
- **6** - Formed four connected hips in tile colors grading to the gray eastern cover. Put two small dormers on the red half. In camera 4 the top enclosure is still missing an independent shade.
- **50** - The pale patch near the eastern part of the overhead image now continues over a section of the main range. Low folds separate the apartment bays from the slightly taller landing caps. The long wall facing the camera still appears too flat.
- **88** - Broke up the red rectangle with west hips and crosswise covers over each residential group. The abrupt transition to a paler eastern cap resembles the broader mosaic, though the middle ridges are too regular.
- **40** - The new central service head lies between separate hipped and folded pairs. The southeast roof is much lighter than 38, following the distinctive tile patch. The depth of the central wells remains uncertain.
- **Bakery** - Overhead there is a dark field with small spots. Used a shallow gray membrane with two assumed vent caps in a pale parapet. The edge still looked narrow in the street image.
- **Retail** - Made the lighter rectangular cover a separate folded-seam sheet with gutters above the darker storefront. Its edge needs a deeper drop toward the entrance and a long awning on the plaza side.
- **48** - Divided the roof into red, gray-brown and red sections, independent of the lower terminal hip. This represents the abrupt changes over the different groups but misses many small irregularities.

## Pass 5 | access, window assemblies and smaller features

- **66** - A narrow vertical glass strip now separates the two blocks as in row 0. Added individual roller shades and air conditioners, a narrow shop canopy and a residential entry in the opposite recess. The camera comparison shows both deck lines and the change in height. The lower storefront width and blind positions are assumed.
- **6** - Added the terminal shade and relief panels in the camera 4 enlargement, plus entrance stairs on the opposite long face. Lowered the shade beneath the eave after checking the close-up. The panel pattern approximates the photographed decoration. The other end and access layout are hidden.
- **50** - Alternate northern bays now have projecting terraces. Short runs of steps, landing windows and condenser brackets interrupt the grid. The close-up reads as several entries. The actual number and distribution are contextual guesses because of 30.
- **88** - Corrected the suppressed west windows and added an ochre field under the short hip. Stairs now meet the individual landing stacks, with deeper railings at selected middle and upper decks. The gallery cadence and roof depth are uncertain over the long hidden eastern portion.
- **40** - Added an entrance stair and deep hood in the north well. A pair of narrow ribs frames the upper landing glazing, and condenser units are mounted on the lighter wall fields. The entrance depth is adapted from 38, not measured here.
- **Bakery** - A deeper unlettered gold band, a narrow shelf and paired service counters frame the glazed door. On the first close-up a counter overlapped the door edge. The entrance now uses a centered panel between narrower counters. The apparent lettering in the original was omitted. The actual interior fit-out is unknown.
- **Retail** - Added a raised unlettered dark fascia and striped awnings supported at the edge facing the stairs. The side view now has an overhang and lower trim. The estimate of how far it projects into the plaza is uncertain.
- **48** - Added railed approaches with shallower hoods than 50, color breaks under alternating window groups and selected wall units. The lower blank end is intentional at the attached contact face. Confirm the transition against the adjoining model before joint use.

## Checks

I inspected all eight sheets for each of the five passes and checked selected camera and detail enlargements. The 32 earlier native-stage row lists matched their intermediate generators. For pass 5 I ran finite dimension and isolated attachment checks at native size, low limits, high limits and two mixed width/depth extremes. All 40 builds passed. These checks do not certify roof watertightness, cross-package seams or identification behind occluders. All eight remain review models.
