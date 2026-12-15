import os,sys,json,numpy as np,gzip,struct
from pathlib import Path
out=Path(os.environ['P'])/'dist/assets'
for code in sys.argv[1:]:
 k=Path(code);meta=json.loads((k/'meta.json').read_text());m=np.load(k/'mesh.npz');tri=m['tri'];mat=m['mat'];N=len(mat);chunks=[]
 header=struct.pack('<III',N,tri.size,len(meta['times']))+tri.astype('<u4').tobytes()+mat.tobytes()
 last=np.zeros((14,N),dtype='u1')
 for f in range(len(meta['times'])):
  a=np.load(k/('%02d.npz'%f));p=np.rint(a['p']*12000);assert abs(p).max()<32767
  xyz=np.ascontiguousarray(p,dtype='<i2').view('u1');n=np.rint(a['n']*127).astype('i1').view('u1');v=np.load(k/('shade%02d.npy'%f));cur=np.concatenate([xyz,n,v],axis=1).T
  header+=(cur-last).tobytes();last=cur
  if len(header)>5500000 or f==len(meta['times'])-1:
   name=code+'-'+str(len(chunks))+'.bin';b=gzip.compress(header,compresslevel=5,mtime=0);(out/name).write_bytes(b);chunks.append([name,len(b)]);header=b''
 meta['chunks']=chunks;(out/(code+'.json')).write_text(json.dumps(meta,ensure_ascii=False));print(code,sum(x[1] for x in chunks),flush=True)
