from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
(ROOT/'scripts/export_belt_neck96.py').write_text((ROOT/'scripts/export_finish95.py').read_text().replace('95','96'))
text=(ROOT/'scripts/review_finish95.py').read_text().replace('95','96');at=text.index("shutil.copy2(ROOT/'assets/compiled_review")
config="""author=json.loads((ROOT/'reports/build96/authoring.json').read_text())
for key in ('garment_dynamics','facing_neck'):
 file=ROOT/f'config/v96_{key}.json';cfg=json.loads(file.read_text())
 for rule in cfg['neck_constraints']:
  if rule.get('name')=='persona_head_extension_damping':rule['children'][1]['relative_origin']=author['head_target_after_source']
 if key=='facing_neck':cfg['head_fixed_offset_source']=author['head_target_after_source']
 file.write_text(json.dumps(cfg,indent=2))
"""
text=text[:at]+config+text[at:];start=text.index('for clip,frame,label,offset in [');end=text.index(']:\n for light',start);views=[('weapon_stand_idle',0,'belt_front',(0,-4.2,.1)),('weapon_stand_idle',0,'belt_side',(-3.8,-1.5,.2)),('weapon_stand_idle',0,'neck_front',(0,-4.2,.1)),('weapon_stand_idle',0,'neck_side',(-3.8,-1.5,.1)),('out_of_combat_stand_idle',0,'neck_reading',(0,-4.2,.1))];text=text[:start]+'for clip,frame,label,offset in '+repr(views)+text[end+1:];at=text.index(' basis={b.name:');text=text[:at]+" if label.startswith('neck_'):\n  focus=native_pose('head').translation+Vector((0,0,-.045));cam.data.ortho_scale=.65;cam.location=focus+Vector(offset);cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()\n"+text[at:];(ROOT/'scripts/review_belt_neck96.py').write_text(text)
text=(ROOT/'scripts/package_finish95.py').read_text().replace('95','96').replace('94','95');start=text.index("for key in ('passed'");end=text.index('base,payload=',start);text=text[:start]+"""for key in ('passed','all_non_DATA_model_blocks_byte_exact95','model_DATA_except_constraint_metadata_exact95','entire_physics_block_byte_exact95','only_head_target_x_shortened','buckle_geometry_cape_orbs_unchanged95'):assert audit[key],key
assert visual['passed'] and visual['payload_hashes']==audit['payload_hashes']
for sample in visual['samples']:assert Path(sample['path']).is_file()
for path,h in cloth['protected_archives'].items():assert sha(Path(path))==h
"""+text[end:];text=text.replace("assert p['hero_model']+'_c' not in changed and len(changed)==4","assert p['hero_model']+'_c' in changed and len(changed)==3");start=text.index("readme='''");end=text.index("'''.replace",start);text=text[:start]+"readme='''YOUNG INVOKER FOR REM - BUILD 96: BROWN BELT, SHORTER NECK, CHAMPAGNE GOLD\nWaistband color sampled from the tied brown leather beside the buckle.\nNeck head-target length reduced by5mm, preserving head size and posture\ncontrols. Buckle is warmer champagne gold instead of95's silver-like tint;\nrim/recess AO, metalness, normal and roughness retained.\nMesh/skin, cape solver, belt tuck, orbs/camera correction and all clips\nretained95. Native in-game posture/lighting still needs review.\nDisable older builds, fully quit Deadlock, import this ZIP and relaunch.\nUse young_invoker_rem_build96.vpk if asked. Disable/restart to uninstall.\nNo automatic installation/publication. Valve assets; book strap adapted\nfrom Rem & Relaxation.\n"+text[end:];(ROOT/'scripts/package_belt_neck96.py').write_text(text);print('Prepared96 tools')
