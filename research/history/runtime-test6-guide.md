# Young Invoker for Rem â€” runtime sandbox candidate

Build: `0.1.0-runtime-test.6`, 2026-11-04. Compiled and packaged; not yet tested in Deadlock or published.

## Load the candidate

1. Close Deadlock and disable the older `0.0.1-compile-test` and the previous runtime-test.1/runtime-test.2/runtime-test.3/runtime-test.4/runtime-test.5 and other Rem model/animation/icon mods.
2. In Deadlock Mod Manager, use **Add Local Mod** and select `young_invoker_rem_0.1.0-runtime-test.6.zip`. Enable it, then launch the game through the manager.
3. Select Rem in Hero Sandbox for the first test. Disable this candidate in the manager to revert.

The ZIP contains exactly one VPK. Local ZIP/VPK import is documented at https://docs.deadlockmods.app/using-mod-manager/library . Compatibility with the user's specific DMM 2.3.0 installation has not been exercised here. No files in the live Deadlock install were modified by this build.

## New in runtime-test.6

- Corrects the compiled overlay masks that let prop/face idle clips override the entire body. Run, jump and casting routes can now reach the rendered pose.
- Claw mask covers only right wrist/fingers; arms remain animated.
- Lil Helper NPC and hero-selection models use the three orbs. The attached form defaults hidden, and the hero-held orb meshes are removed for an empty claw.
- Standing and run-contact feet are flattened/grounded with baked leg IK. Airborne/hopping and stock traversal/melee phases retain their intended poses.
- Tail free length halved to approximately 0.40 m, retaining girth, body size and grip tip.

Close Deadlock before importing. Disable all older Invoker builds and other Rem replacement mods, then enable only test.6 and restart. Test running in multiple directions, first and second jump, each ability, deploying/returning Lil Helper, standing foot contact, melee and death/respawn. The previous build was observed in-game; these new changes have passed compiled/offline checks but still need client confirmation. See `../research/runtime-recovery-v6.md`.

## Previous runtime-test.5

The free tail is 2.5 times the runtime-test.4 length (about 0.80 m) and 1.4 times its girth. The body keeps its previous size and rests farther behind the hero. A tapered 6.5 cm tip extends through the hand.

The flexible surface is now round geometry with 41 sections. Five main skin bones keep fixed segment lengths, and 36 intermediate controls distribute bend/twist while rigidly preserving each section. Physics points cannot directly stretch the skin chain. The existing dragon idle/moving motion and material effects remain.

The 281-step offline turn/melee sequence retains at least 98.5% of section area and main bone lengths within 0.0003%. This is not a zero-clipping claim: the approximate physics controls still show transient compliance, inside/outside surface edges can compress/stretch during strong bends, and full collision and constraint timing need live testing.

First test idle, walking/running, quick/heavy melee, rapid opposite turns, slopes/stairs, jumps and death/respawn. Watch the body/floor contact, the grip, kinks, tail self-intersections and recovery after impacts. See `../research/dragon-tail-stability-v5.md`.

## Previous runtime-test.4

- Body enlarged 1.6 times and centered on the original pillow; tail 1.75 times wider, with 20% more arc length and a longer tip beyond the grip.
- Restrained native dragon idle/run motion, blended by hero movement speed. Root travel and tail morph movement are removed so the prop continues to be dragged.
- Original fire detail texture with scrolling emission, alpha cutout and two-sided rendering. Dota-derived rim/emission masks remain; this approximates its appearance in Deadlock lighting.
- Twenty body surface collision guards, four extra tail contact points and tail/body separation constraints resist folding and intersections. These are coarse proxies and do not guarantee zero clipping.

Test idle-to-run transitions, stopping, all seven ranged variants, quick/heavy melee, abrupt 180-degree turns, stairs/slopes, jumps, terrain impacts and death/respawn. Check that the body stays near the ground, the grip remains closed around the tail, the tail tip remains visible, limbs/wing motion stays subtle, glow is readable in bright/dark areas, and the larger body does not jitter or snag. Compare with runtime-test.3 if necessary. Live behavior remains unverified.

Known stress limitation: the approximate offline solver still shows tail compliance during sharp turns (up to 8.9% segment error at 600 projection iterations). This is not the game solver, but it means the anti-clipping/tail-stretch work remains provisional. See `../research/dragon-size-life-collision.md` before treating this as final physics.

## Previous runtime-test.3

The dragon no longer uses Rem's pillow skin weights. Five anatomical tail bones attach directly to hand_L, with two extra body-support controls. Its original body shape and existing uniform size are retained; no tail resizing was needed. Tail blending comes from the original dragon. Its 3,334 body vertices move together rigidly.

The new drag simulation adapts Tidehunter's left-hand fish system: paired rails, source damping, ground contacts, fixed segment lengths, bend/twist guards and 15 fixed-distance body constraints. The total model skeleton is now 342 bones; all 283 original Rem bones retain their rest transforms and parents. Sleeve/cape cloth and the original 128 AG2 sample bones are unchanged.

The old skinning stretched some edges to 12.39 times rest length in stock melee. The new skinning stays within about 0.06% across the same 99 melee frames. This is deformation validation with runtime physics inactive. The independent turn preview approximates the compiled constraints; it is not an in-game test.

Before public release, test sustained quick/heavy melee, interrupted swings, rapid 180-degree turns, turns on slopes/stairs, both jumps, teleport/death/respawn and recovery after the dragon hits terrain. Look for ground penetration, chain jitter, hand separation or excessive tail compliance. Live engine physics is still unverified. See ../research/dragon-drag-rework.md.

## Features introduced in runtime-test.2

- Tornado spinning hop on the second (air) jump only. Ground, wall and dash jumps remain stock. The game controls jump trajectory.
- Six UI textures from your Icons art: normal/critical/gloat cards, kill-feed icon, minimap and vertical portrait. Critical/gloat use the same supplied key art.
- Original Dota rim, metalness and emissive masks, plus roughness approximated from its specular exponent. Deadlock NPR lighting and status effects stay enabled.
- Sleeve/cape cloth with 52 additional garment bones, 39 moving simulation nodes and seven body collision capsules. The original 283 model bones and 128 AG2 bones retain their transforms and hierarchy.

## Included

- Persona body, clothing and hair, the tail-held forged dragon, and Quas/Wex/Exort meshes on the existing Rem rig.
- Own gameplay/UI animation graphs, six run options and seven ranged gesture options. Original Rem melee and traversal graphs remain.
- Clawed idle, casting/knockdown bindings, animated orb overlay and right-hand follow.
- Closed-mouth mesh basis, facial states for idle, ranged, casting, damage and knockdown, and 50 facial float channels.
- All 28 original ragdoll joints restored with the original limits and friction.

## Test in this order

1. Idle, minimap, kill feed, low-health card and hero selection: body orientation, closed smile, materials/eyes, claw posture, neck, camera and all three orbs. Check that orb centers sit near palm height with a visible hand gap.
2. Run forward/back/strafe/diagonally, start and stop repeatedly, then crouch and jump. Jump again in the air: only the second jump should play the spin. Check interrupted landings and firing in air. Look for feet sliding, sudden pose changes, neck extension and orb clipping.
3. Single shots and repeated fire: verify each shot restarts its gesture, firing remains responsive, and different attack variants can appear. Check muzzle position and projectile direction. Selection uses the existing game random-seed parameter; actual variation coverage needs observation.
4. Light/heavy melee: verify Rem's motions and dragon attachment, particularly dragging on slopes and stairs.
5. Every ability, including interrupted casts. Check casting poses and facial changes.
6. Take light damage and knockdown, then die and respawn. Check facial reaction, ragdoll, attachments and recovery to idle.
7. Revisit hero selection and another sandbox spawn to check cleanup and UI graph behavior.

Record the action, whether stationary/moving/crouched, and what fails. A short clip showing the transition is useful.

## Known limits requiring game verification

- Facial float channels compile and contain dynamic blink/expression data, but their application to mesh morphs by the live client is unverified. If expressions remain static, a different runtime morph binding or bone-driver bridge may be needed.
- The neck cap is authored into the custom poses. Untouched stock melee/traversal clips may extend it; a global runtime cap is not implemented.
- The authored hand-clearance sweep has a 1.5 cm separating gap. Stock runtime poses and graph blends still need the clipping checks above.
- Stock projectile particles remain. The dragon now has compiled world-contact physics; slope/stair behavior is still unverified in-game.
- New sleeve/cape cloth is compiled. Test sharp turns, both jumps, melee and death/respawn for instability and clipping. Motion limits and capsules reduce intersections, but do not guarantee every triangle stays outside the body. Full garment self-collision is not configured.

## Completed build checks

CSDK 13 compiled the model, skeleton, clips and graphs. The audit verified the original 128 AG2 bone order/parents, 49 low-LOD bones, 50 channels in all 22 clips, 18 orb overlay bones, enabled hand follow in gameplay/UI, 75 clip bindings, and 28 restored physics joints. Dependency closure contains 122 compiled resources and 78 verified stock references, with none missing. The compiled orb meshes match the authored idle bounds within 0.000003 m after the exporter offset fix. Source 2 Viewer passed VPK hashes and file CRC checks. The compiled cloth contains 73 nodes (22 static, 51 dynamic: 39 garments and 12 dragon), seven capsules and motion limits on all moving nodes. These checks do not establish in-game correctness. Dota diffuse/fresnel ramps, cubemap and scene lighting do not directly match Deadlock shading; this is a material translation, not an exact lighting clone. See ../research/runtime-character-upgrade.md.

This is a private test candidate. Public release remains gated on the sandbox checks and visual fixes.
