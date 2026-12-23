# Persona clothing inspection and neck damping — test.21

The user requested inspection of the remaining clothes for Dota-like physics and a less stretchy neck. The latest baseline is the full Persona voice build, test.20, which uses the test.18 hero mesh/physics.

## Original Dota inspection

The read-only reference is `assets/invoker_persona/physics_reference/persona.vmdl_c`, extracted previously from the installed Dota VPK. Its FeModel has 229 nodes, 46 static. Named dynamic render controls include collar, cape tails, sleeves, rear bow, tie and cowlick; many are driven by cloth proxy surfaces. The separate sleeve model supplies skin weights but no separate FeModel. Reports `dota_persona_model.json`, `dota_persona_physics.json` and `persona_sleeve_comparison.json` preserve the original data.

Inspection of source part glTF skin weights and the compiled test.18 model shows:

| Area | Dota source | Before test.21 | Test.21 |
| --- | --- | --- | --- |
| Long cape / coat tails | `cape_tail_*` controls | Five existing four-joint native cape chains | Retained; only original rear-bow vertices regain bow weights |
| Sleeves | Twelve `cape_sleeves_*` controls | Restored source weights on four three-joint hanging chains | Preserved exactly |
| High collar | Eight `cape_collar_*` controls | Merged into upper torso | Original weights on eight fitted secondary bones; four native chains |
| Rear bow / ribbon tails | Three `bow_rear_*` controls | Merged into torso or synthetic cape weights | Original weights on three fitted bones; one native chain |
| Chest tie | Two `tie_*` controls | Merged into upper torso | Original weights on two fitted bones; one native chain |
| Hair tuft | Two `cowlick_*` controls | All hair bound to head | Original weights restored; one native chain |
| Fitted body / trousers / boots | Anatomical skin weights, no dedicated cloth groups in these parts | Follow body animation | Preserved |

The initial port's explicit mapping rules in `build_invoker_rem.py` merged collar/tails/tie to `spine_3`, bow to `spine_2` and cowlick to `head`. Existing garment simulation only addressed cape/sleeves. This is a concrete cause of missing independent secondary motion in the remaining accessories; it is not a diagnosis that every stiff-looking part needs a soft body.

## Authoring and native dynamics

`prepare_garments_neck_v21.py` clones source addon `invoker_rem_book18` to isolated `invoker_rem_garments21`. `author_persona_garments_v21.py`, opened on `assets/rigged/invoker_hand_orbs_v18.blend`, reuses the original fitting functions and imports original Persona part weights. Fifteen new `iv_cloth_dota_*` render bones preserve the fitted Dota rest anchors and hierarchy. Corresponding source/port vertex fit errors are at most 2.41e-7 m.

Only vertices with these original secondary influences are reweighted: 60 in the cape mesh, 852 in the shoulder/collar mesh and 181 in the hair. Reassigning each affected vertex's original weights preserves the intended gradients and anatomical attachments. All original mesh positions and original 383 bone bind frames/parents remain unchanged. Saved source: `assets/rigged/invoker_garments_v21.blend`; authoring details: `config/v21_garment_authoring.json`.

`compile_garments_neck_v21.py` adds seven native ClothChains. Five roots are attached/rotation locked; ten lower render controls have free simulation rotation, rotation frames and massive generated supports. End supports avoid single-polygon fitting fallbacks for the new tips. Fixed parent offsets prevent inter-segment stretching. Collar travel is approximately 2.2–3.2 cm; bow travel approximately 4.5–8.5 cm; tie travel 3.5 cm; tuft travel 1.8 cm. Existing body collision shapes remain. These bounded bone chains are not an exact transfer of Dota's complete proxy surfaces or a guarantee against every mesh contact.

An early branch probe generated duplicate ring control names at the shared collar root. The final branch roots disable their extra extrusion and reuse the pinned center; all 228 final physics control names are unique. The final physics model has 70 static nodes and 47 rotation frames. All existing cape/sleeve masses, integrators and static/rotation-lock classifications match test.20 by control name.

The clean hero source's held-orb snapshots lacked material slots on re-export. The authoring script now explicitly assigns the existing canonical orb materials before export. The final compiled orb positions, triangles, weights and material paths match test.20 exactly; there is no `no_material` dependency.

## Neck

The previous Persona neck cap was baked into authored animations and did not constrain every stock runtime pose. Two native `CPointConstraint` entries now act on translation after animation: `neck_0` blends 25% toward its rest offset relative to `spine_3`; `head` blends 55% toward a shorter offset relative to `neck_0`. Head and neck rotation are not constrained. The head target offset ratio is 0.7182847971, derived from the original Persona idle vertical cap 0.097389679 m versus original Rem vertical offset 0.135586441 m.

This is translation damping and a shorter reference, **not a hard maximum-length clamp**. At fixed parent orientation, deviation from the head target is multiplied by 0.45. In the two reviewed clips, mean head-to-neck distance changes from 0.136593651 m to 0.115430143 m (about 15.5% shorter). Rest skeleton/bind frames are preserved, avoiding mesh-rebind or sampling-skeleton changes.

Actual compiled metadata contains the two point constraints with slave weights 0.25/0.55 and the expected native offsets. The local Source 2 Viewer point-constraint evaluator documents the same position interpolation behavior; rotations are retained. The offline review applies that math with an explicit correction for Blender's display-bone axes. Treating Blender display axes as native Source 2 axes would place offsets incorrectly.

## Validation and previews

`audit_garments_neck_v21.py` checks the actual compiled model and physics against test.20. Original 383 rest frames/parents and stock AG2/sampling references are unchanged; total bone count is 398. All nine compiled primitives retain triangle indices. Body, head, sleeves, orbs and book skin are identical. Only cape/shoulder and hair weights change; their maximum compiled rest-position discrepancy is 5.90e-7 m. All fifteen new named controls are weighted to visible geometry. Ten dynamic render controls have supported rotation bases.

`review_garments_neck_v21.py` checks 36 idle/firing pose samples with compiled point settings, and small illustrative rotations of all ten moving garment controls. Every control deforms visible vertices. It does not integrate Rubikon cloth or execute the full game graph. Firing is additive, so `--gltf_compose_additive` is required when exporting it for this review; inspecting its raw additive transforms as a complete pose collapses the neck and is invalid.

Previews under `assets/rigged/previews/`: `v21_neck_before.png`, `v21_neck_after.png`, `v21_garments_front.png`, `v21_garments_back.png`. Native cloth is not simulated in these images. Skin-response and neck samples: `reports/v21_pose_skin_response.json`; compiled audit: `reports/v21_content_audit.json`.

## Build / resume

1. `python scripts/prepare_garments_neck_v21.py` — initializes isolated sources and baseline compiled references.
2. Blender with the project exporter profile, opening `assets/rigged/invoker_hand_orbs_v18.blend`: run `scripts/author_persona_garments_v21.py`.
3. `python scripts/compile_garments_neck_v21.py` — writes cloth/point constraints and compiles hero. Inspect `reports/v21_garments_neck_compile.log`; the existing generic morph-manifest and five cape-tip fitting messages remain. The actual referenced morph texture is present and unchanged.
4. `python scripts/stage_garments_neck_v21.py` — keeps full test.20 resources and replaces the rebuilt hero. The regenerated morph texture is byte-identical to baseline.
5. Export `reports/v21_review.vpk` hero through `staging/v21_review_game/gameinfo.gi` into `assets/compiled_review/v21_garments_neck.gltf`, using `--gltf_export_materials --gltf_textures_adapt --gltf_export_animations --gltf_compose_additive --gltf_animation_list weapon_stand_idle,shoot_idle`.
6. `python scripts/audit_garments_neck_v21.py`; Blender `--factory-startup --python scripts/review_garments_neck_v21.py`; inspect previews; `python scripts/build_garments_neck_v21.py`.

Final package: `dist/young_invoker_rem_0.1.0-runtime-test.21-garments-neck.zip`, 2,094 resources. Only the hero model differs from test.20; all other 2,093 resources, including all 1,973 voice/helper audio overrides, remain byte-identical. Dependency closure for the changed model, every packed resource, single-VPK ZIP and VPK hash/CRC checks pass. VPK SHA256: `ed6997a5d9f4174d35eb480f3cf26df3b3bacc0060961b4b69956900e933b486`.

[Live test guide](../dist/GARMENTS_NECK_TEST21.md). Inspect collar/tie/bow response, head/collar clearance, hard turns and double jump without regressing the known cape/sleeves. Keep test.20 rollback. No installation, upload or native physics execution occurred; in-game quality remains to be checked.

References consulted: installed Valve ModelDoc help and original compiled Dota/Rem data; local ValveResourceFormat cloth and constraint code; the project's [format-support documentation](https://s2v.app/ValveResourceFormat/guides/format-support.html), which distinguishes exported poses/constraints from runtime physics. The implementation is based on inspected local data rather than a claim that a viewer runs the cloth solver.
