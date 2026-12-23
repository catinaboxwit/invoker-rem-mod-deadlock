"""Isolate the successful v15 model, double body mass, and prepare one additive firing slot."""
import json,re,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize,save,walk
SDK=ROOT.parent/'tools/Reduced_CSDK_13';BASE=SDK/'content/citadel_addons/invoker_rem_native15'
CONTENT=SDK/'content/citadel_addons/invoker_rem_shot16';GAME=SDK/'game/citadel_addons/invoker_rem_shot16'
MODEL='models/heroes_wip/familiar/familiar_wip.vmdl'
if not CONTENT.exists():shutil.copytree(BASE,CONTENT)
for file in (ROOT/'staging/v15_compiled').rglob('*_c'):
    target=GAME/file.relative_to(ROOT/'staging/v15_compiled');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
text=(BASE/MODEL).read_text();doc=parse_kv3(text)
chain=next(n for n in walk(doc) if n.get('_class')=='ClothChain' and n.get('name')=='dragon_native_volumetric_tail')
body=chain['chain']['joints'][-1];assert body['joint_name']=='iv_tail_skin_0' and body['mass']==8.
# This toolchain's effective generated-support mass changed quadratically in
# the measured 8->16 probe. Calibrate against compiled inverse masses below.
body['mass']=8.*2.**.5
output=text.splitlines()[0]+'\n'+serialize(doc)+'\n';output=re.sub(r'(?<!resource:)"(scripts/tagged_sounds/[^"\n]+)"',r'resource:"\1"',output)
(CONTENT/MODEL).write_text(output)
stock_source=SDK/'content/citadel_addons/invoker_rem_v10/models/heroes_wip/familiar'
for name in ('familiar.vnmskel','familiar.dmx'):
    target=CONTENT/'models/heroes_wip/familiar'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(stock_source/name,target)
clip=parse_kv3((ROOT/'assets/rem/v9_clip_templates/shoot_idle.vnmclip').read_text())
clip['m_sourceFilename']='models/invoker_rem/v16/shoot_persona_overlay.dmx'
clip['m_additiveType']='RelativeToFrame'
clip['m_additiveBaseFilename']=''
save(CONTENT/'models/heroes_wip/familiar/clips/shoot_idle.vnmclip',clip)
plan={'content':str(CONTENT),'game':str(GAME),'version':'0.1.0-runtime-test.16-heavy-dragon-persona-shot',
      'body_mass_before':8.,'body_mass_after':body['mass'],'target_effective_body_mass_ratio':2.,'source_action':'Invoker_Ranged_01','source_sequence':'attack_anim',
      'overlay_strength':.65,'frames':16,'fps':30,'duration':.5,
      'clip_override':'models/heroes_wip/familiar/clips/shoot_idle.vnmclip',
      'dmx':'models/invoker_rem/v16/shoot_persona_overlay.dmx','stock_clip_composed':True,
      'new_graph_overrides':0,'sampling_skeleton_override':False}
(ROOT/'config/runtime_v16_plan.json').write_text(json.dumps(plan,indent=2))
print(json.dumps(plan,indent=2))
