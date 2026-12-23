"""Check the compiled constraint fields that protect the rendered tail."""
import json,re,subprocess,math
from pathlib import Path
from runtime_common import parse_kv3,walk
ROOT=Path(__file__).resolve().parents[1]
c=json.loads((ROOT/'config/runtime_dragon_drag.json').read_text())
model=Path(r'C:\dev\tools\Reduced_CSDK_13\game\citadel_addons\invoker_rem\models\heroes_wip\familiar\familiar_wip.vmdl_c')
raw=subprocess.check_output([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(model),'-b','DATA'],encoding='utf-8')
embedded=next(b for b in re.findall(r'"""(.*?)"""',raw,re.S) if 'CPointConstraint' in b)
compiled=parse_kv3(embedded)['BoneConstraintList']
source=parse_kv3((ROOT/'staging/content/models/heroes_wip/familiar/familiar_wip.vmdl').read_text())
authored=next(n['children'] for n in walk(source) if n.get('_class')=='AnimConstraintList')
assert len(compiled)==len(authored)==155
data=parse_kv3(re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),raw.split('--- Data for block "DATA" ---')[1],flags=re.S))
skeleton=data['m_modelSkeleton'];names=skeleton['m_boneName'];parents=skeleton['m_nParent']
assert len(names)==c['model_bones']==383
for i,name in enumerate(c['skin_bones']):
    assert names[parents[names.index(name)]]==(c['skin_bones'][i-1] if i else 'hand_L')
for h in c['twist_helpers']:assert names[parents[names.index(h['name'])]]==h['left']
def quat(angles):
    p,y,r=[math.radians(v)/2 for v in angles];cp,sp=math.cos(p),math.sin(p);cy,sy=math.cos(y),math.sin(y);cr,sr=math.cos(r),math.sin(r)
    return [sr*cp*cy-cr*sp*sy,cr*sp*cy+sr*cp*sy,cr*cp*sy-sr*sp*cy,cr*cp*cy+sr*sp*sy]
checked=0
for actual,expected in zip(compiled[21:],authored[21:]):
    typ=expected['_class'].replace('AnimConstraint','')
    if typ not in ('Point','Orient','Aim'):continue
    assert actual['_class']=='C'+typ+'Constraint'
    inputs=[n for n in expected['children'] if n['_class']=='AnimConstraintBoneInput']
    assert len(actual['m_targets'])==len(inputs)
    for a,b in zip(actual['m_targets'],inputs):
        assert abs(a['m_flWeight']-b['weight'])<1e-6
        assert max(abs(x-y) for x,y in zip(a['m_vOffset'],b['relative_origin']))<1e-5
        q=quat(b['relative_angles']);dot=abs(sum(x*y for x,y in zip(q,a['m_qOffset'])))
        assert abs(dot-1)<1e-5,(typ,b,dot)
    if typ=='Aim':
        assert actual['m_nUpType']==3 and actual['m_vUpVector']==[0.,1.,0.]
        assert max(abs(abs(x)-.5) for x in actual['m_qAimOffset'])<1e-5
    checked+=1
assert checked==118
report={'passed':True,'model_bones':383,'main_fixed_length_skin_bones':5,'rigid_ring_helpers':36,'compiled_skin_constraints_checked':checked,
        'position_offsets_weights_and_rotation_offsets_preserved':True,'game_tested':False}
(ROOT/'reports/dragon_v5_compiled_skin_audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
