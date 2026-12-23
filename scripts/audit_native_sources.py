"""Compare native exported skeleton transforms against installed Rem source."""
import importlib.util
import json
import math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('dmxdata',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py')
dm=importlib.util.module_from_spec(spec)
spec.loader.exec_module(dm)
original=dm.load(str(ROOT/'assets/rem/modeldoc/familiar_wip_familiar.dmx'))
exported=dm.load(str(ROOT/'staging/content/models/invoker_rem/invoker_rem_body.dmx'))
def joints(doc):return {e.name.replace('$cloth_','_cloth_'):e for e in doc.elements if e.type=='DmeJoint'}
a,b=joints(original),joints(exported)
assert set(a)<=set(b) and len(a)==283
extra=set(b)-set(a)
cloth_bones={n for n in extra if n.startswith('iv_cloth_')}
drag_bones={n for n in extra if n.startswith('iv_drag_')}
skin_bones={n for n in extra if n.startswith('iv_tail_skin_')}
round_bones={n for n in extra if n.startswith('iv_tail_round_')}
assert extra==cloth_bones|drag_bones|skin_bones|round_bones
assert len(cloth_bones) in (0,52) and len(drag_bones) in (0,7)
assert len(skin_bones) in (0,5)
assert len(round_bones) in (0,36)
position_error=0
angle_error=0
for name in a:
    p,q=a[name]['transform'],b[name]['transform']
    position_error=max(position_error,math.dist(p['position'],q['position']))
    av,bv=p['orientation'],q['orientation']
    dot=abs(sum(x*y for x,y in zip(av,bv)))/(math.sqrt(sum(x*x for x in av))*math.sqrt(sum(x*x for x in bv)))
    angle_error=max(angle_error,2*math.acos(min(1,dot)))
assert position_error<.001,position_error
assert angle_error<.001,angle_error
props={}
for orb in ('quas','wex','exort'):
    data=dm.load(str(ROOT/f'staging/content/models/invoker_rem/orb_{orb}.dmx'))
    count=len(joints(data))
    assert count==7,(orb,count)
    props[orb]=count
result={'original_bone_names_preserved':True,'body_bones':len(b),'added_cloth_bones':len(cloth_bones),'added_drag_bones':len(drag_bones),'fixed_length_skin_bones':len(skin_bones),'twist_skin_helpers':len(round_bones),'maximum_local_position_error_source_units':position_error,
        'name_comparison':'Normalize VRF decompiler $cloth_ to _cloth_ naming.',
        'maximum_local_rotation_error_radians':angle_error,'separate_orb_bones':props,
        'status':'Native skeleton transform audit only; not a compiled or game-tested model.'}
(ROOT/'reports/native_skeleton_audit.json').write_text(json.dumps(result,indent=2))
print('NATIVE SKELETON AUDIT PASSED',json.dumps(result))
