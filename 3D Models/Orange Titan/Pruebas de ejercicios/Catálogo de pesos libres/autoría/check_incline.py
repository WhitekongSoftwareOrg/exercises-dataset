"""Measure both deltoids in the encoded sequence, including transitions."""
import gzip, struct, json
from animate import D
from incline import Surface,fly
from rig import REST
import numpy as np

def frames(key='0319'):
    meta=json.loads((D/(key+'.json')).read_text())
    reverse=[]
    for i,(name,size) in enumerate(meta['chunks']):
        compressed=(D/name).read_bytes()
        assert len(compressed)==size
        buf=gzip.decompress(compressed)
        if i==0:
            n,indices,count=struct.unpack_from('<III',buf)
            assert count==(len(meta['frames'])//2+1 if meta.get('reverseReturn') else len(meta['frames']))
            previous=np.zeros((14,n),dtype='u1')
            buf=buf[12+4*indices+n:]
        for change in np.frombuffer(buf,dtype='u1').reshape(-1,14,n):
            previous+=change
            p=previous[:6].T.copy().view('<i2')/meta['scale']
            normal=previous[6:9].T.view('i1')/127.
            if meta.get('reverseReturn'):reverse.append((p,normal))
            yield p,normal
    yield from reverse[-2::-1]

def check(key='0319'):
    obj=Surface(key)
    m=obj.mesh
    tri=m['tri']
    rest=obj.rest[m['mapping']]
    skin=tri[(m['kind'][tri]==0).all(1)&(m['group'][tri[:,0]]==0)]
    points=rest[skin].mean(1)
    faces=skin[(abs(points[:,0])>.093)&(points[:,2]>1.22)&(points[:,2]<1.585)]
    fixed=(m['group']==3)|((m['group']==0)&(m['kind']==1))
    fixed_pos=None
    worst=0.;closest=2.;jump=0.
    widths=[]
    for i,(p,n) in enumerate(frames(key)):
        if fixed_pos is None:
            fixed_pos=p[fixed]
            assert np.max(abs(fixed_pos-m['p'][fixed]))<.000064
        assert np.array_equal(p[fixed],fixed_pos)
        if i==0:first=last=p;old=n
        if i==32:assert np.array_equal(first,p)
        body,grips=fly(.5-.5*np.cos(np.pi*i/16),m['chest'])
        if key in ('0308','0319'):
            x,y,z=((p[m['group']==0]-body.hip)@body.torso+REST['Pelvis'][0]).T
            # Cross sections of the lateral thorax, below the armpit.
            widths.append([[np.max(sg*x[(abs(z-h)<.004)&(y>-.060)])
                            for h in (1.28,1.30,1.32,1.34)] for sg in (-1,1)])
        for (rotation,center),group in zip(grips,[1,2]):
            # In the authored fist the thumb is on -X for the left hand
            # and +X for the right. Palms face each other at closure.
            sign=1 if group==1 else -1
            assert -sign*rotation[:,0]@body.torso[:,2]>.99
            if i==16:assert sign*rotation[0,1]>.93
            assert rotation[:,2]@body.torso[:,2]<.05
            mask=m['group']==group
            assert np.max(abs(p[mask]-m['p'][mask]@rotation.T-center))<.000064
        closest=min(closest,p[m['group']==1,0].min()-p[m['group']==2,0].max())
        jump=max(jump,np.linalg.norm(p[faces[:,0]]-last[faces[:,0]],axis=1).max())
        for u in [.25,.5,.75,1.]:
            a,b,c=(last+u*(p-last))[faces].transpose(1,0,2)
            normal=(old+u*(n-old))[faces].mean(1)
            cross=np.cross(b-a,c-a)
            inverted=(cross*normal).sum(axis=1)<0
            area=np.linalg.norm(cross[inverted],axis=1).sum()*5.e5
            worst=max(worst,area)
        last=p;old=n
    print('Frames, maximum reversed area (mm²), minimum grip assembly gap (mm), maximum step (mm)',i+1,worst,closest*1000,jump*1000)
    if widths:
        step=np.max(np.abs(np.diff(widths,axis=0)))
        spread=np.ptp(widths,axis=0).max()
        print('Maximum step and range in rib half-width (mm)',np.round([step*1000,spread*1000],2))
        assert step<.002 and spread<.009
    assert i==32 and worst<.5 and closest>.02 and jump<.09

if __name__=='__main__':
    import sys
    check(*sys.argv[1:])
