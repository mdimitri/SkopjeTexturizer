# Jane Sandanski 111, 109A and 113 | Group 06 | Review

[Register](register.md) / [Procedural source](boulevard.py) / [Review](../../../tools/review_boulevard.py)

These neighboring boulevard properties share a commercial and office use. The reconstruction has three distinct street designs. The register has 21, 20 and 18 rows respectively. The contact sheets include repeated positions, vegetation and neighboring subjects. Review the paired images individually. There is no pixel fusion. Local +Z faces the boulevard.

## Evidence and uncertainty

* 111, osm_38004667. Begin with the highest remaining sector coverage. Row 0 shows dark glass verticals, a red sign field and a blue band. Rows 2 and 4 show the rear projection with angled glazing and equipment. Row 15 shows a raised side entrance, end projections and red rails. The roof tile suggests a segmented longitudinal lantern, perimeter changes and equipment clusters. The model approximates the roof as a deck with parapet and projecting bays. Exact edge profiles, ramp slope, mechanical layouts and dimensions remain uncertain. 21,132 triangles and 1,328 glazing IDs.
* 109A, osm_38004666. Rows 12 and 13 support a curved blue center, pale rounded towers and a shop base. Rows 10 and 3 show a different rear grid with horizontal top glazing, canopy and columns. Four floors estimated from these photos. The roof tile constrains the positions of the towers. The curvature, storefront divisions and small roof fixtures need review. 18,792 triangles and 863 glazing IDs.
* 113, osm_38004668. Rows 11, 3 and 8 show red end panels, white concrete frame and gray windows. Row 17 offers a limited view through trees. The rear porch is inferred from the small projection visible above. A ribbed feature on the red roof is interpreted as a skylight. No independent confirmation of its material, the roof pitch or the entry arrangement. 7,608 triangles and 215 glazing IDs.

## Reconstruction and checks

00 verifies envelope direction. 01 separates street and end rhythms, rough roof type, vertical bays, curtain wall and brick framing. The first review exposed rectangular projections, flat ribbon glazing and absent roof features. 02 adds angled glass facets, ramp, entrance steps and rails at 111, faceted curtain curvature and rounded stairs at 109A, and inset panels, mechanical units, roof ribs and porch at 113. Reinspection led to reduced checkerboarding, a chamfered upper projection at 111 and a broader canopy at 109A. Colors are vertex approximations. No lettering, tenants, parked vehicles, trees or adjacent buildings in the models.

Run `python -m tools.review_boulevard 0 1 2` with local tiles, captures and Chrome. Review uses the RTX 4070 Laptop WebGL renderer with per-view resume. See boulevard_street2, boulevard_second2, boulevard_detail2, boulevard_plan2, boulevard_roof2, boulevard_orbit2 and boulevard_sequence2 JPEGs under overfittedExports/renders/jane_sandanski. Camera corrections in camera() apply only to comparisons, with shifts up to 10 m on an axis. The site anchors remain unchanged.

Run `python -m unittest tests.grammar.test_boulevard tests.grammar.test_gallery_blocks tests.grammar.test_frame_blocks`. Seven tests passed. Threaded GLB generation and lighting validation passed 16 variants per address using width 32/95, depth 16/36, levels 3/12 and alterations 0/4. These checks do not certify every intersection. All three are local review candidates.

## Pass 03 | unbranded commercial study

No business names, logos, advertisements or rooftop billboards are part of the models. Opaque architectural fascia remains where supported. This rule also applies to future survey reconstructions. The original source photos are unchanged and may contain lettering.

* 111. Street 0, 7 and side 15 plus parking 2 and 4. Neutral cladding over the old vertical sign field, bronze glazing, framed sidelights at the ramp landing, handrails, a covered rear door and coping over the projecting end bays. The mechanical bank has grilles, guards, feet, duct and exhaust details. The tile does not resolve every appliance or exact parapet offset. 22,752 triangles and 1,330 lighting channels.
* 109A. Street 12 and 13 plus rear 10 and 3. Cobalt glass, staggered opening sash positions, a deeper threshold with canopy posts and lights, and one entrance between two glazed rear displays. Roof curbs, stair drum equipment and edge flashing are approximate. 19,872 triangles and 865 lighting channels including fixtures.
* 113. Rows 11, 3 and 17. Lower reflectivity office glazing, downstands and trim to the rear canopy, side glazing, two entrance lights, metal drip edges, rake flashings and short capped vents. The rear entrance is inferred, including its access and hardware. 7,872 triangles and 219 lighting channels including fixtures.

The GLB writer opts into separate material primitives only when the recipe marks finishes. Draw every primitive with its own index accessor offset. The primitives share vertex attributes, including individual night IDs. Glass is opaque, tinted and reflective. The review uses a procedural environment, with no sky or photos embedded in the model. Reflections in another viewer depend on scene lighting.

Run `python -m tools.review_boulevard 0 1 2 3` for the local sequence. See boulevard_compare3, boulevard_entries3, boulevard_plan3, boulevard_roof3, boulevard_orbit3, boulevard_street3, boulevard_second3 and boulevard_detail3 under the local render directory. Eight tests passed with the prior command, including an unbranded material and night-channel test. All 48 geometry and lighting variants passed and all three previous GLBs regenerated byte for byte. No production packages issued.

## Approved pass 03 export

Run `python -m tools.package_capitol 111 109A 113`. Each unbranded package passed its standalone byte comparison, 16 variants, and comparison of the GLB payload, material definitions and mesh including lighting against the local review.
