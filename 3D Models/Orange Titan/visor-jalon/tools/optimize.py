import numpy as np,gzip,struct,json,meshoptimizer as mo
from pathlib import Path
def read(file,types):
 with gzip.open(file,'rb') as f:
  while size:=f.read(4):
   name,lens=json.loads(f.read(int.from_bytes(size,'little')))
   yield name,[np.frombuffer(f.read(n*np.dtype(t).itemsize),dtype=t).copy() for n,t in zip(lens,types)]
def write(f,n,arr):
 h=json.dumps([n,[a.size for a in arr]]).encode()
 f.write(struct.pack('<I',len(h))+h)
 for a in arr:f.write(a.tobytes())
def simple(p,idx,ratio,err):
 out=np.empty_like(idx);error=np.empty(1,'f')
 count=mo.simplify(out,idx,p,target_index_count=int(len(idx)*ratio),target_error=err,options=mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=error)
 print(n,len(idx)//3,count//3,round(error[0]*1000,3))
 return out[:count]
for file in ('gym','machine'):
 dest=Path('dist/'+file+'.gz');raw=Path('/tmp/'+file+'Hi.gz')
 with gzip.open(dest,'wb',compresslevel=7) as f:
  for n,(p,v,c,idx) in read(raw,['f','b','B','I']):
   p=p.reshape(-1,3)
   if file=='gym' and n not in ['g01','g02','g14']:idx=simple(p,idx,.08,.009)
   if file=='machine' and len(idx)>18000:idx=simple(p,idx,.16,.00055)
   ids,new=np.unique(idx,return_inverse=True)
   write(f,n,[p[ids],v.reshape(-1,3)[ids],c.reshape(-1,4)[ids],new.astype('I')])
n,(p,)=next(read('dist/animation.gz',['f']))
n,(idx,)=next(read('dist/body.gz',['I']))
with gzip.open('dist/lod.gz','wb') as f:
 write(f,n,[simple(p.reshape(-1,3),idx,.23,.0012)])
