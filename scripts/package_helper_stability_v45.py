"""Audit the one-graph correction and create a private/mod-site test ZIP."""
import copy,hashlib,json,struct,subprocess,zipfile
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read,CLI
from audit_installed_animation import entries,read_entry
from kv3_resource_writer import blocks
from package_dmm import pack

p=json.loads((ROOT/'config/runtime_v45_plan.json').read_text());base=ROOT/p['base'];payload=ROOT/p['payload'];name=p['helper_graph']+'_c';owned={f.relative_to(payload).as_posix() for f in payload.rglob('*') if f.is_file()};previous={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()};assert owned==previous;changed={n for n in owned if (payload/n).read_bytes()!=(base/n).read_bytes()};assert changed=={name}
a=read(base/name,'DATA');b=read(payload/name,'DATA');assert len(a['m_nodes'])==len(b['m_nodes'])==97 and not b['m_referencedGraphSlots'];assert b['m_resources']==[p['helper_idle'],p['helper_run']]
for key in a:
    if key not in ('m_referencedGraphSlots','m_resources','m_nodes'):assert a[key]==b[key],key
for x,y in zip(a['m_nodes'],b['m_nodes']):
    index=x['m_nNodeIdx'];assert index==y['m_nNodeIdx']
    if index in (31,36):
        assert x['_class']=='CNmReferencedGraphNode::CDefinition' and y['_class']=='CNmClipNode::CDefinition';assert y['m_nDataSlotIdx']==0 and y['m_bAllowLooping'] and not y['m_bSampleRootMotion'] and y['m_flSpeedMultiplier']==1
    else:
        old=copy.deepcopy(x)
        if old['_class']=='CNmClipNode::CDefinition':assert old['m_nDataSlotIdx'] in (2,3);old['m_nDataSlotIdx']-=2
        assert old==y,index
for clip in b['m_resources']:assert read(payload/(clip+'_c'),'DATA')['m_skeleton']==b['m_skeleton']
raw=dict(blocks((payload/name).read_bytes())[1])[b'RERL'];offset,count=struct.unpack_from('<II',raw);refs=[]
for i in range(count):
    at=offset+16*i;_,relative=struct.unpack_from('<QI',raw,at);start=at+8+relative;end=raw.index(0,start);refs.append(raw[start:end].decode())
assert set(refs)==set(b['m_resources'])|{b['m_skeleton']}
assert not any(n in owned for n in ('scripts/abilities.vdata_c','scripts/heroes.vdata_c','scripts/generic_data.vdata_c'))
vpk=ROOT/'dist'/('young_invoker_rem_'+p['version']+'.vpk');resources=pack(payload,vpk);idx=entries(vpk);assert set(idx)==owned
for n in owned:assert read_entry(vpk,idx[n])==(payload/n).read_bytes(),n
inputpath=ROOT/'reports/v45_dmm_inputs.json';inputpath.write_text(json.dumps({'test45_packed':sorted(idx)}));outpath=ROOT/'reports/v45_dmm_critical_check.json';subprocess.run(['node',str(ROOT/'scripts/check_dmm_critical_paths_v43.cjs'),str(inputpath),str(outpath)],check=True,capture_output=True,text=True);detector=json.loads(outpath.read_text());assert detector['test45_packed']=={'usesCriticalPaths':False,'criticalPaths':[]}
verify=subprocess.check_output([str(CLI),'-i',str(vpk),'--vpk_verify'],encoding='utf8');assert 'Success.' in verify;(ROOT/'reports/v45_vpk_verify.log').write_text(verify)
readme='''YOUNG INVOKER FOR REM
Version: 0.1.0 - Build 45 (stability test)

INSTALL - DEADLOCK MOD MANAGER
1. Close Deadlock completely.
2. Disable older Invoker versions and other Rem replacements.
3. Add this ZIP as a new local mod in Deadlock Mod Manager and enable it.
4. Launch Deadlock with mods enabled. Select Rem to use Young Invoker.

If the manager requests a VPK, extract this ZIP and select
young_invoker_rem_build45.vpk instead. Rem & Relaxation is not required.
To remove this mod, disable it and fully restart Deadlock.

BUILD 45
Fixes two incompatible animation references in the forged-spirit helper.
Both now use the dragon's looping idle. Its regular idle/walk transitions,
and all other Build 44 model, book, orb, cloth, voice and effect assets,
are unchanged. No global ability, hero or generic-data tables are included.

STARTUP FREEZE TEST
The reported freeze before "press a key" has not been reproduced, and
this build is not a confirmed fix for that report. Test with ONLY this
mod enabled, fully restarting between launches. If it hangs, compare
with all mods disabled. Keep the game build, manager version and the
console log from the failed run before another launch overwrites it.

NOTES / CREDITS
The Octarine soul-container replacement also affects other heroes.
Voice subtitles retain Rem's text; some shared hit/whiz sounds are stock.
Original Dota 2 and Deadlock assets: Valve.
Book strap geometry adapted from Rem & Relaxation.
'''.replace('\n','\r\n').encode('utf8')
site=ROOT/'dist/mod-site';site.mkdir(exist_ok=True);zipname=site/'Young_Invoker_for_Rem_0.1.0_Build45.zip'
with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:z.write(vpk,'young_invoker_rem_build45.vpk');z.writestr('README.txt',readme)
with zipfile.ZipFile(zipname) as z:assert z.testzip() is None and z.namelist()==['young_invoker_rem_build45.vpk','README.txt'] and z.read('young_invoker_rem_build45.vpk')==vpk.read_bytes()
with zipfile.ZipFile(vpk.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:z.write(vpk,vpk.name)
report={'passed':True,'version':p['version'],'resources':resources,'compiled_resources':len(owned),'changed_resources':sorted(changed),'unchanged_build44_resources':len(owned)-1,'no_hero_mesh_material_particle_voice_audio_animation_clip_skeleton_or_book_bytes_changed':True,'graph_node_count_and_ids_control_parameters_transitions_and_locomotion_preserved':True,'replaced_nodes':[31,36],'remaining_referenced_graphs':[],'resource_dependencies':refs,'graph_clip_skeletons_match':True,'dmm_critical_check':detector,'vpk_crc_and_zip_checks_passed':True,'vpk_sha256':hashlib.sha256(vpk.read_bytes()).hexdigest(),'modsite_zip':str(zipname),'modsite_zip_sha256':hashlib.sha256(zipname.read_bytes()).hexdigest(),'startup_hang_reproduced':False,'live_game_tested':False,'installed':False,'published':False};(ROOT/'reports/v45_package_audit.json').write_text(json.dumps(report,indent=2));vpk.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2));print('PACKAGED',zipname);print('One helper graph changed; 2289 resources exact Build44');print('VPK SHA256',report['vpk_sha256'])
