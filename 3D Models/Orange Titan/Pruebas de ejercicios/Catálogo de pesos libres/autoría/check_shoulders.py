"""Measure the skinned arm circumference proxy and the Bulgarian split squat supports."""
from animate import BASE, D, deform, geo
from check_standing import check
from rig import F, unit
from motion import make
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
import numpy as np
import gzip, json, struct

def sections(k):
    count=len(json.loads((BASE/k/'info.json').read_text())['frames'])-1
    diameters=[]
    step=np.arange(48)*np.pi/24
    for i in range(count+1):
        p=np.load(BASE/k/f'{i}.npz')['p']
        if i==0:initial=p
        if i==count:assert np.array_equal(initial,p)
        b,_=make(k,'dumbbell',i/count)
        sc=rtcore_scene.EmbreeScene()
        mesh=TriangleMesh(sc,np.ascontiguousarray(p,'f'),np.ascontiguousarray(geo['tri'],'i4'))
        widths=[]
        for side in 'LR':
            shoulder=b.bonehead('Brazo.'+side)
            axis=unit(b.bonehead('Antebrazo.'+side)-shoulder)
            u=unit(np.cross(F,axis))
            rays=np.cos(step[:,None])*u+np.sin(step[:,None])*np.cross(axis,u)
            origins=shoulder+np.repeat([.09,.115,.132],48)[:,None]*axis
            radii=sc.run(np.ascontiguousarray(origins,'f'),np.tile(rays,(3,1)).astype('f'),query='DISTANCE')
            widths.append(2*np.sqrt(np.mean(radii.reshape(3,-1)**2,axis=1)))
        diameters.append(widths)
    spread=np.ptp(np.array(diameters),axis=0)*1000
    print(k,'Diameter range in mm, both arms',spread.round(2),flush=True)
    if k=='0426':assert spread.max()<3.

def supports():
    meta=json.loads((D/'0410.json').read_text())
    raw=gzip.decompress((D/meta['base']).read_bytes())
    n,nt=struct.unpack_from('<II',raw)
    offset=8+nt*4+n
    rest=np.frombuffer(raw,'<i2',3*n,offset).reshape(n,3)/10000
    bones=np.frombuffer(raw,'u1',4*n,offset+9*n).reshape(n,4)
    weights=np.frombuffer(raw,'u1',4*n,offset+13*n).reshape(n,4)/255
    data=gzip.decompress((D/'ej-0410.bin').read_bytes())
    n,nt=struct.unpack_from('<II',data)
    size=(2,meta['steps']+1,meta['bones'],8)
    clips=np.frombuffer(data,'<f4',int(np.prod(size)),8+nt*4+18*n).reshape(size)
    raw=gzip.decompress((D/meta['corrective']).read_bytes())
    count,steps=struct.unpack_from('<II',raw)
    vertices=np.frombuffer(raw,'<u4',count,8)
    patches=np.frombuffer(raw,'<i2',offset=8+4*count).reshape(2,steps,count,6)
    flex=np.array(meta['flexion']).reshape(2,-1)
    assert flex.min()>=0 and flex.max()<=1 and not patches[:,0].any()
    for sign,clip,patch,depth in zip([1,-1],clips,patches,flex):
        front=rest[:,0]*sign>0
        sole=front&(rest[:,2]<.006)
        rearfoot=~front&(rest[:,2]<.17)
        knee=~front&(rest[:,2]>.46)&(rest[:,2]<.68)
        # Check the displayed corrective against the underlying skeleton.
        from scipy.spatial import cKDTree
        x,y,z=rest.T
        thigh=(sign*x>.041)&(sign*x<.24)&(geo['kind']==0)&(z>.59)&(z<.82)&(y<.025)
        belly=(abs(x)<.155)&(geo['kind']==0)&(y<0)&(z>1.038)&(z<1.225)
        distal=thigh&(z<.75)
        motion=np.linalg.norm(patch[:,:,0:3].astype(float),axis=2)[:,distal[vertices]]
        mean=motion.sum(axis=1)/distal.sum()*.0001
        assert mean[steps//2]<.01 and mean.max()<.025
        clearance=1.
        keep=sole|rearfoot|knee|thigh|belly
        pos=rest[keep];normal=np.zeros_like(pos)
        selected=keep[vertices]
        ids=np.searchsorted(np.flatnonzero(keep),vertices[selected])
        low=1.;gap=[];drift=0.
        for i,pal in enumerate(clip[:80]):
            q,_=deform(pos,normal,bones[keep],weights[keep],pal)
            amount=depth[i]*(steps-1)
            lo=min(steps-2,int(amount))
            t=amount-lo
            delta=patch[lo,selected,:3]*(1-t)+patch[lo+1,selected,:3]*t
            q[ids]+=np.rint(delta)*.0001
            if depth[i]>.4:
                gap_to_belly=cKDTree(q[belly[keep]]).query(q[thigh[keep]])[0].min()
                clearance=min(clearance,gap_to_belly)
            if i==0:start=q[sole[keep]]
            drift=max(drift,np.linalg.norm(q[sole[keep]]-start,axis=1).max())
            low=min(low,q[knee[keep],2].min())
            gap.append(q[rearfoot[keep]&(q[:,1]>.509),2].min()-.2925)
        print('0410',sign,'front drift, knee gap, rear foot gap in mm',np.round(np.array([drift,low,min(gap),max(gap)])*1000,2))
        print('0410',sign,'mean quad offset at half/full depth, minimum sampled abdominal clearance (mm)',
              np.round(np.array([mean[steps//2],mean[-1],clearance])*1000,2))
        assert clearance>.02
        assert drift<.0002 and -.001<low<.01 and max(np.abs(gap))<.003

if __name__=='__main__':
    supports()
    for k in ('0426','0120','0521','0410'):
        check(k)
        if k!='0410':sections(k)
