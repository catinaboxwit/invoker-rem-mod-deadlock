# Runtime recovery — test.6

The user tested the previous candidate in Deadlock: idle played, but movement, jumping and casting appeared frozen. The compiled graph revealed the cause. New face, orb and dragon states all had `m_nLayerBoneMaskNodeIdx = -1`; their idle clips therefore covered the full body. The source builder put StateLayerData inside each pose graph. CSDK expects it in the state's secondary ValueTree. Moving it there produces actual compiled masks. A new regression audit checks all nine gameplay and three UI overlay states, including zero bone weight for all five facial states.

The original base gameplay graph still drives locomotion, first jump, traversal, melee and ability state transitions. Six Invoker run variants, seven ranged gestures and the second-jump Tornado clip remain routed. Compiled motion was independently sampled after export: run thigh motion, jumping pelvis rotation, casting arm motion and ranged arm motion all vary. Runtime-test.6 still needs an in-game confirmation; it is not marked game-tested.

The right hand now has a dedicated sixteen-bone mask containing only wrist/fingers. It retains the claw without freezing the arm, torso or legs. The three hero-held orb meshes were removed from the hero's export collection and retained as helper source objects. The archived orb bone layer is still compiled but has no visible hero meshes.

Lil Helper's NPC, attached and hero-selection assets are overridden with the Quas/Wex/Exort meshes. NPC attachments, original skeleton and stock animation graph remain. Its old invisible sphere is a proxy, so the orb fit uses the visible hero-selection helper's footprint rather than the sphere. The cluster is rigidly bound to the helper's cog and follows the helper's motion; independent original orb jaw/limb animation cycles are not wired to its stock graph in this build. Original model particle_cfg entries were removed to avoid the vanilla helper visual appearing over the replacement.

The attached helper defaults to an empty bodygroup: compiled default mask 1 and render-mesh mask 2 do not intersect. The NPC and UI variants default visible. This leaves the hero's claw empty, including when the attached helper would otherwise appear. All three compiled models reference the three correct orb materials.

Foot correction is baked into the idle, six runs, seven ranged gestures and two standing ability clips. It flattens heel/toe support, solves the two-bone legs to contact targets, and lowers the pelvis only as needed. It does not alter the original rest skeleton or force jump/swing phases onto the floor. Initial contact checks are sub-millimeter except run variant 5 at approximately 1.24 mm. Ordinary run contact transitions were smoothed using a cyclic height envelope while retaining planted feet; their final contact error stays below 2.36 mm. The two authored hopping gaits retain their vertical arcs. Ground-jump/traversal and melee clips remain stock and can still use transient toe-weighted poses.

The dragon's main tail chain is exactly half the previous length: approximately 0.39856 m instead of 0.79713 m. Girth and the 6.5 cm grip tip are retained. The body keeps its existing size and moves closer to the grip to make the new length feasible. Mesh basis, all dragon life shapes, bone rest positions, body collision guards and segment lengths were updated together. Fixed-length skinning and rigid cross-section controls remain.

The short-tail offline stress test preserves at least 98.5% of section area and rendered chain lengths within 0.0005%. The approximate physics points still show transient compliance, and tighter folds/terrain contact are not proven free of clipping. In particular the offline preview does not run Rubikon or all live character contacts; body height, floor contact and roll need client testing. Do not call this a final physics release.

Validation reports:

- `v6_layer_mask_audit.json`: compiled mask regression.
- `v6_compiled_motion_audit.json`: real compiled clip variation.
- `v6_foot_plant.json`, `v6_smooth_run_plant.json`: stance correction/contact smoothing.
- `v6_helper_audit.json`: materials, graph preservation and default visibility.
- `native_skeleton_audit.json`, `runtime_audit.json`, `dragon_v5_compiled_skin_audit.json`: skeleton, graph, material, physics and constraint checks (the skin audit filename is historical).
- `dragon_v6_drag_preview.json`: offline contact/deformation approximation.

Current source: `assets/rigged/invoker_runtime_v6.blend`. Run the avatar builder once on v5, then the run-plant smoother once on v6. Do not apply rescaling to its own output. Helper donors can be exported from v5; export UI first so NPC fitting can use its visible bounds. Run native export and all action exports, compile, validate, stage dependency closure, then package test.6. No live installation or publication was performed.

Final packaging: 130 compiled custom resources and 81 stock references verified with no missing dependencies. ZIP contains exactly one VPK; manifest/staging/current compiler outputs match by SHA-256; Source 2 Viewer hash/CRC verification succeeds. The hero mesh has six material draws and no orb materials, while each helper override has the three orb material draws.
