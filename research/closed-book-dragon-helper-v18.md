# Closed tome / held orbs / normal dragon helper — test.18

## Result and scope

Separate experimental package: `dist/young_invoker_rem_0.1.0-runtime-test.18-book-dragon-helper.zip`. One VPK, 121 compiled resources, 104 resources byte-identical to test.17. SHA256 of the VPK: `512f128897dea5d29be669bef8433f112148e3678d1c1bab6033f5f367a625dc`.

The user's latest reference is `F:/SteamLibrary/steamapps/common/Deadlock/game/citadel/addons/pak12_dir.vpk`, the downloaded Rem & Relaxation skin. Its native carried suitcase DMX is `assets/v18_reference/rem_relaxation/source/familiar_wip_pillow4.dmx`; detached reference is `assets/v18_reference/rem_relaxation/loose/familiar_pillow_unnamed_1.dmx`. This reference is read-only. No live addon was edited, installed, disabled or uploaded.

## Closed book

`prepare_native_case_book_v18.py` works directly in native DMX coordinates. It preserves the suitcase's carry-bone ancestry and native binding, fits a closed tome into its body envelope, and reuses 224 original grip triangles. The shell has chamfered leather covers, an inset page block and a closed spine, using the Persona book's original texture atlas. Thickness is 0.61 of the reference case envelope. It is 864 source/render vertices: 192 rigid book-shell vertices plus the grip triangles' corners.

The body is rigid on `pillow_1`; the short bookmark-like grip is on `pillow_0`. There is no long simulated rope, old dragon tail geometry or active tail physics. The detached/thrown prop uses the same authored local book/grip geometry, rigidly bound to its native root. Its stock ModelDoc attachments, hitboxes and skeleton remain identical to stock; only its render source changes.

The hero includes this prop as a separate native RenderMeshFile. Blender conversion of the reference bone display axes caused scale/pose deformation in earlier probes, so it is not used for the final book. Do not rebuild the entire hero Skeleton from the imported rig: explicitly declaring implicit cloth bones changed cape bind placement and generated duplicate cloth bones. The final ModelDoc preserves the original hero declarations and removes only the obsolete carried-dragon physics.

## Orbs and helper

The hero retains its five original character primitives, byte-equivalent positions, triangle indices and skin weights when compared through the compiled export. It adds 3,696 orb vertices rigidly weighted to `hand_R`. These are fixed hand anchors in the prior candlestick area, not the old helper's orbit simulation. The attached helper stays hidden; the summoned helper and its UI model are the normal dragon.

The helper uses the original Dota dragon mesh/47 deforming bones, plus `root_motion` and `cog` for a private 49-bone AG2 sampling skeleton. A uniform fit factor of 0.14475149085127484 gives a 0.45 m source height. Original bone skinning is preserved; the discarded 85-bone Rem-helper retarget did not preserve bind deformation accurately.

The AG2 root bind uses X+90 degrees, yielding an identity root reference quaternion in the compiled sampler. An identity authoring root instead tipped the dragon upright on its nose. Infer the helper render skeleton from the DMX; rebuilding explicit local joints lost the imported fit transform.

Two non-additive 30 Hz clips are compiled: `forge_spirit_idle` → `dragon_idle` (191 frames, 6.3333 s), and `forge_spirit_run` → `dragon_run` (60 frames, 1.9667 s). Ten clip nodes in a private copy of the stock helper graph are rewired to these clips; stock control parameter IDs are retained. Run nodes use the run clip; idle/in-air/crate-dance nodes use idle. Summon/despawn are not separately imported Dota clips. The original orb particle configuration is removed from the helper model.

Test.17 Quas projectile resources, the test.16 ranged gesture and the existing double-jump spin remain. The cape/sleeve masses and integrators match test.17. No hero sampling-skeleton or gameplay-data override is added.

## Evidence and limits

- `reports/v18_content_audit.json`: original 383 hero bones/anatomical bind retained; five original character primitives identical; cape/sleeve physics settings retained; rigid prop and hand-orb weights; helper sampler/graph/clip contracts; actual compiled dragon joint rotation ranges.
- `reports/v18_helper_source_pose_audit.json`: eight original-vs-helper skinned pose samples across idle/run, maximum vertex error 2.9502794e-7 m after the known uniform fit.
- `reports/v18_staged_resources.json`: explicit owned resource set and baseline byte comparisons.
- `reports/v18_package_audit.json` and `reports/v18_vpk_verify.log`: complete reference closure against installed stock, single-VPK ZIP, packed resource bytes and VPK hash/CRC validation.
- `assets/rigged/previews/v18_compiled_book_layout.png`: actual compiled geometry/materials with a base idle pose. The helper is positioned beside the hero for comparison. Native physics, full graph layers and IK are not executed by this preview.

These checks do not prove in-game transitions, ground contact, carry/throw behavior or visual effect cleanup. Follow `dist/BOOK_DRAGON_HELPER_TEST18.md` for the live test. Enable only this replacement; disable Rem & Relaxation and older Invoker packages and restart the game. Keep test.17 and the user-confirmed test.15 rollback.

## Rebuild / resume

All output writes are under `C:/dev`. Source addon is `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_book18`, compiled addon is its matching `game` directory. Blender is `C:/Program Files/Blender Foundation/Blender 5.2/blender.exe`; Source 2 Viewer is `tools/cli/Source2Viewer-CLI.exe`.

1. `python scripts/prepare_book_helper_v18.py` initializes the isolated addon from source16 and compiled17. It resets the plan and copies baseline compiled resources; use it only at the start of a rebuild.
2. In Blender with the project Source 2 exporter profile: load `assets/rigged/invoker_runtime_v15.blend`, then run `author_hand_orbs_base_v18.py` to export original hero + rigid hand orbs without the carried dragon. Its `--save-only` option saves the editable source without touching compiled-source DMX. In a separate Blender process, `author_original_dragon_helper_v18.py` authors the final 49-bone original-rig helper and two DMX clips. Saved sources are `assets/rigged/invoker_hand_orbs_v18.blend` and `assets/rigged/dragon_helper_v18.blend`.
3. `python scripts/prepare_native_case_book_v18.py` authors carried/loose native book DMXs and records their plan paths. Then `python scripts/prepare_book_models_v18.py` writes final ModelDocs, private helper sampling skeleton/graph/clips and materials.
4. `python scripts/compile_book_helper_v18.py`, then `python scripts/stage_book_helper_v18.py`. Compiler logs are `reports/v18_compile_*.log`; inspect compiler messages as well as return codes.
5. Export actual staged models from `reports/v18_review.vpk` using Source 2 Viewer `--vpk_filepath`, `--game staging/v18_review_game/gameinfo.gi`, `-d --gltf_export_format gltf --gltf_export_materials --gltf_textures_adapt --gltf_export_animations`. Export hero idle to `assets/compiled_review/v18_book_hero.gltf`, loose prop to `v18_loose_book.gltf`, and helper idle/run to `v18_dragon_helper.gltf`. The animation flag is needed to retain exported skin binding. Use `--gltf_animation_list weapon_stand_idle` for the hero and `dragon_idle,dragon_run,forge_spirit_idle` for the helper.
6. Run `audit_helper_pose_source_v18.py` in Blender, `python scripts/audit_book_helper_v18.py`, and `render_compiled_book_layout_v18.py` in Blender. Inspect the image. Then `python scripts/build_book_dragon_test_v18.py` writes VPK, ZIP and manifest only after the audit reports pass.

Earlier `author_book_drag_v18.py`, closed/folded-case scripts, `author_loose_book_v18.py`, the 85-bone `author_dragon_helper_v18.py`/retarget probe and `render_book_helper_v18.py` contain abandoned visual/retarget probes. The final hero exporter reuses only the hand-orb/export portions of the first script. Do not run those probes as replacement final stages.

This remains a private test. Credit Rem & Relaxation for reference geometry/binding and Valve for Dota assets. Establish the reference author's identity and reuse terms before public upload; no author name or permission is inferred from the installed VPK.
