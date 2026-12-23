import json,subprocess,collections
from runtime_common import ROOT,parse_kv3
cli=ROOT/'tools/cli/Source2Viewer-CLI.exe'
vpk=r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'
addon=ROOT.parent/'tools/Reduced_CSDK_13/game/citadel_addons/invoker_rem'
out=ROOT/'assets/rem/patch_20261105/graphs';out.mkdir(exist_ok=True)
paths=json.loads((ROOT/'config/runtime_graph_paths.json').read_text())
result=[]
def read(p):
    raw=subprocess.check_output([str(cli),'-i',str(p),'-b','DATA'],encoding='utf-8')
    return parse_kv3(raw.split('--- Data for block "DATA" ---')[1])
for original,modpath in paths.items():
    local=out/(original.split('/')[-1]+'_c')
    if not local.exists():subprocess.run([str(cli),'-i',vpk,'-f',original+'_c','-o',str(local)],capture_output=True,check=True)
    a,b=read(local),read(addon/(modpath+'_c'))
    ca=collections.Counter(n['_class'] for n in a['m_nodes']);cb=collections.Counter(n['_class'] for n in b['m_nodes'])
    masks=lambda d: [(n['_class'],{k:v for k,v in n.items() if 'mask' in k.lower() or 'weight' in k.lower()}) for n in d['m_nodes'] if 'Mask' in n['_class'] or 'Layer' in n['_class']]
    result.append({'original':original,'mod':modpath,'original_counts':ca,'compiled_counts':cb,'original_masks':masks(a),'compiled_masks':masks(b)})
    print(original.split('/')[-1], 'classdiff',dict(cb-ca),dict(ca-cb),flush=True)
(ROOT/'reports/v7_graph_compare.json').write_text(json.dumps(result,indent=2))
