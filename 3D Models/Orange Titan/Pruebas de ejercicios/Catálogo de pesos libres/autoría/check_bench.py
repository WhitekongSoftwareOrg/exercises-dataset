"""Verify grip axes, pad contact, and the dumbbell between the feet."""
import numpy as np
from animate import BASE, body_mesh, make, deform, pack_transforms
from rig import AXES, X, U, unit
from check_incline import frames,check as check_fly
from check_standing import check as check_rig

def bench(k):
    base,skin=body_mesh(k)
    for i in range(25):
        body,g=make(k,'ez barbell' if k=='0454' else 'dumbbell',i/24)
        p=deform(base['p'],base['n'],skin['bones'],skin['w'],pack_transforms(body.transforms()))[0]
        if k=='0320':
            from animate import standing_mesh,geo
            reference=standing_mesh()[0]['p']
            legs=(reference[:,2]>.235)&(reference[:,2]<.78)&(geo['kind']==0)
            if i==0:
                fixed=p[legs].copy()
                for sign in (-1,1):
                    # Profile clearance between the two silhouettes at the fold.
                    for depth in (-.18,-.19):
                        strip=legs&(reference[:,0]*sign>0)&(abs(p[:,1]-depth)<.005)
                        top=p[strip&(reference[:,2]<.53),2].max()
                        bottom=p[strip&(reference[:,2]>.64),2].min()
                        assert abs(bottom-top)<.008,(k,sign,depth,top,bottom)
            assert np.allclose(p[legs],fixed,atol=.00001)
        if k=='0454':
            rot,c=g.groups['barra']
            for s,sg in [('L',1),('R',-1)]:
                handle=body.rot['Mano.'+s]@AXES[s]
                assert handle@(-unit(X+sg*.55*(rot@U)))>.99999
                assert np.linalg.norm(body.grips[s]-c-sg*.236*X)<.0001
        for pad in ('respaldo','asiento'):
            if pad not in g.groups:continue
            rot,c=g.groups[pad]
            size=g.first[pad][0][0].max(axis=0)
            distance=(abs((p-c)@rot)-size).max(axis=1).min()
            assert 0<distance<.003,(k,pad,i,distance)
    check_rig(k)

def feet():
    mat=np.load(BASE/'0339'/'mesh.npz')['kind']
    contacts=[]
    for i,(p,_) in enumerate(frames('0339')):
        if not i:first=p
        metal=p[mat==7]
        center=metal.mean(axis=0)
        axis=np.linalg.svd(metal-center,full_matrices=False)[-1][0]
        d=p[mat==0]-center
        along=np.abs(d@axis)
        radial=np.linalg.norm(d-np.outer(d@axis,axis),axis=1)
        for side in (-1,1):
            contacts.append(radial[(along<.075)&(side*d[:,0]>0)].min())
    assert i==32 and np.array_equal(first,p)
    print('0339 minimum and maximum distance to handle axis (mm)',np.round([min(contacts)*1000,max(contacts)*1000],2))
    assert min(contacts)>.010 and max(contacts)<.014

if __name__=='__main__':
    check_fly('0308')
    feet()
    for k in ('0320','0454'):bench(k)
