# Build 51 - cape layers and hanging belt ends (2026-11-13)

User confirms Build 50 looks good in game. New requests: stop long-cape roots clipping through the shoulder drape and center layers; include the hanging leather belt end in the separate belt accessory so it clears shirt/trousers. Reference: Screenshot 2026-11-13 201102.png. Build 50 is the accepted rollback; 51 is a native-game test candidate, not an accepted clipping-free release.

## Source and rebuild

Plan `config/runtime_v51_plan.json`; source addon `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_layers51`; payload `staging/v51_compiled`. Hero DMX `models/invoker_rem/layers51/body_layers.dmx`; accessory `models/invoker_rem/layers51/belt_complete.dmx`. Helper source remains Build 45.

Run in order:

1. `python scripts/author_layers51.py` (uses `relax_cape51.py`).
2. `python scripts/compile_layers51.py`.
3. `python scripts/stage_layers51.py`.
4. `python scripts/export_layers51.py` (opens its own export log; do not redirect to that same file).
5. `python scripts/audit_layers51.py`.
6. Source2Viewer CLI: `-i staging/v51_compiled --recursive --stats --threads 4` to `reports/v51_full_parse.log`.
7. Blender background: `scripts/measure_layers51.py`, `scripts/measure_belt_ends51.py`, `scripts/review_layers51.py`.
8. `python scripts/package_layers51.py`.

Use the established clothes46 Blender profile. Review supports `-- --after-only`; `-- --after-only --belt-only` refreshes the full isolated belt view. Inspect logs, since Blender can exit zero after a Python exception.

## Final changes

- Rest roots are tucked down and inward under the shoulder drape. 88 existing surface controls get native parent GOAL constraints following spine_3, leaving the skeleton hierarchy intact. These constraints are appended to the exact parsed Build 50 metadata; all original camera, neck, book, orbs, claw and other objects survive unchanged.
- Removes obsolete sparse long-cape influences from the shoulder drape. The drape follows its shoulder/spine support rather than being pulled by the old hanging-cape controls.
- 93 native layer-8-only proxy guards follow the shoulder drape and center tails. All old cloth and old colliders have bit 8 removed; their other collision-layer relationships are retained. Lower cape surface points still use the original body guards on bit 4; upper supported points use the new layer guards. Sleeves cannot see the new guards.
- Inner panel goals are fitted behind the center tails in the actual animated reference frame, then converted into source bind space using the real neutral-frame rotation. Inner-edge movement limits are 0.9 Source units (22.86 mm); supported upper cape is limited to 1.5 units (38.1 mm). Original sleeve parameters are unchanged.
- Center tails have a 30 mm reference-pose layer offset, fading to zero at their stitched roots. Their original bone weights and chain physics are retained.
- Cape fitting uses 45 ARAP iterations and 1,000 original-edge projections over 828 edges. Final center edge ratios: 0.953770 to 1.033759; within 5 percent of original lengths. Source UVs/textures are retained. This avoids the rejected raw point projection that stretched some edges 2.8x.
- Original hanging leather sections (source components 9 and 10), including trim, move from Invoker_Shoulder to the separate accessory. 162 triangles are extracted, not duplicated. Fit uses the full shirt/trouser envelope across 24 animation poses and a consistent waist skin field. The accepted Build 50 leather loop and gold buckle remain.

## Checks / actual limits

- `reports/v51_content_audit.json`: 63 protected animation samples, unchanged skeleton order/parents and all original non-surface binds; body, head, hair, sleeves, book, straps, buckle textures and accepted belt ring protected. Surface bind points intentionally change for fitting.
- Stage compares original non-surface masses/integrators, rods, bases and stray limits by control NAME (the compiler adds a static spine_3 control and shifts FE indices). Surface authored density and native damping remain; baked inverse masses can change with the fitted surface geometry. All hard physics outside m_pFeModel remain exact Build 50.
- Only hero model and regenerated body morph texture change; other 2,288 resources match Build 50. The morph texture must accompany the mesh because vertex packing changes.
- `reports/v51_belt_contacts.json`: new hanging ends have zero triangle crossings against shirt AND trousers across 24 sampled poses. The unchanged existing ring produces 424 aggregate crossing-triangle observations when trousers are included; this is not a new regression and the user accepted its in-game appearance. Do not call the entire belt collision-free.
- `reports/v51_layer_contacts.json`: precise triangle narrow phase after an OFFLINE PBD approximation, not Valve physics. Over four clips, outer/mantle crossing-triangle observations decrease 271 -> 139; outer/center totals decrease 83 -> 37. Residual contacts remain. Crouch outer/mantle counts increase 19 -> 33, despite the overall reduction. Attached/hidden geometry contributes to these counts. Do not claim complete layer separation or a native-game fix from these previews.
- `reports/v51_full_parse.log`: all 2,290 resources parsed. Package audit checks dependency closure, review/payload byte equality, VPK CRC, ZIP integrity and the original DMM 2.3.0 critical-path predicate. No global abilities/heroes/generic-data tables are included.
- Native game execution, cloth transition timing, performance and user acceptance are still pending. No profile installation or publication. The old third-party intro-freeze report remains unconfirmed.

## Images

`assets/rigged/previews/v51_before_cape_back.png` and `v51_after_cape_back.png` show the shoulder change under the same raster lighting/culling. Additional shoulder, crouch, belt front/side and isolated complete-belt views exist with the same v51 prefix. Do not present Blender previews as in-game captures. Crouch limitations must not be hidden.

## Important implementation lessons / discarded trials

- Export glTF points use Y-up; native physics uses Source axes. Layer guard points MUST pass through `nativeBindRoot @ inverse(gltfBindRoot)` before inverse parent conversion. The initial unaligned guard trial is discarded.
- Do not actually reparent cape joints: CSDK reorders skeleton bones. Native parent GOAL constraints preserve the original index order instead.
- A broad continuous center box and raw per-point back offsets caused bunching, extra intersections and excessive source edge stretch; removed from final source. Do not revive these prototypes from earlier log images.
- Cloth cache in `reports/cloth_cache51` is keyed by exact model buffers, PHYS, reference world, goal code and author config. Cache uses atomic writes and stores an offline approximation only.
- Component labels for moved outer fabric come from the original surface-control names and pre-fit Build 48 UV mapping, not nearest deformed positions. Spatial reclassification after moving geometry biases contact metrics.
- The model is a layered collision-guard approximation, not full triangle/triangle self collision. Future work should use a reproduced native pose and inspect the reported layer directly, preserving Build 50 as rollback and the 5-percent fabric-length guard.

## Packaged result

VPK SHA256: `e3b6d68fbc0137b2cc6accfda58eb2cab2b3b6adcfdb424645cb5dd5d83d10a0`. ZIP: `C:\dev\invoker-rem-mod\dist\mod-site\Young_Invoker_for_Rem_0.1.0_Build51.zip`. Package audit passed, original DMM critical predicate false/empty. No installation or publication.
