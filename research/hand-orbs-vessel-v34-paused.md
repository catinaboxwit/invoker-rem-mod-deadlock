> **Resumed 2026-11-07:** Hand/orb component compiled, reviewed and packaged as Test.34. This pause note is historical; see [current build/resume notes](hand-orbs-v34.md). Spirit Vessel model/link remains pending.

# Paused at user request — Test.34 work in progress

User corrected the request to RIGHT hand. Desired hand: palm up, fingers pointing forward, relaxed from the claw. Orbs: 1.3x model size, half visual/light effect radius. Requested Spirit Vessel replaces the growing belt soul container while preserving its runtime growth behavior.

The user is finding a Spirit Vessel 3D model/link and explicitly said "pause for now". Do not create an icon-based substitute or start more work until the user resumes. The shared-model scope has been explained; no replacement was made or accepted yet.

## Saved work

- `config/runtime_v34_plan.json`: isolated source/output addon `C:/dev/tools/Reduced_CSDK_13/{content,game}/citadel_addons/invoker_rem_vessel34`, based on exact delivered Test.33.
- `scripts/measure_open_hand_v34.py`, `config/v34_open_hand.json`: relaxed independent finger frames, 80% toward bind for fingers and 55% for thumb, preserving individual phalanx offsets/lengths. Default palm normal up, fingers forward. Native hand geometry/skin/bind unchanged.
- `scripts/author_hand_orbs_v34.py`, `config/v34_hand_orbs.json`: source edits authored successfully for 21 resources. Right wrist/finger constraints; shared orb/projectile-center attachment compensation; orb mesh/bind/animation positions uniformly scaled 1.3x; orbit radius also 1.3x to avoid inter-orb overlap; elemental renderer radii halved, with spawn/travel spread reductions. Left hand and book retained.
- `reports/v34_open_hand_reference.log`, `reports/v34_author_hand_orbs.log` record successful reference/authoring steps.

These are SOURCE DRAFTS ONLY. No Test.34 compilation, compiled visual/clearance/physics/content audit, staging, packaging or live game test was performed. The copied Test.34 game directory still contains Test.33 outputs. No new ZIP exists. Last delivered usable candidate remains `dist/young_invoker_rem_0.1.0-runtime-test.33-persona-posture.zip`. Do not mistake source authoring success for a validated build.

## Spirit Vessel / soul container research

Dota item definition `assets/v34_reference/dota/scripts/npc/items.txt`, `item_spirit_vessel`, has no dedicated model property. VPK inventory found its icon, sounds and particles, but no named Spirit Vessel or Urn of Shadows 3D model. User will supply a model/link instead; wait for it. Full relevant inventory: `reports/v34_asset_search.json`.

Deadlock shared model: `models/props_gameplay/soul_container/soul_container.vmdl`. Extracted under `assets/v34_reference/deadlock/`; it has one `joint1` skeleton, four LOD meshes and native PHYS. The separate `jar_01` is a breakable map jar and is not the belt container. A read-only server.dll string search confirmed the soul_container model path. No DLL was modified. Native attachment/growth/visibility logic must remain with the existing game entity; a mesh-only replacement at the shared model path should inherit entity scaling, but the exact growth variables still need investigation and live verification. Changing this shared model would affect the jar on other heroes too; no hero-specific override was found so far. No new shared gameplay tables were changed.

## Resume

Read this note and the user's supplied model/link. Continue compiling/reviewing the hand/orb drafts; correct any finger silhouette, collision, effect schema or scaling issues through actual compiled exports before packaging. Keep Test.33 animations/leg lengths/IK targets, book, cloth, voices, helper and projectile/audio behavior intact. Check generated morph atlases if recompiling the hero; never pack a compiler-generated sampling skeleton. Validate all modified resources and dependencies, per-entry packed bytes, VPK hashes/CRC and ZIP. Add the vessel only once the supplied model and shared scope are resolved. Do not install or publish automatically.
