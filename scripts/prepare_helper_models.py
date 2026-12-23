"""Retain helper attachment/animation metadata while swapping its geometry."""
import json,shutil,re,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3,save
variants={'npc':('models/abilities/familiar/familiar_helper_npc.vmdl','npc/familiar_helper_npc.vmdl'),
          'attached':('models/abilities/familiar/familiar_helper_attached.vmdl','attached/familiar_helper_attached.vmdl'),
          'ui':('models/heroes_wip/familiar/helper/familiar_helper_hero_select.vmdl','ui/familiar_helper_hero_select.vmdl')}
rows=[]
for variant,(target,source) in variants.items():
    original=ROOT/'assets/rem/helper'/source;doc=parse_kv3(original.read_text());nodes=doc['rootNode']['children']
    if variant=='attached' and (ROOT/'config/runtime_recovery.json').exists():
        current=ROOT/'assets/rem/patch_20261105/helper_attached/familiar_helper_attached.vmdl'
        fresh=parse_kv3(current.read_text(encoding='utf-8-sig'))['rootNode']['children']
        for kind in ('AttachmentList','GameDataList'):
            replacement=next((n for n in fresh if n['_class']==kind),None)
            if replacement:
                nodes[:]=[n for n in nodes if n['_class']!=kind];nodes.append(replacement)
        binary=current.parent/'current.vmdl_c';cli=ROOT/'tools/cli/Source2Viewer-CLI.exe'
        if not binary.exists():
            subprocess.run([str(cli),'-i',r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk','-f',target+'_c','-o',str(binary)],capture_output=True,check=True)
        raw=subprocess.check_output([str(cli),'-i',str(binary),'-b','DATA'],encoding='utf-8').split('--- Data for block "DATA" ---')[1]
        data=parse_kv3(re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),raw,flags=re.S))
        metadata=parse_kv3(data['m_modelInfo']['m_keyValueText'])
        gd=next(n for n in nodes if n['_class']=='GameDataList')['children']
        if 'AttachmentCameraData' in metadata:
            gd[:]=[n for n in gd if n.get('game_class')!='AttachmentCameraData']
            gd.append({'_class':'GenericGameData','name':'','game_class':'AttachmentCameraData','game_keys':metadata['AttachmentCameraData']})
    next(n for n in nodes if n['_class']=='RenderMeshList')['children']=[{'_class':'RenderMeshFile','name':'orb_cluster','filename':f'models/invoker_rem/helper_{variant}_orbs.dmx'}]
    nodes[:]=[n for n in nodes if n['_class'] not in ('MaterialGroupList','BodyGroupList','LODGroupList')]
    for n in nodes:
        if n['_class']=='GameDataList':n['children']=[r for r in n['children'] if r.get('game_class')!='particle_cfg']
    if variant=='attached':
        nodes.append({'_class':'BodyGroupList','children':[{'_class':'BodyGroup','name':'helper_visibility','children':[
            {'_class':'BodyGroupChoice','name':'empty_claw','meshes':[]},{'_class':'BodyGroupChoice','name':'orbs','meshes':['orb_cluster']}]}]})
    folder=ROOT/'staging/content'/Path(target).parent;folder.mkdir(parents=True,exist_ok=True)
    for file in original.parent.glob('*.dmx'):shutil.copy2(file,folder/file.name)
    output=ROOT/'staging/content'/target;save(output,doc)
    text=output.read_text();output.write_text(original.read_text().splitlines()[0]+'\n'+text.split('\n',1)[1])
    rows.append({'variant':variant,'source':target,'override':target+'_c','hidden':variant=='attached'})
(ROOT/'config/runtime_helper.json').write_text(json.dumps(rows,indent=2));print('PREPARED three Lil Helper variants; attached form defaults to empty claw')
