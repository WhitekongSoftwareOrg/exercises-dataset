"""Validate the exported bar and foot contacts, including interpolated poses."""
import gzip,json,struct
import numpy as np
from animate import D, deform, geo
from rig import NAMES
import lunge

def rig_data():
    meta=json.loads((D/'0054.json').read_text())
    assert meta['duration']==lunge.DURATION and meta['clipCount']==2
    data=gzip.decompress((D/meta['base']).read_bytes())
    n,nt=struct.unpack_from('<II',data)
    start=8+nt*4+n
    p=np.frombuffer(data,'<i2',3*n,start).reshape(n,3)/10000.
    bones=np.frombuffer(data,'u1',4*n,start+9*n).reshape(n,4)
    weights=np.frombuffer(data,'u1',4*n,start+13*n).reshape(n,4)/255.
    data=gzip.decompress((D/'ej-0054.bin').read_bytes())
    n,nt=struct.unpack_from('<II',data)
    shape=(2,meta['steps']+1,meta['bones'],8)
    palette=np.frombuffer(data,'<f4',int(np.prod(shape)),8+nt*4+18*n).reshape(shape)
    return p,bones,weights,palette

def check():
    p,bones,w,pal=rig_data()
    # Find the closest surface edges to the shaft in the chest frame.
    tri=geo['tri']
    t=tri[(abs(p[tri,0])<.31).all(1)]
    q=p[t,1:]
    d=np.roll(q,-1,axis=1)-q
    u=(((lunge.BAR[1:]-q)*d).sum(-1)/np.maximum(1.e-10,(d*d).sum(-1))).clip(0,1)
    margin=np.linalg.norm(q+d*u[:,:,None]-lunge.BAR[1:],axis=-1).min()-.017
    assert 0<margin<.003,margin
    # Check the foot soles and the moving bar in exactly the same blend as the viewer.
    sole=p[:,2]<.004
    rack=(np.linalg.norm(p[:,1:]-lunge.BAR[1:],axis=1)<.021)
    select=sole|rack
    pos=p[select];normal=np.zeros_like(pos)
    b=bones[select];weights=w[select]
    slide=0.;height=1.;drift=0.;lift=0.
    for side,clip in enumerate(pal):
        assert np.allclose(clip[-1],pal[1-side,0],atol=2.e-5)
        front=pos[:,0]*(1 if side==0 else -1)>0
        toes=pos[:,1]<lunge.BALL_Y
        planted=(front|toes)&sole[select]
        for i in range((len(clip)-1)*5):
            left=clip[i//5];right=clip[i//5+1];v=(i%5)/5
            sign=np.where((left[:,:4]*right[:,:4]).sum(1)<0,-1.,1.)
            transforms=left*(1-v)+right*(v*sign)[:,None]
            points,_=deform(pos,normal,b,weights,transforms)
            if i==0:initial=points
            if i<=3*(len(clip)-1)*5//4:
                slide=max(slide,np.linalg.norm((points-initial)[planted],axis=1).max())
            height=min(height,points[sole[select],2].min())
            if i==(len(clip)-1)*5*13//16:lift=max(lift,points[(~front)&sole[select],2].min())
            local=pos[rack[select]]-lunge.BAR
            indices=np.full((len(local),1),len(transforms)-1)
            world,_=deform(local,local,indices,np.ones_like(indices),transforms)
            drift=max(drift,np.linalg.norm(world-points[rack[select]],axis=1).max())
    print('mm: bar clearance, drift, planted foot motion, floor minimum, step lift',1000*np.array([margin,drift,slide,height,lift]))
    assert slide<.0002 and height>-.0002 and lift>.04 and drift<.0003

if __name__=='__main__':check()

