"""Read-only Dota/Deadlock cape and cloth comparison; evidence stays in project."""
import concurrent.futures,hashlib,json,struct,subprocess
from pathlib import Path
from audit_installed_animation import entries,read_entry
from inspect_secondary_motion import read,CLI
from runtime_common import ROOT

OUT=ROOT/'reports/cape_transfer';OUT.mkdir(exist_ok=True)
DOTA=Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk')
DL=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')
resources={'dota_persona':(DOTA,'models/heroes/invoker_kid/invoker_kid.vmdl_c'),
 'dota_cape':(DOTA,'models/heroes/invoker_kid/invoker_kid_cape.vmdl_c'),
 'dota_shoulder':(DOTA,'models/heroes/invoker_kid/invoker_kid_shoulder.vmdl_c'),
 'dota_sleeves':(DOTA,'models/heroes/invoker_kid/invoker_kid_sleeves.vmdl_c'),
 'rem_stock':(DL,'models/heroes_wip/familiar/familiar_wip.vmdl_c'),
 'rem_alternate':(DL,'models/heroes_wip/familiar/familiar.vmdl_c')}
indices={p:entries(p) for p in (DOTA,DL)}
def inspect(item):
 label,(archive,name)=item;blob=read_entry(archive,indices[archive][name]);path=OUT/(label+'.vmdl_c');path.write_bytes(blob)
 _,_,_,offset,count=struct.unpack_from('<IHHII',blob)
 tags=[struct.unpack_from('<4s',blob,8+offset+12*i)[0].decode() for i in range(count)]
 data=read(path,'DATA');phys=read(path,'PHYS') if 'PHYS' in tags else {}
 (OUT/(label+'_DATA.json')).write_text(json.dumps(data,indent=2));(OUT/(label+'_PHYS.json')).write_text(json.dumps(phys,indent=2))
 fe=phys.get('m_pFeModel') or {}
 return label,{'archive':str(archive),'resource':name,'sha256':hashlib.sha256(blob).hexdigest(),'blocks':tags,
 'model_bones':len(data['m_modelSkeleton']['m_boneName']),'bone_names':data['m_modelSkeleton']['m_boneName'],
 'FE_node_count':fe.get('m_nNodeCount',0),'FE_control_count':len(fe.get('m_CtrlName',[])),
 'FE_static_nodes':fe.get('m_nStaticNodes',0),
 'FE_table_counts':{k:len(v) for k,v in fe.items() if isinstance(v,list)},
 'FE_scalars':{k:v for k,v in fe.items() if not isinstance(v,(dict,list))}}
summary=dict(concurrent.futures.ThreadPoolExecutor(max_workers=3).map(inspect,resources.items()))
for label,folder in [('port43','v43_compiled'),('port59','v59_compiled')]:
 path=ROOT/'staging'/folder/'models/heroes_wip/familiar/familiar_wip.vmdl_c'
 data=read(path,'DATA');phys=read(path,'PHYS');fe=phys.get('m_pFeModel') or {}
 (OUT/(label+'_DATA.json')).write_text(json.dumps(data,indent=2));(OUT/(label+'_PHYS.json')).write_text(json.dumps(phys,indent=2))
 summary[label]={'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'model_bones':len(data['m_modelSkeleton']['m_boneName']),
 'bone_names':data['m_modelSkeleton']['m_boneName'],'FE_node_count':fe.get('m_nNodeCount',0),'FE_control_count':len(fe.get('m_CtrlName',[])),
 'FE_static_nodes':fe.get('m_nStaticNodes',0),'FE_table_counts':{k:len(v) for k,v in fe.items() if isinstance(v,list)},
 'FE_scalars':{k:v for k,v in fe.items() if not isinstance(v,(dict,list))}}
(OUT/'source_inventory.json').write_text(json.dumps(summary,indent=2))
for label,row in summary.items():print(label,json.dumps({k:v for k,v in row.items() if k not in ('bone_names','FE_table_counts','FE_scalars','blocks')}));print('  tables',json.dumps({k:v for k,v in row['FE_table_counts'].items() if v}))
