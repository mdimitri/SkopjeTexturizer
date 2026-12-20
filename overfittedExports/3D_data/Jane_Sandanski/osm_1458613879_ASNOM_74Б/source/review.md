# Small commercial and service buildings

Run `.venv/Scripts/python -m tools.family_cycle 30 1` from the checkout. Repeat for stages 2, 3, 4 and 5. The local review sheets are in `overfittedExports/renders/jane_sandanski/family30_<numeric OSM id>_<stage>.jpg`. Camera numbers are zero-based per-building indices. The OSM number, including the numeric keys for addresses with suffixes, is authoritative for the builder.

| Label | OSM | Envelope in m | Levels | Bearing | Survey rows | Comparison rows |
|---|---|---|---|---|---|---|
|ASNOM 66|45421437|45.61 x 20.22|3|37.22|13|05, 01, 07|
|ASNOM 74Б|1458613879|20.16 x 13.30|2|218.72|8|06, 05, 07|
|ASNOM 64Б|1167130531|16.61 x 12.21|1|218.20|9|03, 00, 02|
|Service building|1360423594|11.68 x 9.04|1|129.36|9|00, 01, 04|

## Ownership and evidence

I read the assigned contact sheets and local tiles, enlarged the useful views and checked candidate viewpoints associated with other buildings. Several rows are different headings from the same location. No business names, branding or temporary equipment such as vehicles and ladders were reproduced.

* 66 is an office and retail envelope. The OSM three levels correspond to two visible occupied rows and a high metal-clad loft with a side window strip. In 01 the apartment gable behind the left colonnade is a different building. The angled views 05 and 07 show separate projecting metal boxes and an awning over the public frontage.
* 74Б has the sage-green two-storey block and red hipped roof in 06. Camera 07 sees a cream upper side of the same volume behind a parking court. The taller apartment building belongs to number 74 without the suffix.
* 64Б is the low pavilion under the trees in 03 and 00. In 01 the clearer green two-storey building at left is 74Б and is excluded. Foliage and an external screen obscure much of the lower facade. Its use cannot be confirmed from the inventory.
* The service building has no recorded address or level count. The church visible to the right in 00 and 04 has a separate footprint, osm_488874782, about 19 m away. The model uses the white low building and the neighbouring dark service bay as its immediate context. It does not include any church geometry.


## Pass 1 to 2, volume corrections

I compared each single rectangular baseline with its own photos and roof crop.

* 66 lacked the breaks between high lofts in 05. Five alternating depths and two raised sections now break up the long crown. Camera 01 reads more like a projecting upper volume with the two columns at the end. The front is still almost all glass, unlike the white walls in 05.
* 74Б had no green return on the right. Pulling that bay back and varying its colour gave the correct front shoulder in 06. The flat red plate, particularly clear in the oblique image, missed the diagonal roof edges. The wide overhead frame initially clipped the front.
* 64Б was a rectangular box despite an offset roof. Splitting it into three staggered portions gave the street view a deeper right-hand edge. The featureless flat centre still omitted the entrance peak seen through foliage.
* The service building had a generic white glazed wall. I separated the darker left volume from the two white parts, stepped the three roof heights and kept the right-hand front blank. The main opening was still unsplit and the right wing lacked its triangular roof.

## Pass 2 to 3, roofs

* 66's five unbroken plates missed the two pairs of light spots on the satellite crop. I built shallower pitched folds over each section with a pair of curbed roof lights on each high one. Both pairs read from above. Their precise function is uncertain.
* 74Б's uniform red plate became a principal hip and a smaller transverse footprint hip. The overhead view now reads the red shoulder, though the seam across the narrow wing is more distinct than the source.
* 64Б lacked the diagonal junction under the trees. A front cross-gable intersects the centre hip, with a second smaller gable on the projecting wing. The street view reads two peaks. The rooflight seen through foliage was still missing.
* The service building gained shallow gables on the flanks. The centre was intended as a shallow mono-pitch. Inspection of 00 and 04 caught the panel standing almost upright due to a degree versus radian mismatch. Pass 3 is a rejected diagnostic for this site and must never serve as its final model.

## Pass 3 to 4, opening patterns and the service roof

* 66's oversize upper display windows did not resemble 05. I replaced them with narrow upright openings and a continuous ochre-framed strip, retaining the tall corner glazing over the right end. On the shop side, I split the lower wall into transomed windows and entrance modules. The close view recovered the high proportion of blank wall above, but lacked the shadow and projection of the two awnings.
* 74Б's tall dark panes needed horizontal subdivisions and the entrance was missing. Eleven narrow upper bays, a comparable lighter lower bank, gold-toned transoms and double doors gave the head-on view its continuous glazing. The shallow shelf and utility fixtures seen between window rows remained absent.
* 64Б's undivided panes resembled large shop windows. I added paired openings with muted green glass, dark posts, high transoms and central door leaves beneath the cross-gable. The projected gable still had no enclosed glazed header or supports.
* I discarded the rotated panel over the service volume and generated a sloping wedge directly from the two eave heights. It meets both sides in 00 and 04. A three-part window and cream door now distinguish the centre and left wing, though the centre fascia appeared horizontal below the pitched line. I removed the speculative rows of large rear and flank windows.

## Pass 4 to 5, street projections and services

* 66 gained a projecting metal crown with ribs and high vents, a window strip at the end, a setback under the rightmost corner, two supported awnings and timber planter fronts. Viewed from 05 the right wing floats above the inset wall as in the photo. The distinct green awning and planter gap are visible from close range. The end-wall and rear openings remain regularised. Weathering and changes in timber colour are simplified.
* 74Б now steps inward beneath the upper windows and has a shaded green spandrel, dark plinth, lighter side cladding and attached grilles. A small canopy shelters the dark return. The shelf separates the two glazing rows in 06. The blank spandrel is intentional. The exact door position behind the tree and the hidden rear are inferred.
* 64Б gained a glazed entrance header on two posts, a compact condenser and two curbed roof lights. The entry and gable now read together from the front. I extended the infill into the main wall after the attachment check flagged its whole condenser assembly. The roof light count and the rear junction are interpretations. The green verge screen visible in 03 may be freestanding and is omitted.
* The service building gained a red trim aligned with the mono-pitch, a lowered shutter, condenser and drain at centre, ribbing and a door pull on the shed, and a light and cabinet on the right. Camera 04 reads a small service facade with a single partly screened window. The dark shed may be external to the mapped outline. Its width here is allocated within the total model instead of extending into the parking area. The rear remains blank by assumption.

## Repeatability and scope

The stage 5 recipe accepts widths from 7.5 through 96 m, depths from 7 through 42 m, integer level counts from 1 through 12 and alteration levels from 0 through 4. These are geometry stress limits. In particular a multi-storey utility building is a synthetic test. Width changes the hall section count, glazing cells and cladding rhythm. The small buildings keep their defining wing sequence. Alterations affect fixtures, shutters and planters as appropriate. Material colours are estimates under daylight. Review images are local diagnostics.

For each site I checked the native model at changes 2 and variants at changes 4 with width, depth and level triples (7.5, 7, 1), (14, 9, 2), (96, 42, 12), (30, 14, 4) and (43, 38, 7). The first check caught a detached utility pull at large widths. I tied the pull offset to the actual door width. All 24 final builds returned finite box values and no isolated fixtures using the detailed box-connectivity screen in `tools.check_jane_attachments`. This screen excludes roof triangles and does not establish waterproof roof junctions or verify every unseen side. Earlier native outputs at passes 1 through 4 compared equal to their retained geometry recipes.
