"""Apply supported native PHYS solver parameters omitted by CSDK13's folder handling."""
import copy,json,re,struct,subprocess
from pathlib import Path
from runtime_common import ROOT,parse_kv3
from inspect_secondary_motion import CLI
from kv3_resource_writer import blocks,encode
p=json.loads((ROOT/'config/runtime_v40_plan.json').read_text());path=Path(p['game'])/(p['hero_model']+'_c');blob=path.read_bytes();version,rows=blocks(blob);raw=subprocess.check_output([str(CLI),'-i',str(path),'-b','PHYS'],encoding='utf8').split('--- Data for block "PHYS" ---')[1];binary=[]
def take_blob(m):
 binary.append(bytes.fromhex(m[1]));return json.dumps('__V40_PHYS_BLOB_'+str(len(binary)-1))
raw=re.sub(r'#\[(.*?)\]',take_blob,raw,flags=re.S)
raw=re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),raw,flags=re.S);data=parse_kv3(raw)
def restore(v):
 if isinstance(v,dict):return {k:restore(x) for k,x in v.items()}
 if isinstance(v,list):return [restore(x) for x in v]
 if isinstance(v,str) and v.startswith('__V40_PHYS_BLOB_'):return binary[int(v.split('_')[-1])]
 return v
data=restore(data);before=copy.deepcopy(data);fe=data['m_pFeModel'];fe['m_flAddWorldCollisionRadius']=.15;fe['m_nExtraIterations']=4;fe['m_nDynamicNodeFlags']|=0xF0000
for row in fe['m_WorldCollisionParams']:row.update(flWorldFriction=.05,flGroundFriction=.15)
out=bytearray(struct.pack('<IHHII',0,12,version,8,len(rows))+bytes(12*len(rows)))
for i,(tag,old) in enumerate(rows):
 while len(out)%8:out.append(0)
 block=encode(data,old[4:20]) if tag==b'PHYS' else old;at=16+i*12;struct.pack_into('<4sII',out,at,tag,len(out)-(at+4),len(block));out.extend(block)
struct.pack_into('<I',out,0,len(out));path.write_bytes(out)
from inspect_secondary_motion import read
def strip_blobs(v):
 if isinstance(v,bytes):return []
 if isinstance(v,dict):return {k:strip_blobs(x) for k,x in v.items()}
 if isinstance(v,list):return [strip_blobs(x) for x in v]
 return v
assert read(path,'PHYS')==strip_blobs(data)
roundtrip_raw=subprocess.check_output([str(CLI),'-i',str(path),'-b','PHYS'],encoding='utf8').split('--- Data for block \"PHYS\" ---')[1]
assert [bytes.fromhex(x) for x in re.findall(r'#\[(.*?)\]',roundtrip_raw,re.S)]==binary
(ROOT/'reports/v40_solver_patch.json').write_text(json.dumps({'passed':True,'extra_world_margin_source_units':.15,'extra_solver_iterations':4,'world_hulls_meshes_capsules_spheres_enabled':True,'source_element_binary_blobs_preserved':True,'world_friction':.05,'ground_friction':.15,'other_physics_fields_preserved':True},indent=2));(ROOT/'reports/v40_compiled_physics.json').write_text(json.dumps(strip_blobs(data),indent=2));(ROOT/'reports/v40_compiled_model.json').write_text(json.dumps(read(path,'DATA'),indent=2));print('NATIVE PHYS PARAMETERS VERIFIED')
