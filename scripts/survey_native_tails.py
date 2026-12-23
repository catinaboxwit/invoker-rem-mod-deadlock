"""Inspect installed Deadlock tail bones/physics as primary reference data."""
import json,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
from inspect_secondary_motion import read
VPK=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')
paths=['models/heroes_wip/ivy/ivy.vmdl_c','models/heroes_staging/tengu/tengu_v2/tengu.vmdl_c',
       'models/abilities/nano_catform_model.vmdl_c','models/heroes_staging/nano/nano_v2/nano.vmdl_c',
       'models/heroes_wip/werewolf/transform/werewolf_transform.vmdl_c','models/heroes_wip/werewolf/werewolf.vmdl_c',
       'models/heroes_wip/punkgoat/punkgoat.vmdl_c']
index=entries(VPK);folder=ROOT/'assets/rem/native_tail_reference';folder.mkdir(parents=True,exist_ok=True)
def inspect(path):
    key=path.removesuffix('.vmdl_c').replace('/','_');binary=folder/(key+'.vmdl_c')
    binary.write_bytes(read_entry(VPK,index[path]))
    model=read(binary,'DATA')
    try:phys=read(binary,'PHYS')
    except (IndexError,ValueError):phys={}
    (folder/(key+'_model.json')).write_text(json.dumps(model,indent=2))
    (folder/(key+'_physics.json')).write_text(json.dumps(phys,indent=2))
    sk=model['m_modelSkeleton'];tail=[(i,n) for i,n in enumerate(sk['m_boneName']) if 'tail' in n.lower()]
    fe=phys.get('m_pFeModel') or {};names=fe.get('m_CtrlName',[])
    controls=[]
    for i,n in enumerate(names):
        if 'tail' not in n.lower():continue
        base=next((r for r in fe['m_NodeBases'] if r['nNode']==i),None)
        controls.append({'name':n,'index':i,'static':i<fe['m_nStaticNodes'],'inverse_mass':fe['m_NodeInvMasses'][i],
            'integrator':fe['m_NodeIntegrator'][i],
            'rotation_frame':{k:names[v] if k in ('nNode','nNodeX0','nNodeX1','nNodeY0','nNodeY1') else v for k,v in base.items()} if base else None})
    return {'path':path,'file':str(binary),'tail_bones':[{'name':n,'parent':sk['m_boneName'][sk['m_nParent'][i]] if sk['m_nParent'][i]>=0 else None,
             'bind_offset':sk['m_bonePosParent'][i],'flags':sk['m_nFlag'][i]} for i,n in tail],
            'physics_nodes':fe.get('m_nNodeCount',0),'tail_controls':controls,
            'rod_count':len(fe.get('m_Rods',[])),'rigid_length_tail_bones':[n for i,n in tail if sk['m_nFlag'][i]&0x200000]}
with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(inspect,paths))
(ROOT/'reports/native_tail_survey.json').write_text(json.dumps(results,indent=2))
for r in results:print(json.dumps({'path':r['path'],'tail_bones':[b['name'] for b in r['tail_bones']],
                                 'tail_controls':len(r['tail_controls']),'rigid_length_tail_bones':r['rigid_length_tail_bones'],'physics_nodes':r['physics_nodes']}))
