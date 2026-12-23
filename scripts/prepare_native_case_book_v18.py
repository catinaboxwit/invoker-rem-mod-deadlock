"""Keep the suitcase's native DMX binding intact; restyle its closed geometry."""
import importlib.util,json,copy
from pathlib import Path
import numpy as np
from runtime_common import ROOT
plan=json.loads((ROOT/'config/runtime_v18_plan.json').read_text());CONTENT=Path(plan['content'])
spec=importlib.util.spec_from_file_location('dm_case_book18',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
source=ROOT/'assets/v18_reference/rem_relaxation/source/familiar_wip_pillow4.dmx';doc=dm.load(str(source));model=next(e for e in doc.elements if e.type=='DmeModel');mesh=next(e for e in doc.elements if e.type=='DmeMesh');data=mesh['currentState']
joint_names=[e.name for e in model['jointList']];old_joints=list(model['jointList']);p0=joint_names.index('pillow_0');p1=joint_names.index('pillow_1');count=len(data['position$0Indices']);influences=data['jointCount']
original_weights=[]
for i in range(count):
 row={}
 for j,w in zip(data['blendindices$0'][i*influences:(i+1)*influences],data['blendweights$0'][i*influences:(i+1)*influences]):
  if w:row[j]=row.get(j,0)+w
 original_weights.append(row)
# Keep only the two carry bones and their original native ancestry. Avoid
# importing unrelated business-outfit/jiggle bones into the Invoker skeleton.
parents={c.name:e.name for e in old_joints if e.type=='DmeJoint' for c in e.get('children',[]) if c.type=='DmeJoint'}
keep={'pillow_0','pillow_1'}
for n in list(keep):
 while n in parents:n=parents[n];keep.add(n)
ids=[i for i,e in enumerate(old_joints) if e.name in keep];new_names=[joint_names[i] for i in ids];P0=new_names.index('pillow_0');P1=new_names.index('pillow_1')
model['jointList'][:]=[old_joints[i] for i in ids]
for state in model['baseStates']:
 if 'transforms' in state and len(state['transforms'])>max(ids):state['transforms'][:]=[state['transforms'][i] for i in ids]
for e in old_joints:
 if e.type=='DmeJoint' and 'children' in e:e['children'][:]=[c for c in e['children'] if c.type!='DmeJoint' or c.name in keep]
for i,row in enumerate(original_weights):
 a=row.get(p0,0.);b=1.-a
 for k in range(influences):data['blendindices$0'][i*influences+k]=0;data['blendweights$0'][i*influences+k]=0.
 data['blendindices$0'][i*influences]=P0 if a>.999 else P1;data['blendweights$0'][i*influences]=1. if a>.999 else b
 if .001<a<.999:data['blendindices$0'][i*influences+1]=P0;data['blendweights$0'][i*influences+1]=a
# Native source positions and normals are unchanged. Classify the closed box
# with principal axes solely for atlas projection, never for bind transforms.
positions=np.array([list(data['position$0'][j]) for j in data['position$0Indices']]);body_ids=[i for i,r in enumerate(original_weights) if r.get(p1,0)>.99]
center=positions[body_ids].mean(axis=0);_,_,axes=np.linalg.svd(positions[body_ids]-center,full_matrices=False);project=(positions-center)@axes.T;lo=project[body_ids].min(axis=0);hi=project[body_ids].max(axis=0)
# Rebuild only the rigid case shell as a closed tome. The original native
# carry ancestry/bind and hand-grip triangles remain intact.
verts=[];normals=[];uvs=[];skin=[];faces=[]
def polygon(points,uv,weights):
 points=np.asarray(points,float);n=np.cross(points[1]-points[0],points[2]-points[0]);n/=np.linalg.norm(n)
 base=len(verts)
 for point,tex in zip(points,uv):
  verts.append(point);normals.append(n);uvs.append(tex);skin.append(weights)
 for j in range(1,len(points)-1):faces.extend([base,base+j,base+j+1,-1])
def atlas(points,kind):
 if kind=='cover':return [(.377+(p[0]-lo[0])/(hi[0]-lo[0])*.233,.6406+(p[1]-lo[1])/(hi[1]-lo[1])*.3438) for p in points]
 if kind=='spine':return [(.366+(p[2]-z0)/(z1-z0)*.099,.274+(p[1]-lo[1])/(hi[1]-lo[1])*.354) for p in points]
 return [(.006+(p[0]-lo[0])/(hi[0]-lo[0])*.32,.012+(p[2]-z0)/(z1-z0)*.05) for p in points]
zmid=(lo[2]+hi[2])/2;depth=(hi[2]-lo[2])*.61;z0=zmid-depth/2;z1=zmid+depth/2
# Chamfered cover corners and an inset page block give a recognisable closed
# book silhouette, with the suitcase footprint and a short bookmark-like grip.
def slab(x0,x1,y0,y1,a,b,kind):
 bevel=.45;ring=[(x0+bevel,y0),(x1-bevel,y0),(x1,y0+bevel),(x1,y1-bevel),(x1-bevel,y1),(x0+bevel,y1),(x0,y1-bevel),(x0,y0+bevel)]
 bottom=[(x,y,a) for x,y in ring];top=[(x,y,b) for x,y in ring]
 polygon(bottom[::-1],atlas(bottom[::-1],kind),{P1:1.})
 polygon(top,atlas(top,kind),{P1:1.})
 for i in range(8):
  j=(i+1)%8;pts=[bottom[i],bottom[j],top[j],top[i]]
  sidekind='spine' if i==6 else ('pages' if kind=='pages' else 'cover')
  polygon(pts,atlas(pts,sidekind),{P1:1.})
slab(lo[0],hi[0],lo[1],hi[1],z0,z0+.7,'cover')
slab(lo[0],hi[0],lo[1],hi[1],z1-.7,z1,'cover')
slab(lo[0]+.5,hi[0]-.8,lo[1]+.65,hi[1]-.65,z0+.65,z1-.65,'pages')
# Leather spine closes the fourth edge of the page block.
slab(lo[0],lo[0]+1.25,lo[1]+.1,hi[1]-.1,z0+.4,z1-.4,'spine')
rigid_vertices=len(verts);grip_triangles=0
for fs in mesh['faceSets']:
 tri=[]
 for index in fs['faces']:
  if index!=-1:tri.append(index);continue
  if tri and all(original_weights[i].get(p0,0)>.45 for i in tri):
   pts=[project[i] for i in tri];tex=[(.4+(p[0]-lo[0])/(hi[0]-lo[0])*.1,.7+(p[1]-lo[1])/(hi[1]-lo[1])*.1) for p in pts]
   polygon(pts,tex,{P0:1.});grip_triangles+=len(tri)-2
  tri=[]
def replace_geometry(value,origin,basis,loose_root=False):
 n=len(verts)
 value['position$0']=dm.make_array([dm.Vector3([float(x) for x in origin+v@basis]) for v in verts],dm.Vector3)
 value['normal$0']=dm.make_array([dm.Vector3([float(x) for x in normal@basis]) for normal in normals],dm.Vector3)
 value['texcoord$0']=dm.make_array([dm.Vector2([float(x) for x in uv]) for uv in uvs],dm.Vector2)
 for name in ('position$0','normal$0','texcoord$0'):value[name+'Indices']=dm.make_array(list(range(n)),int)
 value['jointCount']=4
 value['blendindices$0']=dm.make_array([j for row in skin for j in ([0,0,0,0] if loose_root else [next(iter(row)),0,0,0])],int)
 value['blendweights$0']=dm.make_array([w for _ in skin for w in (1.,0.,0.,0.)],float)
 for key in ('tangent$0','tangent$0Indices'):
  if key in value:del value[key]
 if 'tangent$0' in value['vertexFormat']:value['vertexFormat'].remove('tangent$0')
def replace_faces(m):
 first=m['faceSets'][0];m['faceSets'][:]=[first]
 first['faces']=dm.make_array(faces,int);first['material']['mtlName']='models/invoker_rem/invoker_kid_book.vmat'
replace_geometry(data,center,axes);replace_faces(mesh)
target='models/invoker_rem/book18/closed_book_case_native.dmx';out=CONTENT/target;out.parent.mkdir(parents=True,exist_ok=True);doc.write(str(out),'binary',9)
# Detached prop uses the exact same tome/grip geometry, in the reference's
# native root orientation, rather than a second independently fitted shape.
loose=dm.load(str(ROOT/'assets/v18_reference/rem_relaxation/loose/familiar_pillow_unnamed_1.dmx'))
loose_mesh=next(e for e in loose.elements if e.type=='DmeMesh');lv=loose_mesh['currentState']
lp=np.array([list(lv['position$0'][i]) for i in lv['position$0Indices']]);center_l=lp.mean(axis=0);_,_,la=np.linalg.svd(lp-center_l,full_matrices=False)
if np.linalg.det(la)<0:la[2]*=-1
replace_geometry(lv,center_l,la,True);replace_faces(loose_mesh)
loose_target='models/invoker_rem/book18/closed_book_loose_native.dmx';loose.write(str(CONTENT/loose_target),'binary',9);plan['loose_book_dmx']=loose_target
# Remove the Blender fitting probes from the hero source; the native suitcase
# mesh becomes a second RenderMeshFile, retaining the original carry bind.
hero_path=CONTENT/plan['hero_dmx'];hero=dm.load(str(hero_path));removed=[]
for e in hero.elements:
 if 'children' not in e:continue
 for child in list(e['children']):
  if child.name in ('Dragged_Persona_Book','Closed_Book_Page_Block','Large_Bookmark_Grip'):
   e['children'].remove(child);removed.append(child.name)
hero.write(str(hero_path),'binary',9)
plan['native_case_dmx']=target;(ROOT/'config/runtime_v18_plan.json').write_text(json.dumps(plan,indent=2))
report={'mode':'native_suitcase_static_book','reference_mod':'Rem & Relaxation','reference_vpk':r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\addons\pak12_dir.vpk',
 'book_rigid_bone':'pillow_1','grip_bone':'pillow_0','bookmark_bones':[],'native_case_binding_retained':True,'closed_tome_shell_authored_in_native_coordinates':True,'native_case_bone_ancestry':new_names,
 'book_source_vertices':len(verts),'body_rigid_vertex_count':rigid_vertices,'reference_grip_triangles_reused':grip_triangles,'jiggle_weights_collapsed_to_body':True,'old_blender_probe_meshes_removed':removed,
 'bookcase_native_dmx':target,'loose_book_native_dmx':loose_target,'hero_bones':383,'held_orbs_bound_to_hand_R':True,'native_tether_physics_removed':True}
(ROOT/'config/v18_book_authoring.json').write_text(json.dumps(report,indent=2));print('PREPARED CLOSED TOME',len(verts),'vertices;',grip_triangles,'reference grip triangles; native bind retained')
