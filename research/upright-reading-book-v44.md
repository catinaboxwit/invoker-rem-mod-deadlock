# Test.44 — reading book top/bottom correction

Distribution package prepared at the user's request: `dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build44.zip`. It contains only `young_invoker_rem_build44.vpk` (byte-identical to Test.44) and a simple `README.txt` with Mod Manager installation, update/removal, notes and credits. ZIP CRC/content verification passes; the underlying critical-path result is unchanged. Script: `scripts/package_modsite_build44.py`; report: `reports/v44_modsite_package.json`. This packaging step does not change the mod or publish/upload it.

User reports the accepted reading book is inverted by 180 degrees. This build starts from Test.43's cosmetic payload and changes only `models/heroes_wip/familiar/familiar_wip.vmdl_c`.

The existing `persona_book_skeletal_open27` pose-space constraint controls the book, leaves and fitted straps. A common rigid half-turn is applied around the book core's centroid, about the fully open page plane normal transformed into its animated book-root frame. Smoothstep weight is zero at clock 40 (opening begins after the existing 0.5-second delay), one at clock 48 (fully open). Closed carry samples are unchanged. Sixty-seven keys include 0.125-unit opening intervals and retain the original middle quaternion reference. Quaternions are aligned to that reference to match native log-space interpolation.

The authoring ModelDoc is saved in isolated addon `invoker_rem_book44`, derived from accepted Test.42 source. Native output is patched directly from Test.43 rather than recompiled, preserving its accepted mesh/physics/contracts. The DATA block is binary KV3 v5/LZ4: only one existing string-table entry changes, and only its book `m_inputList` substring changes. All numeric/type lanes, other strings and compressed buffer 2 are retained exactly, as are every non-DATA model block. No floating-point values are reconstructed through CLI text serialization.

Outputs:

- `dist/young_invoker_rem_0.1.0-runtime-test.44-upright-reading-book.zip`
- VPK SHA256 `af5e152cd53a5892fe0e5846fa1ad3f54788b9ac082faeab1ed2f003626bda62`
- `config/runtime_v44_plan.json`, `config/v44_book_orientation.json`
- `reports/v44_content_audit.json`, `v44_pose_review.json`, `v44_package_audit.json`, `v44_dmm_critical_check.json`
- `assets/rigged/previews/v44_book_{closed,opening,open}.png`

Rebuild from project root:

```powershell
python scripts/author_book_orientation_v44.py
python scripts/audit_book_orientation_v44.py
python scripts/prepare_review_book_orientation_v44.py
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup --python scripts/review_book_orientation_v44.py
python scripts/package_book_orientation_v44.py
```

Check Blender's log/report, since Python failures can still return exit 0. The review reconstructs native procedural book constraints on exported compiled skin; it does not execute the game graph or cloth solver. Seven sampled poses show no strap/page intersections. Across 297 positions the maximum rigid-turn approximation error is 1.945 mm, closed carry error ~1.6e-12 m; full-open turn is 180 degrees and its centroid stays fixed. Geometry/skin compare exactly to Test.42. RERL closure against current citadel/core has no missing resources. All 2,289 non-hero resources are byte-identical to Test.43, and DMM2.3.0's production detector returns false/empty on the packed VPK. No live game test, manager import, installation or publication.

For future work use `staging/v44_compiled` as payload base and the isolated Test.44 ModelDoc as hero source. Its direct dependencies were copied from Test.42; unrelated particle authoring sources remain in the Test.42 addon. Retain Test.43's omission of the three critical global tables, and rerun the production detector on future packed VPKs. Keep Test.43 as rollback.
