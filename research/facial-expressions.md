# Persona facial expressions

The editable facial prototype is `assets/rigged/invoker_rem_faces.blend`. Its default action is `Invoker_Idle_Claw_Orbs`, with a closed-mouth idle smile, irregular source blinks, gaze shifts and subtle brow/lip changes. The original Rem bind skeleton remains unchanged.

## Review files

- `assets/rigged/previews/persona_expression_collection.png`: ten curated expressions.
- `assets/rigged/previews/persona_closed_smile.png`: default closeup.
- `assets/rigged/invoker_idle_faces.glb`: 23.2 second combined body, orb, dragon and facial loop.
- `assets/rigged/invoker_facial_action_demo.glb`: 17 second action demonstration. Ranged cue starts at 3 seconds, casting at 7 seconds, light damage at 11 seconds, and heavy damage at 13 seconds.

The white eyes in these renders are an outstanding game-eye-shader conversion issue.

## Recovered data and controls

Thirteen original persona expression scenes were extracted from Dota: ability, blank, cast, death, deny, failure, idle, kill, lasthit, level, move, spawn and win. The model contains 40 facial controllers, with 50 usable morph shapes. Its original flex-rule operations were reconstructed; Blender shape keys now have meaningful names and drivers using those operations. Per-track source ranges are converted into controller ranges before evaluation.

Original expression references and the ten curated presets are retained as `FaceSource_*` and `FacePose_*` action assets. The presets are Idle Smile, Idle Curious, Ranged Focus, Cast Focus, Cast Release, Damage Wince, Damage Heavy, Smirk, Victory and Blink. Damage expressions are authored from the source failure pose. Source ease curves use a bounded smoothstep approximation rather than the exact Source choreography spline.

Blender custom properties beginning `FaceCTL_` on `Rem_Rig` expose original physical controller ranges. The JSON catalog at `assets/invoker_persona/expressions/facial_expression_library.json` uses normalized controller values and contains evaluated morph weights. Definitions and rules are preserved in adjacent `morph_metadata.json`.

## Action synchronization

Facial controller tracks accompany 26 body actions: idle, six run variants, seven ranged variants, retained Rem movement/melee references, two Rem casts and one knockdown. Body melee tracks remain Rem's original motion. Facial reactions can also be previewed as separate overlays with these priorities:

| Event | Priority | Duration | Behavior |
| --- | ---: | ---: | --- |
| Ranged | 50 | 1.5 seconds | Focus, then recovery |
| Cast | 70 | 2 seconds | Focus, release, recovery |
| Damage | 100 | 1 second | Fast wince and recovery |
| Heavy damage | 110 | 1.5 seconds | Strong pain reaction and recovery |

The preview helper places facial-only NLA tracks above the current body animation, fades them in/out, and prevents lower-priority reactions from interrupting active damage. Open Blender's Python console and run:

```python
bpy.data.texts['Facial preview helper'].as_module().trigger('damage')
```

Other event keys are `ranged`, `cast`, `damage_heavy`. This helper is for Blender previews. `config/facial_events.json` records the intended event mapping; live Deadlock health, attack and ability events still need integration.

## Build and verification

Run `scripts/build.ps1 -IncludeFaces` for all stages, using the existing exported source assets. To rebuild just the facial stage, open `invoker_rem_orbs.blend` in isolated, factory-startup Blender and run `scripts/add_facial_expressions.py`. See `RESUME.md` for the isolated environment variables and command pattern.

The facial exporter bakes the actual controller curves to portable morph tracks, temporarily removes live morph drivers during export, then restores them. This preserves idle blinks and avoids duplicate glTF weights channels. The combined exports each carry 50 morph targets. Idle changes 13 morphs over time; the action demo changes 24.

`scripts/validate_faces.py` checks the saved skeleton, live morph drivers, closed idle, blink motion, neck cap, facial event priority/recovery, body preservation under a facial overlay, and portable export structure. Results are written to `reports/facial_validation.json` only after all checks pass. The showcase applies the neck cap after blending endpoint poses, because blending itself can increase vertical head-to-neck separation.

Game integration remains: compile Source 2 morphs/controllers, wire the animation and facial events, convert game materials including eyes, package the addon and test in Deadlock. These files are an editable prototype and portable previews, not an installed game addon.
