# Test.25 — runtime correction for the raised-book idle

The user supplied an in-game screenshot of the closed book held upright after standing still. Read-only inspection found Test.24 enabled as `citadel/addons/pak12_dir.vpk`; the installed hero matched Test.24, and both idle clips were byte-identical to their packaged versions. A compiled `out_of_combat_stand_idle` preview with the book morphs forced closed reproduces that raised-book pose (`v25_diagnose_closed_ooc.png`). The animation target is retained. The reported failure is runtime opening, not an established different animation target.

Test.24's offline test explicitly applied its DotToMorph math to shape keys. That verified the clock and mesh, but did not establish live activation. Test.25 replaces those eight constraints with the engine's `m_boneFlexDrivers` data. The model's `FLAG_ANIMATION_DRIVEN_FLEXES` bit (0x200000) and `tail_8`'s `FLAG_BONEFLEXDRIVER` bit (4) are enabled. These were absent in Test.24.

The native driver fields and flags are documented in the [Deadlock ModelBoneFlexDriver schema](https://s2v.app/SchemaExplorer/deadlock/modellib/ModelBoneFlexDriver_t), [control schema](https://s2v.app/SchemaExplorer/deadlock/modellib/ModelBoneFlexDriverControl_t), [translation component enum](https://s2v.app/SchemaExplorer/deadlock/modellib/ModelBoneFlexComponent_t), and [model flag enum](https://s2v.app/SchemaExplorer/deadlock/modellib/PermModelInfo_t::FlagEnum). These establish the supported data route, not proof of runtime playback for this package.

The original unused sampled `tail_8` Z translation encodes 40–48 Source units. Eight controls each map successive one-unit intervals to the unchanged incremental book morphs. All surveyed installed native clips have local Z between -0.00976 and 0.00598, safely below the opening interval. Z also avoids a large difference between absolute and bind-relative translation because its bind value is nearly zero. The same two clips are modified: transition `weapon_to_occ_idle` encodes clamp((time−0.5)/0.6); `out_of_combat_stand_idle` holds the open value. Original guide rotation is restored. Only guide Z position differs from stock; native body/arm tracks, timing, events, root motion, sync and sampling remain. The guide has no visible skin weights and is sampled at low LOD.

The isolated addon is `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_book25` with matching game output. Sources and geometry are copied from Test.24. CSDK's editor `DriverBone` class is a Skeleton helper and does not emit this native flex-driver record. Therefore `patch_native_book_driver_v25.py` adds the native driver after compilation. Recompiling the hero requires rerunning that patch before staging.

`kv3_resource_writer.py` writes uncompressed KV3 version 4 following the layout in the local ValveResourceFormat `BinaryKV3.Serialization.cs`. It preserves the original DATA format GUID and resource annotations, updates block offsets/lengths, and retains every other compiled block as opaque original bytes. The patch is read back through Source 2 Viewer and checked field by field, with whitespace around the embedded metadata normalized. Name tokens use the same StringToken hash as the existing bone constraints. Applying the patch twice is byte-identical. Compared with Test.24, only DATA and compiler provenance RED2 differ inside the hero: render buffers, skin, morph rules, morph atlas references, skeleton bind/parents, cloth/physics, attachments and other compiled blocks remain byte-identical.

Payload: 2,158 resources, 2,155 unchanged from Test.24. Only the hero and the two idle clips change. The separate dragon, orbs, voices, cloth, movement rollback and upward claw are retained. No added sampling skeleton or graph is packed.

Rebuild sequentially, stopping on a failure:

```powershell
python scripts/prepare_book_flex_v25.py
python scripts/compile_book_flex_v25.py
python scripts/patch_native_book_driver_v25.py
python scripts/stage_book_flex_v25.py
python scripts/export_book_review_v25.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts/review_book_flex_v25.py
python scripts/audit_book_flex_v25.py
python scripts/build_book_flex_v25.py
```

`prepare` resets the isolated addon from Test.24. Check Blender logs as its exit status alone does not establish success. Do not audit during staging. The review uses actual compiled guide translation and applies the documented mapping; it does not execute Deadlock's graph, flex update order, IK, cloth or particles. Test.24's skin-space report is reused only because the compiled book geometry/skin/morph blocks are byte-identical. Live activation still needs the user's game test.

Reports: `v25_native_driver_patch.json`, `v25_content_audit.json`, `v25_pose_review.json`, `v25_package_audit.json`, `v25_vpk_verify.log` under `reports/`. Package manifest is beside the ZIP in `dist`. Test.24 remains archived; Test.22 remains the earlier confirmed movement rollback. No live game installation or publication was performed.

Final VPK SHA-256: `411da2b32b4e390f3f5d04b3a634be86599adf33356dd02051dff5815cdc0762`. The ZIP contains exactly the verified VPK; no resource dependencies are missing.
