"""Read-only topology, skin binding and guard-routing audit of current Build87."""
import json,collections,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from runtime_common import ROOT
from cloth_pose46 import Gltf
from audit_installed_animation import entries,read_entry

fe=json.loads((ROOT/'reports/v87_physics.json').read_text())['m_pFeModel'];names=fe['m_CtrlName'];static=fe['m_nStaticNodes'];first_driven=fe['m_nFirstPositionDrivenNode'];positions=np.array(fe['m_InitPose'])[:,:3]*.0254
def group(i):
 n=names[i]
 if n.startswith('$cloth_m1p'):return 'short' if 10<=int(n.split('p')[-1])<=25 else 'long'
 if 'cape_tail_b' in n:return 'short_output'
 if 'cape_tail_a' in n:return 'long_output'
 if n.startswith('$cloth_m0p'):return 'ribbon'
 if n.startswith('$cloth_m2p'):return 'collar_capelet'
 return 'other'
def opposing(a,b):return ('short' in group(a) and 'long' in group(b)) or ('long' in group(a) and 'short' in group(b))
def matrix(p):
 m=np.eye(4);m[:3,3]=np.array(p[:3])*.0254;m[:3,:3]=Rotation.from_quat(p[4:]).as_matrix();return m
frames=[matrix(p) for p in fe['m_InitPose']]
cross_rods=[r for r in fe['m_Rods'] if opposing(*r['nNode'])];cross_goals=[r for r in fe['m_CtrlSoftOffsets'] if opposing(r['nCtrlParent'],r['nCtrlChild'])];cross_other=[]
for key in ('m_CtrlOffsets','m_LockToParent'):
 cross_other += [{'type':key,**r} for r in fe[key] if opposing(r['nCtrlParent'],r['nCtrlChild'])]
cross_bases=[r for r in fe['m_NodeBases'] if any(opposing(r['nNode'],r[k]) for k in ('nNodeX0','nNodeX1','nNodeY0','nNodeY1'))];cross_reverse=[r for r in fe['m_ReverseOffsets'] if opposing(r['nBoneCtrl'],r['nTargetNode'])]
assert not any((cross_rods,cross_goals,cross_other,cross_bases,cross_reverse))
adj=collections.defaultdict(set)
for r in fe['m_Rods']:
 a,b=r['nNode']
 if static<=a<first_driven and static<=b<first_driven and fe['m_NodeInvMasses'][a]>0 and fe['m_NodeInvMasses'][b]>0:adj[a].add(b);adj[b].add(a)
components=[];seen=set()
for i in range(static,first_driven):
 if i in seen or group(i) not in ('short','long'):continue
 stack=[i];found=set()
 while stack:
  j=stack.pop()
  if j in found:continue
  found.add(j);stack.extend(adj[j]-found)
 seen|=found;assert not ({group(j) for j in found}>={'short','long'});components.append({'groups':sorted({group(j) for j in found}),'dynamic_nodes':len(found),'names':[names[j] for j in sorted(found)]})
# Draw vertices and bones are distinct even though they share a proxy file/material.
g=Gltf(ROOT/'assets/compiled_review/v87_garments.gltf');cape=next(p for p in g.primitives if p['material']=='persona_cape60');manifest=json.loads((ROOT/'assets/compiled_review/v87_cape_editor.json').read_text());sets={k:set(np.unique(cape['faces'][manifest['parts'][k]['triangle_indices']]).tolist()) for k in ('short','long')};skin={}
for label,ids in sets.items():
 skin[label]=sorted({g.nodes[cape['joints'][int(j)]]['name'] for i in ids for j,w in zip(cape['ids'][i],cape['weights'][i]) if w>1e-8})
assert not any('tail_a' in n for n in skin['short']) and not any('tail_b' in n for n in skin['long'])
source_guards=json.loads((ROOT/'reports/build80/authoring.json').read_text())['guards'];caps=fe['m_TaperedCapsuleRigids'];prefix=len(caps)-len(source_guards);assert prefix==11
guard_rows=[]
for i,c in enumerate(caps):
 source=source_guards[i-prefix] if i>=prefix else None;endpoints=(frames[c['nNode']]@np.c_[np.array(c['vSphere'])[:,:3]*.0254,np.ones(2)].T).T[:,:3]
 if source:assert np.max(np.linalg.norm(endpoints-np.array(source['native_endpoints_m']),axis=1))<3e-6
 guard_rows.append({'index':i,'name':source['name'] if source else f'legacy_capsule_{i}','kind':('capelet' if source['inner']=='capelet' else 'short_long_separator' if source['outer']=='long' else 'ribbon_separator') if source else 'legacy_body','mask':c['nCollisionMask'],'flags':c['nFlags'],'parent':names[c['nNode']],'native_endpoints_m':endpoints.tolist(),'radius_m':float(c['vSphere'][0][3]*.0254)})
boxes=[]
for i,b in enumerate(fe['m_BoxRigids']):
 world=frames[b['nNode']]@matrix(b['tmFrame2']);boxes.append({'index':i,'mask':b['nCollisionMask'],'flags':b['nFlags'],'world':world,'half_size':np.array(b['vSize'])*.0254})
families={}
for label in ('short','long','ribbon','collar_capelet'):
 ids=[i for i in range(static,first_driven) if group(i)==label];ms=sorted({fe['m_TreeCollisionMasks'][i-static] for i in ids});families[label]={'dynamic_points':len(ids),'masks':ms,'matches_separator16':all(bool(m&16) for m in ms),'matches_capelet176':all(bool(m&176) for m in ms),'matches_rear_body64':all(bool(m&64) for m in ms)}
# Rest geometry overlap: centerline samples of a separator inside the old
# body-exclusion volume. This is NOT a native contact-force measurement.
buried=[]
for r in guard_rows:
 if r['kind']!='short_long_separator':continue
 a,b=np.array(r['native_endpoints_m']);samples=np.array([a+(b-a)*t for t in np.linspace(0,1,9)]);inside=np.zeros(9,bool);ids=set()
 for box in boxes:
  if box['mask']!=64:continue
  local=(np.linalg.inv(box['world'])@np.c_[samples,np.ones(9)].T).T[:,:3];hit=(abs(local)<box['half_size']).all(1)
  if hit.any():ids.add(box['index']);inside|=hit
 if inside.any():buried.append({'separator':r['index'],'name':r['name'],'centerline_samples_inside_body_boxes':int(sum(inside)),'samples':9,'boxes':sorted(ids)})
short_outer=names.index('$cloth_m1p14');long_inner=names.index('$cloth_m1p7');example={'short_node':names[short_outer],'long_node':names[long_inner],'short_native_cm':(positions[short_outer]*100).tolist(),'long_native_cm':(positions[long_inner]*100).tolist(),'depth_gap_cm':float((positions[short_outer,0]-positions[long_inner,0])*100),'shared_body_boxes':[]}
for box in boxes:
 if box['mask']!=64:continue
 pts=np.array([positions[short_outer],positions[long_inner]]);local=(np.linalg.inv(box['world'])@np.c_[pts,np.ones(2)].T).T[:,:3]
 if (abs(local)<box['half_size']).all():
  assert np.allclose(box['world'][:3,:3],np.eye(3),atol=3e-6);rear=box['world'][0,3]-box['half_size'][0];example['shared_body_boxes'].append({'box':box['index'],'rear_surface_native_x_cm':float(rear*100),'required_short_rearward_motion_cm_if_exiting_rear':float((positions[short_outer,0]-rear+fe['m_NodeCollisionRadii'][short_outer-static]*.0254)*100),'required_long_rearward_motion_cm_if_exiting_rear':float((positions[long_inner,0]-rear+fe['m_NodeCollisionRadii'][long_inner-static]*.0254)*100)})
assert example['shared_body_boxes']
installed=None;hero='models/heroes_wip/familiar/familiar_wip.vmdl_c';root=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\addons\profile_1794730115378_1stnextkk_testin');expected=hashlib.sha256((ROOT/'staging/v87_compiled'/hero).read_bytes()).hexdigest()
for file in root.glob('*.vpk'):
 index=entries(file)
 if hero in index:installed=hashlib.sha256(read_entry(file,index[hero])).hexdigest()==expected
report={'build':87,'read_only_analysis':True,'installed_hero_exact87':installed,'direct_short_long_rod_links':len(cross_rods),'direct_short_long_goal_or_parent_links':len(cross_goals)+len(cross_other),'cross_layer_output_bases':len(cross_bases),'cross_layer_reverse_offsets':len(cross_reverse),'physical_dynamic_components':components,'shared_compiled_short_long_vertices':len(sets['short']&sets['long']),'render_bone_influences':skin,'shared_render_bones':sorted(set(skin['short'])&set(skin['long'])),'self_collision_layers':fe['m_SelfCollisionLayers'],'dynamic_capsule_stretches':len(fe['m_TaperedCapsuleStretches']),'guard_families':families,'guard_counts':dict(collections.Counter(r['kind'] for r in guard_rows)),'all_capsule_and_box_flags_zero':all(r['flags']==0 for r in guard_rows+boxes),'all_custom_capsule_parents_torso':all(r['parent']=='spine_3' for r in guard_rows if r['kind']!='legacy_body'),'short_long_separators_partly_inside_rear_body_boxes':buried,'rib_level_control_point_example':example,'native_contact_forces_observed':False,'runtime_attraction_cause_confirmed':False}
out=ROOT/'reports/build87/layer_relationship';out.mkdir(exist_ok=True);(out/'analysis.json').write_text(json.dumps(report,indent=2));(out/'guard_geometry.json').write_text(json.dumps({'capsules':guard_rows,'boxes':[{**b,'world':b['world'].tolist(),'half_size':b['half_size'].tolist()} for b in boxes]},indent=2));print('87 LAYER AUDIT: direct links0; components',[(r['groups'],r['dynamic_nodes']) for r in components]);print('shared render verts',report['shared_compiled_short_long_vertices'],'shared bones',report['shared_render_bones']);print('routing',families);print('separators partly inside body boxes',len(buried),'of32; fully inside',sum(r['centerline_samples_inside_body_boxes']==9 for r in buried));print('example',example)
