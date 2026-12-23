import json,re,subprocess
from runtime_common import ROOT,parse_kv3
cli=ROOT/'tools/cli/Source2Viewer-CLI.exe';addon=ROOT.parent/'tools/Reduced_CSDK_13/game/citadel_addons/invoker_rem'
def block(path,kind):
 raw=subprocess.check_output([str(cli),'-i',str(path),'-b',kind],encoding='utf-8').split(f'--- Data for block "{kind}" ---')[1]
 raw=re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),raw,flags=re.S)
 return parse_kv3(re.sub(r'#\[.*?\]','[]',raw,flags=re.S))
result=[]
for game,mod in [('assets/rem/patch_20261105/familiar_wip.vmdl_c','models/heroes_wip/familiar/familiar_wip.vmdl_c'),('assets/rem/patch_20261105/helper_attached/current.vmdl_c','models/abilities/familiar/familiar_helper_attached.vmdl_c')]:
 a,b=block(ROOT/game,'DATA'),block(addon/mod,'DATA')
 ak=parse_kv3(a['m_modelInfo']['m_keyValueText']);bk=parse_kv3(b['m_modelInfo']['m_keyValueText'])
 for key in ('CitadelCameraSettings_t','AttachmentCameraData','TaggedSoundSettings_t'):
  if key in ak:assert ak[key]==bk.get(key),(key,ak[key],bk.get(key))
 am,bm=block(ROOT/game,'MDAT'),block(addon/mod,'MDAT')
 aa={r['key']:r['value'] for r in am['m_attachments']};ba={r['key']:r['value'] for r in bm['m_attachments']}
 required={r['attachment_name'] for r in ak['AttachmentCameraData']}|{'aim','camera'}
 required&=aa.keys()
 for name in required:
  assert name in ba,name
  x,y=aa[name],ba[name]
  assert x['m_influenceNames']==y['m_influenceNames'],name
  for key in ('m_vInfluenceOffsets','m_vInfluenceRotations'):
   if key=='m_vInfluenceRotations':
    error=max(min(max(abs(u-v) for u,v in zip(p,q)),max(abs(u+v) for u,v in zip(p,q))) for p,q in zip(x[key],y[key]))
   else:error=max(abs(u-v) for p,q in zip(x[key],y[key]) for u,v in zip(p,q))
   assert error<.001,(name,key)
 result.append({'model':mod,'camera_attachments_checked':sorted(required),'camera_settings_current':True,'tagged_sound_settings_current':True})
report={'passed':True,'models':result,'game_tested':False}
(ROOT/'reports/v7_patch_interface_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
