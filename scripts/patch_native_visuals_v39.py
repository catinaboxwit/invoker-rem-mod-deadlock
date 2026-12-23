"""Edit native particle DATA only, retaining every native motion/provider field."""
import copy,json,re,struct,subprocess,colorsys
from pathlib import Path
from runtime_common import ROOT,walk
from inspect_secondary_motion import read,CLI
from kv3_resource_writer import blocks,encode
p=json.loads((ROOT/'config/runtime_v39_plan.json').read_text());game=Path(p['game']);reference=ROOT/'assets/v39_reference/deadlock';template=game/(p['page_renderer_template']+'_c');renderer=read(template,'DATA')['m_Renderers'][0];trows=blocks(template.read_bytes())[1]
def refs(raw):
 offset,count=struct.unpack_from('<II',raw);result=[]
 for i in range(count):
  at=offset+16*i;id,relative=struct.unpack_from('<QI',raw,at);start=at+8+relative;end=raw.index(0,start);result.append((id,raw[start:end].decode()))
 return result
def rerl(rows):
 out=bytearray(struct.pack('<II',8,len(rows))+bytes(16*len(rows)))
 for i,(id,name) in enumerate(rows):
  at=8+16*i;struct.pack_into('<QII',out,at,id,len(out)-(at+8),0);out.extend(name.encode()+b'\0')
 return bytes(out)
extra=[x for tag,b in trows if tag==b'RERL' for x in refs(b) if x[1]==p['page_model']];assert len(extra)==1
def write_native(source,target,data,additional=()):
 blob=source.read_bytes();version,rows=blocks(blob);olddata=next(b for tag,b in rows if tag==b'DATA');raw=subprocess.check_output([str(CLI),'-i',str(source),'-b','DATA'],encoding='utf8');resource_strings={json.loads('"'+s+'"') for s in re.findall(r'(?:resource|resource_name):"((?:\\.|[^"\\])*)"',raw)}|{name for id,name in additional};newdata=encode(data,olddata[4:20],resource_strings);out=bytearray(struct.pack('<IHHII',0,12,version,8,len(rows))+bytes(12*len(rows)))
 for i,(tag,old) in enumerate(rows):
  while len(out)%8:out.append(0)
  block=newdata if tag==b'DATA' else old
  if tag==b'RERL' and additional:
   merged=dict(refs(old));merged.update(additional);block=rerl(list(merged.items()))
  at=16+i*12;struct.pack_into('<4sII',out,at,tag,len(out)-(at+4),len(block));out.extend(block)
 struct.pack_into('<I',out,0,len(out));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(out);assert read(target,'DATA')==data
changes=[]
for name in p['feather_particles']:
 source=reference/(name+'_c');data=read(source,'DATA');before=copy.deepcopy(data);count=0
 for i,row in enumerate(data.get('m_Renderers',[])):
  if any(isinstance(v,str) and v.endswith('/feather_01.vtex') for node in walk(row) for v in node.values()):data['m_Renderers'][i]=copy.deepcopy(renderer);count+=1
 assert count==1,name;write_native(source,game/(name+'_c'),data,extra);after=copy.deepcopy(data);after['m_Renderers']=before['m_Renderers'];assert after==before;changes.append({'path':name,'edit':'feather renderer only','native_motion_emitters_operators_lifetimes_unchanged':True})
purple=p['purple_rgb']
def tint(old):
 # Keep native brightness variation and alpha, replace only hue/saturation.
 rgb=old[:3];value=max(rgb)/255.;factor=value if max(rgb)>0 else 0.;new=[round(v*factor) for v in purple];return new+old[3:]
for name in p['core_color_particles']:
 source=reference/(name+'_c');data=read(source,'DATA');colors=0
 for node in walk(data):
  for k,v in list(node.items()):
   if k in ('m_ConstantColor','m_ColorMin','m_ColorMax','m_ColorFade') and isinstance(v,list) and len(v) in (3,4):node[k]=tint(v);colors+=1
 if colors==0:
  # The model renderer receives a neutral tint so the actual gold/purple
  # materials, rather than a green particle tint, determine its appearance.
  data['m_ConstantColor']=[255,255,255,255];colors=1
 write_native(source,game/(name+'_c'),data);changes.append({'path':name,'edit':'color only','color_fields':colors})
(ROOT/'reports/v39_native_particle_patch.json').write_text(json.dumps({'passed':True,'particle_edits':changes,'page_renderer':renderer,'native_motion_preserved_without_CSDK_recompilation':True,'rerl_ids_merged_from_compiled_page_template':extra,'purple_srgb':purple},indent=2));print('PATCHED',len(changes),'native particle resources; all round-trips pass')
