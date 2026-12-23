# Tidehunter reference and dragon drag rework

Build: 0.1.0-runtime-test.3. Compiled and audited; not installed, published or tested in the client.

## Extracted reference

Tidehunter's left-hand object is the fish, not his right-hand anchor/hook. The extracted model contains the left clavicle/arm/wrist/fingers, required spine ancestry, offhand_weapon and fish_R0C0 through fish_R4C0: 20 bones total. Packed Blender and GLB files are in assets/tidehunter/extracted and dist/tidehunter_left_arm_fish_reference.zip. The Blender file keeps source actions, with irrelevant bone tracks removed. No live physics is baked into those formats.

The source game paths are models/heroes/tidehunter/tidehunter.vmdl_c and tidehunter_fish.vmdl_c. Original PHYS data is retained as tidehunter_original_physics.json; the left-fish subset is tidehunter_left_fish_physics.json. Its five C0 controls have five virtual C1 rail partners, two pinned roots and eight moving points. The original fish uses ground contact, mass/damping and rods that can contract to 5% of their maximum length. This contraction is unsuitable for the dragon tail.

## Why the previous tail broke

The previous dragon maps original tail_4/3/2/1/0 onto pillow_0/pillow_1/pillow_s_0/pillow_s_1. Those pillow controls have a different rest layout and independent positions during Rem's swings. In 99 stock melee frames, some original edges longer than 0.5 mm reached 12.388 times their resting length. See reports/old_dragon_deformation.json and the before image.

## Revised mesh and grip

The new mesh is rebuilt from the original 3,486-vertex forged dragon. Its previous uniform character-fit scale of 0.13460354 is retained. No additional body deformation or tail resizing is applied. Five new iv_drag_tail4..0 bones follow its actual tail joint positions, in reverse hierarchy from grip to body. The original tail blend weights are retained on those controls; non-tail influences consolidate onto the body-end control so all 3,334 body vertices move as one rigid shape. This intentionally preserves the existing carried-body behavior rather than introducing limb animation.

The root attaches directly to hand_L with the fitted grip offset. No dragon vertices use pillow bones. Rem's arm, fingers and melee graph remain compatible; Tidehunter's arm is a reference rather than a replacement gameplay skeleton. Two additional unweighted body-support bones mark the head and body middle. All original 283 Rem bones and the 52 garment bones retain their rest transforms and parents; the complete model now has 342 bones. The AG2 skeleton remains 128 bones in the original order, with the original 49 low-LOD bones.

## Runtime turning and ground contact

The engine ImportedCloth resource adapts the fish's paired-rail construction and damping. It adds anatomy-sized rod lengths, fixed segment lengths (minimum equals maximum), 35-degree two-span fold limits, loose diagonal twist guards and 15 fixed-distance constraints among six body support points. Body probes have individual ground radii so the body can settle/rotate rather than hanging from one oversized collision sphere. Mass, ground friction and mild animation attraction are tuned for the compact dragon; this is an adaptation, not a byte-for-byte physics transplant.

The compiled FeModel has 73 controls: 39 moving garment points, 12 moving dragon points and 22 static controls. All 12 dynamic dragon points have world collision. Seven object-space rail offsets are checked by parent/child names. There is one continuous rope, with no overlapping-basis warning. The body constraints preserve the support shape; the rendered body is skinned rigidly to its body-end control.

CSDK 13 requires ImportedCloth parent indices to address its combined pre-sort table, while rod indices are local to the import. The seven existing body-collider anchors precede this table. The generator accounts for that offset; the audit checks the resulting relationships instead of assuming successful compilation means correct parenting. New drag-bone definitions are also written explicitly under hand_L in ModelDoc from their actual DMX transforms, keeping the unweighted body probes' mesh/proxy orientations aligned. Compiler mismatch and overlapping-rope diagnostics fail the audit.

## Evidence and limits

- reports/dragon_drag_deformation_audit.json: 104 samples, including 99 stock melee frames and five FK tail articulation fixtures. Body-distance error is under 0.0002%; tail bone lengths are preserved. In the stock melee subset, edge-length ratios are about 0.99969..1.00055. Articulation fixtures intentionally bend the tail and show ordinary local skin compression/stretch; this is not a claim of perfectly rigid tail surfaces.
- reports/runtime_compiled_dragon_review.json: actual compiled mesh idle bounds agree with the authoring deformation within about 0.000003 m.
- assets/rigged/previews/dragon_melee_comparison.png: the same source melee frame and camera, old versus new skinning, with runtime physics inactive.
- assets/rigged/previews/dragon_turn_constraint_preview.png: independent offline PBD approximation driven by the compiled constraints. It shows construction/turn lag only, not Rubikon execution. This solver has numerical compliance (up to about 2.8% segment error in the sharp-turn fixture); it does not establish the game's actual solver accuracy.
- reports/runtime_audit.json: compiled skeleton, channels, graphs, ragdoll, garments, drag controls, body constraints and UI checks.

Actual Deadlock drag behavior remains unobserved. Fast melee, sudden turns, slopes, stairs, collisions, death and respawn need sandbox checks. World collision masks and runtime stepping may need tuning. Existing facial float-channel application and stock-pose neck limits also remain client-test items. The scripted physics preview intentionally excludes melee, whose root-motion extraction and graph transitions require the actual client.

## Rebuild

Use the isolated Blender profile. Run extract_tidehunter_reference.py in a fresh scene; rebuild_dragon_drag.py opens invoker_runtime_v2.blend and saves invoker_runtime_v3.blend. Validate with validate_dragon_drag.py, export_native_sources.py from v3, then compile_csdk13.ps1 -Runtime. Existing AG2 clip exports need no changes because the new controls are model physics bones. Run audit_native_sources.py, audit_runtime.py, stage_compiled_candidate.py --runtime, then package_dmm.py --compiled staging/runtime_compiled --version 0.1.0-runtime-test.3. Verify the VPK with Source2Viewer-CLI --vpk_verify.

The physics source schema was inspected in [Source 2 Viewer's ImportedCloth exporter](https://github.com/ValveResourceFormat/ValveResourceFormat/blob/master/ValveResourceFormat/IO/Extract/Cloth/ClothExtract.Imported.cs). Powered by [Source 2 Viewer](https://s2v.app) ([ValveResourceFormat](https://github.com/ValveResourceFormat/ValveResourceFormat)).
