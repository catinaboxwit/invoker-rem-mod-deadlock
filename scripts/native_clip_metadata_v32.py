"""Keep the live game's animation metadata around CSDK-authored pose bytes."""
import re,json,subprocess,copy,hashlib
from pathlib import Path
from runtime_common import parse_kv3,ROOT
from inspect_secondary_motion import CLI
from kv3_resource_writer import blocks,encode,replace_data

def exact(path):
 text=subprocess.check_output([str(CLI),'-i',str(path),'-b','DATA'],encoding='utf8').split('--- Data for block "DATA" ---')[1];binary=[]
 text=re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),text,flags=re.S)
 def blob(m):
  binary.append(bytes.fromhex(m[1]));return json.dumps('__BINARY_V32_'+str(len(binary)-1))
 text=re.sub(r'#\[(.*?)\]',blob,text,flags=re.S);annotations=set(re.findall(r'\b(\w+):(?=")',text));assert annotations<= {'resource'},annotations;resources={json.loads('"'+s+'"') for s in re.findall(r'resource:"((?:\\.|[^"\\])*)"',text)};d=parse_kv3(text)
 def restore(v):
  if isinstance(v,dict):return {k:restore(x) for k,x in v.items()}
  if isinstance(v,list):return [restore(x) for x in v]
  if isinstance(v,str) and v.startswith('__BINARY_V32_'):return binary[int(v.split('_')[-1])]
  return v
 return restore(d),resources

def graft(original,compiled):
 a,resources=exact(original);b,br=exact(compiled);assert br<=resources
 for k in ('m_nNumFrames','m_bIsAdditive','m_skeleton','m_modelSpaceSamplingChain','m_modelSpaceBoneSamplingIndices'):assert a[k]==b[k],k
 assert abs(a['m_flDuration']-b['m_flDuration'])<.00021
 out=copy.deepcopy(a)
 for k in ('m_compressedPoseData','m_trackCompressionSettings','m_compressedPoseOffsets'):out[k]=b[k]
 native=Path(original).read_bytes();data=next(v for k,v in blocks(native)[1] if k==b'DATA');payload=replace_data(native,encode(out,data[4:20],resources));Path(compiled).write_bytes(payload);check,rr=exact(compiled);assert check==out and rr==resources
 return {'native_event_count':len(a['m_events']),'pose_sha256':hashlib.sha256(out['m_compressedPoseData']).hexdigest(),'native_events_sync_root_float_channels_and_duration_retained':True}
