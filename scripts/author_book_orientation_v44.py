"""Flip only the reading book; retain every other Test.43 resource/block."""
import copy,json,re,shutil
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from runtime_common import ROOT,parse_kv3,serialize,walk
from native_clip_metadata_v32 import exact
from kv3_resource_writer import blocks,encode,replace_data
from book_orientation_v44 import Driver,Skin,flipped,metadata_string,replace_metadata_string

old=json.loads((ROOT/'config/runtime_v42_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.44-upright-reading-book',base='staging/v43_compiled',payload='staging/v44_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_book44'),game=str(sdk/'game/citadel_addons/invoker_rem_book44'),authoring_source_plan='config/runtime_v42_plan.json',seeds=[old['hero_model']],compile_sources=[],native_patches=[old['hero_model']+'_c']);source=Path(old['content']);content=Path(p['content']);content.mkdir(parents=True,exist_ok=True);payload=ROOT/p['payload'];shutil.copytree(ROOT/p['base'],payload,dirs_exist_ok=True)
text=(source/p['hero_model']).read_text();doc=parse_kv3(text)
for node in walk(doc):
    for value in node.values():
        if isinstance(value,str) and len(value)<240 and (source/value).is_file():
            dest=content/value;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/value,dest)
constraints=next(n for n in doc['rootNode']['children'] if n['_class']=='AnimConstraintList')['children'];original=next(n for n in constraints if n.get('m_name')=='persona_book_skeletal_open27');model=payload/(p['hero_model']+'_c');native=model.read_bytes();data,resources=exact(model);block=dict(blocks(native)[1])[b'DATA'];metadata=metadata_string(block);compiled=next(n for n in parse_kv3(metadata)['BoneConstraintList'] if n.get('m_name')==original['m_name']);assert np.max(np.abs(np.array([x['m_outputTransformList'] for x in original['m_inputList']])-np.array([x['m_outputTransformList'] for x in compiled['m_inputList']])))<1e-5;driver=Driver(compiled);skin=Skin(source/p['native_case_dmx'],original);full=driver.at(48);points=skin.core_positions(full);center=points.mean(0);_,_,axes=np.linalg.svd(points-center,full_matrices=False);normal=axes[-1];local_normal=R.from_quat(full[skin.root,4:8]).inv().apply(normal)
# Dense keys preserve a rigid half-turn between the existing opening samples.
# Keep the original middle reference for the native quaternion hemisphere rule.
result=copy.deepcopy(original);keys=[44.,0.,20.,40.]+[float(x) for x in np.arange(40.125,48.001,.125) if x!=44];rows=[]
for z in keys:
    poses,_,_=flipped(driver.at(z),skin,local_normal,z);rows.append({'m_inputValue':[*original['m_inputList'][0]['m_inputValue'][:2],z],'m_outputTransformList':poses.tolist()})
for k in range(len(result['m_slaves'])):
    reference=np.array(rows[0]['m_outputTransformList'][k][4:8])
    for row in rows:
        q=row['m_outputTransformList'][k][4:8]
        if np.dot(reference,q)<0:row['m_outputTransformList'][k][4:8]=[-v for v in q]
result['m_inputList']=rows;constraints[constraints.index(original)]=result;raw=text.splitlines()[0]+'\n'+serialize(doc)+'\n';raw=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',raw);out=content/p['hero_model'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(raw)
# Native surgery preserves the accepted mesh, skeleton, PHYS and every other
# resource block byte-for-byte. Only one embedded constraint is replaced.
at=metadata.index('"'+result['m_name']+'"');begin=metadata.index('[',metadata.index('m_inputList',at));depth=1;end=begin+1
while depth:
    depth+=(metadata[end]=='[')-(metadata[end]==']');end+=1
data['m_modelInfo']['m_keyValueText']=metadata[:begin]+serialize(rows)+metadata[end:];model.write_bytes(replace_data(native,replace_metadata_string(block,data['m_modelInfo']['m_keyValueText'])));check,refs=exact(model)
assert refs==resources
for key in data:
    if key!='m_modelInfo':assert check[key]==data[key],key
for key in data['m_modelInfo']:
    if key!='m_keyValueText':assert check['m_modelInfo'][key]==data['m_modelInfo'][key],key
assert parse_kv3(check['m_modelInfo']['m_keyValueText'])==parse_kv3(data['m_modelInfo']['m_keyValueText'])
(ROOT/'config/runtime_v44_plan.json').write_text(json.dumps(p,indent=2));cfg=json.loads((ROOT/'config/v41_skeletal_book.json').read_text());cfg['constraint']=result;(ROOT/'config/v44_skeletal_book.json').write_text(json.dumps(cfg,indent=2));(ROOT/'config/v44_book_orientation.json').write_text(json.dumps({'degrees':180,'axis':'reading-page plane normal','full_open_normal_pillow_local':normal.tolist(),'normal_in_book_root_frame':local_normal.tolist(),'full_open_center_pillow_units':center.tolist(),'closed_carry_unchanged':True,'same_half_second_delay':True,'smooth_flip_during_existing_opening':True,'opening_keys':len(rows),'source_plan':'config/runtime_v42_plan.json'},indent=2));print('AUTHORED / PATCHED',len(rows),'book keys; only hero DATA metadata changed')
