"""Add native dynamics for original Persona secondary weights and neck damping."""
import copy,json,math,re,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,walk
from inspect_secondary_motion import read
plan=json.loads((ROOT/'config/runtime_v21_plan.json').read_text());CONTENT=Path(plan['content']);GAME=Path(plan['game']);SDK=ROOT.parent/'tools/Reduced_CSDK_13'
reference=json.loads((ROOT/'config/v21_garment_authoring.json').read_text());mapping=reference['mapping']
baseplan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());text=(Path(baseplan['content'])/plan['hero_model']).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children']
soft=next(n for n in nodes if n['_class']=='Softbody');cloth=next(n for n in soft['children'] if n['_class']=='Folder' and n['name']=='cloth')['children']
settings=[]
def chain(name,originals,kind):
 names=[mapping[n] for n in originals];rows=[]
 limits={'collar':(.012,.022,.032),'bow':(.015,.045,.085),'tie':(.01,.035,.045),'hair':(.008,.018,.025)}[kind]
 for i,n in enumerate(names):
  row={'joint_name':n,'joint_parent':names[i-1] if i else '', 'simulate':i>0,'allow_rotation':i>0,'lock_translation':True,
   'goal_strength':1. if i==0 else (.30 if kind=='collar' else .16),'goal_damping':0.,'twist_relax':0.,
   'gravity_z':1. if kind in ('bow','tie') else .3,'drag':.30,'mass':1.,'collision_radius':.15,
   'stray_radius':0. if i==0 else limits[min(i,2)]*39.37007874,
   'stretch_spring':1.,'bend_spring':.55 if kind=='collar' else .35,'torsion_spring':.55,
   'extrude_sides':3,'extrude_radius':.25 if kind=='collar' else .15,'world_collision':False,
   'end_effector':max(.35,min(1.,reference['bone_lengths_m'][n]*39.37007874*.5)) if i==len(names)-1 else 0.}
  rows.append(row)
 # The branch shares its pinned center with the long collar chain, but must
 # not generate a second ring with the same control names at that center.
 if name.startswith('dota_collar_b_'):rows[0]['extrude_sides']=0
 attrs={k:{'display':k,'show':True,'default':v} for k,v in rows[0].items()}
 node={'_class':'ClothChain','name':name,'root_bone':names[0],'chain':{'joints':rows,'attrs':attrs,'selection':[],'version':2}}
 cloth.append(node);settings.append({'name':name,'kind':kind,'bones':names,'joints':rows})
for side in ('l','r'):
 chain('dota_collar_a_'+side,[f'cape_collar_a_{i}_{side}' for i in range(3)],'collar')
 chain('dota_collar_b_'+side,[f'cape_collar_a_0_{side}',f'cape_collar_b_0_{side}'],'collar')
chain('dota_rear_bow',[f'bow_rear_{i}' for i in range(3)],'bow')
chain('dota_chest_tie',['tie_0','tie_1'],'tie')
chain('dota_hair_tuft',['cowlick_0','cowlick_1'],'hair')
constraints=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];neck=reference['neck'];neck_ref=json.loads((ROOT/'reports/idle_orbs_neck.json').read_text())
ratio=neck_ref['neck_vertical_cap']/neck_ref['rem_original_neck_vertical']
def point(name,bone,parent,offset,weight):
 node={'_class':'AnimConstraintPoint','name':name,'children':[
  {'_class':'AnimConstraintSlave','parent_bone':bone,'weight':weight,'relative_origin':[0.,0.,0.],'relative_angles':[0.,0.,0.]},
  {'_class':'AnimConstraintBoneInput','parent_bone':parent,'weight':1.,'relative_origin':offset,'relative_angles':[0.,0.,0.]}]}
 constraints.append(node);return node
# Point-only constraints preserve animated head/neck rotation. Blend toward
# the Persona idle length rather than baking corrections into individual clips.
neck_nodes=[point('persona_neck_translation_damping','neck_0','spine_3',neck['neck_bind_offset_source'],.25),
            point('persona_head_extension_damping','head','neck_0',[v*ratio for v in neck['head_bind_offset_source']],.55)]
out=text.splitlines()[0]+'\n'+serialize(doc)+'\n';out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out)
(CONTENT/plan['hero_model']).write_text(out)
log=ROOT/'reports/v21_garments_neck_compile.log'
with log.open('w') as f:run=subprocess.run([str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(CONTENT/plan['hero_model']),'-game',str(SDK/'game/citadel'),'-nop4','-fshallow'],stdout=f,stderr=subprocess.STDOUT)
message=log.read_text(errors='replace');assert run.returncode==0 and '0 failed' in message and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information',message,re.I),str(log)
data=read(GAME/(plan['hero_model']+'_c'),'DATA');physics=read(GAME/(plan['hero_model']+'_c'),'PHYS')
(ROOT/'reports/v21_model.json').write_text(json.dumps(data,indent=2));(ROOT/'reports/v21_physics.json').write_text(json.dumps(physics,indent=2))
report={'chains':settings,'neck_constraints':neck_nodes,'persona_idle_vertical_target_m':neck_ref['neck_vertical_cap'],
 'head_translation_blend':.55,'neck_translation_blend':.25,'head_target_offset_ratio':ratio,
 'predicted_bind_vertical_neck_m':neck_ref['rem_original_neck_vertical']*(1.-.55)+neck_ref['neck_vertical_cap']*.55,
 'head_and_neck_rotation_preserved':True,'native_runtime_constraints':True,'cloth_source':'Original Dota Persona named bone weights/rest anchors adapted to native cloth chains.'}
(ROOT/'config/v21_garment_dynamics.json').write_text(json.dumps(report,indent=2));print('COMPILED v21:',len(settings),'new cloth chains; skeleton',len(data['m_modelSkeleton']['m_boneName']),'physics nodes',physics['m_pFeModel']['m_nNodeCount'])
