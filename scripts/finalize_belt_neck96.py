import json,hashlib,zipfile
from pathlib import Path
from runtime_common import ROOT
r=json.loads((ROOT/'reports/v96_package_audit.json').read_text());assert r['passed'];path=Path(r['modsite_zip']);assert hashlib.sha256(path.read_bytes()).hexdigest()==r['modsite_zip_sha256'];a=r['content_audit']
with zipfile.ZipFile(path) as z:assert z.testzip() is None
text=f'''BUILD 96 CHECKPOINT - 2026-11-16

User: match waistband to dark tied leather beside buckle; slightly shorten
neck. Follow-up:95 buckle too silver, should be goldish without strong yellow.
Isolated SDK invoker_rem_beltneck96, base95. No install/publication/profile writes.

Waistband constant brown RGB{a['belt_brown_srgb']} sampled from upper tied leather
UVs in original cape color atlas, excluding gold/pale welt/highlight pixels.
Retains smooth normal, roughness and sturdy6mm band shape. Tied/hanging mesh,
gold tip and all UV/paint preserved. Champagne gold RGB218/196/150 replaces
95's206/198/177;95 rim/recess AO, roughness, normal and metalness preserved.
No buckle mount/dome/tuck change.95 reading orb yaw correction unchanged.

Head CPointConstraint slave hash1237665725, parent neck_0 hash2008498285:
target offset X4.288546 ->4.091695606299213 Source inches. Y/Z unchanged;
5mm reduction along the existing near-vertical neck length axis. Head size,
binds, head orientation and neck posture controls unchanged. Target length
{a['neck_length_before_m']:.9f} ->{a['neck_length_after_m']:.9f}m. Only this target vector changes in model
metadata. Every other DATA property and all non-DATA model blocks exact95,
including MDAT/geometry/morphs, animations, hitboxes, skeleton and PHYS.
Compiled glTF mesh/skin attributes checked exact95. No added physics/bones.

Five compiled reference/constraint-reconstructed renders: belt front/side,
neck front/side/reading. These are not native game/cloth/particle playback.
Resource/dependency/VPKCRC/readback/ZIP/DMM checks passed.94/95 ZIPs unchanged.
Three resources changed (hero metadata,leather material,gold material),two
small color textures added; other95 assets unchanged.
ZIP {path.name}
ZIP SHA256 {r['modsite_zip_sha256']}
VPK SHA256 {r['vpk_sha256']}

Rebuild: build_belt_neck96.py,prepare_belt_neck96_tools.py,
export_belt_neck96.py,audit_belt_neck96.py,review_belt_neck96.py (Blender),
full resource parse,package_belt_neck96.py,finalize_belt_neck96.py.
README/RESUME legacy bytes preserved by ASCII prepend.

'''
(ROOT/'reports/build96/CHANGES.md').write_text(text,encoding='ascii')
for name in ('README.md','RESUME.md'):
    file=ROOT/name;old=file.read_bytes()
    if not old.startswith(b'BUILD 96 CHECKPOINT'):file.write_bytes(text.encode('ascii')+old)
print('READY',path.name,round(path.stat().st_size/1048576,2),'MiB')
