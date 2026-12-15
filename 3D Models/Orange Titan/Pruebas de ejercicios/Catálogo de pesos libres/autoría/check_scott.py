"""Measure dark slivers in the encoded Scott curls and their transitions."""
import numpy as np
from animate import BASE
from check_incline import frames

def check(key):
    mesh=np.load(BASE/key/'mesh.npz')
    tri=mesh['tri']
    faces=tri[(mesh['kind'][tri]==0).all(1)]
    worst=0.
    for i,(p,n) in enumerate(frames(key)):
        if not i:last,old=p,n
        for t in (.25,.5,.75,1.):
            points=last+t*(p-last)
            x,_,z=points[faces].mean(1).T
            region=faces[(z>.77)&(z<1.38)&(abs(x)<.31)]
            a,b,c=points[region].transpose(1,0,2)
            normal=(old+t*(n-old))[region].mean(1)
            cross=np.cross(b-a,c-a)
            inverted=(cross*normal).sum(1)<0
            center=points[region[inverted]].mean(1)
            assert not (abs(center[:,0])<.11).any(),(key,i,t,'central torso')
            area=np.linalg.norm(cross[inverted],axis=1)*5.e5
            assert area.sum()<2. and area.max(initial=0)<.8,(key,i,t,area)
            worst=max(worst,area.sum())
        last,old=p,n
    assert i==16
    print(key,'OK, maximum combined inverted area near arms (mm²)',round(worst,3))

if __name__=='__main__':
    for key in ('1627','0372'):check(key)
