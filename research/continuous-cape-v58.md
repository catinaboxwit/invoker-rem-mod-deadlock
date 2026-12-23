# Continuous cape test - Build58

User reports no meaningful57 change and describes long cape glued at shoulderblades, curving inward at midarm, outward at waist, then into floor.57 addressed shirt rather than main cape target and did not resolve native issue.

Measured existing source cape chain0 offsets in meters: (-.155,-.244,.770),(-.383,-.234,.630),(-.145,-.249,.490),(-.435,-.319,.350). The other chains also zigzag. Compiled57 weapon_stand_idle root-relative XYZ: (-.129,-.234,.731),(-.282,-.256,.512),(-.008,-.239,.478),(-.208,-.349,.240). This is a direct geometric lead, not a native solver diagnosis. Restoring44 in56 also restored this pre-existing approximation.

58 changes existing five chains to continuous reference target: root unchanged; each row advances90mm back and140mm down, fixed lateral root coordinate. Reassigns424 long-panel source vertices (components3/4), blending out torso skin over source height .84->.74m. Below.74m all their influences are existing cape controls. Mesh positions are lofted onto continuous drape; selected normals recomputed. Other mesh buffers and all UV/topology remain57. No new bones/constraints, no split frame/per-point solver. Existing cape colliders/floor guard retained; compiler regenerated PHYS for revised bind positions, integrator scalar values restored57 by control name. Procedural metadata exactly57.

Source author_cape58.py; compile_cape58.py; stage_cape58.py; export_cape58.py; audit_cape58.py; review_cape58.py/full and review_cape58_final.py/after only; full CLI parse; package_cape58.py. Config runtime_v58_plan.json, source invoker_rem_cape58, payload staging/v58_compiled. Source/bind control changes can also influence other cape sections sharing those existing controls; all non-cape garment meshes stay unchanged.

Final drape slope90/140 was chosen after inspecting the compiled standing root frame: initial45/140 reference slope still tilted slightly inward after actor pose rotation. Do not use first-pass v58_render.log as final visual approval. Final v58_render_final.log and matching visual audit hashes are authoritative.

63 finite pose samples; skeleton names/parents retained, noncape binds within compiler tolerance; source scope audit. Full game/native cloth not run. Native body/floor collisions and turning response still require in-game feedback. Do not claim clipping fully solved from renders.

Final width correction shifts each height cross-section by its smoothed center offset instead of assigning every vertex to a centerline. Median triangle area ratio1.004, range.376..4.151. Final side image has continuous broad panel; backward raw pose still flares substantially. Experimental package, not confirmed visual/native fix. Native cloth must be checked.
