"""Keep the verified delayed idle; replace its angle constraint with native bone flex drivers."""
import json,shutil,re
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize,save
from v23_native import dm,channels,set_layer,sample
old=json.loads((ROOT/'config/runtime_v24_plan.json').read_text());plan=dict(old);plan['version']='0.1.0-runtime-test.25-native-book-driver';plan['content']=old['content'].replace('invoker_rem_book24','invoker_rem_book25');plan['game']=old['game'].replace('invoker_rem_book24','invoker_rem_book25');plan['base']='staging/v24_compiled'
CONTENT=Path(plan['content']);GAME=Path(plan['game']);shutil.copytree(old['content'],CONTENT,dirs_exist_ok=True);shutil.copytree(old['game'],GAME,dirs_exist_ok=True)
text=(CONTENT/plan['hero_model']).read_text();doc=parse_kv3(text);nodes=doc['rootNode']['children'];constraints=next(n for n in nodes if n['_class']=='AnimConstraintList')['children'];constraints[:]=[c for c in constraints if not c.get('m_sMorphChannelName','').startswith('iv_book_open_')]
driver={'_class':'DriverBone','m_boneName':'tail_8','m_controls':[{'m_nBoneComponent':'MODEL_BONE_FLEX_TZ','m_flexController':f'iv_book_open_{i+1:02}','m_flMin':40.+i,'m_flMax':41.+i} for i in range(8)]}
# This editor's DriverBone node is a Skeleton helper, not a flex-driver
# definition. The native PermModelData driver is added after compilation.
out=text.splitlines()[0]+'\n'+serialize(doc)+'\n';out=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',out);(CONTENT/plan['hero_model']).write_text(out)
for row in plan['clips']:
 ref=ROOT/'assets/v24_reference/deadlock/models/heroes_wip/familiar/clips';d=dm.load(str(ref/(row['name']+'.dmx')));ch=channels(d);c=ch[('tail_8','position')];times=[float(t) for t in c['log']['layers'][0]['times']];values=[]
 for t in times:
  p=sample(c,t).copy();u=1. if row['name']=='out_of_combat_stand_idle' else np.clip((t-.5)/.6,0,1);p[2]=40+8*u;values.append(p)
 set_layer(c,values);d.write(str(CONTENT/row['dmx']),'binary',9)
(ROOT/'config/runtime_v25_plan.json').write_text(json.dumps(plan,indent=2));(ROOT/'config/v25_native_book_driver.json').write_text(json.dumps(driver,indent=2));print('PREPARED native translation-to-flex driver; same delayed idle and geometry')
