# Runtime character upgrade

Historical test.2 notes. See [test.13 secondary motion](secondary-motion-v13.md) for the corrected Softbody/folder hierarchy, native rotation frames, cloth attraction tuning and current live-test limitations. The earlier general statement below about Softbody containers was superseded by the successful canonical-layout probe.

Build 0.1.0-runtime-test.2, 2026-11-04. Compiled/audited; live-client behavior remains unobserved. Current authoring scene: assets/rigged/invoker_runtime_v2.blend. Test instructions: ../dist/RUNTIME_TEST_README.md.

## Second jump

The installed persona's invoker_tornado and invoker_ghost_walk sequences share the spinning hop. reports/persona_ability_survey.json records the survey. Tornado supplies Invoker_DoubleJump_Tornado, baked onto Rem with the tail grip retained. No authored jump displacement is added; the game controls trajectory. Only the named jump_air clip node in 11_hero_jump_inair is replaced. Its nonlooping behavior, reset inputs, transitions and stock jump events remain. Ground, forced, wall, zipline and dash bindings remain stock.

Five authored poses were reviewed on the actual compiled mesh: assets/rigged/previews/runtime_double_jump_review.png. This does not execute the game graph or engine cloth.

## UI textures

prepare_icons.py reads the three supplied Icons files, preserving the originals. Dimensions match the installed game: cards 280x380, small icon 128x128, minimap 50x50, vertical portrait 120x200. Key art is proportionally fitted with transparent padding; the wide small-icon source is center cropped. Six compiled textures replace familiar_*_psd.vtex_c. Critical/gloat share the supplied key art. Backgrounds, ability icons and hero-name localization are unchanged.

## Material translation

Nine actual Dota hero.vfx sources and unpacked dependencies are under assets/invoker_persona/material_reference. The conversion retains color/normal maps and adds original metalness, rim-light and emissive masks. Phong exponent times its mask becomes approximate GGX perceptual roughness via (2/(n+2))**0.25, clamped to 0.35..0.95. Emission uses only the original mask, scale 1.0. Every compiled material is audited for Deadlock pbr.vfx NPR lighting and status effects.

Dota diffuse/fresnel warp ramps, hero cubemap and scene lighting do not directly match Deadlock NPR shading. Extra particles or an FX file do not reproduce that lighting. The ramps remain reference assets rather than unsupported material inputs. Bright/shaded in-game review is required for further tuning.

Primary references: [Valve shader masks](https://help.steampowered.com/en/faqs/view/299C-D7F9-09A5-98B6), [Source 2 Viewer Dota shader](https://github.com/ValveResourceFormat/ValveResourceFormat/blob/master/Renderer/Shaders/dota/hero.frag.slang). The installed Deadlock shader parameter dump is reports/deadlock_pbr_shader.txt.

## Cloth

upgrade_runtime_character.py creates 13 garment chains: four per sleeve and five across the cape, four bones per chain. All original 283 model bones keep their transforms and parents. The 52 new bones affect only garments. The original 128 AG2 bone order/parents and 49 low-LOD bones remain unchanged.

591 sleeve vertices and 656 cape vertices receive smooth partial cloth weighting, normalized with at most four influences. Upper attachments keep their existing arm/spine weights. The compiled FeModel has 59 nodes: 39 dynamic, 13 pinned roots and seven collider anchors. Seven capsules cover torso, upper/lower arms and upper legs. All moving nodes have animation-distance limits of 0.6..1.8 Source units (about 1.5..4.6 cm). Full garment self-collision is not configured.

CSDK 13 silently drops cloth inside a Softbody folder. The working source places ClothChain, ClothNode and ClothShapeCapsule nodes directly under the ModelDoc root, with explicit datatable attrs. audit_runtime.py verifies the actual compiled FeModel node/collider counts. Source schema reference: [Source 2 Viewer cloth exporter](https://github.com/ValveResourceFormat/ValveResourceFormat/tree/master/ValveResourceFormat/IO/Extract/Cloth).

Compiled simulation data establishes cloth presence, not stable client behavior or zero clipping. Blender previews do not run Rubikon cloth. Test turns, spinning jumps, melee, abilities and death/respawn. Existing facial-binding and stock-pose neck caveats still apply.

## Build

Run compile_csdk13.ps1 -Runtime, audit_native_sources.py, audit_runtime.py, stage_compiled_candidate.py --runtime, then package_dmm.py --compiled staging/runtime_compiled --version 0.1.0-runtime-test.2. The normal runtime compile now builds icons too. To regenerate authoring, upgrade_runtime_character.py opens invoker_runtime.blend and saves invoker_runtime_v2.blend; native export opens v2, and export_runtime_actions.py --double-jump-only exports its new action. Existing idle/run/ranged/orb exports remain valid.

Evidence: reports/native_skeleton_audit.json, runtime_audit.json, runtime_candidate.json, runtime_cloth_physics.txt, runtime_*_compile.log, runtime_vpk_verify.log and config/runtime_garments.json. The physics dump is a diagnostic snapshot; the audit reads the current compiled model directly.

Powered by [Source 2 Viewer](https://s2v.app) ([ValveResourceFormat](https://github.com/ValveResourceFormat/ValveResourceFormat)).
