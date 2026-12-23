# Test.33: undo stretched calves and reconcile late foot IK

User live feedback on Test.32: vertically stretched calf wraps/model, increased height, still standing on toes. DMM warned about core files, while the game appeared stable.

## Diagnosis

The installed `pak12_dir.vpk` matched delivered Test.32 byte-for-byte. The current native Familiar graph contains two ankle `CNmTwoBoneIKNode` definitions (58/59), reading separate root-parented `leg_R_IKTARGET` and `leg_L_IKTARGET` bones via constant target nodes 67/62. Test.32 retargeted FK legs but left these virtual target tracks unchanged. Authored standing/run samples had up to 115 mm / 42 degrees target disagreement. This is a plausible runtime override path; the full native solver was not executed offline.

Test.32 also enlarged the lower leg from about 0.1206 m to 0.2825 m and added a fixed 0.0964 m pelvis lift. Revert both. Keep all native hip/calf/ankle/toe translation layers exactly, with unchanged mesh, UVs, bind pose and skeleton.

## Implementation

Base is `staging/v31_compiled`, never the failed Test.32 output. Reuse original native source inventory frozen in `config/v32_pose_source_inventory.json`. Only the 48 stance/locomotion clips selected by the prior spine filter are authored. Other native actions and the working Persona second jump stay at Test.31.

Keep Persona-derived spinal and foot orientation offsets. Measure shoe clearance by rigidly rotating actual compiled boot vertices around the existing toe contact (`measure_flat_boots_v33.py`). Solve legs with original per-frame segment lengths, preserving all leg/foot position layers. Project pelvis into the allowed reach shells of both legs, including minimum reach: the first audit caught a crouch-turn with 17 mm toe error because its foot was too near its hip. Adding the minimum shell resolves the over-fold without stretching. Stable anatomical knee poles avoid the original animal rig's singular knee plane.

Bake both virtual IK targets to the final solved ankle world transforms, converted into root-motion-parent local space. Thus clip FK and native late IK request the same pose. Keep previous head/wrist world orientations and the reading-only head-relative arm solve. Preserve all native frame counts, durations, events, root/sync data, float/secondary metadata and model-space sampling contracts using `native_clip_metadata_v32.graft` after CSDK pose compression. CSDK cannot compile the game's newer TaggedSound event class, so only its pose data is used.

## Warning investigation

`reports/v33_foot_ik_diagnosis.json` confirms `scripts/abilities.vdata_c` is the only scripts resource. The Test.31 vanilla snapshot matches the current installed game's table. Only three Rem-only sound routing fields differ; all other values and resource type annotations were checked in Test.31. No stats change. Retained to preserve the requested Invoker hero-hit sound and remove bullet whiz. DMM documentation: https://docs.deadlockmods.app/developer-docs/mod-compatibility . No core table is introduced by this posture pass.

## Build/resume

1. `python scripts/survey_foot_ik_v33.py` (diagnosis expects installed Test.32; don't rerun after changing installs and interpret a false match as an error).
2. Blender background `scripts/measure_flat_boots_v33.py` (working Test.30 compiled body reference).
3. `python scripts/author_posture_v33.py`.
4. `python scripts/compile_posture_v33.py` (all 48; `--changed` is only for comparing against the saved first-pass authored hashes).
5. `python scripts/stage_posture_v33.py` then `python scripts/export_posture_v33.py`.
6. Blender background `scripts/review_posture_v33.py`; append `-- --checks-only` to skip repeating renders.
7. Blender background `scripts/check_reading_preservation_v33.py` (baseline is the working Test.30 compiled page skin).
8. `python scripts/audit_posture_v33.py`, then `python scripts/package_posture_v33.py`.

Metadata copies `reports/v33_model.json` and `config/v33_skeletal_book.json` are unchanged Test.30/31 hero data; the full content audit verifies the packed hero remains identical. Compiled review is `assets/compiled_review/v33_open_book.gltf`. Reports and previews use the `v33_` prefix. Independent authored FK/target comparison is `reports/v33_ik_target_comparison.json`; compiled target/ankle checks are in the pose report.

Private test only. No live game graph, cloth/physics execution, auto-install or publication. Test.31 is rollback. Use final package audit for hashes and counts.

## Final validation

The content audit passes all 48 clip contracts and confirms every original leg/foot translation layer remains unchanged. 2,215 packaged resources, 2,167 byte-identical to Test.31; no missing dependencies. The final compiled export has 353 pose samples including both crouch turns and crouched movement; 510 side-specific FK/IK comparisons have maximum 0.4373 mm position and 0.0885 degree rotation disagreement. Standing outsole heel/toe height difference is 3.77 mm left and 7.49 mm right, with minimum shoe clearance about 5 mm. The ankle-to-toe *bone* slopes about 6.5 degrees; that is not the outsole plane. Native calf length is about 0.12057 m, with no position-track scaling. The final authored toe path error is numerical noise and there are no reach clamps.

Reading page skin in head space differs at most 0.2719 mm from the working compiled reference. VPK per-entry bytes, hashes/CRCs, ZIP entry and contents all pass. SHA256: `66c9228f8164b3f780d580fe99437791c182129ff289e6ed2944510a4b2b0bf1`. ZIP: 46,738,742 bytes. No live test, installation or publication.
