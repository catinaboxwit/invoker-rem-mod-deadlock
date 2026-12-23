# Test.24 build and resume notes

User request: restore the previous running motion, rotate the Persona claw upward, and open the book after a 0.5-second delay during Rem's existing raised-left-arm resting idle.

The payload uses the complete confirmed test.22 as its baseline, with the independent Persona finger geometry and body morph atlas from test.23. It excludes all 24 test.23 movement overrides. There are 2,158 resources: 2,153 byte-identical to test.22, two changed existing resources (hero and body atlas), and three additions (two idle clips and the book morph atlas). Native hero sampling remains 128 bones/49 at low LOD; the 414-bone render skeleton's bind frames/parents are unchanged. No additional hero graph or sampling skeleton is packed.

The right wrist has one native orientation constraint relative to `arm_lower_R`. Its offset was measured from the actual Persona finger surface so the curled palm normal aligns with world up in the default idle. The original 16 independent finger parent constraints remain exact. The orb attachment receives a compensating local offset to keep its old idle world center. Source body mesh, other clothing, native cloth FE data, camera metadata, neck constraints, voices, helper and effects are preserved.

The original Persona book is extracted under `assets/v24_reference/dota/models/heroes/invoker_kid`. It contains 1,792 source vertices, two influences per vertex, page roots and eight leaf bones. Nine poses sample `idle_rare_2_book` frames 57–75 at 30 Hz. Animated source root travel is removed; actual page/leaf rotations are retained. Eight incremental morph targets sum to those exact fitted poses. The fitted reading root changes smoothly during the opening, with the pages facing upward toward the hero. Original Rem & Relaxation closure belts are separated at their fastening seam and assigned to source covers by nearest source skin. The held strap retains its P0/P1 grip skin and tucks to a compact grip loop during opening. Thrown/detached geometry stays at test.22's closed book.

Only `tail_8` orientation changes in the two native idle clips: `weapon_to_occ_idle` and `out_of_combat_stand_idle`. All visible body/arm/root/leg tracks, original clip duration (39 samples / 1.2667 seconds), root motion, sync, events and sampling contracts are unchanged. `tail_8` has no visible skin weights and is included in low LOD. Its original facing angle remains below 135 degrees across the surveyed installed clips and custom double jump. An angle of 140–175 degrees encodes opening progress. Eight native DotToMorph constraints decode successive intervals. The native solver measures guide Z against guide-to-target direction and fades against guide Y; the authored guide keeps Y perpendicular to that direction. The transition encodes clamp((time−0.5)/0.6); the resting loop holds the open value. Other stock states close the book as their guide resumes. Full graph transition behavior remains untested in game.

Important source bind lesson: the carried book uses a separate mesh inverse bind from the character even though they share joint nodes. Correct native-source-to-posed-world mapping is `native_pose(pillow_1) @ IBM_gltf @ Rx(−90°) @ Rz(−90°)` with translations in metres. Left-conjugating the IBM with the character axis produces incorrect placements. `verify_book_skin_space_v24.py` compares the actual compiled and native-source surface centroids using the book's own IBM. The reading fit is stored in `config/v24_reading_fit.json`; the source-to-native fit is in `config/v24_book_opening.json`.

Current isolated addon: `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_book24`, matching game output. Current staging: `staging/v24_compiled`. Compiled review: `assets/compiled_review/v24_open_book.gltf`. Do not pack the compiler's generated hero sampling skeleton. Do not rerun preparation unless intentionally resetting the isolated addon.

Rebuild in sequence from the project directory:

```powershell
python scripts/author_opening_book_v24.py
python scripts/author_book_idle_controls_v24.py
python scripts/compile_book_idle_v24.py
python scripts/stage_book_idle_v24.py
python scripts/export_book_review_v24.py
python scripts/inspect_compiled_book_v24.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts/review_open_book_v24.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts/verify_book_skin_space_v24.py
python scripts/audit_book_idle_v24.py
python scripts/build_book_idle_v24.py
```

Stop on an error; inspect Blender logs because its exit status alone does not prove script success. Do not audit staging concurrently with restaging. Compiler logs require `0 failed`; existing simplified sleeve/cape fit messages are retained from the working build. Both generated book and body morph atlases are present in the payload.

Reports: `reports/v24_content_audit.json`, `v24_pose_review.json`, `v24_book_skin_verification.json`, `v24_package_audit.json`, and `v24_vpk_verify.log`. Package manifest also sits beside the ZIP in `dist`. No live game files were changed; no upload/publication was performed. The next step is the in-game test sequence in [the test guide](../dist/OPEN_BOOK_IDLE_TEST24.md), particularly interruption/re-entry into the opening idle, live hand orientation and book/strap alignment.

Final VPK SHA-256: `00b52160f50a16ac6d45062ab5a5219fd285355f75fed91c9a3f0e2b2275b38f`. ZIP contains exactly one verified VPK. Resource dependency check found no missing references.
