import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import CLI,read
p=ROOT/'assets/startup_audit_20261113/stock/models/heroes_wip/familiar/familiar_wip.vmdl_c';d=read(p,'DATA');text=subprocess.check_output([str(CLI),'-i',str(p),'-b','MDAT'],encoding='utf8');sections=text.split('--- Data for block "MDAT" ---')[1:];assert len(sections)==len(d['m_refLODGroupMasks']);lods={}
for mask,section in zip(d['m_refLODGroupMasks'],sections):
    section=re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),section,flags=re.S);m=parse_kv3(section);draws=[draw for obj in m['m_sceneObjects'] for draw in obj['m_drawCalls']];key=str(mask);r=lods.setdefault(key,{'triangles':0,'draw_calls':0,'vertices_declared':0});r['triangles']+=sum(x['m_nIndexCount']//3 for x in draws);r['draw_calls']+=len(draws);r['vertices_declared']+=sum(x['m_nVertexCount'] for x in draws)
(ROOT/'reports/release96/stock_lods.json').write_text(json.dumps(lods,indent=2));print(lods)
