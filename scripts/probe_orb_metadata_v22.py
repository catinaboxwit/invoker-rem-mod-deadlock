import sys,json
from pathlib import Path
sys.path.insert(0,'scripts');from inspect_secondary_motion import read;from runtime_common import parse_kv3
p=json.loads(Path('config/runtime_v22_plan.json').read_text());g=Path(p['game']);hero=read(g/(p['hero_model']+'_c'),'DATA');meta=parse_kv3(hero['m_modelInfo']['m_keyValueText']);print('bones',len(hero['m_modelSkeleton']['m_boneName']));print('particle cfg',meta.get('particle_cfg_list'));print('attachment',[r for r in hero['m_attachments'] if r.get('m_name')=='iv_orb_cluster22'] if 'm_attachments' in hero else 'not top level');print('mesh masks',hero['m_refMeshGroupMasks']);print('metadata keys',meta.keys())
hand=read(g/'particles/invoker_rem/hand22/hand_orbit.vpcf_c','DATA');print('hand config',hand.get('m_controlPointConfigurations'))
