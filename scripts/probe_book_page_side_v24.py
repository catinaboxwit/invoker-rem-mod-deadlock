exec(open('scripts/probe_book_geometry_v24.py').read().split('for t in [1.9')[0])
from PIL import Image
im=np.array(Image.open(next(Path('assets/invoker_persona/parts/invoker_kid_book').glob('*color*.png'))).convert('RGB'))/255
loc={n:transform(b['transform']) for n,b in j.items()}
for (n,k),ch in c.items():
 if k=='position':loc[n][:3,3]=sample(ch,2.5)
 elif k=='orientation':loc[n][:3,:3]=R.from_quat(sample(ch,2.5)).as_matrix()
w=worlds(j,par,loc);rootinv=np.linalg.inv(w['root']);ys=[]
for i,p in enumerate(verts):
 nn=np.zeros(3)
 for index,weight in zip(v['blendindices$0'][i*v['jointCount']:(i+1)*v['jointCount']],v['blendweights$0'][i*v['jointCount']:(i+1)*v['jointCount']]):
  if weight:nn+=weight*((rootinv@w[m['jointList'][index].name]@np.linalg.inv(bw[m['jointList'][index].name]))[:3,:3]@np.array(list(v['normal$0'][i])))
 ys.append(nn[1]/np.linalg.norm(nn))
uv=np.array([list(t) for t in v['texcoord$0']]);ys=np.array(ys)
for flip in [False,True]:
 x=np.clip((uv[:,0]*im.shape[1]).astype(int),0,im.shape[1]-1);y=np.clip(((1-uv[:,1] if flip else uv[:,1])*im.shape[0]).astype(int),0,im.shape[0]-1);col=im[y,x].mean(1)
 print('flip',flip,'+Y',col[ys>.8].mean(),'-Y',col[ys<-.8].mean(),'white+',sum(col[ys>.8]>.6),'white-',sum(col[ys<-.8]>.6))
