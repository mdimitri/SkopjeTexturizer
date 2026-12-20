# Targeted review C • revision 7

The five selections below correspond to ranks in `overfittedExports/RECONSTRUCTION_PRIORITIES.md`. These are explicit stage 7 recipes only. Native defaults and the previously compared stage are preserved. I reviewed the prior camera, model, rotated tile and roof plan together before editing. The new family sheets include three photo pairs, the plan, obliques and details. Full local camera sets were rendered, including views outside the sheet. I reviewed the sheets and selected close-ups rather than assigning new evidence to every extra frame.

## 10 • Jane Sandanski 88 • Star 153 • 136174336

- Stage 5 treated every set of facade bays as an independent transverse ridge. The full long-block overhead comparison has a pale angled western group, a more continuous red middle and several transverse valleys.
- Stage 7 decouples the roof groups from the facade count. It gives the western tip its own short folded roof, a broader hip, and a separate raised heel. The rest has seven fields with different offsets and directions. Short stair caps and lower front hoods still follow the adaptive facade grid.
- The review plan now has a broader central volume and a clear turn at the west. The precise western ownership boundary and pitch of each valley remain uncertain. The long-block registration is more informative than camera 6, which is dominated by the parked van and landscaping. The original ground envelope remains unchanged.

## 11 • Vladimir Komarov 1A • Star 154 • 38001275

- In 12 the top three floors project as a broad framed crown. The earlier oriels climbed straight through the frame.
- Stage 7 stops the affected stacks at a common soffit, builds deep side cheeks with inset windows, and sets the central glazing back behind slab edges, aprons and a dividing fin. A shorter second frame appears where the bay count allows. The outer radial terraces remain. The inward vault run now stops at the west elbow and the opposite corner carries a separate stepped flashing strip.
- The upper glazing is differentiated from the oriels below and the open turn remains visible from the oblique. Enclosure depth, head width, exact roof seams and the eastern repair are estimates.

## 12 • Metodija Satorov Sarlo 9 • Star 148 • 958603638

- The solid red fronts in stage 6 hid the balcony depths. The roof had two evenly spaced vent rows and one ridge.
- Stage 7 preserves the brick pier widths and adds deeper outer landings, lower open fronts with pickets, and selected glazed closures. The asymmetric roof has three ridge segments, stepped shoulders, a lower service cover and separate vent groups concentrated on the darker pitch.
- An open rail silhouette and corner returns are visible now. The street shot is too close for an exact ridge test. Individual infill states and the vent heights rely on interpretation.

## 14 • Vasko Karangelevski 27 • Star 147 • 37977905

- The taper in stage 5 narrowed to the middle of the roof. The tile instead has a broad red rectangular strip continuing to the eave.
- Stage 7 offsets the head and connects it to four pale corner sections and a constant-width repair. On the camera-facing elevation the bays between the red piers now have independent enclosure sequences, mullions and balusters.
- The repair has parallel edges in plan and the two balcony rows differ. The exact floor-by-floor closures and the material used for the patch remain provisional. No additional closure observations are implied for the far side.

## 15 • ASNOM 116 • Jane 16 • osm_40012373

- The long strips on the prior plan did not capture the short paired red returns. Rechecked the pale rear extension and diagonal high shoulders against the crop at 217.3°. Kept the building orientation to preserve the registration seen in 5, 1 and 7.
- Stage 7 subdivides the four shoulders into separate narrow roof runs. The red returns have different depths, and a pale stepped connector turns around the service room. The higher stair volume retains a broad red cap.
- The side roofs now step around the core in the plan and the obliques. The lower right shoulder still follows the prior wall support envelope and projects farther than the visible pale patch. The canopy edge there is ambiguous in shadow. Neither the pitches nor the hidden roof edges are measured.

## Local review and checks

Use the selected key above and call `build(key, stage=7)` on its family module. Comparison sheets are under `overfittedExports/renders/<survey>/family<family>_<key>_7.jpg`, where the survey is `star_aerodrom` or `jane_sandanski`. Frame counts including diagnostics were 19, 27, 21, 21 and 22 in rank order. Previous reference stages were 5, 6, 6, 5 and 5 respectively. Their regenerated review GLBs matched the cached files byte-for-byte.

I ran the detailed attachment test and custom triangle area checks at native settings and at simultaneous minimum and maximum width, depth and storeys with changes 0 and 4 respectively. No flagged details or zero-area custom triangles appeared. These checks do not prove watertightness, visibility or agreement with hidden features. No production export.
