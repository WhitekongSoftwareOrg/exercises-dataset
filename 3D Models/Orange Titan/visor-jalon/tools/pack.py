import numpy as np,struct,gzip,json,re,pathlib
names,matrix,frames=json.load(open('/tmp/jalmat.json'))
print(len(frames),flush=True)
X=np.fromfile('/tmp/jalpos','f').reshape(len(frames),-1)
mean=X.mean(axis=0,dtype='d').astype('f')
X-=mean
G=X.astype('d')
w,V=np.linalg.eigh(G@G.T)
del G
for n in (10,16,24,32,40):
 print('rms',n,np.sqrt(np.maximum(0,w[:-n]).sum()/X.size)*1000,flush=True)
n=24
v=V[:,-n:][:,::-1].astype('f')
basis=v.T@X
scale=np.maximum(1e-10,np.abs(basis).max(1)/32760)
q=np.round(basis/scale[:,None]).astype('int16')
pred=v@(q.astype('f')*scale[:,None]);err=np.linalg.norm((X-pred).reshape(len(frames),-1,3),axis=2)
print('mm',np.percentile(err,[50,95,99,99.99,100])*1000,flush=True)
coeff=(v*scale)[np.searchsorted(frames,np.arange(1,1113),side='right')-1]
mats=np.array(matrix,'f')
with gzip.open('dist/animation.gz','wb',compresslevel=5) as w:
 for name,arrays in [('motion',[mean,q,coeff]),*[(name,[mats[:,i]]) for i,name in enumerate(names)]]:
  h=json.dumps([name,[a.size for a in arrays]]).encode()
  w.write(struct.pack('<I',len(h)));w.write(h)
  for a in arrays:
   assert np.isfinite(a).all()
   w.write(a.tobytes())
def secs(t):
 a,b,c=map(float,t.replace(',','.').split(':'));return a*3600+b*60+c
subs=[]
for x in pathlib.Path('../Jalón al pecho - Sin marca/Subtítulos.srt').read_text().strip().split('\n\n'):
 _,tim,*txt=x.splitlines()
 subs.append([*map(secs,tim.split(' --> ')),' '.join(txt)])
json.dump(subs,open('src/captions.json','w'))
