# Build 62: hanging cape motion and flat floor collision

November 14, 2026. Based on Build 61; physics candidate, not native-game verified.

The 28 moving proxy points covering the two long strands and shorter center cape have lower animation attraction. Painted goal strength tapers from .25 near attachments to .08 at free ends; compiled force and vertex attraction use the cube (.015625 to .000512). This replaces much stronger inherited attraction (.064/.274625), allowing gravity to pull the cloth away from its raised animation pose. Damping is 3–4.8, with downward acceleration retained at 475.2 Source units/s² (approximately 12.07 m/s²). Anchors remain fixed. Collar, bow, tie, sleeves and hair retain their existing settings.

Ground-collision paint is enabled on these 28 points, with a .4-inch (approximately 1 cm) point collision radius. The compiled `m_WorldCollisionNodes` grows from zero to 28. The existing root-relative floor box collision mask grows from 7 to 15, including the new cape layer 8. Its dimensions, position and other layers remain unchanged. Body capsules remain unchanged.

This provides a broad **flat floor guard relative to root_motion**, not terrain-following collision. It moves with the character during jumps and cannot represent slopes, steps or ledges. The previously inspected installed ModelDoc documentation explicitly distinguishes Dota heightmap support from its absence in Citadel; enabling flags is not evidence that arbitrary Deadlock world geometry will collide. Native floor response remains untested.

All mesh geometry, normals, UVs, weights, skeleton binds and the Build 61 attachment angle remain. 189 exported animation samples match Build 61 exactly. The standalone viewer and Blender raw pose exports do not execute native cloth, so they will continue to show the raised pose. No simulated-droop preview was produced or claimed. The Build 61 inspected images remain applicable only to raw geometry.

Only the hero compiled model changes; 2,294 resources are byte identical to Build 61. Compilation, emitted cape coefficients, ground flags, floor mask, preserved other integrators/physics, unchanged geometry and finite poses are checked. Package checks include parsing 2,295 resources, dependency closure, staged/VPK bytes, CRC, ZIP integrity and DMM critical paths.

Outputs: `dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build62.zip` and `dist/young_invoker_rem_0.1.0-runtime-test.62-cape-drape.*`. Disable older Invoker replacements before importing. Test idle settling, movement/turning, crouch, casting, melee, jumping and floor contact in Deadlock, with cloth enabled by the active performance settings. Neither installation nor publication was performed.

Rebuild: `author_cape_drape62.py`, `compile_cape_drape62.py`, `stage_cape_drape62.py`, `export_cape_drape62.py`, `audit_cape_drape62.py`, full staged-resource parse into `reports/v62_full_parse.log`, then `package_cape_drape62.py`. Configuration: `config/runtime_v62_plan.json`. Evidence: `reports/build62/authoring.json`, `reports/v62_staging.json`, `v62_physics.json`, `v62_content_audit.json`, `v62_visual_review.json`, and `v62_package_audit.json`. The visual report explicitly reuses Build 61 raw-pose views and does not validate cloth motion.
