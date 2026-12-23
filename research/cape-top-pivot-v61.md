# Build 61: rotate the two long cape strands from their top edge

November 14, 2026. User reports remaining back clipping in Build 60 and requests an approximately 35-degree clockwise rotation of the longest cape piece about its top.

Build 61 applies **35 degrees to the two long mesh islands only**: original cape components 1 and 2, totaling 432 source vertices and 552 triangles. The shorter center cape, collar, rear bow/ribbons, front tie and all other surfaces retain Build 60 geometry and animation poses.

## Pivot and cloth configuration

The pivot is the mean of the four vertices within 1 mm of the strands' highest edge, at native coordinates approximately `[-0.228141, 0.000001, 0.844183]` meters. The axis is lateral/native positive Y. With the character facing right in a side view, this is clockwise: the hanging hems swing backward, away from the body. It is not a rotation about the character's vertical axis.

The same rigid transform rotates the matching twenty cloth proxy points: source group 4 slots 0–9 and 26–35, including fixed slots 0, 3, 26 and 29. The two short middle proxy strips stay unchanged. The same capsule shapes, collision masks, motion paint, integrators and masses remain. The native physics compiler regenerates offsets, bases and constraints from the moved cage.

Skeleton names, ordering, parents and bind frames stay unchanged. The compiler derives output-bone offsets between the moved cage and these existing frames. Keeping the frames avoids an incidental change to the shorter center piece, which shares a small influence from the long strands' root bones. No new bones are required.

Render triangle topology, UVs, skin weights, widths and lengths remain. Selected corner normals rotate with the strands; shared normal entries are split if needed to protect unselected surfaces. The final compiled rotation differs from the requested rigid transform by at most about 1.11 micrometers. The compiled cage point check also passes within 2 micrometers.

## Results and limits

Across 105 exported skeletal poses (21 clips, five time samples each), long-panel/rear-torso crossing triangle observations fall from **6,749 in Build 60 to 103 in Build 61**, a reduction of approximately **98.5%**. This is a sum of crossing triangle observations across sampled poses, not a count of unique vertices or an in-game percentage. The comparison uses the same 552 long-panel triangles and a fixed rear-torso face selection.

These results do not measure native cloth simulation, the shorter center cape, all other garment layers, settling, floor collision or wind. Remaining intersections are not eliminated. Nine opaque compiled previews were inspected. Idle and running show the intended backward pitch. Crouch and melee still show strong flaring and some layer intersections in their raw skeletal poses. The maximum raw edge stretch ratio increases from 1.99 to 2.32; the minimum changes from 0.155 to 0.297. The rotation improves the tested back contacts but does not improve every deformation metric.

189 animation pose samples are finite. Ten other compiled primitives, plus the unrotated portion of the combined cape material, have zero measured pose error against Build 60. Source geometry, weights and topology outside the selection are unchanged. All skeleton binds/order, collision capsules and the shared floor guard are preserved.

Only `models/heroes_wip/familiar/familiar_wip.vmdl_c` changes in the payload. **2,294 resources, including the morph resource and every material/texture, remain byte identical to Build 60.** The compiler emitted new dependency provenance for four material/texture files because the addon source path changed. Their runtime blocks and raw pixels were verified identical, and the original Build 60 bytes were retained. Generated stock default textures are excluded from the mod.

Full parsing of all 2,295 resources, dependency closure, staged/packed byte identity, VPK CRC, both ZIPs and the original DMM 2.3.0 critical-path detector pass. No installation, manager profile change, publication or native game test occurred.

## Outputs and rebuild

- Import ZIP: `dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build61.zip`.
- Runtime VPK/ZIP/manifest: `dist/young_invoker_rem_0.1.0-runtime-test.61-cape-top-pivot.*`.
- VPK SHA-256: `ae51cb9770f5f828f1ccf8e67c14debbd9380ba17c43541e65dcff007340ae31`.
- Preview: `assets/rigged/previews/v61_side.png`; the other eight `v61_*.png` views show the same compiled model.
- Evidence: `reports/v61_content_audit.json`, `v61_contacts.json`, `v61_visual_review.json`, `v61_package_audit.json`, and `reports/build61/authoring.json`.
- Configuration: `config/runtime_v61_plan.json`.

Run `author_cape_angle61.py`, `compile_cape_angle61.py`, `stage_cape_angle61.py`, `export_cape_angle61.py`, and `audit_cape_angle61.py` from `scripts` using the project's Python environment. Render `review_cape_angle61.py` and measure `measure_cape_angle61.py` with Blender 5.2 in background, using the isolated `tools/blender60-profile` directories. Record a fresh human preview assessment after rerendering. Parse `staging/v61_compiled` into `reports/v61_full_parse.log`, then run `package_cape_angle61.py`.

The standalone viewer discovers Build 61 once its package audit exists. Use **Refresh latest**. Disable older Invoker entries and import the fresh ZIP for an in-game test, including idle settling, turning, forward/backward running, crouching, casting, melee and floor contact.
