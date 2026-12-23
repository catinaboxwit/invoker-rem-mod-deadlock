import sys,json
sys.path.insert(0,'scripts');from audit_v13_mesh import load
for n in ['v21_garments_neck.gltf','v22_sleeves_straps.gltf','v22_loose_book.gltf','v22_orb_quas.gltf']:
 print(n,[(r['material'],len(r['positions']),len(r['indices'])//3) for r in load(n)])
 d=json.load(open('assets/compiled_review/'+n));print('anims',[(a.get('name'),len(a['channels'])) for a in d.get('animations',[])])
