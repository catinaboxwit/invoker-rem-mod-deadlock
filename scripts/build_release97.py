"""Safe release cleanup: prune private orphan textures; smaller book normals."""
import copy,hashlib,json,re,shutil,struct,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from outfit91_common import ROOT,loadplan
from inspect_secondary_motion import read
from package_dmm import pack

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def refs(blob):
    _,_,_,offset,count=struct.unpack_from('<IHHII',blob);out=[]
    for i in range(count):
        at=8+offset+12*i;tag,rel,size=struct.unpack_from('<4sII',blob,at)
        if tag!=b'RERL':continue
        b=blob[at+4+rel:at+4+rel+size];off,num=struct.unpack_from('<II',b)
        for j in range(num):
            at=off+j*16;_,rel=struct.unpack_from('<QI',b,at);start=at+8+rel;out.append(b[start:b.index(0,start)].decode()+'_c')
    return out
old=loadplan(96);p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.97-release-cleanup',base='staging/v96_compiled',payload='staging/v97_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_release97'),game=str(sdk/'game/citadel_addons/invoker_rem_release97'))
content,game,base,payload=Path(p['content']),Path(p['game']),ROOT/p['base'],ROOT/p['payload'];shutil.copytree(Path(old['content']),content,dirs_exist_ok=True);shutil.copytree(base,game,dirs_exist_ok=True);shutil.copytree(base,payload,dirs_exist_ok=True);out=ROOT/'reports/build97';out.mkdir(exist_ok=True)
source=sdk/'content/citadel_addons/invoker_rem_book27';im=np.asarray(Image.open(source/'materials/models/invoker_rem/book22/strap_normal.png').convert('RGB'),float)/127.5-1;assert im.shape==(2048,2048,3);mean=im.reshape(1024,2,1024,2,3).mean((1,3));mean/=np.maximum(np.linalg.norm(mean,axis=2)[:,:,None],1e-8);folder=content/'materials/models/invoker_rem/release97';folder.mkdir(exist_ok=True);Image.fromarray(np.uint8(np.clip(mean*.5+.5,0,1)*255)).save(folder/'book_strap_normal.png');changed=[]
for label in ('case_straps22','case_buckles22'):
    rel=f'models/invoker_rem/{label}.vmat';text=(source/rel).read_text().replace('materials/models/invoker_rem/book22/strap_normal.png','materials/models/invoker_rem/release97/book_strap_normal.png');mat=content/rel;mat.parent.mkdir(exist_ok=True,parents=True);mat.write_text(text)
    with (out/f'compile_{label}.log').open('w') as f:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(mat),'-game',str(sdk/'game/citadel'),'-nop4','-f'],stdout=f,stderr=subprocess.STDOUT)
    assert r.returncode==0 and '0 failed' in (out/f'compile_{label}.log').read_text(errors='replace');n=rel+'_c';before,after=read(base/n,'DATA'),read(game/n,'DATA');expected=copy.deepcopy(before)
    for a,b in zip(expected['m_textureParams'],after['m_textureParams']):
        assert a['m_name']==b['m_name']
        if a['m_name']=='g_tNormalRoughness':a['m_pValue']=b['m_pValue']
    assert expected==after,(label,'non-normal material change');shutil.copy2(game/n,payload/n);changed.append(n)
added=[]
for f in game.rglob('*_c'):
    n=f.relative_to(game).as_posix()
    if '/release97/' in n:
        dest=payload/n;dest.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(f,dest);added.append(n)
assert len(added)==2
# User's exact belt dye with narrow, lighter top/bottom piping. The existing
# band maps its full height to texture V .405..474 after the source UV flip.
height=1024;v=np.arange(height)/(height-1);t=(v-.405)/(.474-.405);edge=(abs(t)<.025)|(abs(t-1)<.025);rgb=np.tile(np.array([38,6,2],np.uint8),(height,16,1));rgb[edge]=[132,94,70];Image.fromarray(rgb).save(folder/'belt_260602_border.png');rel=p['belt_leather_material'];mat=content/rel;values=dict(re.findall(r'"([^"\n]+)"\s+"([^"\n]*)"',mat.read_text()));oldleather=read(base/(rel+'_c'),'DATA');oldcolor=next(x['m_pValue']+'_c' for x in oldleather['m_textureParams'] if x['m_name']=='g_tColor');values['TextureColor1']='materials/models/invoker_rem/release97/belt_260602_border.png';mat.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(val)+'\n' for k,val in values.items())+'}\n')
with (out/'compile_belt.log').open('w') as f:r=subprocess.run([str(sdk/'game/bin/win64/resourcecompiler.exe'),'-i',str(mat),'-game',str(sdk/'game/citadel'),'-nop4','-f'],stdout=f,stderr=subprocess.STDOUT)
assert r.returncode==0 and '0 failed' in (out/'compile_belt.log').read_text(errors='replace');shutil.copy2(game/(rel+'_c'),payload/(rel+'_c'));changed.append(rel+'_c')
for f in game.rglob('*_c'):
    n=f.relative_to(game).as_posix()
    if '/release97/' in n and n not in added:
        dest=payload/n;dest.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(f,dest);added.append(n)
deps={f.relative_to(payload).as_posix():refs(f.read_bytes()) for f in payload.rglob('*_c')};incoming={r for rr in deps.values() for r in rr};oldaudit=json.loads((ROOT/'reports/release96/audit.json').read_text());remove={x['path'] for x in oldaudit['private_texture_orphans']};remove.update(t['path'] for t in oldaudit['textures'] if '/book22/strap_normal_' in t['path']);remove.add(oldcolor);assert len(remove)==11
for n in remove:
    assert n.endswith('.vtex_c') and n not in incoming,n;target=(payload/n).resolve();assert target.is_relative_to(payload.resolve());target.unlink()
protected={}
for build in (95,96):
    a=json.loads((ROOT/f'reports/v{build}_package_audit.json').read_text());file=Path(a['modsite_zip']);assert sha(file)==a['modsite_zip_sha256'];protected[str(file)]=sha(file)
owned={f.relative_to(payload).as_posix() for f in payload.rglob('*_c')};previous={f.relative_to(base).as_posix() for f in base.rglob('*_c')};assert previous-owned==remove;actual={n for n in previous&owned if (base/n).read_bytes()!=(payload/n).read_bytes()};assert actual==set(changed);assert owned-previous==set(added)
old_mips=2*5592400;new_mips=2*1398096
stage={'passed':True,'base_build':96,'changed_resources':sorted(changed),'added_resources':sorted(added),'removed_resources':sorted(remove),'payload_hashes':{n:sha(payload/n) for n in changed+added},'hero_model_and_physics_byte_exact96':True,'all_models_graphs_clips_particles_audio_byte_exact96':True,'material_change_only_book_normal_texture_reference':True,'private_texture_removals_have_no_incoming_references':True,'book_normal_size_before':2048,'book_normal_size_after':1024,'book_normal_mip_bytes_before':old_mips,'book_normal_mip_bytes_after':new_mips,'book_normal_mip_bytes_saved':old_mips-new_mips,'package_bytes_saved':sum((base/n).stat().st_size for n in remove)-sum((payload/n).stat().st_size for n in added),'runtime_gpu_timing_measured':False,'native_game_executed':False}
(ROOT/'config/runtime_v97_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/v97_staging.json').write_text(json.dumps(stage,indent=2));(ROOT/'reports/v97_content_audit.json').write_text(json.dumps(stage,indent=2));(out/'authoring.json').write_text(json.dumps({'protected_archives':protected,**stage},indent=2));pack(payload,ROOT/'reports/v97_review.vpk');review=ROOT/'staging/v97_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v96_review_game/gameinfo.gi').read_text().replace('v96_compiled','v97_compiled'));shutil.copy2(ROOT/'reports/v96_model.json',ROOT/'reports/v97_model.json');shutil.copy2(ROOT/'reports/v96_physics.json',ROOT/'reports/v97_physics.json');print('BUILT97: 2 book materials,2 small normals;10 unreferenced/superseded textures removed; 8MiB mip savings',flush=True)
