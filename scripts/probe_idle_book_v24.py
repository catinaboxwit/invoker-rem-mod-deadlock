import json,sys
from pathlib import Path
sys.path.insert(0,'scripts');from audit_installed_animation import entries
v=entries(Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'))
print('IDLES', '\n'.join(n for n in v if n.startswith('models/heroes_wip/familiar/clips/') and any(s in n for s in ['idle','stand','relax'])))
for p in ['assets/invoker_persona/parts/invoker_kid_book/invoker_kid_book.gltf','assets/invoker_persona/idle_reference/invoker_idle.gltf']:
 d=json.loads(Path(p).read_text());print(p,'animations',[(a.get('name'),len(a['channels'])) for a in d.get('animations',[])],'joints',[d['nodes'][i]['name'] for s in d.get('skins',[]) for i in s['joints'] if 'book' in d['nodes'][i]['name']])
