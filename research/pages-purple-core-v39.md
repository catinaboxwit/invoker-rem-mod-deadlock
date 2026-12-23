# Test.39 checkpoint

Completed loose Persona pages for four native Rem feather systems and purple Octarine container effects/material. See ../dist/PAGES_PURPLE_CORE_TEST39.md for test instructions.

Build order: prepare_pages_core_v39.py (resets isolated addon game output to Test.38); Blender author_page_model_v39.py; author_core_material_v39.py; author_page_modeldoc_v39.py; compile_pages_core_v39.py; patch_native_visuals_v39.py; retain_soul_physics_v39.py; stage_pages_core_v39.py; export compiled page/core glTF with Source2Viewer CLI; Blender review_pages_core_v39.py; audit_pages_core_v39.py; package_pages_core_v39.py. Do not reset prepared game output after compiling without rebuilding every new asset.

Native compiled DATA is patched directly to retain current game motion/provider fields that CSDK13 may omit. Only the feather sprite renderer is replaced; the real page model's dependency ID is merged from the compiled renderer template. Color effects change only color arrays. Page is 30 vertices / 40 triangles with original book UVs and two page joints, 31 frames at 30 Hz. One-unit radius follows native particle sizing. Flutter seam error is zero. Core geometry is unchanged, with 1203 purple and 3261 gold triangles separated by sampled original texture hue; purple material has self-illumination scale .65 and linear tint [.445201,.097587,1]. Native soul-container joint frame and exact PHYS retained. Shared all-hero asset scope inherited from Test.35.

Reports: v39_content_audit.json, v39_pose_review.json, v39_native_particle_patch.json, v39_package_audit.json. Native game execution remains pending. No installation/publication.
