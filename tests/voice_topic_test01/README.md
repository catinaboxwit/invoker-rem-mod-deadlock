> If the game still uses Rem: the installed-addon audit found only model test.18 enabled, without the separate voice test. A [combined model + core voices test.19 ZIP](../../dist/young_invoker_rem_0.1.0-runtime-test.19-book-dragon-voices.zip) is now available. Use that single package instead of enabling model test.18 and the separate voice test. [Live-test guide](../../dist/BOOK_DRAGON_VOICES_TEST19.md).

# Persona → Rem voice topic test 1

Open **index.html** in your browser to hear Rem and the proposed Young Invoker replacement side by side. Search either dialogue, filter by topic and switch between core and optional adaptations. The audio files are local; the review page needs no server or network connection. Keep the `audio` folder beside it.

This folder has **134 core replacements** and **121 optional adaptations**, drawn from 95 distinct Persona recordings. The core includes 17 short conversation replies. Full inventories cover 1,938 Rem audio files (1,664 with supplied English dialogue) and 1,330 Persona files (1,326 with supplied English dialogue).

## Files

- `index.html`: searchable listening comparison with both dialogue texts and match reasons.
- `mapping.csv` / `mapping.json`: all 255 target → source matches, topics, original/replacement durations, events and response groups. CSV opens in Excel.
- `replacements/sounds/vo/familiar/`: the 134 compiled core replacements at Rem's actual resource paths.
- `optional_adaptations/sounds/vo/familiar/`: 121 broader ability/selection adaptations for review. **These are excluded from the core VPK.**
- `audio/rem/` and `audio/persona/`: playable original recordings, exported without changing speed, pitch or wording.
- `inventory/rem_dialogue.csv` / `persona_dialogue.csv`: complete installed voice inventories and dialogue.
- `inventory/unmatched.csv`: 1,683 lines left unchanged, including specific map/hero/item callouts, sleep/healing meanings without an equivalent, and longer conversations. Some proposed candidates were also skipped because they exceeded the original duration.
- `reference_compiled/`: original game audio resources used for comparison; not an installation payload.
- `audit.json`: byte, duration, decode and VPK verification results.

## Core examples

| Rem topic / line | Persona replacement |
| --- | --- |
| Low health: “I'm not feeling so good..” | “I don't feel so good.” |
| Helper summon: “Wanna meet some friends?” | “I make friends wherever I go!” |
| Helper summon: “I got little buddies.” | “Burning battle buddy!” |
| Sleepy selection: “Being awake is hard.” | “Aw, just five more minutes...” |
| On my way: “On my way.” | “I'm on my way!” |
| Cooldown: “Pillow's on cooldown.” | “Not ready...” |
| Conversation: “I'm Rem!” | “Carl!” |

Matches follow the topic or conversational intent, rather than assuming identical wording. Cooldown responses lose the spoken ability/item name but retain the not-ready status. Generic kills use generic taunts rather than Dota character names. The supplied dialogue for some emotes/alternate takes is absent; these are explicitly marked and use the response category/filename as evidence.

Optional adaptations are weaker matches: generic magic in place of enemy-sleep commands, learning/mastery in place of specific ability upgrades, and Invoker introductions in place of Rem's home/sleep chatter. They are separated so those substitutions can be judged before using them in game.

## In-game audio test

Import **young_invoker_rem_voice-topic-test.1.zip** into Deadlock Mod Manager and enable it as a sound-only test, then fully restart Deadlock. It can accompany the existing Invoker model package: their resource paths do not overlap. Disable another Rem voice replacement if one is enabled.

The ZIP contains only one VPK with the 134 core sound overrides. It does not contain the optional adaptations, original listening samples or inventories. Do not install the entire review folder.

Suggested checks: select Rem several times, use Lil Helper, take damage, get kills and a streak, trigger cooldown/thanks/yes/no/on-my-way pings, and listen for the short conversation replies during a match intro. In the developer console, an individual override can be auditioned with, for example:

```text
play sounds/vo/familiar/familiar_low_health_warning.vsnd
play sounds/vo/familiar/familiar_use_power3_01.vsnd
play sounds/vo/familiar/ping/familiar_ping_on_way.vsnd
```

Response rules, soundevents and conversation scene timing are retained. Every replacement is no longer than its original slot. Fixed conversations retain their original pauses and other speakers may still call the character Rem. **In-game subtitles still contain Rem's original wording**; the replacement dialogue is available in the review page/CSV. This is a partial test, so unmapped situations still use Rem's voice.

## Validation and sources

All 350 preview MP3s passed full FFmpeg decoding. The 134 packaged sounds are standalone Source 2 version-4 resources, byte-identical to their installed Dota originals, with the original audio and phoneme data retained. They are placed under Rem's sound paths. VPK packed-byte/hash/CRC checks and single-VPK ZIP checks passed. **Deadlock playback, volume, subtitle behavior and conversational timing still need an in-game test.** No game files were changed, and nothing was installed or published.

Dialogue came from the installed games, rather than inferred transcripts:

- Rem: `F:/SteamLibrary/steamapps/common/Deadlock/game/citadel/resource/localization/citadel_generated_vo/citadel_generated_vo_english.txt`, joined to `soundevents/vo/generated_vo_hero_familiar.vsndevts_c` and the familiar response rules in `citadel/pak01_dir.vpk`.
- Young Invoker: `resource/subtitles/subtitles_invoker_english.txt` and `sounds/vo/invoker/kidvo_la_*` / `kidvoker_*` from `E:/SteamLibrary/steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk`. Adult `invo_*` audio is excluded.

Rebuild from the project root: `python scripts/survey_persona_rem_voices.py`, `python scripts/prepare_voice_topic_matches.py`, then `python scripts/build_voice_topic_test01.py`. Edit the curated pools or individual pairs in `scripts/prepare_voice_topic_matches.py` when changing matches; its generated rule record is `config/voice_topic_test01_rules.json`.
