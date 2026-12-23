import json,re,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3,walk
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
out={}
for tag,path in [('stock',ROOT/'assets/rem/v9_clip_templates/weapon_run_n.vnmclip_c'),('v10',ROOT/'staging/v10_compiled/models/heroes_wip/familiar/clips/weapon_run_n.vnmclip_c')]:
    raw=subprocess.check_output([str(CLI),'-i',str(path),'-b','DATA'],encoding='utf8').split('--- Data for block "DATA" ---')[1]
    d=parse_kv3(re.sub(r'#\[.*?\]','[]',raw,flags=re.S))
    out[tag]={k:v for k,v in d.items() if k not in ('m_compressedPoseData','m_boneStaticOffsets','m_boneCompressionSettings','m_compressedPoseOffsets','m_floatChannelData')}
    for k,v in list(out[tag].items()):
        if isinstance(v,list) and len(v)>20:out[tag][k]={'length':len(v),'first':v[:2]}
graphs={}
for file in (ROOT/'assets/rem/runtime_graphs').glob('*.vnmgraph'):
    doc=parse_kv3(file.read_text())
    relevant=[]
    for graph in walk(doc):
        if graph.get('_class')!='CNmGraphDocFlowGraph':continue
        nodes={n['m_ID']:n for n in graph.get('m_nodes',[]) if 'm_ID' in n}
        for n in nodes.values():
            kind=n['_class']
            if ('Speed' in kind or 'Velocity' in kind or ('ClipNode' in kind and 'weapon_run_n.vnmclip' in str(n))):
                inputs=[nodes.get(c['m_fromNodeID'],{}) for c in graph.get('m_connections',[]) if c['m_toNodeID']==n['m_ID']]
                relevant.append({'node':n,'inputs':[{'class':a.get('_class'),'name':a.get('m_name'),'value':{k:v for k,v in a.items() if k not in ('m_pChildGraph','m_pSecondaryGraph','m_inputPins','m_outputPins')}} for a in inputs]})
    if relevant:graphs[file.name]=relevant
(ROOT/'reports/motion_contract_inspection.json').write_text(json.dumps({'clips':out,'graphs':graphs},indent=2))
print(json.dumps({'clips':out,'graph_files':{k:len(v) for k,v in graphs.items()}},indent=2))
