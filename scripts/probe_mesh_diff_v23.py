import sys,math
sys.path.insert(0,'scripts');from audit_v13_mesh import load
for a,b in zip(load('v23_stock_motion.gltf'),load('v23_claw_motion.gltf')):print(a['material'],len(a['positions']),len(b['positions']),a['indices']==b['indices'],max(math.dist(p,q) for p,q in zip(a['positions'],b['positions'])))
