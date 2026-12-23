# Test.31 checkpoint — projectile origin and firing/hit audio

Base is Test.30. User requests 30% louder Invoker firing audio, no bright firing orb at the hand, removal of remaining gun sounds, projectiles starting at the three-ball center, and Invoker projectile-hit audio against heroes.

## Final implementation

All seven existing firing WAV slots are multiplied by 1.3 and recompiled. Independent decoding of every compiled sound measures amplitude ratios about 1.299997 with correlation above 0.9999 and no clipping. Existing three pitch variants remain. The firing event retains its volume but changes parent from `Base.Weapon.Pistol` to the already-used `Base.Ability.Detached.Close`; explicit pistol tails and last-shot layers are empty. The seventh last-shot resource is also boosted for safety, although the ability sound parent uses the main six random slots.

`Familiar.Wpn.Impact` previously inherited `Base.Bullet.Impact`. It now uses the actual Dota `Hero_Invoker.ProjectileImpact` sample, resolved from the installed Invoker sound bank to `sounds/weapons/hero/witch_doctor/projectile_impact.vsnd`. Dota's event gain of 0.5 is baked into the WAV. Rem-specific normal/heavy hero-hit events use that same sample. Their event volume is -6 dB to leave headroom when general/local hit callbacks coincide. This is the genuine shared Invoker recording; the installed Persona has no separate attack SFX override.

`muzzle_fx` now matches `iv_orb_cluster22` exactly (parent, offset, rotation and influence settings), verified in both compiled mesh attachment tables. The firing muzzle particle root has no children, emitters, initializers, operators, renderers or particle budget. All four old launch flash children remain unreferenced inherited assets, so none can contribute a light to this firing root. The traveling Quas glow has a first particle and a zero-time burst, preserving the native tracker and existing colored renderers while reducing continuous-emission startup delay. Persistent hand-orb effects remain unchanged. Live game timing is still unverified.

The weapon references separate generic local hit feedback and bullet whiz events. To avoid changing these for every hero, `scripts/abilities.vdata_c` is patched only at three fields under `ability_familiar_primary_weapon_bubblegun/m_mapWeaponInfos/primary`:

| Field | New event |
| --- | --- |
| `m_strLocalPlayerBulletImpactSound` | `Familiar.Wpn.HeroImpact` |
| `m_strLocalPlayerBulletImpactHeavySound` | `Familiar.Wpn.HeroImpact.Heavy` |
| `m_strBulletWhizSound` | `Familiar.Wpn.Whiz` (silent sample) |

`scripts/patch_kv3_v5_fields.py` walks native KV3 v5 lanes using the checked-in ValveResourceFormat reader's layout. It appends three strings and changes only the selected string IDs. Types, flags, numeric lanes and all other nodes remain intact; the output DATA is stored uncompressed. All non-DATA resource blocks remain byte-identical. A separate Source 2 Viewer decode compares the complete before/after DATA text and annotations, allowing exactly these three event names. No weapon damage, speed, cooldown, spread, animation, graph or other hero values change. The source snapshot is in `assets/v31_reference/scripts/abilities.vdata_c`; rebase this snapshot if the game updates that bank before a future build.

## Build and validation

Isolated addon: `C:/dev/tools/Reduced_CSDK_13/{content,game}/citadel_addons/invoker_rem_book31`. Config: `config/runtime_v31_plan.json` and `config/v31_projectile_audio.json`. Sources/reference audio: `assets/v31_reference`. Staging: `staging/v31_compiled`.

1. `python scripts/prepare_projectile_audio_v31.py`
2. `python scripts/compile_projectile_audio_v31.py`
3. `python scripts/stage_projectile_audio_v31.py`
4. `python scripts/audit_projectile_audio_v31.py`
5. `python scripts/package_projectile_audio_v31.py`

The content audit also writes `reports/v31_pose_review.json`, recording the verified preservation of Test.30's pose; no new pose is authored.

Reports: `reports/v31_content_audit.json`, `v31_package_audit.json`, `v31_vpk_verify.log`; compile logs `v31_compile_*.log`. The audit checks hero/mesh/skin/physics preservation except the launch attachment, disabled flash, immediate travel seed, audio gain/decode, scoped native ability sound changes, native metadata preservation and the complete changed-resource allowlist. All Test.30 head and other animation clips are byte-identical.

2,169 resources: 14 changed/added, 2,155 identical to Test.30. Native tracker, book, head clips, cloth, orbs, helper and voice resources are preserved. No new full pose render is necessary because skin and animations are unchanged; launch attachment matching is checked from compiled MDAT. Final native particle timing, sound mixing and hero-hit callback behavior require a user in-game test. No game installation, execution or publication performed automatically.

Output: `dist/young_invoker_rem_0.1.0-runtime-test.31-orb-shot-audio.zip`. Test.30 is rollback.
