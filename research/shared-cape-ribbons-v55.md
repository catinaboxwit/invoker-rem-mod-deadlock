# Build55 - shared cape skins and surface-following ribbons (2026-11-14)

User reports the ribbon still clips in game, movement is more glitchy, and moving purple shadow-like colors remain on the outer cape previously folding into the midline. Treat53/54 ribbon guards/shading changes as unsuccessful for that reported symptom. Base54 preserves the hand-orb fix.

## Changes and rationale

Original49 per-point grouping joined only points closer than2mm. Each long panel actually has70 pairs separated roughly7.6-19.7mm, leaving the two faces on independent controls. Matching must be PER ORIGINAL PANEL (labels3/4 from51), not across all280 points: near the center, the nearest point can belong to the opposite panel. Within each panel all70 nearest pairs are mutual. Total140 paired locations.

Both sides at each location now use one identical full-weight render control. Positions, UVs, triangles, texture maps, normals, skeleton binds/order/parents remain unchanged. Their separation cannot vary independently under the shared rigid transform. Original280 controls are retained in the skeleton/FE rig to avoid animation contracts changing; unused render controls are still present. No new material or lighting override is used. True purple lining can still be visible when the whole cape turns or folds; this is not proof every purple patch was the lining.

Remove157 reciprocal guard shapes:84 ribbon53 guards following cape and73 layer51 center guards following bow/ribbons. Disable rear-bow chain simulation/extruded rings. Its three pinned bone controls can remain; no dynamic bow control/ring remains. This removes the failed feedback loop instead of increasing collisions or damping further. Existing shoulder guards, body guards, sleeves and other cloth remain.

Hanging yellow ribbons (172 source positions) follow a common center guide blended from the two cape panels.The upper ribbon follows spine_3, matching the short blue flaps. A smoothstep lower bend blends toward one lower control per long panel. At most three support bones drive the ribbon, with the same field across each cross-section. This retains ribbon width and removes independent spring flapping. The first prototype bound each vertex to its nearest cloth triangle; the running render stretched the ribbon wide as panels separated. A second many-row guide introduced zigzag bends and was also discarded. Final three-support guide uses reference height rather than lateral position.

Fit ribbon standoff in actual standing pose, 35mm outward from backmost ray-hit cape AND shoulder-flap triangles, fading at stitched roots (nearest triangle fallback at center gaps); up to78.8mm local posed correction. Retain original UVs/triangles and refit source points by inverse skin so standing silhouette is intentional. This is a layered skinning approximation, not full triangle collision or continuous self-collision.

Reduce dynamic cape travel from up to12 Source units to at most3 (76.2mm); retain existing tighter upper1.5/center0.9 limits. Minimum goal attraction becomes0.30, retaining higher existing goals. Bend springs allow5% contraction instead of15%; edges/masses/damping retain existing values. This limits the large midline/inside-out folds rather than trying to shade them away. Cape remains position simulated; sleeve tuning is unchanged. Tradeoff: calmer cape and ribbons moving with it rather than freely flapping.

## Rebuild and evidence

Plan config/runtime_v55_plan.json. Source addon invoker_rem_shared55; body models/invoker_rem/shared55/body_shared.dmx; payload staging/v55_compiled. Run author_layers55.py, compile_layers55.py, stage_layers55.py, export_layers55.py, audit_layers55.py. Export opens its own log. Full parse with CLI `-i staging/v55_compiled --recursive --stats --threads 4` ->reports/v55_full_parse.log. Blender existing clothes46 profile runs review_layers55.py; inspect fresh logs/images/visual JSON. package_layers55.py gates content/visual hashes, full parse, dependencies, packed bytes, VPK CRC/ZIP and original DMM2.3.0 predicate.

Stage preserves complete54 procedural metadata and verifies skeleton names/order/parents/binds. Non-cape/non-bow integrators and hard physics remain exact by name (FE indices reorder when bow rings disappear). Corrected palm-orb and muzzle attachments are exact54. Source audit confines changes to cape skin IDs and selected hanging-ribbon positions/weights. All other source geometry/UVs/normals/triangles/weights remain.140 shell pairs pass shared-control proof,45 compiled pose samples are finite. Only hero resource changes;2290 inventory and2289 other resources exact54. Compiler morph texture remains byte-identical; no stale morph texture swap is needed.

Images use actual compiled geometry with offline51 PBD, honoring current compiled spring/goal limits. They are not Valve Rubikon or native game lighting. Standing, side, running and crouching must be inspected. No installation/publication. User game verification is still required; historical startup freeze remains unconfirmed. Rollback54, helper45.

## Final packaged candidate and remaining limits

ZIP `C:\dev\invoker-rem-mod\dist\mod-site\Young_Invoker_for_Rem_0.1.0_Build55.zip`; VPK SHA256 `c85dac9dfa5e027d9b1ad2c0274250c0fb6f7cf8fe56b7b226f04438bce94721`. Package audit passed:2290 resources,2289 exact54, dependencies empty, original DMM critical predicate false/empty, packed bytes/CRC/ZIP valid. Final images `v55_after_back/side/run/crouch.png` inspected; composite `v55_shared_layers_comparison.png`.

Offline narrow-phase ribbon crossing-triangle counts (168 ribbon faces below sourceheight0.68m; hidden geometry can contribute): standing23->10, running24->10, crouching6->20. Report `reports/v55_ribbon_contacts.json`, final log v55_contacts_release.log. Crouch remains worse by this measure; residual intersections remain. Do not call this complete, clipping-free or a verified purple-lighting fix. It is a targeted native-game TEST candidate. The inside lining can remain visible at extreme folds. No installation/publication.
