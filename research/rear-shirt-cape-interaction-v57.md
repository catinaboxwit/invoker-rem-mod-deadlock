# Build57 - investigate clothing under the cape (2026-11-14)

User reports56's cape clips/sticks in the torso again and associates onset with the45 clothing overhaul. Explicitly asks to avoid the previous cape-rig solution and investigate other clothing deformation. Base56. No install/profile writes, publication or live game execution.

## Findings: separate verified facts from inference

-44 and45 hero resources are BYTE IDENTICAL.45 changed the dragon helper graph; clothing weight work actually starts46. Do not blame45's hero changes, since none exist.
-46's smoothing leaves source geometry/physics unchanged and is not an aggregate regression in the controlled test. Across105 fixed-pose comparisons,44 shirt produces7421 crossing-cape-triangle observations,46 produces7333. This is a posed-mesh comparison without native cloth, not proof of how either behaved in game.
-50's belt authoring locked444 shirt source positions to a pelvis0.4/spine_0=0.6 waist field, with support reaching28cm below and12cm above the belt plane.275 changed points lie on the rear side. This exceeds the actual45mm belt width.56 retains that later shirt behavior even though its cape was restored44.
-Holding44 cape AND all animation matrices fixed, the later shirt50/56 gives7497 aggregate crossing observations versus7333 with46's shirt. Rear running/firing show localized increases. This establishes a measurable contributor, not the sole cause of the native clipping/sticking.
-56 cape's native rods561, bases28, offsets96, stray92, reverse offsets21 and lock-to-parent2 rows match44 exactly after name normalization.124 cape/collar masses/integrators were already checked56. Global solver scalars match except node counts/tree depth from other current garments. The later split-frame/per-surface rig is inactive and is NOT reintroduced here.
-Installed enabled hero in pak01_dir.vpk matches our56 payload exactly. No second enabled hero override found. Check was read-only. Do not repeat generic installation-conflict warnings without evidence.

This model's cape collision uses bone-bound proxy shapes; the rendered shirt's skin field can change independently of those shapes. Reverting the cape alone leaves the later waist-locked shirt in place. The resulting render/proxy mismatch is consistent with the extra measured contacts. Native cloth behavior and the full explanation of sticking remain unverified.

## Final controlled fix candidate

The user clarified both upper back and waist clipping, then specifically deeper penetration around the waist. Final candidate adjusts275 rear-shirt source positions toward46 anatomical weights. Above/below the belt, the bounded field uses a50mm half-band with50mm transition, gain1 above and0.5 below. A2% release also reaches the central belt strip. A smooth rear depth fade avoids a side seam. Positions/normals are back-bound to preserve the standing surface; compiled maximum difference0.000543909m. Topology/UVs remain exact56.

Final105-pose controlled lower-back totals:44=7421,46=7333,50/56=7497,57=7413. This removes84 of164 EXTRA later-waist-associated observations (51.22%), NOT51% of all intersections. Some existing contacts remain. Upper comparison:44=12696,46=11920,50/56=11972,57=11958; the evidence does not support a blanket upper-body46 rollback.

All24 belt-region rows are identical56: shirt0, pants424 aggregate. Hanging-end contacts0. Cape mesh, other garments, accepted separate belt, ALL PHYS bytes and original procedural metadata are unchanged56. All original skeleton names/parents/binds retained and animation prefix357 exact. NO new helper bones or constraints in final.

Rejected trials retained for diagnosis: full rear release created new belt/shirt intersections; similar skin weights plus4mm clearance also crossed the shirt. A93-helper native Parent surface attachment reproduced its intended reference frame within0.000000504 native matrix error, but still created224 shirt contact observations in movement, so it was rejected. Extra radial padding did not reliably solve crossing. None of these belt experiments is packaged. Private helper author/evaluator/config files are historical experiments only, not rebuild steps.

The chosen conservative correction passes the baseline belt checks and improves measured cape contact. It remains an IN-GAME TEST CANDIDATE, not a proven full fix for native cloth sticking. No native cloth solver is executed by our offline previews.

## Rebuild/evidence

History: investigate_clothes57.py, investigate_directions57.py, compare_rear_shirt57.py (the final comparison uses a fixed UV-defined1941-triangle torso set across all versions, avoiding differing rest-position masks), check_installed57.py, audit_cape_history57.py. Raw initial history summaries with geometry-selected torso masks are exploratory; prefer v57_controlled_shirt_comparison.json for final numbers.

Tuning: tune_rear_shirt57.py was run against the initial full-release endpoint. Its recorded trial report is retained. Do not rerun it against the later bounded endpoint and interpret the gains as equivalent; the endpoint has changed.

Candidate: author_backshirt57.py, compile_shirt57.py, stage_shirt57.py, export_shirt57.py (opens its own log), compare_rear_shirt57.py, audit_backshirt57.py, measure_belt57.py and measure_belt56_baseline57.py in Blender for contact verification. Full CLI parse staging/v57_compiled ->reports/v57_full_parse.log. Blender review_backshirt57.py renders actual compiled poses with cape material faded ONLY IN THE PREVIEW to expose the shirt. Runtime materials/lighting are unchanged. Final package_shirt57.py requires fresh audit/visual payload hashes, dependencies, packed bytes, CRC/ZIP and original DMM2.3.0 checks.

Source addon invoker_rem_backshirt57, body models/invoker_rem/backshirt57/body_rear_release.dmx; plan runtime_v57_plan.json, payload staging/v57_compiled. Only hero changes;2289 resources remain56. No morph texture regeneration necessary because compiler produced an identical morph texture. Helper45, rollback56.

Known limits: native movement/cloth and actual sticking response need in-game feedback. This is a targeted diagnostic/fix candidate, not a verified full solution. Current56/44 cape layer overlaps can remain. No installation/publication; previous startup-hang report remains unconfirmed.
