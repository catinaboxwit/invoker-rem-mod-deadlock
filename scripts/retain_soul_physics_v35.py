"""Keep native collision bytes with the replacement's unchanged joint1 frame."""
import json,struct
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import blocks
p=json.loads((ROOT/'config/runtime_v35_plan.json').read_text());old=ROOT/'assets/v34_reference/deadlock'/(p['container_model']+'_c');new=Path(p['game'])/(p['container_model']+'_c');a=read(old,'DATA');b=read(new,'DATA')
for key in ('m_boneName','m_nParent','m_nFlag','m_bonePosParent','m_boneRotParent','m_boneScaleParent'):assert a['m_modelSkeleton'][key]==b['m_modelSkeleton'][key],key
for key in a['m_modelInfo']:
 if key!='m_keyValueText':assert a['m_modelInfo'][key]==b['m_modelInfo'][key],key
native=next(data for tag,data in blocks(old.read_bytes())[1] if tag==b'PHYS');version,rows=blocks(new.read_bytes());assert sum(tag==b'PHYS' for tag,_ in rows)==1;out=bytearray(struct.pack('<IHHII',0,12,version,8,len(rows)));out.extend(bytes(12*len(rows)))
for i,(tag,data) in enumerate(rows):
 while len(out)%8:out.append(0)
 data=native if tag==b'PHYS' else data;offset=16+i*12;struct.pack_into('<4sII',out,offset,tag,len(out)-(offset+4),len(data));out.extend(data)
struct.pack_into('<I',out,0,len(out));new.write_bytes(out);assert next(data for tag,data in blocks(out)[1] if tag==b'PHYS')==native
print('NATIVE SOUL COLLISION BYTES AND JOINT1 FRAME PRESERVED')
