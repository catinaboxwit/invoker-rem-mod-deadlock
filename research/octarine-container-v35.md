# Octarine Core / soul container — Test.35, 2026-11-07

User changed the pending Spirit Vessel request to Octarine Core and supplied general extraction notes. Search of 18,675 installed Dota models found no standalone inventory-item model under the item name, but `models/items/courier/hermit_crab/hermit_crab_octarine.vmdl_c` contains a separate Octarine material component. The extracted inventory icon matches its gold cage and purple orb. Actual geometry is used; no reconstruction is generated.

Original item effects reference only textures/other particles; they are not a hidden model source. The selected courier face set uses `materials/models/items/courier/hermit_crab/hermit_crab_octarine.vmat`; removing `hermit_crab_purple` separates it from the crab. Source: 3,120 vertices / 4,464 triangles. Color and normal textures are retained in a compatible PBR/NPR material. No new Core particles are included.

## Fit / native contract

`author_octarine_v35.py` copies exact delivered Test.34 to isolated addon `invoker_rem_octarine35`. Native source model is `assets/v34_reference/deadlock/models/props_gameplay/soul_container/soul_container.vmdl`. The source DMX supplies the existing joint/base states and schema. Only the mesh buffers/material are replaced. Original face-set indices select the Core's source corners; UV/normal/tangent buffers are copied, with one rigid `joint1` influence. Uniform fit factor 0.15371281665 centers the component at native origin and matches maximum diameter 12.67896366 Source units (0.3220457 m), without reshaping its cage.

Four native LOD slots/switches retain the complete 4,464-triangle Core. Native highest LOD has more triangles; no new distant disappearance is introduced. Native joint1 has quaternion [.5,.5,.5,.5], parent -1 and scale 1. Compiler preserves these exactly. `retain_soul_physics_v35.py` restores the exact opaque original PHYS block after CSDK compilation; native model info/mass and root frame are checked equal first. The compiled Core radius is 0.17366055 m, inside the unchanged 7-Source-unit / 0.1778 m collision sphere.

The existing model path is used by the shared soul-container entity (including other heroes). No script, entity, gameplay table, scale variable or server code changes. Native scale/visibility/growth logic is inherited by the mesh swap; the exact in-game variable curve and belt placement remain untested.

## Verification / artifacts

`review_octarine_v35.py` exports standalone Dota and compiled/fitted GLBs, checks finite geometry / 4,464 triangles / native footprint / collision containment, and demonstrates monotonically increasing extents for illustrative entity scales .25/.5/1/1.5/2. It does not execute the native soul-count system.

`audit_octarine_v35.py` confirms native frame/flags/scale/model info and collision bytes, LOD contract, all 2,215 Test.34 resources identical, five additions only, and no new gameplay/animation/graph resources. The static compiled glTF vertex buffer is in joint1-local space: compare against inverse native joint1 bind rotation, rather than assuming generic Rx(-90). Maximum bidirectional compiled surface error is 9.2925e-8 m, with no geometry deformation.

Package: 2,220 resources, five additions, zero missing dependencies. Native source still matches the current installed vanilla model. Packed bytes, VPK hashes/CRC and ZIP pass. SHA256 `6755ad8db1b4783139f1aa17f11d8623c1823909dcf7d7839ef1925091a10057`. No live installation, game test or publication.

## Rebuild / resume

Plan `config/runtime_v35_plan.json`, fit `config/v35_octarine_fit.json`. Order: `author_octarine_v35.py`, `compile_octarine_v35.py`, `retain_soul_physics_v35.py`, `stage_octarine_v35.py`, export compiled container from `reports/v35_review.vpk` with `staging/v35_review_game/gameinfo.gi`, Blender `review_octarine_v35.py`, `audit_octarine_v35.py`, `package_octarine_v35.py`. The native source and decompiled full courier are under `assets/v35_reference/` / `assets/v34_reference/`; original stock soul-container DATA/PHYS are not from a modded addons VPK.

Final user files: `dist/young_invoker_rem_0.1.0-runtime-test.35-octarine-container.zip`, `dist/OCTARINE_CONTAINER_TEST35.md`, `assets/extracted_items/octarine_core/`, `research/dota-item-extraction.md`. Previews `assets/rigged/previews/v35_compiled_octarine_{front,back}.png`. Test.34 rollback. Next in-game check: shared belt location, growth/visibility, distant LOD, and inherited Test.34 hand/orbs/effects. No icon-based Spirit Vessel substitute is pending now; Octarine replaces that request.
