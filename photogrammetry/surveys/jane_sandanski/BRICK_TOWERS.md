# Jane Sandanski · family review 02

[Register](register.md) · [Recipe](brick_towers.py) · [Packages](review/) · [Prior procedure](../novo_lisice/README.md)

Capitol received visual approval. This second family combines three apartment towers. Repeated cameras are retained to expose changes in framing. Each image pair isolates the intended tower. Neighbors and trees can completely obscure that tower in the source. Never transfer their measured heights or fit an obscurer as a wall.

|ASNOM|OSM|Plan m|Tagged floors|Target rows|Triangles|Glazing IDs|
|---|---|---|---:|---:|---:|---:|
|72|38003238|22 × 23.6|12|30|29208|298|
|70|38003230|24.8 × 24|18|29|45204|449|
|68|38003235|23 × 23.2|15|30|37692|372|

## Review log

The target counts alone overstate coverage. After inspecting the contact sheets, start with 72 for the closest entrance and slab evidence. Use pass 01 to compare paired slab stacks, white spandrels, stair spine, vertical red strips, contrasting brick end walls and roof tier breaks. The first orbit framing cut off the taller crowns. The first attempt also overstated the glazing at the base, repeated a bare roof and placed the viewer too close at 72. Pass 02 adjusts the close pose, frames the orbit according to each height, adds grounded bases, pier returns, service projections, individual roof bays and parapet details. All 89 target rows were visually checked in comparison sheets. Indices below are zero-based in the stored evidence.

- **72** · Cameras 01, 09, 17, 21 and 29 show the balcony ends, stepped entry, low commercial frontage, central slot and narrow concrete spine. Camera 03 shows two separate towers. The right building is the target. Rotate the balcony axis by 90 degrees relative to 68 and 70. At camera distances under 26 m a provisional 5.1 m local Z offset reduces cropping. The right stack skips the first residential slab, with localized planters and infill. Trees obscure the left. Storefront divisions, side ribs and the rear entrance remain estimates. Signs and the exact asymmetric entrance ramp remain absent.
- **70** · Cameras 03, 04 and 14 show paired projecting banks, a central recessed zone and deep brick returns. Camera 00 shows the narrow central series of openings and broad blind brick flanks. The nearby shop in 06, 13 and 22 belongs to the foreground neighbor. Preserve it as contextual evidence for 72. End openings and the arrangement near the crown remain more regular than the photographs. The side walls and inferred rear need close inspection.
- **68** · Cameras 02 and 26 repeat the clearest balcony stack. Camera 10 adds a partly hidden oblique view. Images 04 and 12 are dominated by another building. Retain the distinct red roof finish at one end. The lower shops, right stack, roof plant, infill and rear face have the weakest support of the three. Family inference fills obscured regions.

Dimensions use a shared 2.86 m interval above a 3.85 m base and individual roof rises. Floor counts are OSM priors. The footprint orientation is a common fitted approximation. Satellite tiles constrain roof groupings but do not establish pitch. The separated stepped deck and vents are hypotheses. No pixel fusion was used. Orbit images reveal the inferred sides. Color uses opaque vertex shading. Individual balcony closures are partly synthetic. No full-height posts are added to open balconies.

## Reproduction

```powershell
python -m tools.review_asnom 1 2
python -m tools.package_capitol 68 70 72
```

Local sheets are in overfittedExports/renders/jane_sandanski under the house number. Check review2.jpg and all2.jpg. The renderer uses the same Chrome WebGL path as Capitol with per-camera stamps. The pass 02 and packaged GLBs have identical binary payloads. The node names reflect their different filenames. The independent subprocess rebuilds also match. Each package includes a recipe, ordered geometry, manifest, lighting, standalone Python sources, frame references, projected DXF outlines and 16 export tests. Three worker threads tested width 16/52, depth 17/44, floors 6/30 and alteration setting 0/4. These validate generation and light IDs. They do not prove architectural validity under every combination. Live library registration, full structural editing and end-user approval remain pending.

## Pass 03 · supervised refinement, pending export

Run `python -m tools.review_asnom 3` from the repository root. This stage uses local preview files and shadowed RTX rendering. The earlier packages and default recipe remain at pass 02. Do not treat the files in review/ as pass 03. The earlier DXF outline writer only understands axial boxes. For publication include the connected roof triangles and tilted elements in the drawings.

- **72** · Frame 01 shows the stair rising below a red awning, a landing, railing and ramp beside shop windows. Lift the concrete spine above the door. Use five steps, a sloping approach, two fascia colors, shop transoms and localized planting. Preserve the skipped first slab. Set the last outer residential bay back 0.54 m. The modeled ramp runs along the shop and differs from the photographed alignment. Graphics, tread measurements and obscured shop interiors are unavailable.
- **70** · Frames 00 and 03 show the brick gable with an abrupt change in pitch line and more than one upper terrace. Recede the outer two floors by 1.05 m, keep a separate raised central section, and bring the upper window sills down at terrace doors. The lower entrance is largely concealed. Roof rise 3.05 m and the inferred side openings need independent confirmation.
- **68** · Frame 02 constrains the left stack of enclosed, planted and exposed bays. Recede the outer two levels by 1.32 m. Use two red roof fields on the northern half and an offset service head. The central shop access, hidden right stack and back remain contextual. The measured-looking offsets in this recipe are hypotheses in metres.

The four transverse roof bays each contain two slopes on each side of the ridge. Sixteen closed wedges, edge flashing, individual flue groups and a shorter ventilated lift room replace the flat tiers. Satellite crops are north up. The inspection orbit looks obliquely toward the center. Registration and roof pitch remain approximate.

After inspecting the first refinement renders, move the ramp beyond the shop glazing and replace upper ledges crossing windows with terrace slabs at floor level. Inspect all 89 camera pairs and the opening, high and orbit views. The local sheets are brick_street03.jpg, brick_roofs03.jpg and brick_entries03.jpg in overfittedExports/renders/jane_sandanski. Preview counts for 68, 70 and 72 are 46,668 / 56,040 / 36,132 triangles and 376 / 450 / 300 light channels. Run `python -m unittest tests.grammar.test_jane_towers` for component checks. The 16 extreme export and light checks per tower used tools.package_capitol.variant with build bound to stage 3. Visual checks cover native forms. No claim is made that every extreme combination is habitable.

## Approved pass 03 release

The approved exports supersede the earlier review folders. Run python -m tools.package_capitol 68 70 72 from the project root. [Released folders](../../../overfittedExports/3D_data/Jane_Sandanski/) contain the full stage 3 source and settings. The DXF now projects GLB vertices for inclined elements and roof triangles. Each GLB binary buffer matched its approved preview. Only the GLB node names changed for address traceability. All three archived standalone rebuilds were byte-identical to their releases. All 48 variation checks passed. The indexer for the previous district remains separate.
