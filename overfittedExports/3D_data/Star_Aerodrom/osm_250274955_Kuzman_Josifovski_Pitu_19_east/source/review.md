# Star Aerodrom, Pitu and Komarov

The recipe uses integer OSM keys. The camera indices below refer to the unmodified inventory, including different headings and duplicate rows. Run `.venv/Scripts/python -m tools.family_cycle 102 1` then repeat with 2, 3, 4 and 5. Local comparison sheets live at `overfittedExports/renders/star_aerodrom/family102_<id>_<pass>.jpg`.

| Address | Key | Rows | Comparison indices | Local dimensions in m | Assumed levels | Bearing |
|---|---|---|---|---|---|---|
| Kuzman Josifovski Pitu 28 |236542248|22|2,3,14|113.4 x 15.4|9|37.5|
| Kuzman Josifovski Pitu 30 |174471987|19|5,17,18|58 x 35|7|36|
| Kuzman Josifovski Pitu 19 east |250274955|30|24,9,2|118.9 x 40.2|10|221|
| Kuzman Josifovski Pitu 19 west |284497927|23|5,7,14|77.1 x 32.4|10|221|
| Vladimir Komarov 14 |38002603|18|16,15,8|85.8 x 13.4|6|219|

None of these inventory records includes a storey count. I estimated levels from openings, balconies and roof bands. East and west distinguish the two polygons sharing number 19. Their roof colour and layout differ. I used the largest useful opposite-side views as well as frontal views where possible. Photos 5 and 15 at Pitu 28 prominently show a different peach building between the camera and the target. At Pitu 30 the dark foreground enclosure is distinct from the housing facade. The parking ramps, freestanding kiosks, signs, street planting and cars are excluded.

## Baseline to pass 2

* Pitu 28 as a single long slab contradicted camera 3. I split the upper floors into two separate blocks and kept a low connector between them. The sky opening now reads from both sides. The connector is still flat in 14.
* At Pitu 30 the first solid box was so close in view 5 it obscured the entire ordering of the blocks. Three adjoining wings follow the offset footprints in the overhead image. The side view now reads the bend, although the near perspective still crops the upper storeys.
* Pitu 19 east was missing the long stagger into the rear court. I broke it into stepped sections and lowered part of the central mass to podium height. The recess and front offsets now read from above. Its rear block has a more rectangular edge than the satellite roofs.
* Pitu 19 west showed a straight upper block with no rear void. Splitting the wings and dropping the court to a two-storey base opened the centre from behind. The projection in view 7 remains an almost blank side.
* Komarov 14 was a continuous green bar. Four separate bays with shallow offsets and two paint tones gave the structure of the rows visible through the trees. The grid of four end windows per floor was still a poor fit to view 15.

## Pass 2 to 3

* At Pitu 28 the front grid in camera 2 lacked both tall white stair shafts. A pair of repeating brick bays per block now holds paired strips of dark glass with red floor bands, narrow window pairs and open or enclosed terraces. The stair arch remained disconnected from the glass below and the balcony corners too square.
* Pitu 30 needed the same arched shaft on the end wall in 17 and a narrower return at the right. I wrapped the shaft motif around to that end and limited the other end to a single white stair strip. The silhouette was still flat above all three wings.
* Pitu 19 east needed projecting white stacks on the wider wall portions in 24. I separated terrace bays from groups of wide and narrow windows. Projections are visible in 9 but still sit on an even wall with an undifferentiated top storey.
* Pitu 19 west gained its own arrangement of mixed open and enclosed terraces in 5. The rear court and front elevations show more depth. The continuous unbroken upper edge missed the panels dropping below the roof in 14.
* At Komarov 14 the end now has a tall window stack beside a line of small square vents. The long wall has green projecting parapets. In 16 the base still lacks a low basement and entrance. The roof in 15 remains a thin plate.

## Pass 3 to 4

* Pitu 28 needed both repeated roof ends and the gable on the lower link visible above the trees. Separate hips, stair cross-gables, rear dormer-like projections and a pitched link now read from above. The new stair cap covered the curved glass top in the oblique view.
* Pitu 30 lacked the hip returns where the wings change direction. Three hip units and an end-facing projection give the roof distinct high points in the model. The exposed flank in front of the side stair remained blank and the upper glazing appeared interrupted.
* Pitu 19 east needed a red metal roof facing the boulevard. I introduced alternating roof bands, shallow folded roof surfaces, grouped upper openings, vents and a second tier on selected rear bays. The result broke up the silhouette in 2. At street height, the two-storey base still read as oversize rectangular windows.
* Pitu 19 west needed a lighter upper band and deeper rear overhangs. The taupe upper story with stepped down panels and rear glazing is visible in 14. The fully flat front in 5 still lacked the deep slot between the two tall parts.
* The muted overhead patches on Komarov 14 suggested separate roof coverings. Four shallow folds, vent blocks and varied roof colours now read from above. The two central diagnostic views still showed an unbroken grid without a stair or entrance.

## Pass 4 to 5

* Pitu 28 received round front corners at the balconies, an arched light on the low link, split base glazing and revised junctions at the stair caps. The low connector now has its own entry. The arch uses a stepped approximation. The block ends and rear balcony positions are less certain than the twin front shafts.
* At Pitu 30 I moved the gable backing inboard, rounded the terraces, differentiated the entry glazing, and added slim green hoods and return windows. I left out the dark freestanding or attached storefront structure in 18 because the connection and ownership are ambiguous. The camera in 5 crops significantly closer in the reconstruction than in the source.
* Pitu 19 east now has two deeper projections over a glazed base, with narrow central access glazing, wide ground doors, pale podium spandrels, new piers and a shutter pattern. The overhang and entrance separation are much clearer. I used the bearing from the roof and the OSM centre, with no image-dependent changes to the exported pose. The real top profile is more irregular and its applications of metal cladding are less uniform.
* Pitu 19 west gained two shallower projections and a recessed centre rising through the two-story podium. In 7 a bare stepped flank still dominated after the first pass at the projecting volumes, so I returned the podium glazing onto the exposed face with a sparser upper window row. The facing section beyond this building is omitted from its isolated render.
* At Komarov 14 I lifted the main window rows onto a basement plinth and added low basement openings, individual stair windows, doors, short canopies and varied shutters. View 16 now has a recognisable basement and differentiated access. The trees conceal the actual number of entrances and several enclosure choices. I repeated the access rhythm on the opposite side as an assumption.

## Verification and limitations

The comparison uses synthetic daylight. Exact frame registration remains uncertain, particularly 30's view 5 and the two number 19 frontage cameras. The fitted massing can be evaluated independently in the standard front, overhead and rear poses. Shared equipment is distributed deterministically by bay and floor. Only the visible pattern is inferred, not a resident-by-resident inventory. No branded lettering appears in the geometry.

The recipes accept alteration settings from 0 to 4. Limits below describe the generator test envelope, including synthetic configurations outside the survey.

| Key | Width m | Depth m | Levels |
|---|---|---|---|
|236542248|60-148|13-30|5-16|
|174471987|42-88|25-48|4-16|
|250274955|76-145|32-55|5-16|
|284497927|48-122|22-49|5-16|
|38002603|22-114|11-24|3-12|

I tested each native stage 5 recipe at alteration setting 2 and four altered versions at setting 4. These use all minimums, all maximums, minimum width with maximum depth and nine levels, and maximum width with minimum depth and eight levels. All 25 builds returned finite box values and passed `tools.check_jane_attachments.isolated(..., details=True)`. The box screen excludes triangle assemblies such as roof slopes and rounded corners. It cannot certify watertightness, unseen details or every combination. All 20 native outputs at passes 1 through 4 compared equal to the respective original generator outputs.
