"""Record the verified95 finish/gaze package; preserve legacy note bytes."""
import json,hashlib,zipfile
from pathlib import Path
from runtime_common import ROOT
r=json.loads((ROOT/'reports/v95_package_audit.json').read_text());assert r['passed'];path=Path(r['modsite_zip']);assert hashlib.sha256(path.read_bytes()).hexdigest()==r['modsite_zip_sha256']
with zipfile.ZipFile(path) as z:assert z.testzip() is None
text=f'''BUILD 95 CHECKPOINT - 2026-11-16

User: paler metallic buckle center, darker sides/recesses; reading orbs track
camera without constant rightward gaze. Base94. Dome/rim/tuck/skin and whole
hero resource byte-identical94. All physics and other resources preserved.
Gold RGB206/198/177 replaces230/195/95. Full metalness, original normal XY,
zero emission/authored rim; numeric AO from radial dome profile plus normal
gradient-integrated recess estimate; center roughness.30 rising to.44 rim.
Compiled AO sampled at actual mesh UVs: rim darker than center by>40/255.
Original lighting still controls reflections. Four compiled lighting views
generated; native in-game lighting not executed.

Three reading36 orb model particles: ONLY m_vecRotation.m_FloatComponentZ
m_flOutput1 in C_OP_RemapVectorToRotations changes90->0. Earlier52 mistook
Blender -Y forward for native -Y; native +X maps to Blender -Y through glTF
axis conversion. Remove that extra reading yaw, keep closed-hand endpoints,
camera CP30/smoothing/blending/size/orbit/idle/FX unchanged.125 algebraic
direction tests use native +X assumption; native game gaze still needs user
validation. This is not a claim that a reconstructed viewer ran the engine.

Four existing resources changed (gold material,three particle leaves);three
textures added (pale color,AO,combined original normal/new roughness).
Entire hero model including morphs and PHYS unchanged94; no added geometry,
solver controls or bones. Resource/dependency/CRC/VPKreadback/ZIP/DMM checks
pass; archives93/94 preserved. No installation/publication or profile writes.
ZIP {path.name}
ZIP SHA256 {r['modsite_zip_sha256']}
VPK SHA256 {r['vpk_sha256']}

Rebuild: build_finish95.py,export_finish95.py,audit_finish95.py,
review_finish95.py (Blender),package_finish95.py,finalize_finish95.py.
Copy reports/v94_model.json and v94_physics.json to95 for unchanged-model
review helpers. Compiler normal/roughness combined output is located under
personacape60 rather than finish95: always stage that new referenced texture.
README/RESUME legacy bytes preserved with ASCII prepend only.

'''
(ROOT/'reports/build95/CHANGES.md').write_text(text,encoding='ascii')
for name in ('README.md','RESUME.md'):
    file=ROOT/name;old=file.read_bytes()
    if not old.startswith(b'BUILD 95 CHECKPOINT'):file.write_bytes(text.encode('ascii')+old)
print('READY',path.name,round(path.stat().st_size/1048576,2),'MiB')
