import os,sys,json,time,numpy as np,gzip,struct
from pathlib import Path
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from scipy import sparse
from scipy.stats import qmc
k=Path(sys.argv[1]);meta=json.loads((k/'meta.json').read_text());m=np.load(k/'mesh.npz');tri=m['tri'];mat=m['mat'];N=len(mat)
i,j=tri.ravel(),np.roll(tri,1,axis=1).ravel();adj=sparse.csr_matrix((np.ones(len(i),'f'),(i,j)),shape=(N,N));adj=adj+adj.T+sparse.eye(N,dtype='f')*3;adj=sparse.diags(1/np.asarray(adj.sum(1)).ravel())@adj
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-8)
def bake(f):
 t=time.time();a=np.load(k/('%02d.npz'%f));p=a['p'];n=a['n'];scene=rtcore_scene.EmbreeScene();mesh=TriangleMesh(scene,p,tri);origin=(p+n*.0012).astype('f')
 def hit(d):return scene.run(origin,np.ascontiguousarray(d,dtype='f'))<0
 vals=[]
 for l in meta['lights']:
  M=np.array(l['matrix'],'f');s=np.array(l['size'],'f');v=np.zeros(N,'f');w=v.copy()
  for uv in qmc.Sobol(2,scramble=False).random_base2(3)+.0625:
   d=norm((np.array(l['p'])+M[:,:2]@((uv-.5)*s)-p).astype('f'));c=np.maximum(.015,np.einsum('ij,ij->i',n,d));v+=hit(d)*c;w+=c
  vals.append(v/w)
 v=np.zeros(N,'f');w=v.copy()
 for j in range(32):
  z=1-(2*j+1)/32;r=np.sqrt(1-z*z);d=np.tile(np.array([r*np.cos(j*2.39996),r*np.sin(j*2.39996),z],'f'),(N,1));c=np.maximum(0,(n@d[0]));v+=hit(d)*c;w+=c
 vals.append(v/w);v=np.stack(vals,axis=1);v=adj@(adj@v)
 np.save(k/('shade%02d'%f),np.rint(np.clip(v,0,1)*63).astype('u1'));print(k,f,round(time.time()-t,2),flush=True)
for f in range(len(meta['times'])):
 if not (k/('shade%02d.npy'%f)).exists():bake(f)
