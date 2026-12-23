import json,sys
from pathlib import Path
sys.path.insert(0,'scripts');from audit_installed_animation import entries;from inspect_secondary_motion import read
p=Path('assets/invoker_persona/parts/invoker_kid_book/invoker_kid_book.gltf');d=json.loads(p.read_text());print('book joints',[d['nodes'][i].get('name') for s in d.get('skins',[]) for i in s['joints']]);print('all named nodes',[n.get('name') for n in d['nodes']][:35]);v=entries(Path(r'E:\SteamLibrary\steamapps\common\dota 2 beta\game\dota\pak01_dir.vpk'));print([n for n in v if 'invoker_kid_book' in n and n.endswith('.vmdl_c')]);s=read(Path('assets/rem/patch_20261105/familiar.vnmskel_c'),'DATA');print('sampled pillow',[n for n in s['m_boneIDs'] if any(t in n for t in ['pillow','balloon','spine','hand','finger'])])
