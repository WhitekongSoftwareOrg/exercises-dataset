"""Flat and incline flies. Use the original undisplaced topology and a continuous arm sweep."""
import json
import axilla
import numpy as np
from animate import deform,pack_transforms,BASE,pack
from rig import ROOT,REST,Pose,X,U,F,unit,turn,basis,NAMES
from review_motion import orient_arm
from anatomy import arm_skin,shoulder_weights,smooth,vertex_normals
from front_raise import shoulder_patch,elbow_patch,fair_shoulders
from shoulder_fit import rib_lock,contour

def fly(progress,torso):
    T=torso[:3,:3]
    tilt=np.rad2deg(np.arctan2(T[2,1],T[1,1]))
    b=Pose(T@REST['Pelvis'][0]+torso[:3,3],tilt)
    frames=[]
    for s,sg in [('L',1),('R',-1)]:
        lat=sg*X
        # The scapula glides forward slightly on closing. The elbow maintains
        # a soft bend as the humerus sweeps in the plane of the upper chest.
        clav=T@turn(U,sg*(5-15*progress))@turn(F,sg*6)
        b.child('Clavicula.'+s,'Pecho',clav)
        b.child('Escápula.'+s,'Pecho',T@turn(U,sg*(3-10*progress))@turn(F,sg*5))
        sh=b.point('Clavicula.'+s,REST['Brazo.'+s][0])
        a=np.deg2rad(-6+94.5*progress)
        bend=np.deg2rad(25-6*progress)
        def arc(angle,drop):
            return T@unit(lat*np.cos(angle)+F*np.sin(angle)-drop*U)
        upper=arc(a,.156-.046*progress)
        lower=arc(a+bend,.031-.044*progress)
        front=T@unit(-lat*np.sin(a)+F*np.cos(a)+.56*U)
        # The authored left and right fists are mirrored. The thumb side
        # of each handle points toward the head, not toward the waist.
        axis=-sg*T@U
        axis=unit(axis-(axis@lower)*lower)
        orient_arm(b,s,upper,lower,axis,front,frame=(sh,clav),upper_front=front)
        # Match the wrist-to-grip offset from the authored hand. A single
        # transform carries the whole hand, wristband, handle and both plates.
        rotation=basis(axis,lower)@basis(X,U).T
        grip=b.wrists[s]+rotation@np.array([0.,-.021,.078])
        frames.append((rotation,grip))
    return b,frames

class Surface:
    def __init__(self,key='0319'):
        self.flat=key=='0308'
        source={'0308':'flat.npz','0319':'incline.npz'}[key]
        m=self.mesh=dict(np.load(ROOT/'raw'/source))
        rest=np.load(ROOT/'raw/neutral/bind.npz')
        kind=np.zeros(len(m['raw']),dtype='u1')
        kind[m['mapping']]=m['kind'][m['group']==0]
        self.top={'kind':kind,'tri':m['faces']}
        p,bi,w=arm_skin(rest['p'],rest['b'],rest['w'],True)
        self.rest=p
        self.bi,self.w=shoulder_weights(p,bi,w,kind,m['faces'])
        self.bi,self.w=axilla.bind(p,self.bi,self.w,kind)
        self.patch=shoulder_patch(p,self.top,True)
        self.elbows=elbow_patch(p,self.top)
        ix,_,_=self.patch
        x,y,z=p[ix].T
        crease=np.sqrt((abs(x)-.18)**2+(y+.043)**2+(z-1.42)**2)
        self.fold=(1-smooth(.032,.091,crease))[:,None]
        # The shorts and the relaxed forearms overlap in bind height.
        # Select the arms by bone membership, leaving the seated legs intact.
        arms=[i for i,name in enumerate(NAMES) if name.startswith(('Brazo.','Antebrazo.','Pronación.'))]
        arm=np.isin(rest['b'][:,0],arms)
        chest=smooth(1.135,1.225,p[:,2])*(1-smooth(1.56,1.635,p[:,2]))
        self.mask=np.maximum(chest,arm)[:,None]
        self.groups=[m['group']==i for i in range(3)]
    def pose(self,v):
        m=self.mesh
        body,frames=fly(v,m['chest'])
        q,_=deform(self.rest,np.zeros_like(self.rest),self.bi,self.w,pack_transforms(body.transforms()))
        q=m['raw']+self.mask*(q-m['raw'])
        ix,influence,_=self.patch
        before=q[ix].copy()
        rib_lock(self.rest,body,q,self.patch)
        q[ix]=before+influence*(q[ix]-before)
        fair_shoulders(q,self.patch,.61,body)
        ix,fade,links=self.elbows
        for _ in range(14):q[ix]+=.43*fade*(links@q-q[ix])
        ix,_,links=self.patch
        fold_rest=q[ix].copy()
        contour(q,body,self.patch,'0319')
        # Keep the inside of the deltopectoral groove off the radial profile.
        q[ix]+=.72*self.fold*(fold_rest-q[ix])
        # At closure spread the narrow anterior fold over adjacent faces,
        # without pulling the pectoral or the far side of the armpit.
        ix,_,links=self.patch
        for _ in range(37):
            q[ix]+=.56*self.fold*smooth(.28,.92,v)*(links@q-q[ix])
        # Both benches sweep across the chest even at full closure.
        axilla.fold(q,body,self.patch,horizontal_sweep=True)
        p=m['p'].copy();n=m['n'].copy()
        p[self.groups[0]]=q[m['mapping']]
        n[self.groups[0]]=vertex_normals(q,m['faces'])[m['mapping']]
        for mask,(rotation,grip) in zip(self.groups[1:],frames):
            p[mask]=m['p'][mask]@rotation.T+grip
            n[mask]=m['n'][mask]@rotation.T
        return p,n,body,frames

def bake(key='0319'):
    folder=BASE/key
    folder.mkdir(exist_ok=True,parents=True)
    obj=Surface(key)
    np.savez(folder/'mesh.npz',tri=obj.mesh['tri'],kind=obj.mesh['kind'])
    for i in range(17):
        p,n,_,_=obj.pose(.5-.5*np.cos(np.pi*i/16))
        for frame in {i,32-i}:np.savez(folder/f'{frame}.npz',p=p,n=n)
    (folder/'info.json').write_text(json.dumps(dict(frames=list(range(33)),duration=3.0,reverseReturn=True)))
    pack(key)

if __name__=='__main__':
    import sys
    bake(*sys.argv[1:])
