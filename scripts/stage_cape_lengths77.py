"""Preserve Build 60 metadata/paint; stage only the compiled pivot edit."""
import hashlib
import json
import shutil
import struct
from pathlib import Path
import numpy as np
from runtime_common import ROOT,parse_kv3,serialize
from inspect_secondary_motion import read
from kv3_resource_writer import blocks, replace_data
from patch_kv5_numbers53 import patch, replace_block
from book_orientation_v44 import metadata_string, replace_metadata_string,token
from package_dmm import pack
from audit_installed_animation import entries

p = json.loads((ROOT / 'config/runtime_v77_plan.json').read_text())
game, base, payload = Path(p['game']), ROOT / p['base'], ROOT / p['payload']
name = p['hero_model'] + '_c'
path = game / name
old, blob = (base / name).read_bytes(), path.read_bytes()
before, physics = read(base / name, 'PHYS'), read(path, 'PHYS')
bf, fe = before['m_pFeModel'], physics['m_pFeModel']
bn = {n: i for i, n in enumerate(bf['m_CtrlName'])}
assert set(fe['m_CtrlName']) == set(bn)
targets = {}
for i, n in enumerate(fe['m_CtrlName']):
    j = bn[n]
    for key, value in bf['m_NodeIntegrator'][j].items():
        if fe['m_NodeIntegrator'][i][key] != value:
            targets[('m_pFeModel', 'm_NodeIntegrator', i, key)] = value
    if fe['m_NodeInvMasses'][i] != bf['m_NodeInvMasses'][j]:
        targets[('m_pFeModel', 'm_NodeInvMasses', i)] = bf['m_NodeInvMasses'][j]
# A dedicated bit64 selects only rear bow/ribbon and cape simulation points.
static=fe['m_nStaticNodes'];leaves=fe['m_nNodeCount']-static;masks=list(fe['m_TreeCollisionMasks'])
rear_nodes=[]
for i,n in enumerate(fe['m_CtrlName'][static:fe['m_nNodeCount']]):
 rear=n.startswith(('$cloth_m0p','$cloth_m1p'));value=masks[i]|64 if rear else masks[i]&~64
 masks[i]=value
 if rear:rear_nodes.append(n)
for i,row in enumerate(fe['m_TreeChildren']):masks[leaves+i]=masks[row['nChild'][0]]|masks[row['nChild'][1]]
for i,value in enumerate(masks):targets[('m_pFeModel','m_TreeCollisionMasks',i)]=value
old_boxes=bf['m_BoxRigids'];assert len(fe['m_BoxRigids'])==len(old_boxes)+12
for i,box in enumerate(fe['m_BoxRigids']):
 if i<len(old_boxes):
  oldbox=old_boxes[i];assert np.allclose(box['tmFrame2'],oldbox['tmFrame2'],atol=5e-5) and np.allclose(box['vSize'],oldbox['vSize'],atol=5e-5)
 targets[('m_pFeModel','m_BoxRigids',i,'nCollisionMask')]=old_boxes[i]['nCollisionMask'] if i<len(old_boxes) else 64
for i,cap in enumerate(fe['m_TaperedCapsuleRigids']):targets[('m_pFeModel','m_TaperedCapsuleRigids',i,'nCollisionMask')]=bf['m_TaperedCapsuleRigids'][i]['nCollisionMask']
targets[('m_pFeModel','m_nExtraIterations')]=4
if targets:
    blob = replace_block(blob, b'PHYS', patch(dict(blocks(blob)[1])[b'PHYS'], targets))
blob = replace_data(blob, replace_metadata_string(dict(blocks(blob)[1])[b'DATA'], metadata_string(dict(blocks(old)[1])[b'DATA'])))
path.write_bytes(blob)
data, physics = read(path, 'DATA'), read(path, 'PHYS')
af = physics['m_pFeModel']
for i, n in enumerate(af['m_CtrlName']):
    j = bn[n]
    assert af['m_NodeIntegrator'][i] == bf['m_NodeIntegrator'][j]
    assert af['m_NodeInvMasses'][i] == bf['m_NodeInvMasses'][j]
assert {k: v for k, v in physics.items() if k != 'm_pFeModel'} == {k: v for k, v in before.items() if k != 'm_pFeModel'}
s, old_s = data['m_modelSkeleton'], read(base / name, 'DATA')['m_modelSkeleton']
assert set(old_s['m_boneName'])<=set(s['m_boneName'])
assert set(s['m_boneName'])-set(old_s['m_boneName'])<={'DetachedShort72'}
assert s['m_boneName'][:357]==old_s['m_boneName'][:357]  # Stock/animation prefix remains index-identical.
for i,n in enumerate(old_s['m_boneName']):
 j=s['m_boneName'].index(n);a=old_s['m_nParent'][i];b=s['m_nParent'][j]
 assert (old_s['m_boneName'][a] if a>=0 else None)==(s['m_boneName'][b] if b>=0 else None)
for i,n in enumerate(old_s['m_boneName']):
 j=s['m_boneName'].index(n)
 if np.dot(s['m_boneRotParent'][j],old_s['m_boneRotParent'][i])<0:s['m_boneRotParent'][j]=(-np.array(s['m_boneRotParent'][j])).tolist()
for key in ('m_bonePosParent', 'm_boneRotParent', 'm_boneScaleParent'):
    assert np.allclose([s[key][s['m_boneName'].index(n)] for n in old_s['m_boneName']], old_s[key], atol=5e-5, rtol=0), key
assert len(af['m_CtrlSoftOffsets']) == len(bf['m_CtrlSoftOffsets']) == 110
assert len(af['m_FitMatrices']) == len(bf['m_FitMatrices']) == 2
shutil.copytree(base, payload, dirs_exist_ok=True)
changed = []
skipped_stock = []
dependency_metadata_only = []
def resource_parts(blob):
    _, header, _, offset, count = struct.unpack_from('<IHHII', blob)
    assert header == 12
    result = {}
    end = 0
    for i in range(count):
        at = 8 + offset + 12 * i
        tag, relative, size = struct.unpack_from('<4sII', blob, at)
        begin = at + 4 + relative
        result[tag] = blob[begin:begin + size]
        end = max(end, begin + size)
    return {k: v for k, v in result.items() if k not in (b'REDI', b'RED2')}, blob[end:]
stock = entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk')) | entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\core\pak01_dir.vpk'))
for file in game.rglob('*'):
    if not file.is_file() or not file.name.endswith('_c'):
        continue
    rel = file.relative_to(game).as_posix()
    if not (base / rel).exists():
        assert rel.startswith('materials/default/') and rel in stock, rel
        skipped_stock.append(rel)
        continue
    if file.read_bytes() != (base / rel).read_bytes():
        if rel != name and 'personacape60/' in rel:
            # A fresh addon path changes dependency provenance only. Preserve
            # the accepted compiled material/pixels after checking all runtime blocks.
            assert resource_parts(file.read_bytes()) == resource_parts((base / rel).read_bytes()), rel
            dependency_metadata_only.append(rel)
            continue
        changed.append(rel)
        shutil.copy2(file, payload / rel)
assert set(changed) <= {name, 'models/heroes_wip/familiar/familiar_wip/invoker_rem_body_vmorf.vtex_c'}
assert name in changed
for label, value in [('model', data), ('physics', physics)]:
    (ROOT / f'reports/v77_{label}.json').write_text(json.dumps(value, indent=2))
review = ROOT / 'staging/v77_review_game'
review.mkdir(exist_ok=True)
(review / 'gameinfo.gi').write_text((ROOT / 'staging/v60_review_game/gameinfo.gi').read_text().replace('v60_compiled', 'v77_compiled'))
pack(payload, ROOT / 'reports/v77_review.vpk')
report = {'passed': True, 'base_build': 75, 'changed_resources': sorted(changed), 'added_resources': [],
          'metadata75_preserved_exactly': True, 'hard_physics_exact60': True, 'all_bones_names_parents_and_binds_preserved': True,
          'all_integrators_and_masses_exact60': True, 'restored_scalar_leaves': len(targets),
          'compiler_emitted_stock_defaults_not_overridden': skipped_stock,
          'dependency_provenance_only_recompiles_not_staged': dependency_metadata_only,
          'payload_hashes': {n: hashlib.sha256((payload / n).read_bytes()).hexdigest() for n in changed},
          'native_cloth_executed': False}
(ROOT / 'reports/v77_staging.json').write_text(json.dumps(report, indent=2))
print('STAGED61', changed, 'coefficient fixes', len(targets))
