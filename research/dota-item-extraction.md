# Extracting Dota assets with Source 2 Viewer

1. Open Source 2 Viewer and choose File > Open. Open `E:/SteamLibrary/steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk`.
2. Search the package for the name. A 3D model is `.vmdl_c`; inventory icons are usually under `panorama/images/items/` as `.vtex_c`; effects are `.vpcf_c`. `models/items/` contains cosmetic models, so an inventory item need not have a standalone model there.
3. For a model, right-click > **Decompile & export**, choose **glTF** or **glTF Binary (.glb)**, and export into an empty directory. Open from the game VPK so the viewer can resolve the materials/textures. Keep the exported glTF, buffers and texture files together. GLB is convenient as a single model file.
4. In Blender use **File > Import > glTF 2.0**. For a component of a larger mesh, enter Edit Mode, deselect everything, select its material slot and use Select, then separate the selection. Preview its geometry before removing the donor body/rig. Export from Blender if you need FBX or OBJ.

Official references: [Model export and Blender import](https://s2v.app/ValveResourceFormat/guides/exporting-models), [Source 2 Viewer basics](https://s2v.app/ValveResourceFormat/guides/getting-started). VRF's interchange export is glTF/GLB; do not treat an icon texture as an existing mesh.

## Octarine Core found in this installation

There is no standalone `octarine_core.vmdl_c` entry. The inventory icon is `panorama/images/items/octarine_core_png.vtex_c`; item effects are `particles/items3_fx/octarine_core_lifesteal.vpcf_c` and `octarine_core_plasma.vpcf_c`. Neither effect references a model.

The usable mesh is the shell in **`models/items/courier/hermit_crab/hermit_crab_octarine.vmdl_c`**. Its two materials separate the purple crab from **`hermit_crab_octarine`**, the gold cage/purple Core. Keep that material's faces to obtain the actual 3D Core. It has 3,120 source vertices and 4,464 triangles. Walking/flying courier variants exist; this extraction uses the walking model.

Already extracted: [Dota component GLB](../assets/extracted_items/octarine_core/octarine_core_dota.glb), [Deadlock-fitted GLB](../assets/extracted_items/octarine_core/octarine_core_deadlock.glb), [source preview](../assets/rigged/previews/v35_octarine_core_front.png). Original VPK resources, decompiled DMX, full courier glTF and textures are in `assets/v35_reference/`.

## Repeatable command

Run from `C:/dev/invoker-rem-mod`:

```powershell
& ./tools/cli/Source2Viewer-CLI.exe `
  -i 'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk' `
  --vpk_filepath 'models/items/courier/hermit_crab/hermit_crab_octarine.vmdl_c' `
  --game 'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\gameinfo.gi' `
  -d --gltf_export_format gltf --gltf_export_materials --gltf_textures_adapt `
  -o 'assets/v35_reference/hermit_crab_octarine.gltf'
```

This exports the full donor; the saved standalone GLBs contain the separated Core. No Steam game files are modified by this extraction.
