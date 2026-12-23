import copy,json
from pathlib import Path
from runtime_common import ROOT
from native_clip_metadata_v32 import exact
from kv3_resource_writer import blocks,encode,replace_data
p=json.loads((ROOT/'config/runtime_v40_plan.json').read_text());base=ROOT/p['base'];game=Path(p['game']);source=base/(p['jump_graph']+'_c');data,resources=exact(source);before=copy.deepcopy(data)
for n in data['m_nodes']:
 if n['m_nNodeIdx'] in (39,40):assert n['_class']=='CNmClipNode::CDefinition';n['m_bAllowLooping']=True
old=next(v for k,v in blocks(source.read_bytes())[1] if k==b'DATA');out=game/(p['jump_graph']+'_c');out.write_bytes(replace_data(source.read_bytes(),encode(data,old[4:20],resources)));assert exact(out)[0]==data
(ROOT/'reports/v40_jump_graph_patch.json').write_text(json.dumps({'passed':True,'only_changed_nodes':[39,40],'airborne_looping_enabled':True,'all_transition_conditions_durations_and_control_parameters_unchanged':True},indent=2));print('GRAPH PATCH PASSED')
