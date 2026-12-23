# Orb anchor correction — Test.37, 2026-11-07

User confirms Test.36's book/overall look, but the orbs sit near the floor during both ordinary standing/walking and reading. Treat Test.36's native placement as failed. Its original offline reconstruction was insufficient because it assumed the authored transform was present after compilation.

## Concrete compiler mismatch

All three Test.36 `reading36/*_orbit.vpcf_c` files contain `C_OP_SetSingleControlPointPosition` with `m_nCP1=3` and the small phase offset vector, but no `m_transformInput`. CSDK 13 silently replaces the supplied modern field during its legacy upgrade. Supplying `m_nHeadLocation=4`, `m_bUseWorldLocation=false` and `m_bOrient=true` produces the required compiled field:

```
m_transformInput = {
    m_nType = "PT_TYPE_CONTROL_POINT"
    m_nControlPoint = 4
    m_bUseOrientation = true
}
```

These are asserted in the actual compiled DATA for all three orbits. A trial compile confirmed that adding the legacy inputs restores the field; source-only validation would miss this. The native schema identifies this input as the transform to offset positions from: [Deadlock SetSingleControlPointPosition schema](https://s2v.app/SchemaExplorer/deadlock/particles/C_OP_SetSingleControlPointPosition).

## Explicit CP flow / reliable hand base

The model ambient hook returns from root_motion's `iv_orb36_root` to the proven `iv_orb_cluster22` on hand_R. CP0 is the actual hand center. The root forwards it directly to CP10 of guide_1; no hand hitbox guide is needed. The unused guide_0 resource is inherited unchanged.

The guides form one chain: guide_1 (overhead / CP11) → guide_2 (reading state / CP12) → guide_3 (head / CP13) → guide_4 (head+unit / CP16) → layout. Each invisible particle uses the existing model/hitbox initializer/lock and `C_OP_SetChildControlPoints` to publish its position to its single child. Previously collected CP10..13 are explicitly forwarded through each stage. There are no sibling-to-root CP writes in the active tree.

Layout math, smoothing, lift arch, equal-size models, original idle clips, six-second orbit and effect settings are retained. Layout explicitly forwards CP4 position/rotation and CP15 size state to each orbit; each orbit forwards CP3 and CP15 to each model/effect child. Nested FX children receive the same explicit exports. Each system has a unique group ID, and each export matches exactly one child. [Parent-to-child CP schema](https://s2v.app/SchemaExplorer/deadlock/particles/C_OP_SetParentControlPointsToChildCP) and [particle-to-child CP schema](https://s2v.app/SchemaExplorer/deadlock/particles/C_OP_SetChildControlPoints) document these native controls. This is additional connection hardening; the confirmed compiled transform loss is the concrete floor-placement defect.

## Verification / unchanged data

`audit_anchor_fix_v37.py` checks hero DATA equality except the ambient attachment string and exact MVTX/MIDX/MDAT/PHYS/CTRL blocks. Thus all geometry, skin, skeleton, book/neck/hand constraints, attachments, hitboxes and cloth are preserved. All clips/graphs, audio/voices, helper, projectile and Octarine resources are byte-identical. Particle idle/scale/color settings remain; only transform binding, publication operators and group IDs change. 2,246 resources total, 27 changed and 2,219 exact Test.36 resources.

`probe_anchor_inputs_v37.py` collects real compiled-model guide positions for five representative poses using the unchanged Test.36 compiled model/constraints. `review_anchor_flow_v37.py` evaluates the actual Test.37 compiled operators, starting every child CP unbound. Sixteen cases cover standing, walking, two opening points and reading, at origin and translated/scaled owner transforms, plus a deliberately failed-guide hand fallback. Every model/FX leaf receives the computed CP3 and size state; maximum average-center error is below 1e-8 m. This tests publication math, not native engine execution or all particle visuals.

Content, dependency closure, packed bytes, VPK CRC/hash and ZIP checks pass. Reports: `v37_content_audit.json`, `v37_compiled_fx.json`, `v37_compiled_anchor_inputs.json`, `v37_anchor_flow_review.json`, `v37_package_audit.json`. No live game test, automatic installation or publication.

## Build / resume

Plan `config/runtime_v37_plan.json`. Isolated source addon `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_anchor37`, compiled sibling under game/citadel_addons. Base `staging/v36_compiled`. Run `author_anchor_fix_v37.py`, `compile_anchor_v37.py`, `stage_anchor_v37.py`, `audit_anchor_fix_v37.py`, Blender `probe_anchor_inputs_v37.py` if guide geometry changes, `review_anchor_flow_v37.py`, `package_anchor_fix_v37.py`. Authoring resets the compiled addon game directory to the base, so compile all seeds afterward, not just the three orbit files. Existing probe inputs are reusable while geometry/constraints remain exact.

Package `dist/young_invoker_rem_0.1.0-runtime-test.37-orb-anchor-fix.zip`; guide `dist/ORB_ANCHOR_FIX_TEST37.md`. Next action is the user's in-game retest after enabling only Test.37 and fully restarting. Check hand standing/walking first, overhead reading second, and shrinking/return on walking or firing third. Test.35 is the known pre-overhead hand-placement rollback; Test.36 retains the reported placement failure. If native overhead guides still fail, diagnose their model/hitbox binding separately; do not change movement clips or raise the entire model.

Final VPK SHA256: `be31705d2feb7367fecd183142bd56bf02b14841016ccaa0054927b6cd660279`. ZIP size: 47,225,989 bytes.
