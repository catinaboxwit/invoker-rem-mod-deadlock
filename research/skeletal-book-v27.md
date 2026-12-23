> User subsequently confirmed Test.27 book opening works in game. Test.28 continues this same skeletal route with color and reading-pose adjustments.

# Test.27 — replace the failed flex opening with skeletal skinning

User reports Test.26 still rests its head against the closed book. Read-only inspection of DMM's enabled `pak12_dir.vpk` verified its hero and both idle clips exactly match Test.26. The current stock compiled `familiar_abilityset_idle.vnmgraph_c` references the same modified clip paths. The exact engine reason the flex opening remains inactive is not proven. The prior manually reconstructed flex previews were not evidence of live activation.

This candidate removes the book's eight morph targets and native bone-flex-driver records. It reconstructs the original Persona book skin on 11 new render controls: root, two page roots and eight leaf joints. All are children of the existing `pillow_1` carry bone and use identity local closed bind frames. The original source skin weights are reused; the closed pose is fitted in the established suitcase source frame. The original root has 210 weighted vertices, including spine/cover geometry, so it must move with the reading root rather than remain on `pillow_1`. The original hand-contact strap weights are preserved, with a compact held loop and closure belts following their respective covers.

The source opening uses Persona `idle_rare_2_book` frames 57–75, stripping source root travel. Runtime local page transforms are derived through the carried mesh's own inverse bind and forward-axis conversion. This separate case bind is essential; using the character bind misplaces the book. The source reading root rotation/position is retained, but the old morph-only 0.75 reading shrink is replaced by constant book size. The root translation preserves the intended book center. Late leaf motion settles into flat page stacks at the final sample. The existing Test.26 head pose looks toward the resulting vertex center within about 4 degrees in the reviewed pose.

Native `CBoneConstraintPoseSpaceBone` interpolates these local bone transforms from the existing idle clock. Its fields and sample layout are supported by the [Deadlock schema](https://s2v.app/SchemaExplorer/deadlock/modellib/CBoneConstraintPoseSpaceBone) and [Input_t schema](https://s2v.app/SchemaExplorer/deadlock/modellib/CBoneConstraintPoseSpaceBone::Input_t). The local Source 2 Viewer solver implementation supplies the independent review algorithm. The target is a named attachment at `tail_8`, forcing an explicit attachment dependency; local Z encodes 40–48 during the two existing idle clips. Eleven unique samples use linear radial basis interpolation: closed at Z=0/20/40, then eight opening increments up to 48. Stock local guide Z remains close to zero.

Important compiler finding: the pass-through pose-space node alone did **not** mark its output joints procedural. Eleven ordinary parent constraints establish the closed carry and native procedural flags before the pose-space layer. All 11 compiled output bones now have `FLAG_PROCEDURAL`, actual book skin weights, valid bone hashes, and resolved carry parents. The old bone-flex route and animation-driven-flex flag are absent. All original 56 facial controls remain.

Render skeleton: 425 bones, comprising the original 414 with identical bind frames/parents plus 11 book controls. Original game sampling remains 128 bones / 49 at low LOD. No new sampling skeleton or graph is packaged. The compiled PHYS block is identical to Test.26; the first five character material primitives and their skin are identical. Only the hero resource differs in the 2,158-resource payload; all 2,157 other resources, including the Test.26 head/clock clips, are unchanged. The previous unused book morph texture remains an unreferenced inherited payload resource; the book mesh itself has no morph block.

Preview lesson: Blender's render operation can re-evaluate imported FK animation curves and discard manually posed constraint joints. The reviewer now bakes the checked neck/hand/book transforms into the temporary preview action, re-evaluates it and checks that the actual surface coordinates are unchanged before rendering. This affects preview-only in-memory data, not the packaged clips. Verification requires actual book surface movement (about 0.93 m for the furthest point), cover rotation separation, closed/open state timing and finite geometry, rather than checking controller numbers alone.

Windows GUI verification was attempted using the computer-use skill. `sky.list_apps()` failed with **“Computer Use native pipe is unavailable: failed to connect native pipe: The system cannot find the file specified. (os error 2)”** after the prescribed retry/reset recovery. No viewer or game was controlled. The preview still reconstructs the native bone algorithm; no full Deadlock graph, IK, cloth or live pose evaluation was executed. Do not describe this as proven fixed in game until the user tests it.

Current isolated addon: `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_book27`, matching game output. Source config: `config/runtime_v27_plan.json`, `v27_skeletal_book.json`. Source generator reuses the established Test.24 closed-fit/strap prefix and writes a new morph-free `models/invoker_rem/book27/skeletal_book.dmx` plus the hero ModelDoc. It does not alter prior addons.

Rebuild sequentially, stopping on failures:

```powershell
python scripts/author_skeletal_book_v27.py
python scripts/compile_skeletal_book_v27.py
python scripts/stage_skeletal_book_v27.py
python scripts/export_book_review_v27.py
python scripts/inspect_skeletal_book_v27.py
```

The inspection script refreshes the current compiled model and physics data; then:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python scripts/review_skeletal_book_v27.py
python scripts/audit_skeletal_book_v27.py
python scripts/build_skeletal_book_v27.py
```

The compiler script builds only the hero; it retains Test.26's already compiled sampling skeleton and clips. Inspect Blender logs because a script failure may still exit with status zero. Audit checks all original bind frames/parents, procedural flags, the real page skin, no book flexes, unchanged physics and character skin, preserved head/clock clips, dependency closure and VPK/ZIP bytes. Reports: `v27_content_audit.json`, `v27_pose_review.json`, `v27_package_audit.json`, `v27_vpk_verify.log` under `reports/`. No live installation or publication was performed. Next required step is [the in-game opening/hold/exit check](../dist/SKELETAL_BOOK_TEST27.md).

Final VPK SHA-256: `bb8c15c87159fecfce335cafd0620cee6ca507dae254df2bed181d1c358b87d4`. ZIP contains the verified VPK; missing resource dependencies: zero.
