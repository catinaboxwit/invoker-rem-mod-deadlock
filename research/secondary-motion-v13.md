# Secondary motion and isolated Persona second jump — 2026-11-05

User reports test.12 looks better, but clothes and dragon remain stiff; custom Persona animations such as the second jump are absent. Read-only deployment audit confirms the enabled VPK is an exact test.12 match. The absent custom clips are deliberate in the recovery build, not a missing dependency or lost source action.

## Findings and implementation

The old model does contain physics (102 nodes, 79 dynamic), but has **zero `m_NodeBases` rotation frames and zero `m_CtrlOffsets`**. Its garment dynamic controls have very strong animation vertex attraction: approximately 0.932–0.970. A physics-node count alone was therefore insufficient evidence for natural visible secondary motion.

The isolated test.13 source puts the cloth under the canonical `Softbody` → `Folder` named `cloth` hierarchy, retaining `ClothParams` alongside that folder. This hierarchy is based on the local ValveResourceFormat cloth extractor. Earlier broad statements that CSDK 13 cannot compile any Softbody container were too strong: this exact hierarchy compiles successfully. A root-layout probe produces garment frames but drops the six explicitly declared dragon frames; the canonical layout preserves all 58 frames.

Each of the 13 four-joint garment chains now has three-sided simulation extrusion, radius 0.45 Source units, giving an orientation basis rather than an unframed line. The attached roots remain static. Dynamic goal strengths are 0.32/0.20/0.12, damping zero, and stray radii 2/4/5 Source units. These compile to vertex attraction 0.032768/0.008/0.001728, confirmed on all 39 original dynamic garment controls. With nonzero goal damping, the weakest goals still compiled to vertex attraction near 0.96; that failed tuning was corrected before packaging. Generated ring controls carry gravity; their center controls have zero gravity, as expected for this generated representation.

Six explicit `ClothNode` declarations supply two-axis rotation bases for the simulated dragon controls: tail3, tail2, tail1, tail0, body-front and body-mid. Each uses a forward control and its existing side rail. The grip/root remains pinned. World collision is explicitly retained on these controls. Existing simulation masses are verified unchanged. The original render skeleton, anatomical tail skin constraints and all 381 combined dragon rod-pair intervals remain intact, including fixed lengths, bend limits, body guards and the third volume-support rail. No dragon or garment mesh is reweighted or resized. This addresses concrete physics-output/attraction defects, but does not prove the previous live rigidity had no other contributing cause.

The compiled result has 258 nodes, 196 dynamic, 52 garment rotation frames, six dragon rotation frames and 156 garment control offsets. The seven body capsules remain, and garment displacement limits do not exceed five Source units (0.127 m). Solver iteration/air-drag edits and Softbody sleep settings were tested but did not appear in this toolchain's compiled data, so they are not claimed as working changes and were removed from the recipe.

## Animation isolation

Start with the test.12 payload, replace only the hero model, and add the verified test.10 second-jump clip plus its single in-air leaf graph. The graph retains the stock ground jump and replaces only `InAir/Jump_Types/SM/Jump_Air/jump_air`. The clip has the original 89-frame/2.9333-second non-additive contract; its existing recipe turns the pelvis over 0.65 seconds, retaining Tornado limbs and baked IK targets. This restores one custom action without reintroducing the rejected idle/run/ranged set or any broad idle layer. Other Persona animations are still a separate unresolved runtime task.

## Validation and reproducibility

1. `python scripts/inspect_secondary_motion.py` snapshots the actual test.12/stock physics and model data.
2. `python scripts/probe_secondary_motion_v13.py canonical` generates and compiles isolated addon `invoker_rem_physics13_canonical` from the preserved stock-motion A source. `config/v13_dragon_frame_masses.json` records the per-frame declaration mass multipliers; inverse masses are compared with the previous compiled model. No calibration change was required in the final build.
3. `python scripts/build_secondary_motion_v13.py` verifies skeleton names, parents and bind transforms; metadata/skin constraints; all garment and dragon frames; actual attraction; world collision; preserved rod bounds; the second-jump binding; dependencies; and ZIP/VPK integrity. It stages 73 resources and writes the package and audit.
4. Export the packaged model through `staging/v13_review_game/gameinfo.gi` into `assets/compiled_review/v13_secondary_motion.gltf` with Source2Viewer's glTF exporter and animation filter `__none__`. `python scripts/audit_v13_mesh.py` compares it against the prior compiled model: all 15,060 vertices across six primitives have exactly identical positions, skin weights by bone name and triangle indices. This is a static geometry comparison. The exporter emits an unchanged legacy `ui_hero_reveal` load warning; the packaged RERL dependency audit has no missing references.

Output: `dist/young_invoker_rem_0.1.0-runtime-test.13-secondary-motion.zip`, matching VPK/manifest. VPK SHA256: `bebeb49800c6f85bdb73e5e39484d2b6921fbac3f922be9541fdc023eab4ac53`.

Reports: `v13_secondary_motion_audit.json`, `v13_compiled_mesh_audit.json`, `v13_dragon_mass_calibration.json`, `v13_vpk_verify.log`; source probe physics/model snapshots under `reports/v13_*_canonical.json`. The root-layout probe is diagnostic only and is not packaged. No live Steam files were modified, and no installation, publication or actual Rubikon simulation was performed.

Next acceptance step: `dist/SECONDARY_MOTION_TEST13.md`. User must confirm visible cloth/dragon response and that the isolated spin does not regress normal motion. Full custom locomotion/ranged playback, unanimated retarget spine joints/left carry arm, and clothing/dragon collision quality remain open until tested. Do not infer live physics quality from these offline data checks.
