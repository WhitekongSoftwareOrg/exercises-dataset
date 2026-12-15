import os,json,gzip,struct,sys
from pathlib import Path
import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from scipy import sparse
import threading
BASE=Path(os.environ.get('WK_SAMPLE_DIR',Path(__file__).resolve().parent/'raw'))
DEST=Path('visor-pesos-libres/dist/assets')
lights=json.loads((DEST/'0285.json').read_text())['lights']
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-8)
def shadows(p,n,tri):
 scene=rtcore_scene.EmbreeScene();mesh=TriangleMesh(scene,np.ascontiguousarray(p,'f'),np.ascontiguousarray(tri,'i4'));orig=np.ascontiguousarray(p+n*.0015,'f')
 def hit(d):return scene.run(orig,np.ascontiguousarray(d,'f'))<0
 vals=[]
 for l in lights:
  m=np.array(l['matrix'])[:,:2];result=np.zeros(len(p))
  for xy in [(-.28,-.20),(.25,.28),(-.21,.29),(.26,-.25)]:
   d=unit(np.array(l['p'])+m@(np.array(xy)*l['size'])-p);result+=hit(d)
  vals.append(result*.25)
 v=np.zeros(len(p));w=v.copy()
 for j in range(12):
  z=1-(2*j+1)/12;r=np.sqrt(1-z*z);d=np.array([r*np.cos(j*2.39996),r*np.sin(j*2.39996),z]);c=np.maximum(0,(n@d));v+=hit(np.broadcast_to(d,p.shape))*c;w+=c
 vals.append(v/np.maximum(w,1e-6));return np.column_stack(vals)
def adjacency(tri,count):
 i,j=tri.ravel(),np.roll(tri,1,axis=1).ravel();adj=sparse.csr_matrix((np.ones(len(i),'f'),(i,j)),shape=(count,count));adj=adj+adj.T+sparse.eye(count,dtype='f')*3;return sparse.diags(1/np.asarray(adj.sum(1)).ravel())@adj
def compact_return(key):
 """Keep an exact mirrored return only once, including all light channels."""
 path=DEST/(key+'.json')
 meta=json.loads(path.read_text())
 if meta.get('reverseReturn'):return
 chunks=meta['chunks']
 blocks=[gzip.decompress((DEST/name).read_bytes()) for name,_ in chunks]
 n,nt,count=struct.unpack_from('<III',blocks[0])
 header=12+nt*4+n
 data=np.frombuffer(b''.join(blocks),'u1',offset=header).reshape(count,14*n)
 poses=data.cumsum(0,dtype='u1')
 assert count%2==1 and np.array_equal(poses,poses[::-1])
 half=count//2+1
 end=header+half*14*n
 kept=[]
 for (name,size),block in zip(chunks,blocks):
  if end<=0:break
  part=bytearray(block[:end])
  if not kept:struct.pack_into('<I',part,8,half)
  if part!=block:
   packed=gzip.compress(part,compresslevel=5,mtime=0)
   (DEST/name).write_bytes(packed)
   size=len(packed)
  kept.append([name,size])
  end-=len(part)
 assert end==0
 meta.update(chunks=kept,reverseReturn=True)
 path.write_text(json.dumps(meta,separators=(',',':')))
 for name,_ in chunks[len(kept):]:
  assert name.startswith(key+'-cat-') and Path(name).name==name
  (DEST/name).unlink()

def pack(key):
 folder=BASE/key
 if key in ('0315','0372','1627') and (folder/"repair-curl").exists():
  from clean_curl import repair
  repair(folder)
  (folder/"repair-curl").unlink()
 info=json.loads((folder/'info.json').read_text());m=np.load(folder/'mesh.npz');tri=m['tri'];mat=m['kind'];N=len(mat);chunks=[]
 frames=info['frames']
 reverse=info.get('reverseReturn',False)
 count=len(frames)//2+1 if reverse else len(frames)
 header=struct.pack('<III',N,tri.size,count)+tri.astype('<u4').tobytes()+mat.tobytes()
 last=np.zeros((14,N),'u1');adj=adjacency(tri,N);bounds=[]
 for ix in range(count):
  a=np.load(folder/f'{ix}.npz');p=a['p'];n=a['n'];bounds.append([p.min(0).tolist(),p.max(0).tolist()]);assert np.isfinite(p).all()
  sh=np.rint(np.clip(adj@(adj@shadows(p,n,tri)),0,1)*63).astype('u1')
  if key=='neutral':np.save(folder/'shade.npy',sh);return
  # The furthest rack and bench supports may extend outside the original compression range.
  coords=np.rint(p*8000);assert np.abs(coords).max()<32768,(key,p.min(),p.max())
  cur=np.concatenate([np.ascontiguousarray(coords.astype('<i2')).view('u1'),np.rint(n*127).astype('i1').view('u1'),sh],axis=1).T
  header+=(cur-last).tobytes();last=cur
  if len(header)>5500000 or ix==count-1:
   name=f'{key}-cat-{len(chunks)}.bin';data=gzip.compress(header,compresslevel=5,mtime=0);(DEST/name).write_bytes(data);chunks.append([name,len(data)]);header=b''
 base=json.loads((DEST/'0285.json').read_text())
 meta=dict(skin=base['skin'],lights=lights,chunks=chunks,sequence=True,scale=8000,frames=frames,duration=info['duration'],bounds=[np.min(np.array(bounds)[:,0,:],axis=0).tolist(),np.max(np.array(bounds)[:,1,:],axis=0).tolist()])
 if reverse:meta['reverseReturn']=True
 (DEST/f'{key}.json').write_text(json.dumps(meta,separators=(',',':')));print('PACKED',key,sum(i[1] for i in chunks),flush=True)
 if key in ('0308','0319','1760','0041','0834','0396','0120','0310','0351'):compact_return(key)
if __name__=='__main__':pack(sys.argv[1])
