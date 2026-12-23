# Build 47 — right cuff, waist belt and outer cape fit

**Live feedback received:** Sleeve hang looks good, but walking flap is excessive. Belt and long outer cape still clip. User clarifies both waist bands need fitting. Continue from [Build 48 notes](garments-v48.md); do not treat the belt/cape fixes below as live successes.

User supplies three in-game close-ups: a right cuff pulled toward the torso around a point below the hand, belt/shirt overlap and long outer cape panels entering the body's center. They like sleeve weight and explicitly ask not to make sleeves more sensitive. The left sleeve's droop is the reference. Base is Build 46; all prior helper/book/orb/audio work is retained.

## Findings and changes

### Right sleeve

The active cuff roots already attach to `arm_lower_R`, not `hand_R`. Their mesh has no right-hand bone influence. The claw-hand constraint therefore is not directly dragging a hand-weighted cuff vertex. Both sides have the same sort of two-column root/mid/tip panel, but Rem's right-arm pose puts the animated hanging targets far more sideways. At standing/reading idle the right goal directions average only 0.222 alignment with downward gravity; the left points much farther down. Native animation attraction can consequently pull the right cloth toward the model even though the physical springs and weight are symmetrical.

Two native Orient constraints on `iv_cloth_sleeve_R_{0,1}_0` establish 80% heading-relative downward goal frames, keeping their forearm anchor positions unchanged. The target is calibrated from the actual compiled standing-idle pose. **Do not derive it solely from model bind `root_motion`: that bind frame differs from the runtime idle root basis.** The final sampled right goals average 0.964 downward alignment in idle, range 0.954–0.989 across the tested standing/reading/movement/cast/crouch poses. This is goal-frame evaluation, not a cloth solver result.

All sleeve inverse masses, integrators, damping, gravity, spring constraints, node bases, attachment positions and stray limits remain exact. The left cuff mesh, skin, bind and goal frames are unchanged. The right hand/claw pose, fingers and orbs are unchanged. These constraints alter the moving goal frame rather than increasing sensitivity or removing required cloth anchors.

### Belt

The brown waist band is in the body mesh's texture/geometry, while the front buckle belongs to the shoulder accessory mesh. Both are skinned. The band had a small amount of leg influence and its field did not consistently match the adjacent shirt. Its radius also sits inside the neighboring shirt envelope in parts of the fitted model. A generic 3–7 mm first offset was visibly insufficient in preview and was superseded before packaging.

Final fit samples the adjacent torso-weighted shirt by waist angle and height and moves the band toward the local outer radius with a small margin, capped at **25 mm**. The front buckle receives the same surface-based treatment (maximum actual rest shift ~16.5 mm). Band and buckle weights blend toward the neighboring shirt's pelvis/spine field, excluding leg tug. The topology and UV layout remain unchanged; no belt simulation or runtime surface-contact constraint is claimed. Actual clipping during gameplay remains an acceptance test.

### Outer long cape

The main cape mesh separates into the smaller inner panel and two long outer panels. The outer tips carried artificial torso weights, including the original port's spine attachment blend, even well down the flap. Their lower portions now transfer that pinning to the existing cape controls with a smooth root-to-tip gradient; the roots retain their attachment. A small distal curve lifts the tips 15 mm, spreads them 10 mm and moves them back 8 mm at full strength (~19.7 mm combined).

A single native torso capsule on `spine_0`, from local `[-2.5,0,0]` to `[7.607237,-.465531,0]`, radius 5.6 Source units, protects the torso region for cape only. Cape nodes use collision layer 1 (mask 2); all other cloth excludes that bit (mask 13). Existing colliders retain mask 15 and therefore still interact with their previous cloth. Every dynamic control's compiled mask is checked so the new guard cannot affect sleeves, collar, bow, tie or hair. This is a capsule approximation, not exact mesh self-collision or guaranteed zero clipping.

The physics model remains 182 controls, with the exact same masses, integrators, rods, node bases, limits and solver scalars; only collision masks and one additional capsule change. No increased iterations or newly simulated joints are introduced. Existing cape floor/hair guards are preserved.

## Native resource preservation

Only the hero model differs from Build 46. All other 2,289 resources are byte-identical, including textures, materials, animation clips/graphs, voices, orbs, helper and projectile effects. Skeleton names/parents/bind transforms remain; only the two right cuff procedural flags and influence bounds can change. Accepted procedural book, claw, neck, camera and other metadata is copied exactly, then the two new compiled Orient constraints are appended.

The KV3 string-table patch helper was hardened to re-align each auxiliary 2/4/8-byte lane independently after a string size change. Its compressed numeric/type lanes must be preserved; the final model is checked against the accepted complete skeleton, binds and metadata. An interim local candidate failed that exact skeleton audit and was discarded/rebuilt before any ZIP was produced. Build 46 itself had already passed its exact DATA audit. The final Build 47 passes it, allowing only the intended new constraints/flags/bounds.

Compiler vertex/triangle optimization reorders affected primitives. `surface_match47.py` matches unchanged UV vertices and compares UV triangle multisets rather than assuming raw indices remain in the same order. Source faces/UVs are not edited. The head, hair, sleeves, book and strap geometry/skin are unchanged; changed rest surfaces are limited to band/buckle and the outer cape curve.

## Verification / outputs

- Compiled physics comparison: every previous value except collision masks identical; one extra cape-only capsule.
- Eight clips × seven times: forearm anchor positions fixed, left goals unchanged, right target directions consistently downward. Hand/book controls unchanged.
- Before/after cuff, belt, rear cape and reading preview renders generated; close-ups inspected. The cuff preview reconstructs constrained animation goals, **not a simulated native drape**. The book remains open in reading.
- All 2,290 resources parse; dependency closure, packed bytes, VPK CRC/hash, ZIP contents and DMM2.3.0 critical-path check pass. No critical global tables.
- No game/mod-manager installation, profile change or publication. Native cloth response and gameplay clipping are untested.

ZIP with README: `dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build47.zip`.

VPK SHA256: `45f5ffb235e03893cdf898773ecb029acee8761b74d8ae72e9e88e097f9510d0`.

Reports: `v47_content_audit.json`, `v47_visual_review.json`, `v47_package_audit.json`, `v47_dmm_critical_check.json`.

Source/plan: `config/runtime_v47_plan.json`, `config/v47_garment_fit.json`; isolated addon `invoker_rem_fit47`.

Rebuild from project root:

```powershell
python scripts/author_garment_fit_v47.py
python scripts/compile_garment_fit_v47.py
python scripts/export_garment_fit_v47.py
python scripts/audit_garment_fit_v47.py
```

Run `review_garment_fit_v47.py` through Blender background/factory mode with the isolated `tools/blender-profile/clothes46` user config/extensions, then full CLI parsing into `reports/v47_resource_parse.log`, and `python scripts/package_garment_fit_v47.py`. `-- --after-only` on the Blender command reuses the saved Build 46 baseline renders. Check Blender JSON/logs since Python errors may return process exit 0.

For future cumulative work, payload and hero source are Build 47; helper authoring source remains Build 45. Keep all global critical tables omitted. Build 46 is rollback. User should test only Build 47, restart completely, inspect the right cuff through idle/reading/turning/cast, belt front/back through crouch/run and outer cape while turning/jumping. Do not label native clipping or drape fixed until that test confirms it.
