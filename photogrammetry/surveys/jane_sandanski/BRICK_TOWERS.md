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
