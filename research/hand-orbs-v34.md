# Test.34 completed — 2026-11-07

User resumed after the pause. Complete the authorized hand/orb work while waiting for their Spirit Vessel model/link. No jar replacement or substitute is included. See `hand-orbs-vessel-v34-paused.md` for the previous research and original source drafts.

## Implementation

`measure_open_hand_v34.py` measures a forward-facing, palm-up default wrist frame and relaxes all independent Persona finger controls toward bind (80% fingers, 55% thumb), retaining segment translations. `author_hand_orbs_v34.py` updates the 17 right-hand constraints in a Test.33 ModelDoc copy. The geometry and weights are unchanged. Orb and muzzle attachment offsets compensate for the new wrist pose and continue to share the same center.

All three orb mesh/bind/animation position tracks scale uniformly 1.3x; quaternions/timing stay unchanged. Orbit radius becomes 0.0624 m, keeping 0/120/240 phases and 60 degrees/second. Fourteen elemental particle resources use half-radius render multipliers, including all three deferred lights. Existing literal scale 2 becomes 1 (compiler omits that default), so the audit must interpret an absent renderer scale as 1. Spawn radius and specified motion spread shrink separately. Light alpha/intensity settings are retained; no change to dragon/projectile particles.

## Verification

`reports/v34_pose_review.json`: 333 compiled hero samples; minimum distal joint gap >5 mm, minimum conservative orbit/hand gap 0.0345598 m, inter-orb sphere gap 0.0189220 m. All three compiled orb radii are 1.3x the Test.22/33 reference, with unchanged idle frame counts and nonzero surface motion. Palm normal is up and projected finger direction forward in default idle. Native constraints are reconstructed for review; native particles/game graph/physics are not run.

`reports/v34_content_audit.json`: all hero MVTX/MIDX and PHYS blocks byte-identical to Test.33; full skeleton, graph refs and sampling data equal. Model DATA changes only the 17 intended right-hand constraint targets. Both MDAT blocks differ only at `iv_orb_cluster22` and `muzzle_fx` attachment offsets. Other constraints, cameras, mesh metadata, morph set, book/head/neck and left arm stay unchanged. All animation clips/graphs, voices, helper, projectile/audio and other resources compare byte-identical. Current installed vanilla abilities table still matches the retained Test.31 source snapshot.

Package: 2,215 resources; 21 changed and 2,194 identical to Test.33. No missing dependencies. Every packed resource, VPK CRC/hash and ZIP bytes verified. VPK SHA256: `f05f43cff201c7f516982785e0a90ba9507a41bee6888d9daad925eac9ac7b2f`. ZIP size 46,739,047 bytes. No install, publication or live test.

## Build/resume

Plan `config/runtime_v34_plan.json`; content/game addon `invoker_rem_vessel34` (internal directory name retained; package version is open-hand-orbs). Base `staging/v33_compiled`. Rebuild in order: `author_hand_orbs_v34.py`, `compile_hand_orbs_v34.py`, `stage_hand_orbs_v34.py`, `export_hand_orbs_v34.py`, Blender `review_hand_orbs_v34.py`, `audit_hand_orbs_v34.py`, `package_hand_orbs_v34.py`. If changing the hero again, refresh `reports/v34_model.json` from compiled DATA before review. `config/v34_skeletal_book.json` is the unchanged Test.33 book metadata. Native MDAT attachment checks are parsed from all CLI MDAT blocks; hero DATA alone does not contain attachments.

The reviewer shares the skeletal-book helper's namespace: do not use its global `samples` variable for hand results (it holds the book pose-space tensor); use `hand_samples`. No generated sampling skeleton is staged. Preview images use actual compiled skins and reconstructed constraints/orbit mathematics, with neutral scene lighting rather than native VPCF effects.

Next: obtain the user's Spirit Vessel model/link; inspect its format and fit it to the native shared soul-container pivot/skeleton/bounds. Preserve the existing runtime entity's variables, scale/visibility and growth behavior. Investigate exact growth variables and confirm the shared scope before packaging a replacement. Do not create an icon-based stand-in without a new instruction. Do not modify gameplay logic or auto-install/publish.
