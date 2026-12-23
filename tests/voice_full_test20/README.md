# Full Persona voice test.20

The user requested no remaining Rem voice, after confirming the small test played only occasional Invoker lines. This folder records the full replacement mapping and listening material.

- Open `index.html` for searchable original/replacement dialogue, topics, reasons and Persona audio.
- `mapping.csv` / `mapping.json` contains all **1,938** main voice-bank replacements.
- `helper_mapping.json` records **35** helper vocal replacements outside the dialogue folder.
- `audio/persona/` contains the **268 distinct Persona recordings** used for main dialogue.
- `audio/helper_replacements/` contains the short helper vocal replacements.
- `audit.json` records coverage, duration/audio and package checks.

Install the combined [test.20 ZIP](../../dist/young_invoker_rem_0.1.0-runtime-test.20-full-persona-voices.zip); follow [the live-test guide](../../dist/FULL_PERSONA_VOICES_TEST20.md). This review folder is not the installation payload.

All original Rem VO paths are overridden. Stronger existing matches are retained; other situations use broader Persona analogies. Some named/map/tactical details and dialogue continuity are lost because no equivalent Persona recording exists. There is no original Rem audio fallback. In-game subtitle text is still original Rem text.

Sources are the same installed Dota Persona and current Deadlock English dialogue/audio inventories used by `voice_topic_test01`. Adult Invoker files are excluded. Source speed and pitch remain unchanged. Main dialogue samples retain original compiled Dota audio/phonemes; helper grunts are shortened at boundaries and compiled with CSDK 13 to fit their much shorter slots.

Rebuild from the project root: `python scripts/prepare_full_persona_voices_v20.py`, `python scripts/build_full_persona_voices_v20.py`, then `python scripts/render_full_voice_review_v20.py`. The combined package is based on the verified model test.18 VPK; later voice files replace the entire bank. All source/output paths are under `C:/dev`; installed games are read-only references.
