# Native Deadlock tail replacement and sleeve stabilization — 2026-11-05

User reports test.14 improves sleeves and makes the dragon look more alive, but sleeve openings flip/roll during idle/movement and the tail still stretches into obvious base geometry during turns. The user requested inspection of actual Deadlock tails for a more suitable framework. Read-only deployment audit confirms test.14 is active. Test.14 is therefore a partial improvement, not a stable tail solution.

## Installed-game references and tool help

`scripts/survey_native_tails.py` reads the installed Deadlock VPK directly, extracts selected compiled models, and records their actual skeleton/FeModel data under `assets/rem/native_tail_reference/` and `reports/native_tail_survey.json`.

- Ivy (`models/heroes_wip/ivy/ivy.vmdl_c`) and the staging Tengu model each have nine tail bones/controls in a 27-node FeModel.
- Calico's cat form (`models/abilities/nano_catform_model.vmdl_c`) has a nine-control tail with no volumetric rotation frames; the full Nano model also contains that chain.
- The transformed werewolf (`models/heroes_wip/werewolf/transform/werewolf_transform.vmdl_c`) has seven render-tail bones with three-sided generated support around each: 28 tail controls and seven actual tail rotation frames. This volumetric native arrangement was selected as the reference. The base werewolf model also has a simpler seven-control tail.

This inspection identifies native structures; it does not establish that any donor can be retargeted and withstand arbitrary 180-degree flips without testing. The donor's actual geometry is not transplanted: the dragon's existing appearance, round tail and weights are retained.

Valve's installed ModelDoc help at `C:/dev/tools/Reduced_CSDK_13/game/core/resource/toolhelp_modeldoc_editor_english.txt` describes parent-space translation locking to prevent shearing, tube extrusion for thick tails, end supports, root rotation and experimental twist relaxation. A tracked copy of the same Valve help is available [here](https://github.com/SteamTracking/GameTracking-CS2/blob/master/game/core/pak01_dir/resource/toolhelp_modeldoc_editor_english.txt). The local ValveResourceFormat extractor provides the exact ClothChain/collision source schema. Its [format support documentation](https://github.com/ValveResourceFormat/ValveResourceFormat/blob/master/docs/guides/format-support.md) confirms that its viewer/exporter does not run a cloth solver; no glTF review is treated as a game physics test.

## Tail replacement

The old ImportedCloth/Tidehunter node/rod network and all its guard controls are removed from the active FeModel. There is no ImportedCloth node in the new ModelDoc and no `iv_drag_*` or `iv_guard_*` control in the new simulation. Old unused skeleton bones remain for compatibility; the model still has 383 bones and unchanged stock sampling-skeleton references.

`scripts/author_native_tail_v15.py` opens the v14 editable scene and reparents the existing 41 weighted tail/ring bones into a continuous chain, preserving their world rest frames, mesh positions and skin weights. It saves `assets/rigged/invoker_runtime_v15.blend` and exports `staging/v15_sources/models/invoker_rem/invoker_rem_body.dmx` using the same native units, axes, materials and closed-mouth basis as the working builds.

The native chain uses triangular extrusion, stretch/bend/torsion springs, mild hinge resistance and fixed parent-space translation. The first two positions compile as fixed inputs; every remaining segment has an actual `m_LockToParent` entry naming its immediate predecessor. Those two fixed inputs still permit the downstream chain to bend. The purpose of the hard offsets is to keep visible bone spacing from depending on approximate convergence of a large imported point/rod network. Runtime orientation/collision behavior is still an acceptance test.

Body/head support uses a native end effector. A dynamic body-core capsule is attached to the final render control; its collision mask is restricted to layer 1, and the nearby attachment/end controls exclude that layer. A sparse five-station `ClothSelfCollisionCluster` creates ten core-separation pairs. This is approximate core avoidance, not complete mesh self-collision. Ground-collision flags and the original Rem ground-plane metadata are retained. Neither terrain support nor zero penetration is guaranteed by the offline audit.

Native per-joint extra iterations were initially tested at two, producing 4,379 rod rows. The final native-default zero setting produces 2,117 rod rows after adding sleeve end supports. The final model has 314 physics nodes, 266 dynamic: more than test.14's 214/168, so frame pacing is included in the live test. This is a structural rebuild, not a claim of reduced runtime cost.

## Sleeve stabilization

The four sleeve roots were previously static in position but free in rotation, with no pose attraction below them. Test.15 fixes their rotation; the compiled node indices all fall within `m_nRotLockStaticNodes`. Hanging weights and geometry are unchanged. Lower controls use mild goal strength/damping: actual compiled vertex-attraction values are about 0.0316 and 0.0487, preserving gravity-driven drape with some stabilization. Experimental twist relaxation is disabled for these extruded chains, torsion resistance is added, and cross-width links are slightly tightened.

The compiler also reported simplified single-polygon shape fitting at all four sleeve tips. Adding a 0.75-Source-unit virtual end support to each sleeve chain removes those four fallback warnings; the five unchanged cape-tip fallbacks remain. This provides more orientation support at the ends without changing the visible mesh. These are concrete changes addressing the observed flipping; the live result is not yet known.

## Build and checks

1. `python scripts/survey_native_tails.py` — read-only native reference survey.
2. Blender, opening `assets/rigged/invoker_runtime_v14.blend`: `scripts/author_native_tail_v15.py`.
3. `python scripts/prepare_native_dynamics_v15.py` — prepare and compile isolated CSDK addon `invoker_rem_native15`.
4. `python scripts/build_native_stability_v15.py` — validate interfaces, native control/rotation/length locks, unchanged cape masses/integrators, sleeve root flags, separation/collision settings, dependencies and package integrity.
5. Export the compiled payload through `staging/v15_review_game/gameinfo.gi` into `assets/compiled_review/v15_native_stability.gltf`, filter `__none__`, then `python scripts/audit_v15_mesh.py`.

The fixed-offset audit checks 39 compiled parent links at 21 rotations each (three axes and 0/90/179/180/-180/270/360 degrees): 819 transform/length samples, maximum bind-length discrepancy about 3.43e-7 m. This verifies the actual stored fixed offsets under unit rotations. It does not simulate spring integration, contacts, timing or native quaternion-frame evolution and must not be described as 819 successful Rubikon flip tests.

Actual compiled render comparison passes: all 15,060 vertices remain within 7.99e-6 m, triangles and every skin weight are identical. All 383 rest skin bind matrices are consistent, maximum matrix discrepancy 1.92e-7. The parent hierarchy changes only within the dragon render tail; gameplay bones, stock graph references and camera/constraint metadata remain unchanged. All 72 non-model resources are byte-identical to test.14, including the working second jump, orb orbit, materials and icons. The old generic morph-manifest and legacy UI-reveal warnings remain; required compiled dependencies are present in the verified payload.

Output: `dist/young_invoker_rem_0.1.0-runtime-test.15-native-tail-stability.zip`, matching VPK/manifest, 73 resources. VPK SHA256: `20956076cb8a4d735745d72f192a2a5a5c1e5a80c8cd016cba25aa2b1f90ffb3`. Audits: `reports/v15_native_stability_audit.json`, `v15_compiled_mesh_audit.json`, `v15_native_preparation.json`, `v15_vpk_verify.log`.

Next: `dist/NATIVE_TAIL_STABILITY_TEST15.md`. Confirm cuff stability, tail behavior under fast turns/180-degree reversals/melee/spinning jump, body/hero clipping and frame pacing. Full Persona run/ranged playback remains a separate unresolved task. No live installation, publication or game-physics execution was performed by the agent.
