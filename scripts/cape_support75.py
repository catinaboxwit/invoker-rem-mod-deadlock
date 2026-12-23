"""Evaluate just the two added parent constraints; does not simulate cloth."""
import numpy as np
ROOTS=('iv_cloth_dota_cape_tail_a_0_l','iv_cloth_dota_cape_tail_a_0_r')
def constrained_worlds(g,clip=None,time=0):
 world=g.worlds(clip,time).copy();target=g.names['spine_3']
 for name in ROOTS:
  node=g.names[name];goal=world[target]@np.linalg.inv(g.rest[target])@g.rest[node];delta=goal@np.linalg.inv(world[node]);world[node]=goal
  for i in range(len(g.nodes)):
   if i==node:continue
   parent=g.parents.get(i)
   while parent is not None and parent!=node:parent=g.parents.get(parent)
   if parent==node:world[i]=delta@world[i]
 return world
