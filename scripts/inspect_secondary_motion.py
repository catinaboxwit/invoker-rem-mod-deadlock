"""Inspect compiled cloth bindings and settings, without assuming live simulation."""
import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'

def read(path,block):
    raw=subprocess.check_output([str(CLI),'-i',str(path),'-b',block],encoding='utf8').split(f'--- Data for block "{block}" ---')[1]
    raw=re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),raw,flags=re.S)
    return parse_kv3(re.sub(r'#\[.*?\]','[]',raw,flags=re.S))

if __name__=='__main__':
    result={}
    for label,path in [('custom',ROOT/'staging/v12_compiled/models/heroes_wip/familiar/familiar_wip.vmdl_c'),('stock',ROOT/'assets/rem/patch_20261105/familiar_wip.vmdl_c')]:
        data=read(path,'DATA');physics=read(path,'PHYS');cloth=physics['m_pFeModel'];names=cloth.get('m_CtrlName',[])
        modelnames=data['m_modelSkeleton']['m_boneName']
        metadata=parse_kv3(data['m_modelInfo']['m_keyValueText'])
        out={'model_info':{k:v for k,v in data['m_modelInfo'].items() if k!='m_keyValueText'},
             'metadata_cloth':{k:v for k,v in metadata.items() if any(s in k.lower() for s in ('cloth','soft','physics'))},
             'physics_keys':list(physics),'cloth_scalars':{k:v for k,v in cloth.items() if not isinstance(v,(list,dict))},
             'cloth_tables':{k:len(v) for k,v in cloth.items() if isinstance(v,list)},
             'cloth_controls_missing_from_model':[n for n in names if n not in modelnames],
             'control_names':names,'model_cloth_flags':{n:data['m_modelSkeleton'].get('m_nFlag',[None]*len(modelnames))[i] for i,n in enumerate(modelnames) if n.startswith(('iv_cloth_','iv_drag_'))}}
        for key in ('m_CtrlOffsets','m_CtrlOsOffsets','m_NodeIntegrator','m_AnimStrayRadii','m_CtrlLocalOffsets','m_CtrlMatrices','m_InitPose','m_NodeBases','m_ClothStates'):
            out[key]=cloth.get(key)
        result[label]=out
        (ROOT/f'reports/secondary_motion_{label}_physics.json').write_text(json.dumps(physics,indent=2))
        (ROOT/f'reports/secondary_motion_{label}_model.json').write_text(json.dumps(data,indent=2))
    (ROOT/'reports/secondary_motion_inspection.json').write_text(json.dumps(result,indent=2))
    for tag,d in result.items():
        print(tag,json.dumps({k:v for k,v in d.items() if k in ('cloth_scalars','cloth_tables','metadata_cloth','model_cloth_flags')},indent=2))
