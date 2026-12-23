"""Match waistband to tied leather and slightly shorten the neck constraint."""
import copy,json,re,shutil,subprocess,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from outfit91_common import *
from runtime_common import parse_kv3,serialize
from book_orientation_v44 import metadata_string,replace_metadata_string
from kv3_resource_writer import blocks,replace_data
from inspect_secondary_motion import read
from package_dmm import pack

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=loadplan(95);p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.96-brown-belt-shorter-neck',base='staging/v95_compiled',payload='staging/v96_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_beltneck96'),game=str(sdk/'game/citadel_addons/invoker_rem_beltneck96'))
content,game,base,payload=Path(p['content']),Path(p['game']),ROOT/p['base'],ROOT/p['payload'];shutil.copytree(Path(old['content']),content,dirs_exist_ok=True);shutil.copytree(base,game,dirs_exist_ok=True);shutil.copytree(base,payload,dirs_exist_ok=True);out=ROOT/'reports/build96';out.mkdir(exist_ok=True)
protected={}
for build in (94,95):
    r=json.loads((ROOT/f'reports/v{build}_package_audit.json').read_text());path=Path(r['modsite_zip']);assert sha(path)==r['modsite_zip_sha256'];protected[str(path)]=sha(path)
# Sample actual tied leather UVs, rejecting the gold tip and pale welt pixels.
d=dm.load(str(content/p['belt_dmx']));ends=data(d,mesh(d,'Hanging_Leather_Ends51'));cape=content/p['cape_material'];vals=dict(re.findall(r'"([^"\n]+)"\s+"([^"\n]*)"',cape.read_text()));tex=np.asarray(Image.open(content/vals['TextureColor1']).convert('RGB'));H,W=tex.shape[:2];samples=[]
for face,uv in zip(ends['faces'],ends['uv']):
    if ends['positions'][face,2].mean()<.48:continue # the tied section beside buckle
    for u in (.15,.4,.7):
        for v in (.15,.4,.7):
            if u+v>=1:continue
            t=uv[0]*(1-u-v)+uv[1]*u+uv[2]*v;x=int(np.clip(t[0]*(W-1),0,W-1));y=int(np.clip((1-t[1])*(H-1),0,H-1));samples.append(tex[y,x])
samples=np.asarray(samples,float);brown=(samples[:,0]>=samples[:,2]*.9)&(samples[:,0]>=samples[:,1])&(samples.max(1)<110)&(samples.min(1)>14);assert brown.sum()>100
color=np.round(np.median(samples[brown],axis=0)).astype(int);assert color[0]>color[2] and color.max()<155
folder=content/'materials/models/invoker_rem/beltneck96';folder.mkdir(exist_ok=True);Image.new('RGB',(8,8),tuple(color)).save(folder/'tied_brown.png');mat=content/p['belt_leather_material'];mv=dict(re.findall(r'"([^"\n]+)"\s+"([^"\n]*)"',mat.read_text()));mv['TextureColor1']='materials/models/invoker_rem/beltneck96/tied_brown.png';mat.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in mv.items())+'}\n')
with (out/'compile_material.log').open('w') as f:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(mat),'-game',str(sdk/'game/citadel'),'-nop4','-f'],stdout=f,stderr=subprocess.STDOUT)
assert r.returncode==0 and '0 failed' in (out/'compile_material.log').read_text(errors='replace')
Image.new('RGB',(8,8),(218,196,150)).save(folder/'champagne_gold.png');gm=content/p['buckle_material'];gv=dict(re.findall(r'"([^"\n]+)"\s+"([^"\n]*)"',gm.read_text()));gv['TextureColor1']='materials/models/invoker_rem/beltneck96/champagne_gold.png';gm.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in gv.items())+'}\n')
with (out/'compile_gold.log').open('w') as f:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(gm),'-game',str(sdk/'game/citadel'),'-nop4','-f'],stdout=f,stderr=subprocess.STDOUT)
assert r.returncode==0 and '0 failed' in (out/'compile_gold.log').read_text(errors='replace')
changed=[p['belt_leather_material']+'_c',p['buckle_material']+'_c'];added=[]
for f in game.rglob('*_c'):
    rel=f.relative_to(game).as_posix()
    if rel in (p['belt_leather_material']+'_c',p['buckle_material']+'_c') or '/beltneck96/' in rel:
        target=payload/rel;target.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(f,target)
        if not (base/rel).exists():added.append(rel)
# Only the head's existing point target is moved ~5mm toward the neck root.
# No bind-frame, mesh, cloth, animation, or physical hitbox edits.
name=p['hero_model']+'_c';raw=(base/name).read_bytes();data=dict(blocks(raw)[1])[b'DATA'];text=metadata_string(data);before=parse_kv3(text);meta=copy.deepcopy(before);index=next(i for i,c in enumerate(meta['BoneConstraintList']) if c['_class']=='CPointConstraint' and c['m_slaves'][0]['m_nBoneHash']==1237665725);rule=meta['BoneConstraintList'][index];assert rule['m_targets'][0]['m_nBoneHash']==2008498285;previous=rule['m_targets'][0]['m_vOffset'].copy();rule['m_targets'][0]['m_vOffset'][0]-=.005/.0254;current=rule['m_targets'][0]['m_vOffset'];newtext=text.splitlines()[0]+'\n'+serialize(meta)+'\n';new=replace_data(raw,replace_metadata_string(data,newtext));(payload/name).write_bytes(new);assert parse_kv3(metadata_string(dict(blocks(new)[1])[b'DATA']))==meta
assert all(a==b for a,b in zip(blocks(raw)[1],blocks(new)[1]) if a[0]!=b'DATA');changed.append(name)
# Keep the owning ModelDoc source in agreement for a future full compile.
source=content/p['hero_model'];s=source.read_text();doc=parse_kv3(s);constraints=next(n for n in doc['rootNode']['children'] if n['_class']=='AnimConstraintList')['children'];head=next(c for c in constraints if c.get('name')=='persona_head_extension_damping');head['children'][1]['relative_origin'][0]=current[0];outtext=s.splitlines()[0]+'\n'+serialize(doc)+'\n';outtext=re.sub(r'"RES:([^"\n]+)"',r'resource:"\1"',outtext);outtext=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',outtext);source.write_text(outtext)
bd=read(base/name,'DATA');nd=read(payload/name,'DATA');expected=copy.deepcopy(bd);expected['m_modelInfo']['m_keyValueText']=nd['m_modelInfo']['m_keyValueText'];assert expected==nd
(ROOT/'reports/v96_model.json').write_text(json.dumps(nd,indent=2));shutil.copy2(ROOT/'reports/v94_physics.json',ROOT/'reports/v96_physics.json')
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*_c')};actual=sorted(n for n in owned if (base/n).exists() and (base/n).read_bytes()!=(payload/n).read_bytes());assert actual==sorted(changed)
stage={'passed':True,'base_build':95,'changed_resources':actual,'added_resources':sorted(added),'payload_hashes':{n:sha(payload/n) for n in changed+added},'all_non_DATA_model_blocks_byte_exact95':True,'model_DATA_except_constraint_metadata_exact95':True,'entire_physics_block_byte_exact95':True,'only_head_target_x_shortened':True,'neck_target_reduction_m':.005,'belt_brown_srgb':color.tolist(),'gold_srgb':[218,196,150],'buckle_geometry_cape_orbs_unchanged95':True,'native_game_executed':False}
(ROOT/'config/runtime_v96_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/v96_staging.json').write_text(json.dumps(stage,indent=2));(ROOT/'reports/v96_content_audit.json').write_text(json.dumps(stage,indent=2));(out/'authoring.json').write_text(json.dumps({'protected_archives':protected,'belt_brown_srgb':color.tolist(),'brown_sample_count':int(brown.sum()),'constraint_index':index,'head_target_before_source':previous,'head_target_after_source':current,'neck_reduction_along_local_length_m':.005},indent=2));pack(payload,ROOT/'reports/v96_review.vpk');review=ROOT/'staging/v96_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v95_review_game/gameinfo.gi').read_text().replace('v95_compiled','v96_compiled'));print('BUILT96 brown',color.tolist(),'neck -5mm; changed',len(changed),'added',len(added),flush=True)
