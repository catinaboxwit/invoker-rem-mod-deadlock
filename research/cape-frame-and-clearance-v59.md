# Build59 - repair58 cape and investigate persistent body clipping

User reports bunched cape below right arm visible both in Blender and game, asks fix then continue resolving original long cape/body clipping. No install/profile writes or publication.

## Verified regression
58 authoring compared source mesh XYZ directly with native skeleton XYZ. In compiled57, root-frame conversion A maps glTF to native; source-mesh conversion C maps (x,y,z) to glTF(x,z,-y). A*C is approximately [[0,-1,0],[1,0,0],[0,0,1]]. Thus native X=-meshY, native Y=meshX.58 instead changed meshX as backward and selected lateral chains using meshY. It also moved all5 chains, affecting inner cape. This explains visible sideways collapse; source/compiled bind skin matrices are otherwise consistent to float precision. Do not continue the wrong-axis58 loft.

## Final source changes
Start from57 source, preserve all other mesh buffers and UV/topology. Select long cape components3/4 (432 source positions). Keep source meshX (width) and Z (height) EXACT57. Add a smooth mesh+Y backward shift with PCHIP knots: z[.25,.30,.35,.42,.49,.56,.63,.70,.77,.84,.86], offset[0,.015,.05,.13,.18,.18,.13,.08,.04,0,0] meters. Normals transported through inverse-transpose shear Jacobian, preserving original shaded folds.

Use native chain4 only for panel3 and native chain0 only for panel4, blended between height stations. Remove upper-arm/clavicle weights completely; top anchors spine3, smoothly transitioning to cloth between source height.845 and.700m. This avoids initial corrected trial's5.49x seam stretch from arm-vs-cloth disagreement in melee/casting. No new controls. Existing outer chain points (native m): [(-.225,+/-.244,.77),(-.280,+/-.20,.63),(-.350,+/-.23,.49),(-.490,+/-.38,.35)]. Restore inner3 chains to57. Other cape components sharing the outer controls can respond differently to native physics; noncape mesh buffers unchanged.

## Persistent clipping contributor
Existing cape-only torso capsule radius was.115m. Reference rear-shirt samples radially measured about.139m median and.164-.179m p90/p99 in idle, higher in casting. For eligible samples along capsule axis,95/113 idle samples exceeded proxy by more than8mm. Thus proxy can stop cloth inside the rendered shirt. This is independent of simply reverting cape to44. Resize ONLY existing layer8 spine0 capsule to.19m, fit to current clothing. Other caps/spheres/boxes exact58, existing floor box retained. No gameplay collider/global hero data changes. Restored compiled integrators and inverse masses to58 values after compiler regeneration.

## Evidence / limits
reports/v59_content_audit.json: source mesh/frame/side invariants, outer-chain-only free drape, no arm weights, skeleton names/parents and357 animation prefix preserved;189 finite pose samples, no new bones; noncape mesh buffers exact57/58; physical masses/integrators and metadata58; guard radius verified; all other collision shapes exact58.
reports/v59_contacts.json:105 raw animation poses, fixed UV-defined552 long triangles.57=9943 contacts,58=7313,59=3718. Regions57 upper2589/waist5357/hem1997;58 4020/3165/128;59 182/2998/538. This is49.16% aggregate reduction vs58 and62.61% vs57, NOT proof all native intersections gone. Some poses still contact. Waist-only reduction vs58 is modest; upper regression is greatly reduced. Native guard fit is not represented in these raw-pose numbers. Edge ratio min/max57 .155/1.989,58 .130/5.002,59 .477/1.780; p99 1.390/1.479/1.239. Torso selection uses rear rest-region faces and can include nearby arm cloth.

Final actual opaque renders: v59_after_side/backward/casting/melee.png in assets/rigged/previews. v59_before_side/backward.png show58. reports/v59_render_final.log and matching visual hashes authoritative. No native cloth simulation/game run; verify guard/turning/floor response in game. No claim zero clipping.

Rebuild: author_cape59 ->compile_cape59 ->stage_cape59 ->export_cape59 ->audit_cape59 ->measure_cape59 (Blender) ->review_cape59_final (Blender) ->full CLI parse ->package_cape59. Source addoninvoker_rem_cape59, planruntime_v59_plan.json, payloadstaging/v59_compiled. Only hero+morph resources change from58,2288 assets remain. Model Preview Refresh latest discovers59 after package audit is written.
