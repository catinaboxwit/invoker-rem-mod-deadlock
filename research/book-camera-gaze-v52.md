# Build 52 - smaller book and camera-facing orbs

User asks for a 20 percent smaller pillow-replacement book and lagged gaze for the enlarged reading orbs. User explicitly confirms faces should look toward the CAMERA ITSELF, not the crosshair aiming direction.

## Current source / rebuild

Plan: `config/runtime_v52_plan.json`. Base/payload: `staging/v51_compiled` / `staging/v52_compiled`. Source addon: `C:/dev/tools/Reduced_CSDK_13/content/citadel_addons/invoker_rem_bookgaze52`. Hero source carries forward Build 51. Book DMX: `models/invoker_rem/bookgaze52/book_small.dmx`; loose book: `book_small_loose.dmx`. Orb sources: `particles/invoker_rem/reading36/{quas,wex,exort}_model.vpcf`.

Rebuild order: `author_book_gaze52.py`, `compile_book_gaze52.py`, `stage_book_gaze52.py`, `export_book_gaze52.py`, `audit_book_gaze52.py`. Source2Viewer CLI parse: `-i staging/v52_compiled --recursive --stats --threads 4` -> `reports/v52_full_parse.log`. Blender previews: `review_book52.py`, `review_orb_gaze52.py`, using the established clothes46 profile. `compose_book_gaze52.py` makes the image comparison. Finally `package_book_gaze52.py`.

Export script opens its own log; do not redirect to the same log. Blender exit zero alone does not prove success: inspect logs/reports. Package checks audit payload hashes to reject stale checks after another compile.

## Book implementation / pitfalls

- Carried core, pages and fitted wrap bands are scaled 0.8 in bind-local geometry around the compiled pillow_1 grip pivot. Every translation in the 67-key, 95-slave book RBF is also multiplied by 0.8. Quaternion samples, scale fields, clock, opening delay and all other metadata remain exact.
- Native carrying-handle vertices weighted to pillow_0 retain the grip. The vertex scale is `0.8 + 0.2 * pillow_0_weight`, giving a smooth transition to resized book-side handle ends.
- Do NOT rely on the transform's uniform-scale output field in the pose-space constraint; the reconstructed native algorithm does not apply it. Geometry plus translation scaling is validated against actual compiled skinning.
- This partial book DMX has a different coordinate convention from the main body. Compiled glTF coordinates are `0.0254 * (sourceY, sourceZ, sourceX)`. Convert the COMPILED pillow_1 bind position back with `(gltfZ, gltfX, gltfY)/0.0254` to choose the source pivot. A generic body conversion picks the wrong pivot.
- Closed leaves share coincident vertices and UVs but different page bones. Audit vertex matching adds a stable bone-weight signature before Hungarian matching, then verifies real geometry/weights. Plain UV/spatial matching can silently swap leaves and falsely report deformation.
- The dropped/thrown independent familiar_pillow model is also 0.8 size. Its existing hitboxes and attachments are retained. Loose-book audit compares its compiled geometry with the earlier unchanged v36 loose export.

## Orb implementation

Only the three model-renderer leaf particles change. Orb paths, sizes, effects, original idle clips and existing hand tilt are unchanged. New reserved CPs:

- CP30: actual closest renderer camera position via `PVEC_TYPE_CLOSEST_CAMERA_POSITION`.
- CP31: position follows CP3 (orb center); native `C_OP_SetCPOrientationToPointAtCP` turns it toward CP30 with quaternion interpolation 0.10 each particle step.
- CP33: reconstructs actor-forward from the existing CP18/CP19 root guide pair.
- CP34: resets to the actor frame and slerps toward smoothed CP31 using the existing reading/growth state CP15. This avoids the zero-vector case when the camera is opposite the actor during growth/shrink.
- CP32: forward direction of CP34, fed into the existing particle normal/rotation operators.

All three facial axes were checked from their compiled jaw bones: native model front is -Y, so a +90-degree yaw offset is blended in during enlargement. The old setup assumed +X, explaining the sideways faces. At 60 updates/sec, the 0.10 lag reaches 90 percent of a turn in 22 frames (about 0.37 sec); timing depends on simulation update rate. No gameplay scripts, camera settings or server data are needed.

Relevant primary tool documentation: [point-at orientation](https://s2v.app/SchemaExplorer/deadlock/particles/C_OP_SetCPOrientationToPointAtCP), plus local ValveResourceFormat `SetCPOrientationToPointAtCP.cs`, `SetControlPointOrientation.cs`, `IVectorProvider.cs`, and `Renderer/Animation/BoneConstraintSolver.cs`. Operators are present in the installed Deadlock and CSDK particle modules, and all new definitions compile. An initial eye/aim-direction experiment was replaced after the user's clarification.

## Validation and limitations

- Book physical skin tested across 45 closed, opening, reading, running and double-jump poses; maximum exact 0.8-similarity error 0.000005957 m. Opening rotations remain byte-for-byte numeric equal.
- Loose geometry scale error below 0.001 mm; hitboxes and attachments preserved.
- Quaternion lag tested through 180-degree turns. Growth/shrink orientation blends tested across full state range with no zero directions.
- Hero PHYS bytes and all skeleton names/parents/binds exact Build 51. All non-book metadata exact, including Build 51 cape controls. Non-book mesh positions/skin retained. Only hero model, loose model and three particle leaves change; other 2,285 of 2,290 resources match Build 51. No new morph texture is needed because packing is unchanged.
- All resources parse. Package verifies dependency closure, packed payload bytes, VPK checksums, ZIP integrity and the original DMM 2.3.0 critical-path predicate. No global abilities/heroes/generic-data tables.
- Book shrinking reduces floor intrusion but is not a new floor-collision system. Reconstructed idle book minimum improves about 10 cm, from -0.139 m to -0.039 m in the sampled coordinate frame. Native game root placement/IK may differ; do not promise that all floor clipping is eliminated.
- Camera input, actual in-game lag and final hand/floor clearance still require user testing. Blender images reconstruct geometry/rotation, not native particles, gameplay, lighting or cloth simulation. Existing Build 51 cape limitations are unchanged.
- No installation or publication. The third-party intro-freeze report remains unconfirmed.

Previews: `assets/rigged/previews/v52_book_camera_comparison.png`; full before/after carry/reading images and camera-lag frames 00/07/30 exist beside it. Test ZIP: `dist/mod-site/Young_Invoker_for_Rem_0.1.0_Build52.zip`. Disable older builds and restart before testing.

## Packaged result

VPK SHA256: `271de9f5478d014ccc4ecaad072b3c5f3161b6a3ab2508a4706d42037871271d`. ZIP SHA256: `5f1bb42bab026ba0e4aaad5189ec5257cac34c87a0a334a509534d8920be88ea`. Package audit passed; original DMM critical predicate false/empty. No installation or publication.
