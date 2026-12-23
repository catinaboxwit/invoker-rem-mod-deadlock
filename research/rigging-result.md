# Persona fitted to Rem

The first rigged version is in `assets/rigged/invoker_on_rem.blend`, with a portable `assets/rigged/invoker_on_rem.glb`. Both include the persona body, hair, cape, shoulder clothing and sleeves: five meshes totaling 10,781 vertices. Textures are packed into the Blender file and embedded in the GLB. The assembled original persona is saved separately as `assets/invoker_persona.blend`.

The fit uses anatomical joint positions to shorten and align the persona's limbs and torso to Rem's rest pose. It transforms the persona mesh and its morph targets using its existing skin weights, then merges those weights onto Rem's bones. Rem's armature is retained, including attachment, weapon, helper and cloth bones.

Validation in `reports/invoker_on_rem.json` confirms:

- Rem's 283 bone names, hierarchy and rest matrices were preserved. Rest bone positions match the original Rem Blender inventory exactly.
- All 96 weighted source groups received explicit mapping rules. Every vertex is weighted, the weights sum to one, and each vertex has at most four influences.
- Cape, hair, shoulder and sleeve bind positions matched the source body rig within 0.0001 Blender units before assembly.
- Four exported Rem clips were sampled: aim idle, jump, dash and hero selection. Vertex coordinates stayed finite. The dash includes several meters of root movement.
- Rest, aim and jump renders were reviewed. The GLB contains five meshes, all 283 original bone names and embedded textures. Export checks are in `reports/rig_export_validation.json`.

Review images:

```text
assets/rigged/previews/rest_front.png
assets/rigged/previews/rest_threequarter.png
assets/rigged/previews/rem_aim_pose.png
assets/rigged/previews/rem_jump_pose.png
```

The saved scene is in the rest pose. Rem's original alternate meshes are hidden in a reference collection. The four preview actions are available in Blender's Action Editor with names beginning `models/heroes_wip/familiar/clips/`; these actions have fake-user storage so they remain available without an active animation.

## Mapping decisions and remaining work

Invoker's deltoid and thigh helper weights merge into the upper arm and upper leg respectively. Hair follows the head. Sleeve cloth follows the forearms; the cape, collar, tie and rear bow follow torso bones. These bindings preserve the outline in the checked poses but do not provide independent cloth simulation. Cape tails remain flared in the source bind shape and may need reshaping for locomotion and tighter silhouettes.

Rem has four fingers per hand. The persona keeps its five-finger mesh, with the pinky following the ring-finger chain. Its separation is preserved in the fitted rest shape. Fine hand poses and weapon contact may need weight or mesh edits.

The book and spell orbs remain separate source assets and are omitted from the character body. Facial morph geometry remains present, but it is not connected to Deadlock's facial controls.

The animation reference was exported with `--gltf_compose_additive`. The VNM clips under `models/heroes_wip/familiar/clips/` display correctly for the reviewed poses. Older embedded sequences named simply `aim_idle` and `ui_hero_select` were excluded from the Blender previews because their transforms do not match the newer skeleton's rest basis in this export.

This is a Blender rigging milestone. ModelDoc import, material reconstruction, game-data and attachment checks, addon compilation, and in-game animation checks remain.

## Rebuild

From the project folder, run:

```powershell
.\scripts\build.ps1
```

The script uses the existing local source exports and the composed Rem animation reference. It runs Blender with an isolated profile, writes a log to `reports/rig_build.log`, rebuilds the assembled persona, fits the five meshes to Rem, samples the reference animations, renders review images, and saves the Blender and GLB results.
