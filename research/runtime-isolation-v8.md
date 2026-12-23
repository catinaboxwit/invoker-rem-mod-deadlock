# Frozen-body isolation — 2026-11-05

The user's test.7 report disproves the global idle-overlay hypothesis as the primary cause: the live body remains stiff, with only hands moving. The manager no longer reports patch issues. Its 3D preview shows deformation mainly in legs, chest and hands/forearms. Do not call test.7 a movement fix or infer live graph behavior from package health.

## New A/B probes

`scripts/build_stock_motion_probes.py` builds two isolated CSDK addons without modifying the main addon, staged authoring source or Blender scene:

- `invoker_rem_probe_stock_motion`: stock Rem gameplay/UI graph and stock sampling skeleton, existing procedural rig.
- `invoker_rem_probe_stock_motion_no_procedural`: same stock animation bindings, all Cloth/Softbody/ImportedCloth processing and AnimConstraintList removed. Physics shapes/ragdoll remain; FeModel and bone-constraint metadata are absent.

Packages are `dist/young_invoker_rem_0.1.0-runtime-test.8-stock-motion.zip` and `dist/young_invoker_rem_0.1.0-runtime-test.8-stock-motion-no-procedural.zip`. Each has 64 resources and ten verified direct stock references. Neither contains a custom graph, NM clip or sampling skeleton. Both use exactly the installed game's `m_animGraph2Refs` and `m_vecNmSkeletonRefs`. The 383 bone names, named parents and rest transforms are retained within 0.001 Source units; compiler ordering can change after removing procedural processing.

Temporary omissions: all custom body clips, permanent claw overlay, expression overlays and second-jump spin. B also removes simulated garment/dragon motion and tail constraints. Cloth remains weighted to its parent rig; absent simulation is not evidence of failed skeletal animation. Dragon grip/pose is not a criterion for these probes.

The stock clips were exported with `Source2Viewer-CLI` from B's compiled model into `assets/compiled_review/v8_stock_motion.gltf`. `scripts/audit_stock_motion_probe.py` imports these compiled artifacts only and evaluates rendered regions for stock idle, north run and cast. It checks 85 vertices per foot, 33 hand, 3481 head, 100 neck, 1285 chest, 562 cape and 403 sleeve vertices. Run centroids move about 0.61/0.66 m at the feet, 0.20 m at the head, 0.23 m at the neck and 0.24 m at the chest. This is offline deformation, not a runtime animation/physics test. Quaternion rotation differences use the shortest arc to account for sign equivalence.

## Evidence and next decision

- `reports/v8_stock_motion_probes.json`: package bindings and flags.
- Matching `dist/*.manifest.json`: complete per-resource hashes and direct stock references.
- `reports/v8_stock-motion*_compile.log` and `*_vpk_verify.log`: compiler and VPK verification.
- `reports/v8_stock_mesh_deformation.json`: rendered-region and bone motion.
- `reports/v8_package_audit.json`: final ZIP contents, hashes, absence of custom animation overrides, and preserved main test.7 package.
- `dist/STOCK_MOTION_DIAGNOSTIC.md`: user test sequence and result interpretation.

Await A/B live observations. If both animate, examine custom graph/control/clip/sampling integration. If only B animates, isolate procedural constraints versus cloth. If neither animates, investigate model runtime mapping, engine skinning and effective loaded assets. No specific root cause has been proven. Do not send another guessed overlay adjustment as a confirmed fix.

Repeat: `python scripts/build_stock_motion_probes.py`. It refuses to mix differing file sets into an existing probe payload, uses scoped addon directories in C:\dev, and verifies both packages. The main addon need not be rebuilt or restored afterwards.
