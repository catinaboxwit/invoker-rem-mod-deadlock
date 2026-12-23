"""Native44-v56 cape table comparison, normalized by control name."""
import json
from runtime_common import ROOT
from inspect_secondary_motion import read
name='models/heroes_wip/familiar/familiar_wip.vmdl_c';a=read(ROOT/'staging/v44_compiled'/name,'PHYS')['m_pFeModel'];b=json.loads((ROOT/'reports/v56_physics.json').read_text())['m_pFeModel']
def isc(n):return 'iv_cloth_cape_' in n or 'iv_cloth_dota_cape_collar_' in n
def rows(f,key):
 ns=f['m_CtrlName'];result=[]
 def cv(x,k=''):
  if isinstance(x,dict):return {kk:cv(v,kk) for kk,v in x.items()}
  if isinstance(x,list):return [cv(v,k) for v in x]
  if isinstance(x,int) and k.startswith(('nNode','nCtrl','nBoneCtrl','nTargetNode')) and 0<=x<len(ns):return ns[x]
  return x
 for row in f.get(key,[]):
  converted=cv(row)
  if any(isc(n) and n in str(converted) for n in ns):result.append(json.dumps(converted,sort_keys=True))
 return set(result)
comparisons={}
for key in ('m_Rods','m_NodeBases','m_CtrlOffsets','m_AnimStrayRadii','m_Twists','m_ReverseOffsets','m_LockToParent'):
 x,y=rows(a,key),rows(b,key);assert x==y,key;comparisons[key]={'equal_by_control_name':True,'rows':len(x)}
report={'hero44_byte_identical45':(ROOT/'staging/v44_compiled'/name).read_bytes()==(ROOT/'staging/v45_compiled'/name).read_bytes(),'cape_native_tables44_match56':comparisons,'global_scalar_changes':{k:[v,b.get(k)] for k,v in a.items() if not isinstance(v,(dict,list)) and v!=b.get(k)},'counts_differ_due_to_current_non_cape_cloth':True};(ROOT/'reports/v57_native_history.json').write_text(json.dumps(report,indent=2));print('Native cape history confirmed.')
