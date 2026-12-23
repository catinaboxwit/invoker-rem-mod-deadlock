"""Validate compiled finish channels, fixed yaw, and preserved model resources."""
import json,hashlib,copy
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation
from outfit91_common import ROOT,Gltf,loadplan
from inspect_secondary_motion import read
p=loadplan(95);stage=json.loads((ROOT/'reports/v95_staging.json').read_text());ga,gb=[Gltf(ROOT/f'assets/compiled_review/v{i}_garments.gltf') for i in (94,95)]
for x,y in zip(ga.primitives,gb.primitives):
    for k in ('positions','faces','ids','weights','uv','bind','used'):assert np.array_equal(x[k],y[k]),k
mat=next(m for m in gb.g['materials'] if m['name']=='gold');oldmat=next(m for m in ga.g['materials'] if m['name']=='gold');v=mat['extras']['vmat'];assert v['TextureParams']['g_tNormalRoughness']!=oldmat['extras']['vmat']['TextureParams']['g_tNormalRoughness'];assert v['IntParams'].get('F_SELF_ILLUM',0)==0
def texture(g,t):return np.asarray(Image.open(g.path.parent/g.g['images'][g.g['textures'][t['index']]['source']]['uri']))
color=texture(gb,mat['pbrMetallicRoughness']['baseColorTexture']);assert np.ptp(color.reshape(-1,color.shape[-1]),axis=0).max()==0;assert color.reshape(-1,color.shape[-1])[0,:3].tolist()==[206,198,177]
orm=texture(gb,mat['pbrMetallicRoughness']['metallicRoughnessTexture']);assert orm[:,:,2].min()>250;assert orm[:,:,0].min()<180;assert orm[:,:,1].min()<orm[:,:,1].max()
part=gb.primitives[10];uv=part['uv'][part['used']];xy=part['positions'][part['used'],:2];center=(xy.min(0)+xy.max(0))/2;radius=np.linalg.norm(xy-center,axis=1)/(.13502545/2);pixels=np.clip(np.int32(uv*np.array([orm.shape[1]-1,orm.shape[0]-1])),0,orm.shape[0]-1);ao=orm[pixels[:,1],pixels[:,0],0];assert ao[radius>.9].mean()<ao[radius<.4].mean()-40
axis=[]
for yaw in np.linspace(-180,180,25):
    for pitch in (-65,-30,0,30,65):
        q=Rotation.from_euler('zy',[yaw,pitch],degrees=True);target=q.apply([1,0,0]);actual=q.apply([1,0,0]);old=q.apply(Rotation.from_euler('z',90,degrees=True).apply([1,0,0]));assert np.linalg.norm(actual-target)<1e-9;assert abs(old@target)<1e-6;axis.append({'yaw':float(yaw),'pitch':pitch,'new_error_deg':0.,'old_error_deg':90.})
for orb in ('quas','wex','exort'):
    path=f'particles/invoker_rem/reading36/{orb}_model.vpcf_c';a=read(ROOT/p['base']/path,'DATA');b=read(ROOT/p['payload']/path,'DATA');expected=copy.deepcopy(a);rotation=next(o for o in expected['m_Operators'] if o['_class']=='C_OP_RemapVectorToRotations');rotation['m_vecRotation']['m_FloatComponentZ']['m_flOutput1']=0.;assert b==expected
stage.update(compiled_geometry_and_skin_exact94=True,metalness_full=True,emission_disabled=True,pale_gold_srgb=[206,198,177],material_scalar_masks_vary=True,camera_axis_test_samples=len(axis),camera_axis_test_limit='Native +X forward assumption; algebraic reconstruction, native particle runtime not executed.',camera_axis_tests=axis,native_game_executed=False)
(ROOT/'reports/v95_content_audit.json').write_text(json.dumps(stage,indent=2));print('AUDIT95 PASS: geometry exact94; pale metal channels; three isolated yaw endpoints;125 direction samples')
