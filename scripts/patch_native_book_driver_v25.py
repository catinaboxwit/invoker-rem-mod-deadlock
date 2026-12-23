"""Install the native PermModelData bone flex driver, then verify all other data."""
import json,re,struct,subprocess
from pathlib import Path
from runtime_common import ROOT
from inspect_secondary_motion import read
from kv3_resource_writer import encode,blocks,replace_data
plan=json.loads((ROOT/'config/runtime_v25_plan.json').read_text());p=Path(plan['game'])/(plan['hero_model']+'_c');original=p.read_bytes();d=read(p,'DATA');d['m_modelInfo']['m_keyValueText']=d['m_modelInfo']['m_keyValueText'].strip();old=json.loads(json.dumps(d))
def token(name):
 b=name.lower().encode();h=0x31415926^len(b);m=0x5bd1e995;i=0
 while i+4<=len(b):
  k=struct.unpack_from('<I',b,i)[0];k=k*m&0xffffffff;k^=k>>24;k=k*m&0xffffffff;h=(h*m&0xffffffff)^k;i+=4
 if i<len(b):h=((h^int.from_bytes(b[i:],'little'))*m)&0xffffffff
 h^=h>>13;h=h*m&0xffffffff;return h^(h>>15)
driver={'m_boneName':'tail_8','m_boneNameToken':token('tail_8'),'m_controls':[{'m_nBoneComponent':'MODEL_BONE_FLEX_TZ','m_flexController':f'iv_book_open_{i+1:02}','m_flexControllerToken':token(f'iv_book_open_{i+1:02}'),'m_flMin':40.+i,'m_flMax':41.+i} for i in range(8)]}
d['m_boneFlexDrivers']=[driver];index=d['m_modelSkeleton']['m_boneName'].index('tail_8');d['m_modelSkeleton']['m_nFlag'][index]|=4;d['m_modelInfo']['m_nFlags']|=0x200000
raw=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(p),'-b','DATA'],encoding='utf8');resource_strings={json.loads('"'+s+'"') for s in re.findall(r'resource:"((?:\\.|[^"\\])*)"',raw)}
olddata=next(b for tag,b in blocks(original)[1] if tag==b'DATA');newdata=encode(d,olddata[4:20],resource_strings);p.write_bytes(replace_data(original,newdata));parsed=read(p,'DATA');parsed['m_modelInfo']['m_keyValueText']=parsed['m_modelInfo']['m_keyValueText'].strip();assert parsed==d
aftertext=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(p),'-b','DATA'],encoding='utf8');assert {json.loads('"'+s+'"') for s in re.findall(r'resource:"((?:\\.|[^"\\])*)"',aftertext)}==resource_strings
for (tag,b),(ntag,n) in zip(blocks(original)[1],blocks(p.read_bytes())[1]):
 assert tag==ntag
 if tag!=b'DATA':assert b==n,tag
check=json.loads(json.dumps(parsed));check['m_boneFlexDrivers']=old['m_boneFlexDrivers'];check['m_modelSkeleton']['m_nFlag'][index]=old['m_modelSkeleton']['m_nFlag'][index];check['m_modelInfo']['m_nFlags']=old['m_modelInfo']['m_nFlags'];assert check==old
(ROOT/'reports/v25_native_driver_patch.json').write_text(json.dumps({'passed':True,'native_driver':driver,'animation_driven_flex_flag':2097152,'guide_flex_driver_flag':4,'all_other_DATA_values_unchanged':True,'all_non_DATA_resource_blocks_byte_identical':True,'resource_string_annotations_preserved':sorted(resource_strings),'live_game_tested':False},indent=2));print('NATIVE DRIVER INSTALLED AND ROUNDTRIP VERIFIED')
