"""Recess only the lower rear shirt/leather belt; preserve accepted88 physics."""
import copy,json,shutil,textwrap
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from v23_native import dm,transform
from lower_back_fit89 import deform

old=json.loads((ROOT/'config/runtime_v88_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13'
p.pop('compiled_physics_patch',None)
p.update(version='0.1.0-runtime-test.89-lower-back-clearance',base='staging/v88_compiled',payload='staging/v89_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_lowback89'),game=str(sdk/'game/citadel_addons/invoker_rem_lowback89'),compiled_physics_preserve_build=88)
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True)
normal_code=(ROOT/'scripts/author_shirt_pocket78.py').read_text();normal_code=normal_code[normal_code.index(' # Weld equal'):normal_code.index(' if not affected:')]
exec('def smooth_normals(mesh,state,before,after,changed,pi,ni,triangles):\n'+textwrap.indent(textwrap.dedent(normal_code),' '))
records=[];depth=.045
for key,meshname in (('hero_dmx','Invoker_Body'),('belt_dmx','Leather_Belt50')):
    d=dm.load(str(content/p[key]));mesh=next(e for e in d.elements if e.type=='DmeMesh' and e.name==meshname);dag=next(e for e in d.elements if e.type=='DmeDag' and e.get('shape')==mesh);matrix=transform(dag['transform']);inverse=np.linalg.inv(matrix)
    model=next(e for e in d.elements if e.type=='DmeModel');names=[j.name for j in model['jointList']];allowed=set();triangles=[]
    for fs in mesh['faceSets']:
        face=[]
        for corner in fs['faces']:
            if corner>=0:face.append(int(corner));continue
            if fs['material']['mtlName'].removesuffix('.vmat').endswith('/invoker_kid_body'):allowed.update(int(mesh['currentState']['position$0Indices'][i]) for i in face)
            for j in range(1,len(face)-1):triangles.append([face[0],face[j],face[j+1]])
            face=[]
    triangles=np.array(triangles);seen=set();changed_ref=None
    for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
        if id(state) in seen:continue
        seen.add(id(state));before=np.array(state['position$0']);native=(matrix@np.c_[before,np.ones(len(before))].T).T[:,:3]*.0254
        ids=np.array(state['blendindices$0']).reshape(-1,int(state['jointCount']));weights=np.array(state['blendweights$0']).reshape(ids.shape)
        support=np.array([sum(float(w) for j,w in zip(ii,ww) if names[int(j)] in ('pelvis','spine_0','spine_1','spine_2','spine_3','neck_0')) for ii,ww in zip(ids,weights)])
        wanted=deform(native,depth,support);active=np.array([i in allowed for i in range(len(before))]);wanted[~active]=native[~active]
        changed=np.flatnonzero(np.linalg.norm(wanted-native,axis=1)>1e-9);assert len(changed)>0
        after=before.copy();after[changed]=(inverse@np.c_[wanted[changed]/.0254,np.ones(len(changed))].T).T[:,:3]
        pi=np.array(state['position$0Indices']);ni=np.array(state['normal$0Indices']);state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in after],dm.Vector3)
        smooth_normals(mesh,state,before,after,changed,pi,ni,triangles)
        if changed_ref is None:changed_ref=changed;original=native;final=wanted
        for delta in mesh.get('deltaStates',[]):
            assert not set(delta.get('position$0Indices',[]))&set(changed),(meshname,delta.name)
    d.write(str(content/p[key]),'binary',9)
    displacement=np.linalg.norm(final-original,axis=1)[changed_ref]
    records.append({'mesh':meshname,'source_key':key,'source_vertex_ids':changed_ref.tolist(),'body_mesh_to_model':matrix.tolist(),'maximum_recess_cm':float(displacement.max()*100),'displacement_cm_p50_p95_max':(np.quantile(displacement,[.5,.95,1])*100).tolist(),'region_bounds_native_cm':[(original[changed_ref].min(0)*100).tolist(),(original[changed_ref].max(0)*100).tolist()]})
shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v89_plan.json').write_text(json.dumps(p,indent=2));out=ROOT/'reports/build89';out.mkdir(exist_ok=True)
(out/'authoring.json').write_text(json.dumps({'base_build':88,'user_confirmed_native88_stable':True,'maximum_added_recess_cm':4.5,'edit_type':'baked rest-mesh positions and corresponding existing normals; no runtime deformation','meshes':records,'all_source_cloth_guards_cages_and_cape_exact88':True,'all_skin_weights_uvs_topology_and_facial_morph_deltas_unchanged':True,'front_buckle_and_hanging_ends_unchanged':True,'native_game_tested':False},indent=2))
print('AUTHORED89',[(r['mesh'],len(r['source_vertex_ids'])) for r in records],'source vertices; no new guards or triangles')
