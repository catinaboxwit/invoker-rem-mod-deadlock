"""Compile the isolated mass change and additive firing overlay; inspect actual outputs."""
import importlib.util,json,re,subprocess
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
plan=json.loads((ROOT/'config/runtime_v16_plan.json').read_text());content=Path(plan['content']);game=Path(plan['game'])
SDK=ROOT.parent/'tools/Reduced_CSDK_13';MODEL='models/heroes_wip/familiar/familiar_wip.vmdl_c'
spec=importlib.util.spec_from_file_location('dmx_shot16',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py')
dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
path=content/plan['dmx'];doc=dm.load(str(path))
# Blender's imported glTF joint axes differ on some IK translation controls.
# Preserve the native stock position curves verbatim except the three right
# hand goals intentionally rebaked for the gesture.
stock_dmx=dm.load(str(ROOT/'assets/rem/v9_clip_templates/shoot_idle.dmx'))
stock_positions={c['toElement'].name:c for e in stock_dmx.elements if e.type=='DmeChannelsClip' for c in e['channels'] if c.get('toAttribute')=='position'}
preserved_positions=[]
for e in doc.elements:
    if e.type!='DmeChannelsClip':continue
    for c in list(e['channels']):
        name=c['toElement'].name
        if c.get('toAttribute')=='position' and name in stock_positions and name not in {'weaponPivot','weapon','weaponHand_R'}:
            layer=c['log']['layers'][0];original=stock_positions[name]['log']['layers'][0]
            layer['times']=original['times'];layer['values']=original['values'];preserved_positions.append(name)
        if c.get('toAttribute')=='scale':
            if 'scale' in c['toElement']:c['toElement']['scale']=1.
            e['channels'].remove(c)
doc.write(str(path),'binary',9)
def compile(label,path,shallow=False):
    log=ROOT/f'reports/v16_{label}_compile.log'
    args=[str(SDK/'game/bin/win64/resourcecompiler.exe'),'-i',str(path),'-game',str(SDK/'game/citadel'),'-nop4']
    args.append('-fshallow' if shallow else '-f')
    with log.open('w') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
    assert r.returncode==0 and not re.search(r'RESOURCE COMPILE ERROR:|ERROR: .*failed|accessviolation|loses value information',log.read_text(),re.I),str(log)
    print('COMPILED',label,flush=True)
compile('model',content/MODEL.removesuffix('_c'),True)
compile('sampling_source',content/'models/heroes_wip/familiar/familiar.vnmskel')
compile('shoot_overlay',content/plan['clip_override'])
newsk=read(game/'models/heroes_wip/familiar/familiar.vnmskel_c','DATA')
stocksk=read(ROOT/'assets/rem/patch_20261105/familiar.vnmskel_c','DATA')
assert newsk['m_boneIDs']==stocksk['m_boneIDs'] and newsk['m_parentIndices']==stocksk['m_parentIndices']
assert newsk['m_numBonesToSampleAtLowLOD']==stocksk['m_numBonesToSampleAtLowLOD']==49
oldfe=read(ROOT/'staging/v15_compiled'/MODEL,'PHYS')['m_pFeModel'];fe=read(game/MODEL,'PHYS')['m_pFeModel']
assert set(oldfe['m_CtrlName'])==set(fe['m_CtrlName'])
mass=[]
for i,name in enumerate(fe['m_CtrlName']):
    j=oldfe['m_CtrlName'].index(name);a=oldfe['m_NodeInvMasses'][j];b=fe['m_NodeInvMasses'][i]
    if name.startswith('$cciv_tail_skin_0_'):
        assert a>0 and b>0 and abs(b-a*.5)<=1.1e-6,(name,a,b)
        mass.append({'control':name,'old_inverse_mass':a,'new_inverse_mass':b,'mass_ratio_from_rounded_dump':a/b})
    else:assert a==b,(name,a,b)
    assert oldfe['m_NodeIntegrator'][j]==fe['m_NodeIntegrator'][i],name
assert len(mass)==6
def locks(f):return {f['m_CtrlName'][r['nCtrlChild']]:(f['m_CtrlName'][r['nCtrlParent']],r['vOffset']) for r in f['m_LockToParent']}
assert locks(oldfe)==locks(fe)
def rods(f):
    out={}
    for r in f['m_Rods']:
        pair=tuple(sorted(f['m_CtrlName'][i] for i in r['nNode']))
        if pair not in out:out[pair]=[r['flMinDist'],r['flMaxDist']]
        else:out[pair]=[max(out[pair][0],r['flMinDist']),min(out[pair][1],r['flMaxDist'])]
    return out
assert rods(oldfe)==rods(fe)
oldmodel=read(ROOT/'staging/v15_compiled'/MODEL,'DATA');newmodel=read(game/MODEL,'DATA')
for key in ('m_modelSkeleton','m_animGraph2Refs','m_vecNmSkeletonRefs','m_modelInfo'):
    assert newmodel[key]==oldmodel[key],key
clip=read(game/(plan['clip_override']+'_c'),'DATA');oldclip=read(ROOT/'assets/rem/v9_clip_templates/shoot_idle.vnmclip_c','DATA')
for key in ('m_nNumFrames','m_flDuration','m_bIsAdditive','m_skeleton','m_events','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):
    assert clip[key]==oldclip[key],(key,clip[key],oldclip[key])
assert clip['m_bIsAdditive'] and not clip['m_floatChannelData']
assert len(clip['m_trackCompressionSettings'])==128
(ROOT/'reports/v16_model.json').write_text(json.dumps(newmodel,indent=2));(ROOT/'reports/v16_physics.json').write_text(json.dumps(read(game/MODEL,'PHYS'),indent=2))
report={'passed':True,'body_source_mass_before':plan['body_mass_before'],'body_source_mass_after':plan['body_mass_after'],
        'native_stock_position_curves_preserved':sorted(preserved_positions),
        'target_effective_body_mass_ratio':2.,'body_support_masses':mass,
        'all_other_node_masses_and_integrators_unchanged':True,'length_locks_and_rod_bounds_unchanged':True,
        'model_skeleton_graphs_metadata_unchanged':True,'clip_frames':clip['m_nNumFrames'],'clip_duration':clip['m_flDuration'],
        'clip_additive':True,'stock_timing_events_skeleton_preserved':True,'sampling_skeleton_is_compile_only':True,
        'live_game_tested':False}
(ROOT/'reports/v16_compile_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
