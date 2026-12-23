# Test.29 checkpoint

User confirms Test.28 projectile coloring works. New candidate: `dist/young_invoker_rem_0.1.0-runtime-test.29-hand-gaze-audio.zip`. No game files changed and no publication performed.

## Changes and evidence

`muzzle_fx` was parented to the old Rem `weapon` bone. It now follows `hand_R` at the palm center inferred from the independently fitted finger roots. `CitadelMuzzleSettings_t` explicitly uses this attachment for primary fire. Both compiled MDAT attachment tables were checked. The old weapon bone loses only its now-unused attachment flag; other hero DATA, skin, geometry, physics and constraints are semantically identical. The hero also registers the already-existing hand orbit particle as a resource dependency; its particle definition is unchanged.

Four Quas muzzle children have 0.25 radius and spatial-motion scaling. This includes float radius initializers and creation-noise radius output, rather than double-scaling renderer radius. Flash/bloom remain at CP0 with zero initial velocity/radius spread, no positional vector noise and full-lifetime attachment following. Renderer color, textures, self illumination and additive modes are unchanged. Colored travel/impact resources are byte-identical to Test.28.

`measure_eye_frame_v29.py` samples the visible eye UV patch from the real compiled head mesh and recovers the opposite eye from the mirrored mesh surface. This gives a paired eye origin and face frame instead of using the head bone +Y as an estimated gaze. `author_eye_gaze_v29.py` aims that frame at the area-weighted open book surface center, with the original 0.8–1.2 second head blend. The book's Test.28 lift and all book control outputs are preserved. Compiled review checks all 39 reading frames: eye aim error below 0.2 degrees and at least 5 degrees upward head correction from Test.28. Opening/hold/carry skin checks also pass. Preview rendering bakes reconstructed constraint poses into temporary imported actions to prevent render reevaluation from resetting them.

Dota's `soundevents/game_sounds_heroes/game_sounds_invoker.vsndevts_c` maps `Hero_Invoker.Attack` to `sounds/weapons/hero/witch_doctor/attack.vsnd`. The Persona selector in the installed `items_game.txt` has no attack sound override; no separate Kid attack event was found. Therefore these are three pitch variants of one genuine shared Invoker attack recording, not three original Persona recordings. All six Rem primary firing slots plus the last shot are overridden with compiled mono 44.1 kHz sounds. Pitch 0.96/1/1.04; source gain 0.55, retaining native event volume 2 and native random slot selection. The stock Rem event inherits pistol tails from `Base.Weapon.Pistol`: only this event's exterior/interior tail offsets become -120 dB. The compiler recalculates its duration to the longest new shot. Other 51 events are unchanged. All seven compiled replacements decode, have expected duration/nonzero bounded waveform, and produce exactly three unique PCM streams. No spoken lines are added per bullet.

## Build and resume

Isolated addon: `C:/dev/tools/Reduced_CSDK_13/{content,game}/citadel_addons/invoker_rem_book29`.

Run, in order, from the project root:

1. `python scripts/prepare_hand_gaze_audio_v29.py`
2. Blender background: `scripts/measure_eye_frame_v29.py`, then `scripts/author_eye_gaze_v29.py`.
3. `python scripts/prepare_attack_audio_v29.py`
4. `python scripts/compile_reading_fx_v29.py`
5. `python scripts/stage_reading_fx_v29.py`
6. `python scripts/inspect_reading_model_v29.py`
7. `python scripts/export_book_review_v29.py`
8. Blender background: `scripts/review_eye_gaze_v29.py`.
9. `python scripts/audit_hand_gaze_audio_v29.py`
10. `python scripts/build_hand_gaze_audio_v29.py`

Source references and decoded audio are in `assets/v29_reference`; plan and measurement configs are `config/*v29*`. Reports: `reports/v29_{content_audit,pose_review,package_audit}.json`, `v29_vpk_verify.log`. Previews: `assets/rigged/previews/v29_skeletal_book_{open,side}.png`.

2,166 resources, 15 changed/added, 2,151 identical to Test.28. No missing dependencies; every packed entry and ZIP payload checked against staging; VPK CRC/hash verification passes. VPK SHA-256 `9869c6d01afb9a64f332289362ca88ee7e8bccc59730ec487c1a680b0926fd95`.

Runtime flash attachment/light behavior, rapid-fire sound balance and full game graph blending remain for the next user test. Offline review does not execute the full Deadlock graph/physics. Test.28 is rollback.
