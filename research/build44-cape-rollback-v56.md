# Build56 - selective Build44 cape rollback (2026-11-14)

User reports the long cape appears split and does not turn with the rest of the garment, stretching during angular movement. Explicit request: analyze/restore ONLY the Build44 cape, keeping the current other clothing and retaining floor dragging/clearance if possible. Base55, cape reference44. No installation, publication or live game test.

## Scope and implementation

- Restore all804 Invoker_Cape source positions (original components2/3/4: shoulder drape and long cape) and998 Invoker_Shoulder positions (components0/1: cape collar halves). Restore44 position, named bone weights and split normals only at these positions/corners. Face topology/UVs remain unchanged.
- Other shoulder components retain55: waist/belt, bow/ribbons, front ties and small decorative attachments. Sleeves, shirt, trousers, hair, book, separated belt accessory, hands, neck, orbs and effects retain current sources/settings.
- Restore44's five cape chains and four original cape-collar chains.124 cape/collar FE controls have matching compiled masses and integrators versus44. Original cape bone binds were already unchanged, so no anatomical rebinding was needed.
- Remove later per-surface cloth nodes, cape48 braces, cape49 springs/guards and layer51 shoulder guards. Remove89 native bone constraints (neutral upright cape frame and later upper-panel parent goals). This eliminates the separate root-upright versus upper-spine-driven frame system. No active56 cloth control references iv_cape_surface49_*.
- Retain all skeleton names for compatibility. CSDK moves unused281 later cape joints to the end of its skeleton, without changing hierarchy. First357 animation bones retain exact ordering; all active named binds/parents are exact55. Unused legacy cape joint bind translations vary only at submicrometer compile precision (allowed1e-4 Source units). All references compiled into the model are generated consistently; procedural metadata uses bone hashes. Do not claim full791-bone order is unchanged.
- Restore44 collider geometry for this cape on reserved layer8, including its root-relative cape_foot_plane41 box. Copying all original44 body/head/floor guards onto a cape-only mask recreates cape interactions without changing collision masks of current sleeves/other garments. Keep existing55 copies on their original masks for other cloth. This is the old actor-relative floor guard, not arbitrary world-triangle collision; tips between chain points can still penetrate uneven terrain, so native floor clearance remains unverified.
- Current ribbons had lower influences on the now-unused later cape controls. Substitute those influences with the original44 cape weights from corresponding source positions.108 ribbon positions require compatibility remapping/back-binding; their standing posed geometry is preserved to numerical precision. No ribbon resizing, UV, topology or material edits. This is the only necessary adjustment outside restored cape selections.

## Source/rebuild

Plan config/runtime_v56_plan.json. Source addon invoker_rem_cape44_56, body models/invoker_rem/cape44_56/body_cape44.dmx; staged payload staging/v56_compiled. Base55; helper remains45; rollback55.

Run author_cape56.py, compile_cape56.py, stage_cape56.py, export_cape56.py, audit_cape56.py. Export opens its own log. CLI full parse `-i staging/v56_compiled --recursive --stats --threads 4` ->reports/v56_full_parse.log. Blender existing clothes46 profile runs review_cape56.py. Finally package_cape56.py.

Stage applies only current sleeve damping7/sec; it does NOT apply later8/sec cape damping. Restored cape native integration remains44. Stage preserves all current metadata except89 constraints targeting later cape controls. Non-cape masses/integrators remain55 by control name. Hard physics outside the FE model remains55.

## Evidence and limits

Source audit proves44 positions, weights by bone name and normals at restored cape selections. All other source changes are confined to the necessary ribbon compatibility vertices. Entire MDAT attachment list remains55, including corrected right-palm orbs and matching projectile origin. All retained metadata (book, reading/camera orbs, claw, neck, sleeve corrections etc.) matches55 after removing exactly89 cape constraints.

Compiled cape geometry matches44 with ZERO maximum error over25 pose samples: idle, run, double jump and both reading/transition clips. All21 exported clips also pass finite-skin checks.124 original cape/collar physical controls match44 integration/mass parameters. This proves rollback consistency, not native cloth motion, turning or floor contact.

Previews v56_after_back/side/run/diagonal/crouch.png use actual compiled mesh and animation poses. They do NOT approximate the old chain solver with the later per-point solver; no native cloth execution is claimed. Original44 layer overlaps can therefore appear in raw poses. Composite v56_cape44_preview.png shows standing and diagonal movement. New source/damping guesses were deliberately avoided beyond retaining current non-cape settings and isolated old floor protection.

Only hero and regenerated body morph texture change;2288 other resources remain55. Include both compiled resources because packing changes. Packaging requires2290 parses, dependency closure, packed-byte equality, CRC/ZIP integrity and original DMM2.3.0 critical-path false/empty check. No global critical tables are introduced. The old startup-hang report remains unconfirmed.

## Packaged result

ZIP `C:\dev\invoker-rem-mod\dist\mod-site\Young_Invoker_for_Rem_0.1.0_Build56.zip`; VPK SHA256 `4251744b341984680399a7fad9626469cf35867eadfff76841d29f06345a5df6`.2290 resources,2288 exact55, no missing dependencies, original DMM critical check false/empty, packed-byte/CRC/ZIP checks passed. Native layer mask verification confirms ONLY cape/collar dynamic controls see bit8. No install/publication.
