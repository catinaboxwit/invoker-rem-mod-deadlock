# Rem source export

On 2026-11-03, Source 2 Viewer CLI 20.1 read the installed Deadlock archive at `F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk`. The model and skeleton entries are:

```text
models/heroes_wip/familiar/familiar_wip.vmdl_c
models/heroes_wip/familiar/familiar.vnmskel_c
animgraphs/animgraph2/hero/hero.vnmgraph+familiar.vnmgraph_c
```

The model's own references identify the skeleton and graph. See the community [hero paths table](https://wiki.divineskins.gg/en/docs/deadlock/basics/hero-codenames) for the corresponding Rem codename.

Project copies:

- `assets/rem/gltf/familiar_wip.gltf`: model with its binary buffer and 28 texture images. All referenced glTF buffers and images were present after export. The animation filter omitted animation clips from this Blender interchange copy.
- `assets/rem.blend`: Blender import of the glTF, containing one 283 bone armature and 12 skinned meshes. Several are alternate heads, clothing or UI meshes; inspect mesh visibility before using the scene as a visual reference.
- `assets/rem/modeldoc/familiar_wip.vmdl`: decompiled ModelDoc source with exported DMX meshes and clips nearby. It has not been compiled or tested in ModelDoc.
- `assets/rem/compiled/`: unchanged compiled copies of the model, skeleton and gameplay animation graph at their original relative paths.
- `reports/rem.json`: Blender armature and mesh inventory. `reports/invoker_body.json` and `reports/bone_map_body_draft.json` provide an initial body-only comparison. The draft matches names only, leaves 12 of 59 weighted Invoker body groups unresolved, and must be reviewed against bone hierarchy and rest poses before use. It does not cover Invoker's separate clothing or hair.

The exporter reported that `models/heroes_wip/familiar/clips/ui_hero_reveal.vnmclip_c` could not be loaded. This affects the completeness of the decompiled animation material and needs investigation before relying on the ModelDoc export. It does not prevent opening the exported rest-pose glTF and armature in Blender.
