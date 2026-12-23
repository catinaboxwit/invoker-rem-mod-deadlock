# Build54 - palm-centered small orbs (2026-11-14)

User reports the small right-hand orbs have shifted forward and requests hovering directly above the palm. Base53. No install/publication/native game execution.

The old hand-local anchor was [-10.201421,-5.385558,1.869385] Source units. It remains from the earlier hand fit. Fit54 derives a palm center halfway from the wrist to the mean of four original Persona knuckle bases, evaluates the actual compiled wrist orientation constraint and all16 finger parent constraints, then sets a palm-normal offset with orbital clearance. New anchor [-1.8214883594,-6.8315845560,0.9762812342]; it moves back over the palm rather than beyond the fingers. Height along palm normal0.175m, conservative for the existing62.4mm world-horizontal orbit and up-to42.66mm animated orb bounding sphere. Standing sphere-to-nearest-hand-vertex margin50mm; worst sampled margin15.56mm during casting. Bounds/vertices sampling is not exact triangle collision or native physics proof.

18 poses (idle, four run directions, cast) x72 orbit positions checked. Orb mesh/animation/size/orbit/FX untouched. Entire overhead reading center and camera gaze unchanged; hand-to-reading interpolation returns to the corrected anchor.

Only six numeric leaves in the FIRST MDAT block change: two hand_R attachment offsets, `iv_orb_cluster22` and `muzzle_fx`. Matching visual projectile attachment preserves the earlier requirement that shots start at the orb cluster. Other MDAT leaves, DATA, PHYS, all embedded mesh buffers, book/skeleton/animation/metadata and every other block byte-exact53. Preserve repeated MDAT order: do not use a tag-wide replace helper. All2289 other payload resources exact53. No morph texture regeneration is needed because no geometry/packing changes.

Rebuild:
1. python scripts/fit_hand54.py ->config/v54_hand_fit.json
2. python scripts/build_hand54.py ->plan/source54, staged hero, review VPK and content audit
3. Source2Viewer-CLI.exe -i staging/v54_compiled --recursive --stats --threads4 ->reports/v54_full_parse.log (use separate arguments `--threads 4`)
4. Blender background scripts/review_hand54.py, existing clothes46 profile. Renders actual compiled53 hero and34 orb geometry with reconstructed positions, not game captures. Geometry is exact54 except the attachment offsets, which are read from the fit and checked against compiled MDAT. Check fresh visual JSON/logs; Blender exit0 does not prove script success.
5. python scripts/package_hand54.py ->site ZIP. Same inventory/dependency/VPK CRC/packed-byte/ZIP and original DMM2.3.0 checks as53, with payload-hash freshness gating.

Source addon invoker_rem_palm54 holds an updated modeldoc plus all direct referenced sources copied from53. Compiled hero was minimally patched; rebuilding from modeldoc alone must preserve53's staged native PHYS, full procedural metadata and other compiled adjustments. Prefer this exact staged payload as next base. Helper45, rollback53.

Inherited53 limitations remain: cloth collision is proxy-based, native cape shading/ribbon motion and historical intro-freeze report unconfirmed. This is a targeted hand-placement test.

## Packaged result

ZIP `C:\dev\invoker-rem-mod\dist\mod-site\Young_Invoker_for_Rem_0.1.0_Build54.zip`; VPK SHA256 `208bebad3255ce68ff6eb9a94297b7cebed617d9efae3cda50be6f7a42d3ccb1`. Package audit passed:2290 resources,2289 exact53, zero missing dependencies, original DMM critical predicate false/empty, packed bytes/CRC/ZIP valid. Final before/after actual geometry images inspected; composite `assets/rigged/previews/v54_hand_comparison.png`. Native game confirmation pending. No installation/publication.
