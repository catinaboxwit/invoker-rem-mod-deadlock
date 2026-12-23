# Build 48 — quieter sleeves, both waist bands and direct outer cape controls

## User feedback / scope

Build 47's sleeve hanging directions are accepted in game, but both sleeves flap too much when walking. The user requests about 50% less response. The long outer cape still bends into the body's midline, and the waist fit looks unchanged. When asked which waist piece, the user explicitly answers **both** the brown strap/buckle and the wide blue band with gold trim and hanging panels.

Build 47's belt/cape fixes therefore remain failed live candidates. Its accepted sleeve direction, hand posture and all other existing character features are the baseline for this pass. No installation, game profile modification or publication was performed.

## Changes and compilation findings

### Sleeves

The eight dynamic sleeve stations have their actual compiled `m_AnimStrayRadii.flMaxDist` halved relative to 47. Masses, gravity, animation attraction, bind shapes, mesh/skin and the accepted right-root Orient constraints remain exact. This halves a movement **limit**, not a proven visible swing amplitude.

Inspection also found that this CSDK build drops the source `drag` / duplicate frame `super_damping` paint: the previous compiled sleeve stations all had point damping zero. A native PHYS patch now sets only those eight `m_NodeIntegrator.flPointDamping` values to **7/sec**. All other parsed PHYS values after compilation remain exact. The helper edits raw numeric lanes and preserves opaque binary blobs rather than round-tripping the entire physics tree through text floats. This is additional velocity damping intended to reduce walking flap while retaining weight; actual gameplay motion needs comparison with 47.

### Both waist sections

The previous pass targeted the thin brown strap and buckle but missed the wide blue section. The new fit samples the shirt's actual torso-weighted surface by waist angle/height and uses that envelope plus a small clearance. The brown band and upper blue band/panel portions are coupled closely to the shirt's pelvis/spine skin field, fading toward the low hanging panel edges so those retain movement. The front buckle and two accessory panels receive matching treatment.

Source selections contain 142 compiled brown-band vertices, 67 blue-section vertices and 93 shirt donor vertices. Source edits affect 207 body and 265 shoulder-accessory position entries; compiler seam duplication produces 209 and 289 moved final vertices. Maximum final rest changes are 19.64 mm and 33.01 mm respectively. All original UV triangle topology and bind matrices are retained. This is a geometry/skin fit, not a runtime cloth-to-shirt contact solver. Idle, reading and running rear previews were inspected; in-game crouch/turn overlap still needs acceptance.

### Long outer cape

In 47 the visible long cape controls were all position-driven outputs after the directly simulated nodes. Their offsets from tube proxy points allowed the rendered mesh to enter the torso even while a proxy point was kept outside its capsule. A capsule alone was insufficient.

Outer columns 0/1 and 4/3 now form two cross-braced panels without the old generated tubes. All twelve outer render controls compile as actual dynamic nodes, with positive inverse mass and indices before `m_nFirstPositionDrivenNode`. Thirty requested native distance braces are verified between those controls (width, longitudinal and diagonal). Existing root attachment positions remain. Native twist/swing links provide their rotational response; **the added duplicate ClothNode frame hints do not produce NodeBases for these chains**, so do not claim that those hints enforce panel-frame orientation. The actual compiled twist links and distance braces are audited instead.

The panel goals are stronger, with bounded movement, a mass multiplier of 2.5 in source and a torso keepout box on `spine_0`, dimensions 16 x 10 x 13 Source units, offset 2.5 along its local X. This guard uses only cape layer 1 / mask 2. Existing torso capsule, hair guard and floor proxy remain. All other cloth excludes mask 2. The inner cape chain keeps its previous tube arrangement. Final native model has 134 controls (48 static), first position-driven node 128, rather than 182/60/164 in 47; no extra render skeleton bones are added.

Keep `twist_relax=.25` on the rebuilt outer chains. A discarded zero-twist trial selected the old rope path and emitted misaligned-chain warnings. The final compiler log has no such warnings. The retained compiler notice about simplified shape fitting applies to sleeve midpoints and the unchanged inner cape tip; it also exists in prior builds. The vmorf texture warning is an isolated-addon manifest warning; dependency closure against the packaged payload/current game passes.

## Verification and limits

- Final hero metadata string is exactly 47, including book, neck, hand/claw, camera and right-cuff constraints. Skeleton names/parents/bind transforms remain exact; compiler-generated influence bounds/flags may change for the new cloth arrangement.
- All eight final sleeve limit ratios are 0.5; actual point damping is 7; masses/gravity/goal force and sleeve skin remain exact.
- Twelve outer cape controls are directly simulated; all thirty requested brace ranges exist as native rods. The added box is cape-only and existing capsule guards retain their geometry/masks.
- 21 exported clips at five times produce 210 body/accessory surface samples, all finite, with original animation transforms. Largest pose change is about 11.9 cm in the refitted waist/accessories during an extreme pose; it is not a clearance guarantee. Eight before/after renders inspect cuff, waist, running rear and reading. The book remains open in reading.
- All 2,290 resources parse without errors. Only the hero differs from 47; 2,289 other resources, including animations, textures, graphs, orbs, helper, audio and projectile effects, are byte-identical.
- Dependency closure, exact packed payload bytes, VPK CRC, ZIP integrity and the original DMM 2.3.0 critical-path predicate pass. No global abilities/heroes/generic-data tables are included.
- Native game cloth simulation, contact, graph transitions and visible 50% flap reduction have **not** been executed or proven offline. This remains a local test candidate. Do not claim zero clipping or a confirmed runtime fix.

## Outputs and next check

Install ZIP with README: [Young_Invoker_for_Rem_0.1.0_Build48.zip](../dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build48.zip).

VPK SHA256: `9fbf008a10188248eaa70ab823af4350e31099f922a1d35446642db4cc7d8b5b`.

Enable only 48 and fully restart Deadlock. Walk/strafe/turn/stop repeatedly for sleeves; inspect both waist sections front/back during crouching and running; inspect the long outer cape while turning/jumping/landing; check book opening and return to closed carry. Build 47 is rollback for this pass. The previously reported intro hang remains unconfirmed.

## Rebuild / resume

Hero authoring addon: `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_garments48`. Helper authoring source remains Build 45. Base payload 47; current cumulative payload `staging/v48_compiled`. Plan `config/runtime_v48_plan.json`; garment settings `config/v48_garments.json`. Preserve global critical-table omission in future builds.

Run from the project root, in this order:

```powershell
python scripts/author_garments_v48.py
python scripts/compile_garments_v48.py
python scripts/stage_garments_v48.py
python scripts/patch_sleeve_damping_v48.py
python scripts/export_garments_v48.py
python scripts/audit_garments_v48.py
```

Then run `review_garments_v48.py` in Blender background/factory mode with the isolated `tools/blender-profile/clothes46` config/extensions, parse the complete payload with Source2Viewer CLI, and run `python scripts/package_garments_v48.py`. **Recompiling resets the damping patch; always reapply it after staging and before export/packaging.** Staging alone also packs an unpatched review VPK; the damping step repacks it. Check report JSON and Blender log since Blender may exit 0 after a script exception.

Reports: `reports/v48_content_audit.json`, `v48_physics.json`, `v48_sleeve_damping_patch.json`, `v48_visual_review.json`, `v48_resource_parse_summary.json`, `v48_package_audit.json`, `v48_dmm_critical_check.json`.
