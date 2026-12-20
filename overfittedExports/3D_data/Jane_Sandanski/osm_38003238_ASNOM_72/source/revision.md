# Follow-up review of the Jane Sandanski and ASNOM blocks

These are opt-in candidate revisions. The default stages remain 2 for brick, 3 for core, frame and gallery, and 4 for family 19. I compared the default build and each previously reviewed stage at original dimensions against Git HEAD for every address. The generated rows were equal. This checks reproducibility, not geometric accuracy. No candidate has replaced a production package.

I inspected the street, roof and detail sheets for the earlier versions, then the new sheets at each address. These are selected comparisons. I did not individually check every camera file. Context buildings, foliage and vehicles are absent from the model-only views. The isolated front, rear and roof studies expose assumptions that a survey camera cannot validate. Shopfronts use no names or lettering. Mechanical and small domestic fittings are inferred unless explicitly supported.

## Reproduction

Run from the repository root with the local virtual environment. The legacy reviewer writes legacyf_ADDRESS_STAGE.jpg and the family reviewer writes family19_ADDRESS_STAGE.jpg in overfittedExports/renders/jane_sandanski. Review GLBs and images stay local.

```powershell
.venv/Scripts/python -m tools.review_legacy_f brick 4
.venv/Scripts/python -m tools.review_legacy_f brick 5
.venv/Scripts/python -m tools.review_legacy_f core 4
.venv/Scripts/python -m tools.review_legacy_f frame 4
.venv/Scripts/python -m tools.review_legacy_f gallery 4
.venv/Scripts/python -m tools.family_cycle 19 5
```

## Brick towers on ASNOM

I found sheets for stages 1–3. I therefore inspected two subsequent revisions, with an intermediate review before adding stage 5. The satellite is too coarse to assign individual sheet joints or access covers. These are construction hypotheses.

- **68, 3 → 4.** In the tree-framed street view the exposed balcony stack has uneven pale interruptions. The model's infilled levels repeated almost the same glazing. I fitted transoms, blind boxes and variable drops to the closed bays and a short visor at the doorway. Camera 2 now reads as a mixture of pale closures and dark rail fronts. The right side remains mostly obscured.
- **68, 4 → 5.** The top study showed two featureless red rectangles and a plain rectangular lift roof. I kept their asymmetric positions, modelled standing seams on the red plates and added a left-of-centre access cover and cap returns. Both red pitches remain distinct in the roof view. The lift room looks broader than the darkest satellite mark.
- **70, 3 → 4.** The high uninterrupted dark balcony stacks dominated the oblique view. Dividing the screens, varying the closed glazing and giving the entrance a projecting edge improved the near-view subdivision. The long brick side walls remain very clean compared with camera 3.
- **70, 4 → 5.** The pale outer strips and central roof room read as smooth slabs. The folds now run down the outer roof strips, with ridge and step flashing, cap returns and a right-of-centre hatch. The overhead view retains the light colour and original vent banks. The roof perimeter remains more regular than the tile.
- **72, 3 → 4.** Camera 1 shows a raised access and active shop strip below lighter balcony edges. I added outer shop door modules, thresholds, pale balcony copings and rails. The entry view exposed a possible conflict between the right-hand door approach and the ramp.
- **72, 4 → 5.** I removed the right end door and its step, keeping the left access and leaving the ramp side clear. The central roof strips gained seams, ridge and step flashing and a centred access hatch. The street view keeps the raised entry and the overhead view resolves the inner strips. Exact tenancy divisions remain unknown.

## Stair-core blocks on ASNOM, 3 → 4

- **74.** Camera 0 shows dark accents near the top of the red cores. The model's core ends and caps looked uniformly smooth. I added recessed-looking grille panels with raised blades, cap access covers, corner beads and fixed the handles to the doors with paired mounts. The top view now shows discrete covers, and the entrance study separates the kick plates and red visor from the glass. The blade count and opening function are inferred.
- **64.** The street camera hides most entrances behind trees. The squared head projections lacked a shadow edge and the same door detailing appeared on both addresses. I added a projecting drip, paired supports, access covers and a dark entrance edge with intercoms. The roof study retains the two red and two pale stair caps. The end view still shows a broad neutral gable, with limited evidence for additional openings.

## Frame blocks on ASNOM, 3 → 4

- **60.** Camera 13 shows a deeply framed elevation, while the entry study showed a flat canopy and thin vestibule edge. I recessed the opening visually with wall linings, a raised outer fascia, side verges and an underside light. The front render now has a deeper shadow at the stair entrance. The canopy and entrance materials are inferred behind foliage.
- **24.** Camera 18 shows a pale dish and appliances on the projecting brick end, absent from the baseline. I added the dish on an arm and two grille-fronted compressor boxes, plus a ridge cap and light on the entrance porch. The gable view retains the raised upper bay with the smaller fixtures breaking the brick plane. The receiver is a stepped approximation and the exact installation heights are estimated.

## Gallery blocks on Jane Sandanski, 3 → 4

- **67.** Camera 2 shows several kinds of street frontage. The baseline had flat display glass and the open balcony shade lacked visible fixings. I added raised display bases and ledges, door pull mounts, drip edges and shade stays. The ground study shows a clearer lower edge below display glazing. The anonymous colour panels only suggest the commercial rhythm.
- **59.** Camera 12 has extensive balcony enclosures, while the previous study repeated an almost identical pane arrangement. I added sliding stiles, partial blinds on selected closed bays, projecting office reveals and continuous sills over the active shops. The detail study shows denser frames over the entrance and deeper office windows. The upper closures and rear court remain partly inferred.

## ASNOM family 19, 4 → 5

The trees in all three sets of camera views obscure most of the elevations. The changes here improve the architectural plausibility of the exposed model surfaces. They cannot establish the exact arrangement of fittings or openings. In particular, the rear studies are hypotheses. All three now have staggered vertical mortar joints in open balcony aprons and paired wall stays under the blind rollers.

- **102.** The rear study repeated the same pane size in the brick and concrete strips. Wider windows, offset sashes and projecting hoods now distinguish the brick bays. The rear view has a different rhythm but still repeats at each floor. The front red hip and the long pale roof junction remain unchanged.
- **100.** The upper open terrace pair had no variation in use. I added two fixed troughs and planting on the penultimate floor. The side study retains the exposed upper pair and the pale roof with one muted red area. The new fittings are small at street scale and the inferred entrance still resembles 102.
- **98.** The brick strips on the back lacked the contrast visible between the different face treatments in the isolated model. Narrower framed lights with upper transoms and paired projecting reveals now subdivide the rear bays. The oblique view retains the broad red roof. The regular valley and anonymous front door remain uncertain.

## Stage 4 attachment correction

The detailed proximity test flagged 69 blinds on ASNOM 60, 81 on ASNOM 24 and eight entrance pulls each on Jane Sandanski 67 and 59. I connected the projecting frames to their spandrels with liners, added blind cassettes and fitted paired standoffs behind the door pulls. The rerendered sheets for all four preserve the opening patterns and entry clearances at review scale. Small fastenings are below street-view resolution. The detailed box test returned zero flags at native settings and at the minimum and maximum size combinations with resident changes set to 4. Stages 0–3 still generated identical rows at original dimensions.
