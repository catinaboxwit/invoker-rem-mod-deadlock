"""Apply offline capelet attachment fit without modifying accepted89 physics."""
import copy,json,shutil,textwrap
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from v23_native import dm
from capelet_attachment90 import mesh_data

old=json.loads((ROOT/'config/runtime_v89_plan.json').read_text());p=copy.deepcopy(old);sdk=ROOT.parent/'tools/Reduced_CSDK_13';p.update(version='0.1.0-runtime-test.90-capelet-attachments',base='staging/v89_compiled',payload='staging/v90_compiled',content=str(sdk/'content/citadel_addons/invoker_rem_capelet90'),game=str(sdk/'game/citadel_addons/invoker_rem_capelet90'),compiled_physics_preserve_build=89)
source,content=Path(old['content']),Path(p['content']);shutil.copytree(source,content,dirs_exist_ok=True);d=dm.load(str(content/p['hero_dmx']));meshes={m.name:m for m in d.elements if m.type=='DmeMesh'};fit=np.load(ROOT/'reports/build90/attachment_fit.npz');search=json.loads((ROOT/'reports/build90/attachment_search.json').read_text());records=[]
normal_code=(ROOT/'scripts/author_shirt_pocket78.py').read_text();normal_code=normal_code[normal_code.index(' # Weld equal'):normal_code.index(' if not affected:')]
exec('def smooth_normals(mesh,state,before,after,changed,pi,ni,triangles):\n'+textwrap.indent(textwrap.dedent(normal_code),' '))
for record in search['parts']:
    name=record['mesh'];mesh=meshes[name];oldpart=mesh_data(mesh);newpos=fit[name+'_positions'];newids=fit[name+'_ids'];newweights=fit[name+'_weights'];delta=newpos-oldpart['positions'];changed=np.flatnonzero(np.linalg.norm(delta,axis=1)>1e-8);weightschanged=np.flatnonzero((newids!=oldpart['ids']).any(1)|(abs(newweights-oldpart['weights'])>1e-7).any(1));assert set(changed)<=set(record['active_source_ids']) and set(weightschanged)<=set(record['active_source_ids'])
    tri=oldpart['faces'];a,b=oldpart['positions'][tri],newpos[tri];na=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);nb=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]);assert (np.linalg.norm(nb,axis=1)>1e-10).all(),name
    reversed_count=int(((na*nb).sum(1)<0).sum());assert reversed_count==0,(name,'reversed relative normals',reversed_count)
    pi=np.array(mesh['currentState']['position$0Indices']);triangles=[]
    for fs in mesh['faceSets']:
        face=[]
        for corner in fs['faces']:
            if corner>=0:face.append(int(corner));continue
            for i in range(1,len(face)-1):triangles.append([face[0],face[i],face[i+1]])
            face=[]
    triangles=np.array(triangles);seen=set()
    for state in [mesh['currentState'],*mesh.get('baseStates',[])]:
        if id(state) in seen:continue
        seen.add(id(state));before=np.array(state['position$0']);after=before+delta/.0254;ni=np.array(state['normal$0Indices']);state['position$0']=dm.make_array([dm.Vector3(v.tolist()) for v in after],dm.Vector3);state['blendindices$0']=dm.make_array(newids.flatten().tolist(),int);state['blendweights$0']=dm.make_array(newweights.flatten().tolist(),float);smooth_normals(mesh,state,before,after,changed,pi,ni,triangles)
    records.append({'mesh':name,'position_changed_ids':changed.tolist(),'weights_changed_ids':weightschanged.tolist(),'active_source_ids':record['active_source_ids'],'max_displacement_cm':float(np.linalg.norm(delta,axis=1).max()*100),'max_abs_xyz_change_cm':(abs(delta).max(0)*100).tolist(),'source_degenerate_or_reversed_triangles':0,'pose_rows':record['pose_rows']})
d.write(str(content/p['hero_dmx']),'binary',9);shutil.copytree(ROOT/p['base'],Path(p['game']),dirs_exist_ok=True);(ROOT/'config/runtime_v90_plan.json').write_text(json.dumps(p,indent=2));(ROOT/'reports/build90/authoring.json').write_text(json.dumps({'base_build':89,'user_confirmed89_looks_great':True,'parts':records,'physics_and_guards_to_be_kept_byte_exact89':True,'new_guards_or_runtime_constraints':0,'offline_fit_pose_samples':search['pose_samples'],'all_non_attachment_meshes_unchanged':True,'native_game_tested':False},indent=2));print('AUTHORED90',[(r['mesh'],len(r['position_changed_ids']),len(r['weights_changed_ids'])) for r in records],'; guards/physics sources unchanged')
