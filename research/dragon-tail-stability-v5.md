# Longer, round tail — runtime-test.5

The user's latest size request is relative to runtime-test.4: free tail length is 2.5 times longer (approximately 0.797 m of main chain), and girth is 1.4 times wider. The hand anchor stays fixed. The body keeps its 1.6-times v4 size and moves 0.45 m rearward and 0.05 m down in the rest fit to provide trailing space. A separate 0.065 m tapered tip extends through the grip.

The flexible section has been remodeled as a continuous rounded tube with 40 longitudinal spans and 16 vertices around each section. It joins the existing body boundary. Body vertices, materials and the 16 restrained life poses remain; four duplicate body seam vertices were welded. The current mesh has 4,018 vertices: 3,330 rigid body vertices and 688 tail vertices. The tail uses the dragon material and a small opaque body-color UV region; the source atlas is not stretched along the long new surface.

Physics points no longer directly skin the tail. Five separate skin bones form a fixed-length chain rooted at the hand. Native Point constraints restore their bind offsets; four Aim constraints follow the simulated chain, and the body control copies simulated torso orientation. This prevents solver point-distance errors from directly lengthening the rendered bone chain.

Thirty-six intermediate ring controls distribute deformation rotations between these main bones. Each ring is weighted rigidly to one control. Each intermediate control has a Point constraint interpolating endpoint positions, an Orient constraint explicitly resetting to its left endpoint, and another Orient constraint blending toward the right endpoint with a bind-frame rotation offset. This spreads a large bend or twist across several sections rather than blending opposing rotations inside a single cross-section. The main skin chain and ring controls are not cloth simulation nodes.

The model has 383 bones: original 283, 52 garment controls, seven dragon simulation/support bones, five main skin bones, and 36 ring controls. The original 128 AG2 sample bones, 49-bone low LOD, 50 face channels, 24 custom clips, 75 clip bindings and 28 ragdoll joints remain. Compiled constraints total 155; the skin audit explicitly checks all 118 new Point/Aim/Orient constraints, including offsets, weights, aim axes and hierarchy.

The paired drag rails now have five third-axis support points, forming cross-section triangles. Body/tail bend guards supplement the prior segment-length, twist, nonadjacent-tail, body-exclusion and ground-contact constraints. The FeModel has 102 nodes (23 static and 79 dynamic), including 39 moving garment nodes and 40 moving dragon nodes. Body collision coverage remains 20 spheres plus four tail midpoint contacts and seven character capsules.

A rest-fit error was fixed while rebuilding the attachment: editing ShapeKey.data does not update Mesh.vertices. BMesh was constructing the seam from old body positions while the bones and shape-key basis used the new trailing position. Both representations are synchronized before building the seam. The life audit now checks that the saved raw mesh and shape-key basis agree.

The offline test covers 281 steps: idle, opposite sharp turns, and a stock quick-melee sequence. It measures fixed-chain length and all 41 section areas. Current measurements are in `reports/dragon_v5_drag_preview.json`. The compiled skin field audit is `reports/dragon_v5_compiled_skin_audit.json`; stock melee/FK shape checks are `reports/dragon_drag_deformation_audit.json`.

This is not a zero-intersection guarantee. The offline solver approximates distances and floor contacts, not Rubikon or the complete character/terrain collision system. Simulated control points can still have transient compliance (the stress approximation reaches approximately 18.2%), but these translations are no longer applied directly to skin vertices. The fixed skin chain and rigid ring skinning protect length and cross-section. Surface edges on the inside/outside of a sharp bend can still compress/stretch, and whole-tail self-intersections, floor contact, grip, body roll and engine constraint/cloth evaluation order need in-game testing. Later preview orbs use an incomplete follow emulation; their appearance is not a new runtime orb change. Lighting in Blender previews is not Deadlock lighting.

Rebuild in isolated Blender processes, starting from v4:

1. `lengthen_dragon_tail.py` on `invoker_runtime_v4.blend`.
2. `rebuild_dragon_tail_surface.py` on the resulting `invoker_runtime_v5.blend`.
3. `add_tail_twist_support.py` on v5.
4. `add_tail_grip_tip.py` on v5.
5. `export_native_sources.py` on v5, then `compile_csdk13.ps1 -Runtime`.
6. Run native/runtime/tail-skin, deformation and life audits, export compiled review geometry, and run the drag preview.
7. Stage dependency closure, package `0.1.0-runtime-test.5`, verify ZIP contents and VPK hashes/CRCs.

Do not run individual resize/ring/tip builders repeatedly on their own output. The previous runtime-test.4 ZIP remains available for comparison. Nothing was installed into the live game or uploaded.

Final package verification passed: 127 custom compiled resources, 78 stock dependencies, no missing references; ZIP contains exactly one VPK with matching manifest hashes, and Source 2 Viewer VPK hash/CRC verification succeeds. Current preview is `dragon_v5_drag_168.png`; earlier development captures were moved to `assets/rigged/previews/archive/v5-prototypes/`.
