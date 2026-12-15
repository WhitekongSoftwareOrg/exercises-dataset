"""Local, pose-dependent deltoid insertion for the working arm in 0323."""
import struct
import numpy as np
from scipy.interpolate import CubicSpline
from anatomy import smooth,vertex_normals
from front_raise import skin_patch
from rig import REST,unit,F

# Axial location and three radii in mm. Preserve the cap and taper the
# outside edge before the two muscle bellies arrive at the elbow.
profile=CubicSpline(np.array([0,24,52,79,103,127,150,184,220])*.001,
    np.array([[90,93,91],[83,90,88],[74,85,81],[69,80,71],[71,79,67],
              [70,77,66],[64,72,63],[53,63,56],[47,51,51]])*.001,bc_type='natural')

class LateralRaise:
    def __init__(self,rest,mesh):
        self.tri=mesh['tri']
        self.patches={}
        for side,sign in [('L',1),('R',-1)]:
            sh,el=REST['Brazo.'+side]
            h=(rest-sh)@unit(el-sh)
            mask=(mesh['kind']==0)*smooth(.132,.195,sign*rest[:,0])
            mask*=smooth(-.101,-.035,h)*(1-smooth(.160,.228,h))
            self.patches[side]=skin_patch(rest,mesh,mask,uniform=True)

    def adjust(self,p,n,body,side):
        q=p.copy()
        ix,w,links=self.patches[side]
        sg=1 if side=='L' else -1
        sh=body.bonehead('Brazo.'+side)
        ax=unit(body.bonehead('Antebrazo.'+side)-sh)
        out=sg*unit(np.cross(F,ax))
        fr=unit(F-ax*(F@ax))
        height=(q[ix]-sh)@ax
        x=(q[ix]-sh)@out
        # Redistribute compressed rings along the skin before fitting their
        # radii. Include the small fold at the inner edge in the low pose.
        zone=w[:,0]*smooth(-.050,.041,height)*(1-smooth(.14,.211,height))*smooth(-.07,.037,x)
        inner=.78*w[:,0]*smooth(-.070,-.005,height)*(1-smooth(.05,.13,height))
        zone=np.maximum(zone,inner*(1-smooth(-.04,.015,x)))
        for _ in range(42):
            q[ix]+=.56*zone[:,None]*(links@q-q[ix])
        d=q[ix]-sh
        h=d@ax
        rad=d-ax*h[:,None]
        r=np.linalg.norm(rad,axis=1).clip(.0001)
        c=rad@fr/r
        a=rad@out/r
        front,back,outer=profile(h.clip(0,.22)).T
        goal=1/np.hypot(c/np.where(c>=0,front,back),a/outer)
        fade=smooth(.008,.066,h)*(1-smooth(.137,.208,h))*smooth(-.18,.66,a)*w[:,0]
        goal+=.004*np.exp(-((h-.127)/.040)**2)*(c**4-.65*a**10)
        goal-=.003*np.exp(-((h-.074+.021*c)/.018)**2)
        q[ix]+=rad*(.80*fade*(goal/r-1))[:,None]
        for _ in range(13):
            q[ix]+=.53*zone[:,None]*(links@q-q[ix])
        # Blend the lighting back into the rig at the edge of the patch.
        normal=n.copy()
        update=vertex_normals(q,self.tri,n)
        normal[ix]+=(update[ix]-n[ix])*smooth(0,.23,np.maximum(zone,fade))[:,None]
        return q,normal

    def export(self,steps,base,skin,make,deform,pack_transforms,zipped):
        # The second half retraces the first. Index by frame to match the
        # interpolation of the rig exactly, including the two endpoints.
        assert steps%2==0
        count=steps//2+1
        vertices=np.union1d(*(patch[0] for patch in self.patches.values()))
        offsets=np.empty((2,count,len(vertices),6),'<i2')
        for side,s in enumerate('LR'):
            for frame in range(count):
                body,_=make('0323','dumbbell',(side+frame/steps)*.5)
                p,n=deform(base['p'],base['n'],skin['bones'],skin['w'],pack_transforms(body.transforms()))
                q,normal=self.adjust(p,n,body,s)
                delta=np.column_stack(((q-p)[vertices],(normal-n)[vertices]))
                offsets[side,frame]=np.rint(delta*10000)
        used=np.any(offsets!=0,axis=(0,1,3))
        raw=struct.pack('<II',int(used.sum()),count)+vertices[used].astype('<u4').tobytes()
        name='deltoides-0323.bin'
        zipped(name,raw+offsets[:,:,used,:].tobytes())
        return dict(corrective=name,flexion=[min(i,steps-i)/(count-1) for i in range(steps+1)]*2)
