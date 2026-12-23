# Young Invoker export log

Exported on 2026-11-03 from the installed Dota archive at `E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk` using the official Source 2 Viewer CLI 20.1. The CLI is kept locally under `tools/` and excluded from Git.

The exports are under `assets/invoker_persona/`. Each `.gltf` has a `.bin` and texture images alongside it. All referenced buffers and images were found after export. Animation clips were deliberately omitted because this project will use Rem's rig and animations.

| Model | Export path | Vertices | Joints | Materials | Role |
| --- | --- | ---: | ---: | ---: | --- |
| Main persona | `full/invoker_kid.gltf` | 5,254 | 100 | 2 | Body and head |
| Cape | `parts/invoker_kid_cape/invoker_kid_cape.gltf` | 804 | 35 | 1 | Visible clothing |
| Hair | `parts/invoker_kid_hair/invoker_kid_hair.gltf` | 1,666 | 3 | 1 | Visible hair |
| Shoulder | `parts/invoker_kid_shoulder/invoker_kid_shoulder.gltf` | 2,056 | 26 | 1 | Visible clothing |
| Sleeves | `parts/invoker_kid_sleeves/invoker_kid_sleeves.gltf` | 1,001 | 24 | 1 | Visible clothing |
| Book | `parts/invoker_kid_book/invoker_kid_book.gltf` | 1,792 | 11 | 1 | Optional animated prop |

The main model references only the `invoker_kid_body` and `invoker_kid_head` materials. Cape, hair, shoulder, and sleeves therefore require separate model exports to reproduce the standard persona appearance. All their joint names exist in the main model's 100 bone skeleton. The book uses a different 11 joint rig; keep it separate until deciding how it should attach to Rem.

The Quas, Wex, Exort, and loadout orb models were identified in the VPK but were not exported for the body conversion. They can be added if the final Deadlock look calls for floating spell effects.

One Source 2 Viewer warning was emitted while exporting the book: its `global_lit_simple` shader could not resolve a normal map parameter. The book geometry and images exported, but its normal shading should be inspected in Blender.

To reproduce the main export with the installed CLI:

```powershell
& 'tools/cli/Source2Viewer-CLI.exe' -i 'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk' -f 'models/heroes/invoker_kid/invoker_kid.vmdl_c' -d -o 'assets/invoker_persona/full/invoker_kid.gltf' --gltf_export_format gltf --gltf_export_materials --gltf_textures_adapt --gltf_export_animations --gltf_animation_list '__none__'
```

The CLI 20.1 requires `-d` for glTF output and explicit `--gltf_export_materials`; enabling animation export with a deliberately unmatched filter preserves the armature while leaving animation clips out.

Source 2 Viewer documents [model export](https://s2v.app/ValveResourceFormat/guides/exporting-models.html) and [CLI options](https://s2v.app/ValveResourceFormat/guides/command-line.html).
