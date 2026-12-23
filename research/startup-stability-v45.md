# Startup stability audit — 2026-11-13 / Build 45

The user reports a successful full match. A mod-site commenter reports a freeze before the intro screen's "press a key" prompt. No follow-up, reproducible sequence, game version, mod list or log is available from that commenter. This is an application startup hang report, distinct from a hero's frozen animation. The reported hang has not been reproduced and its cause remains unknown.

## Concrete finding and correction

The local November 10 game console contains two `Different skeleton for referenced graph detected, this is not allowed` errors. They name the private dragon helper graph and the stock Rem helper rope-climb/mantle graphs. Inspection confirmed these references exist in the original shipped Build 44 graph, not only a Mod Manager repaired copy. The dragon uses its own 49-bone sampling skeleton; the referenced stock graphs use Rem helper's skeleton. Successful file dependency resolution alone did not catch this semantic mismatch in earlier audits.

Build 45 replaces those two referenced graph nodes (31 and 36) with the original dragon idle clip, looping at normal speed without root motion. The existing idle/run clips, locomotion, control parameters, state transitions, node IDs/paths and other graph behavior are preserved. The compiler removes both incompatible referenced-graph slots and both native graph dependencies. Resource indices for the existing clips are remapped without changing their settings. The graph remains 97 nodes. Reachable graphs fall from 37 to 35; all referenced-graph skeleton mismatches fall from two to zero. All 55 checked custom graph/clip pairings use matching sampling skeletons.

Only `animgraphs/invoker_rem/book18/dragon_helper.vnmgraph_c` changes. All other 2,289 resources are byte-identical to Build 44, including the hero model, book orientation and opening, cloth, orbs, icons, VO, effects, helper meshes/skin and actual animation clips. This is a targeted reliability correction, **not a confirmed fix for the reported intro hang**. No live Build 45 startup run or game session was performed.

## Audit against current local game

Installed Deadlock is build **26546669**, updated November 12. Read-only checks found:

- All 2,290 compiled resources parse with Source 2 Viewer CLI; no parse errors.
- No missing direct resource dependencies against current citadel/core; no cycles among packaged resources.
- Hero camera/game metadata and hero/UI graph bindings match the current native game. Camera/aim attachments are equivalent; two quaternion signs differ but represent identical rotations. Native bone names remain present after normalizing the exporter `$cloth_` / `_cloth_` spelling.
- No startup menu/layout/script/config/executable overrides, or critical global ability/hero/generic-data tables, in the package.
- ZIP CRC/content and VPK integrity checks pass. DMM2.3.0's original critical-path predicate still returns false/empty for Build 45.
- No file overlap between Invoker and the other locally enabled mods was found. This says nothing about the commenter's configuration.
- Local Mod Manager metadata currently enables the Build 43 local entry and disables the Build 44 site entry. The hero file differs; helper model, helper graph and jump graph match the audited Build 44 resources. This snapshot does not establish which build was used for the user's successful match.
- The log also reports an orb particle blocking-load warning and missing resources from several stock/unrelated hero paths. These messages are not evidence that the reported intro hang came from Invoker; the log is from this machine and a different session, not the commenter.

Static resource/graph checks do not execute the native startup sequence, shader compilation, cloth solver or animation state machine. They cannot prove crash-free behavior across GPUs, drivers, game patches or mod combinations.

## Outputs and reproduction

- Site/import ZIP with simple README: `dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build45.zip`
- Private one-VPK ZIP: `dist/young_invoker_rem_0.1.0-runtime-test.45-helper-graph-stability.zip`
- VPK SHA256: `5ff8e63cdb3d70783edf07d292212d849485c2912a5209fcca01d5a3f74a16d5`
- Detailed read-only reports: `reports/startup44_audit_20261113.json`, `startup45_audit_20261113.json`
- Focused package audit: `reports/v45_package_audit.json`; compile log: `v45_compile_helper.log`

```powershell
python scripts/author_helper_stability_v45.py
python scripts/compile_helper_stability_v45.py
python scripts/package_helper_stability_v45.py
.\tools\cli\Source2Viewer-CLI.exe -i staging/v45_compiled --recursive --threads 4 *> reports/startup45_resource_parse_20261113.log
python scripts/audit_startup_20261113.py --build 45
```

The baseline audit defaults to Build 44. It writes current stock/resolved fixtures under `assets/startup_audit_20261113` without modifying the game. The original helper source is from the isolated Build 18 addon; corrected source is in `invoker_rem_stability45`. For future cumulative work use `staging/v45_compiled` as the payload base and Build 44 as hero authoring source. Build 45's addon contains the corrected helper graph, not a new hero source. Retain the omission of critical global tables.

## Small startup test for affected players

1. Fully exit Deadlock. Test with all mods disabled to check whether the intro reaches the prompt and then the hideout.
2. Fully exit again. Enable **only Build 45**, with older Invoker entries/Rem replacements disabled. Repeat the intro-to-hideout launch several times; include one launch after a PC restart if the original failure happened on the first launch.
3. If both cases work, restore other mods in groups to isolate a combination. If only the Invoker case hangs, keep its failed-run `game/citadel/console.log` if present **before launching again**, plus game build, manager version, repair status, GPU/driver and enabled-mod list. Record the last screen reached and whether music/cursor/CPU activity continues.
4. In the hideout, check hero preview/selection, summon and move Lil Helper, move/jump/double-jump, use abilities and wait for the book-reading idle. Check whether the two named helper skeleton errors have stopped appearing in the new log. Keep Build 44 available for an otherwise identical comparison.

Do not describe Build 45 as solving the reported startup freeze until an affected player confirms that comparison. No game/mod-manager settings, enabled mods, installation or publication were changed during this task.

Primary reference for the test approach: [DMM repair checks after game updates](https://docs.deadlockmods.app/using-mod-manager/fixing-mods-after-updates). Its health check is scoped and does not guarantee every mod works. [DMM issue 876](https://github.com/deadlock-mod-manager/deadlock-mod-manager/issues/876) records startup failures from outdated mods and the bisect workflow; it does not identify this specific reported freeze.
