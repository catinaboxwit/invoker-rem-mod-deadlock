"""Pale metallic buckle with numeric AO masks; reading-only gaze axis repair."""
import copy,json,hashlib,re,shutil,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from outfit91_common import *
from inspect_secondary_motion import read
from patch_kv5_numbers53 import patch,replace_block
from kv3_resource_writer import blocks
from package_dmm import pack

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=loadplan(94);p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.update(version='0.1.0-runtime-test.95-pale-gold-camera-orbs',base='staging/v94_compiled',payload='staging/v95_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_finish95'),game=str(sdk/'game/citadel_addons/invoker_rem_finish95'))
content=Path(p['content']);game=Path(p['game']);base=ROOT/p['base'];payload=ROOT/p['payload'];shutil.copytree(Path(old['content']),content,dirs_exist_ok=True);shutil.copytree(base,game,dirs_exist_ok=True);shutil.copytree(base,payload,dirs_exist_ok=True);out=ROOT/'reports/build95';out.mkdir(exist_ok=True)
protected={}
for build in (93,94):
    r=json.loads((ROOT/f'reports/v{build}_package_audit.json').read_text());path=Path(r['modsite_zip']);assert sha(path)==r['modsite_zip_sha256'];protected[str(path)]=sha(path)
# Source2Viewer glTF uses Y up; Blender imports native +X as Blender -Y.
# Build52 used that Blender -Y as a native -Y face, adding an erroneous yaw.
orbs=[]
for orb in ('quas','wex','exort'):
    rel=f'particles/invoker_rem/reading36/{orb}_model.vpcf_c';before=read(base/rel,'DATA');after=copy.deepcopy(before);i=next(i for i,v in enumerate(after['m_Operators']) if v['_class']=='C_OP_RemapVectorToRotations');node=after['m_Operators'][i]['m_vecRotation']['m_FloatComponentZ'];assert node['m_flOutput0']==0 and node['m_flOutput1']==90;node['m_flOutput1']=0.
    raw=(base/rel).read_bytes();new=replace_block(raw,b'DATA',patch(dict(blocks(raw)[1])[b'DATA'],{('m_Operators',i,'m_vecRotation','m_FloatComponentZ','m_flOutput1'):0.}));(payload/rel).write_bytes(new);assert read(payload/rel,'DATA')==after
    assert all(x==y for x,y in zip(blocks(raw)[1],blocks(new)[1]) if x[0]!=b'DATA');orbs.append(rel)
    (out/f'{orb}_before.json').write_text(json.dumps(before,indent=2));(out/f'{orb}_after.json').write_text(json.dumps(after,indent=2))
# Derive only scalar material masks from the existing tangent normal field.
# FFT integrates the normal gradients to estimate engraved recess depth. This
# changes shading parameters, never mesh, UV, normal, or other atlas materials.
matpath=content/p['buckle_material'];values=dict(re.findall(r'"([^"\n]+)"\s+"([^"\n]*)"',matpath.read_text()));normal=np.asarray(Image.open(content/values['TextureNormal1']).convert('RGB'),float)/127.5-1;H,W=normal.shape[:2];nz=np.maximum(normal[:,:,2],.15);gx=-normal[:,:,0]/nz;gy=-normal[:,:,1]/nz;fx=2*np.pi*np.fft.fftfreq(W)[None,:];fy=2*np.pi*np.fft.fftfreq(H)[:,None];den=fx*fx+fy*fy;den[0,0]=1;height=np.fft.ifft2((-1j*fx*np.fft.fft2(gx)-1j*fy*np.fft.fft2(gy))/den).real
recess=np.maximum(0,gaussian_filter(height,5)-height);q=np.quantile(recess,.98);recess=np.clip(recess/max(q,1e-6),0,1)
d=dm.load(str(content/p['belt_dmx']));gold=data(d,mesh(d,'Gold_Buckle50'));# only radial ratios matter, use original buckle coordinates via unchanged UV
ogdoc=dm.load(str(next((ROOT/'reports/build60/original/dota_shoulder').glob('*.dmx'))));og=data(ogdoc,next(e for e in ogdoc.elements if e.type=='DmeMesh'));pos=og['positions'][map_original(gold,og)];center=(pos[:,1:].min(0)+pos[:,1:].max(0))/2;rad=np.ptp(pos[:,1])/2;radius=np.linalg.norm(pos[:,1:]-center,axis=1)/rad
ao=np.ones((H,W));rough=np.full((H,W),.32);mask=np.zeros((H,W),bool)
for face,uv in zip(gold['faces'],gold['uv']):
    t=uv.copy();t[:,1]=1-t[:,1];t*=np.array([W-1,H-1]);lo=np.maximum(0,np.floor(t.min(0)).astype(int));hi=np.minimum([W-1,H-1],np.ceil(t.max(0)).astype(int));a,b,c=t;det=np.cross(b-a,c-a)
    if abs(det)<1e-6:continue
    xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));pp=np.stack([xx-a[0],yy-a[1]],-1);u=(pp[:,:,0]*(c-a)[1]-pp[:,:,1]*(c-a)[0])/det;v=((b-a)[0]*pp[:,:,1]-(b-a)[1]*pp[:,:,0])/det;inside=(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001);r=(1-u-v)*radius[face[0]]+u*radius[face[1]]+v*radius[face[2]];edge=np.clip((r-.50)/.50,0,1);edge=edge*edge*(3-2*edge);idx=(yy[inside],xx[inside]);ao[idx]=1-.46*edge[inside];rough[idx]=.30+.14*edge[inside];mask[idx]=True
ao*=1-.32*recess;folder=content/'materials/models/invoker_rem/finish95';folder.mkdir(exist_ok=True)
Image.new('RGB',(8,8),(206,198,177)).save(folder/'pale_gold.png');Image.fromarray(np.uint8(np.clip(ao,0,1)*255)).save(folder/'gold_ao.png');Image.fromarray(np.uint8(rough*255)).save(folder/'gold_rough.png')
values.update(TextureColor1='materials/models/invoker_rem/finish95/pale_gold.png',TextureAmbientOcclusion1='materials/models/invoker_rem/finish95/gold_ao.png',TextureRoughness1='materials/models/invoker_rem/finish95/gold_rough.png');matpath.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in values.items())+'}\n')
log=out/'compile.log'
with log.open('w') as f:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(matpath),'-game',str(sdk/'game/citadel'),'-nop4','-f'],stdout=f,stderr=subprocess.STDOUT)
assert r.returncode==0 and '0 failed' in log.read_text(errors='replace')
changed=[p['buckle_material']+'_c',*orbs];added=[]
for file in game.rglob('*_c'):
    rel=file.relative_to(game).as_posix()
    if rel==p['buckle_material']+'_c' or '/finish95/' in rel or (not (base/rel).exists() and '/invoker_rem/' in rel):
        target=payload/rel;target.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(file,target)
        if not (base/rel).exists():added.append(rel)
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*_c')};actual=sorted(n for n in owned if (base/n).exists() and (base/n).read_bytes()!=(payload/n).read_bytes());assert actual==sorted(changed),actual
hero=p['hero_model']+'_c';assert (payload/hero).read_bytes()==(base/hero).read_bytes();assert len(added)>0
stage={'passed':True,'base_build':94,'changed_resources':actual,'added_resources':sorted(added),'payload_hashes':{n:sha(payload/n) for n in actual+added},'hero_model_byte_exact94':True,'entire_physics_block_byte_exact94':True,'geometry_skin_buckle_mount_and_material_metalness_normal_unchanged':True,'orb_only_reading_yaw_changed_90_to_0':True,'hand_pose_offsets_and_camera_lag_unchanged':True,'native_game_executed':False}
(ROOT/'config/runtime_v95_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/v95_staging.json').write_text(json.dumps(stage,indent=2));(ROOT/'reports/v95_content_audit.json').write_text(json.dumps(stage,indent=2));(out/'authoring.json').write_text(json.dumps({'protected_archives':protected,'gold_base_srgb':[206,198,177],'ao_min':float(ao[mask].min()),'ao_max':float(ao[mask].max()),'roughness_min':.30,'roughness_max':.44,'engraving_ao_strength':.32,'orb_native_face_axis':[1,0,0]},indent=2));pack(payload,ROOT/'reports/v95_review.vpk');review=ROOT/'staging/v95_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v94_review_game/gameinfo.gi').read_text().replace('v94_compiled','v95_compiled'));print('BUILT95',len(changed),'changed',len(added),'added; hero exact94',flush=True)
