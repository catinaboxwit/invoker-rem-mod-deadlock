# Test.30 — explicit additional upward head rotation

User reports the head is still too low and explicitly requests 30 degrees upward. This supersedes further automatic geometric gaze fitting for the reading idle.

The two Test.29 DMXs are retained apart from `head/orientation`. The final head orientation is postmultiplied by a -30-degree rotation around the measured head-local face-right axis. The held reading idle receives the full rotation; `weapon_to_occ_idle` blends it in with the existing smoothstep from 0.8 to 1.2 seconds. All native clip metadata, events, root motion and sampling contracts remain. This targets the ongoing raised-book idle request; ordinary carry idle is unchanged.

Plan: `config/runtime_v30_plan.json`. Isolated addon: `C:/dev/tools/Reduced_CSDK_13/{content,game}/citadel_addons/invoker_rem_book30`. Base payload: `staging/v29_compiled`. Test payload: `staging/v30_compiled`.

Build sequence:

1. `python scripts/build_head_lift_v30.py`
2. `python scripts/export_book_review_v30.py`
3. Blender background: `scripts/review_head_lift_v30.py`.
4. `python scripts/audit_head_lift_v30.py`
5. `python scripts/package_head_lift_v30.py`

The compiled Blender review measures the actual head quaternion delta against Test.29 at all 39 frames of both clips, allowing at most 0.15 degrees export/quantization error. It also retains closed/open book skin and opening clock tests. Preview posing is baked into temporary imported actions before rendering. The content audit requires precisely two changed resources and all 2,164 other resources byte-identical. Package audit verifies dependencies, every VPK entry, CRC/hash and ZIP payload.

Output: `dist/young_invoker_rem_0.1.0-runtime-test.30-head-up-30.zip`. Previews: `assets/rigged/previews/v30_skeletal_book_{open,side}.png`. Reports: `reports/v30_{pose_review,content_audit,package_audit}.json`.

No live installation, game execution or publication performed. Test.29 is rollback. Next check: user verifies the explicit head angle in the delayed raised-book idle in Deadlock.
