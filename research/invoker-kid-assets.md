# Young Invoker persona asset paths

Checked against the local Dota package at `E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk` on 2026-11-03. These are entries inside the VPK, not loose files beside it.

## Primary character model

```text
models/heroes/invoker_kid/invoker_kid.vmdl_c
```

This is the persona model referenced in Dota's hero persona metadata. Open this compiled model in Source 2 Viewer and export its mesh, armature, and dependencies. The historical Dota data change that introduced the persona records the source path as `models/heroes/invoker_kid/invoker_kid.vmdl`.

## Separate persona parts

The package has these separate model entries beside the main model:

```text
models/heroes/invoker_kid/invoker_kid_book.vmdl_c
models/heroes/invoker_kid/invoker_kid_cape.vmdl_c
models/heroes/invoker_kid/invoker_kid_exort.vmdl_c
models/heroes/invoker_kid/invoker_kid_hair.vmdl_c
models/heroes/invoker_kid/invoker_kid_orbs_loadout.vmdl_c
models/heroes/invoker_kid/invoker_kid_quas.vmdl_c
models/heroes/invoker_kid/invoker_kid_shoulder.vmdl_c
models/heroes/invoker_kid/invoker_kid_sleeves.vmdl_c
models/heroes/invoker_kid/invoker_kid_wex.vmdl_c
```

They may be loadout slots or visual attachments, so inspect the exported main model first and only add parts needed for the intended look. `invoker_kid_trainer_dragon.vmdl_c` is the companion creature, not part of the player body.

## Materials and textures

Base persona materials:

```text
materials/models/heroes/invoker_kid/
```

The package includes base `.vmat_c` resources in this folder, with their compiled texture resources (`.vtex_c`) nearby. Source 2 Viewer can export the model and dependencies; these references help identify the relevant texture set if manual export is needed.

Cosmetic items are in separate trees:

```text
models/items/invoker_kid/
materials/models/items/invoker_kid/
```

Those include sets such as Continuum Echoes, Dark Artistry Kid, and The Little Thief of Kazim. They are optional clothing variants, not the base Acolyte of the Lost Arts persona.

## Entries to ignore for this body conversion

`models/heroes/invoker_kid/debut/` contains persona debut scene props. `models/mvp/mvp_camera_offset_invoker_kid.vmdl_c`, `game/dota/maps/backgrounds/hero_showcase_invoker_kid.vpk`, and `game/dota/maps/scenes/mvp/mvp_invoker_kid.vpk` are scene, camera, or showcase assets rather than the character's primary model.

## References

- [Source 2 Viewer Dota 2 extraction guide](https://s2v.app/ValveResourceFormat/games/dota-2): game assets live in `game/dota/pak01_dir.vpk`; hero models are organized under `models/heroes/<hero>/`.
- [Dota persona data change](https://steamdb.info/patchnotes/4020717/): records the young Invoker model path as `models/heroes/invoker_kid/invoker_kid.vmdl`.
