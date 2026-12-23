# Reading book / overhead orbs — Test.36, 2026-11-07

Latest cumulative private test: `dist/young_invoker_rem_0.1.0-runtime-test.36-reading-orbs-book-fit.zip`. Base Test.35; rollback Test.35. No game files modified, installation, live test or publication. User asked for fitted cover straps, tucked inner-cover ends, a small further neck reduction, and original animated Dota-sized orbs above the reading idle with a smooth hand return.

## Surface-fit straps

`author_book_straps_v36.py` starts from delivered Test.35. All 2,044 Persona book triangles, normal/UV corners and original skin are preserved; all 1,690 triangles of the held Rem & Relaxation loop remain exact. Old closure strips are replaced with two dark leather bands, 0.78 Source units wide and 0.035 thick. Each has two cover halves with 64 exterior stations, 11 exterior fit controls and five controls at each end. Two compact brass keepers sit on the outer cover. New controls total 84, parented to pillow_1, with procedural Parent constraints followed by the existing book pose-space driver. No book shape keys.

Closed bands are fit to the actual book triangle exterior, retaining about 3 mm nominal stand-off. Posed surfaces and inner ribbon corners are ray checked; a minimum-norm constrained solve moves the exterior controls outward only as needed. Fore-edge ends move around the cover first, then tuck into the inside lip during the final 35% of opening, beyond the leaf/page footprint. Spine-side controls follow the book root. The original held loop is untouched. Dropped/thrown book remains Test.35, since these controls are specific to the carried/opening model.

The existing 11 book outputs retain their original key poses. Half-step samples make 19 input keys. Critical correction: native log-space quaternion averaging aligns signs to the first sample. Original ordering began at the closed pose, making the right cover cross the 180-degree branch between clock 45 and 46. The first sample is now the middle pose, clock 44; all covering/strap rotations share a continuous hemisphere. Review uses the native first-quaternion sign alignment, rather than scipy's shortest `as_rotvec()` branch. Driver input X/Y must retain the original [6.732269, 0.000002]; only Z is the clock. Earlier sparse/intersecting drafts were rejected locally and never packaged.

## Orb runtime path

The hero gains one procedural bone `iv_orb36_state`, parent head. A pose-space constraint uses the existing working `iv_book_clock27` attachment on tail_8 (relative tail_7). Its relative X displacement is a 0..1 reading signal, with smoothstep key outputs over clock 40..48. Body mesh/skin and all animation clips remain unchanged. Total render bones 510: original 425 plus 84 strap controls and one state guide.

Separate hitbox set `iv_orb36_fx` has five point capsules: hand orbit center, spine_3 overhead center, state bone, head origin, and head+one Source unit. The original three hitbox sets are exact. Five invisible persistent particles use `CreateOnModel` at desired set-local hitbox ordinals 0..4 and `LockToBone`; `SetControlPointsToParticle` writes live positions to root CP10/11/12/13/16. A layout child measures CP12–13 distance divided by CP16–13, normalizing entity scale. CP15.x approaches this reading value at 0.08 per simulation step.

The center interpolates hand to overhead, with a 0.22 m lift arch (4*u*(1-u)). A world-Z control-point rotation at 60 degrees/second drives three equally spaced orbit nodes. Orbit radius interpolates 0.0624 m to 0.32 m; original idles remain ACT_DOTA_IDLE and loop. Uniform scale starts growing at state 0.3, after leaving the hand. Reading maximum radii equal 0.23727337 m, the mean original Persona orb bound at the character's 0.44 fit scale. Model multipliers: Quas 5.60512071, Wex 6.02178603, Exort 5.06708175. Existing sprite/trail and deferred-light radius scaling follows the same delayed map, retaining the preceding half-FX treatment. Existing orb model/clip resources are byte-identical.

Only the ambient hand-orbit model hook changes to `iv_orb36_root` on root_motion. The old root particle path is overridden to spawn the guide children followed by the layout. Leaf model systems retain their original position lock and activity. Namespaced copies of FX avoid changing projectile particles. Camera, primary muzzle and existing attachments are exact. The original hand/muzzle locations remain important when the player attacks out of reading.

The state signal and particle definitions compile successfully, but native CP propagation/locking and graph exit behavior still require a live game check. The offline review reconstructs the compiled operators' math; it is not a claim that the native particle system was executed.

## Neck / preserved behavior

Head point-constraint target is shifted to lower the standing head by 6.71029 mm, about 6% of the previous default vertical neck gap. It does not change head rotations, neck rest frames, limb proportions, movement/action clips or IK. Test.35 cloth PHYS is byte-identical. Original 425 bind positions/rotations/scales/parents remain exact; spine_3 gains only UsedByHitbox for the FX guide. All prior clips/graphs/custom spin, voices, helper, projectiles, audio and shared Octarine container are byte-identical.

## Verification / resume

83 book pose checks pass with zero real strap/core triangle intersections and minimum sampled distance 0.99366 mm. 223 orb pose/state samples pass: 60.8996 mm minimum conservative character/book clearance, 18.9223 mm minimum pair gap, original idle motion and equal reading bounds. The return reaches state 0.000551 after 3 seconds at the 30 Hz illustrative step rate. No native particles/full graph/physics or live game execution.

Content audit passes 2,246 resources: 28 changed/added, 2,218 exact Test.35 resources. Source book normals/UVs/skin and contact loop, compiled original body geometry/named weights, original bind skeleton, existing combat hitboxes/attachments, native PHYS, all unaffected resources and FX declarations checked. Dependency closure, packed bytes, VPK CRC/hash and ZIP checks pass. Reports: `v36_book_pose_review.json`, `v36_orb_pose_review.json`, `v36_content_audit.json`, `v36_package_audit.json`.

Plan: `config/runtime_v36_plan.json`. Source addon `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_reading36`; compiled sibling under game/citadel_addons. Order: `author_book_straps_v36.py`, then `author_reading_orbs_v36.py`, `compile_reading_v36.py`, refresh reports/v36_model.json from compiled hero DATA, `stage_reading_v36.py`, `export_reading_v36.py`, `prepare_reading_review_v36.py`, Blender `review_reading_v36.py -- --full`, Blender `review_reading_orbs_v36.py`, `audit_reading_v36.py`, `package_reading_v36.py`.

Author ordering matters: book author resets from Test.35 ModelDoc; orb author adds the new head target, state bone, guide hitboxes/constraints and particle hook. Repeating orb author alone on already-modified ModelDoc duplicates nodes. `measure_reading_v36.py` is historical initial reference generation; do not rerun it over the tuned reference (0.08 smoothing, 0.3 delayed growth and 0.22 m lift were tuned afterward). `review_reading_v36.py` uses the earlier review helper prefix and updated v36 garment targets; retain its native quaternion log correction. `reports/v36_model.json` must match the latest compile. No animation clip edits or custom model skeleton export is needed.

Next action is the user's in-game test: enable only Test.36 and fully restart; stand until the raised-book idle, inspect strap ends and three overhead idles, then walk/fire/ability/melee out of it and watch the hand return. Test.35 remains rollback. If the guides fail to publish live poses in the native runtime, inspect the loaded package and CP values before changing movement clips.

Final VPK SHA256: `1e45204ddc0c6e394b444f79a52d961c875aa218951b6897d8d8b7d6020462d6`. Import ZIP size: 47,223,404 bytes.
