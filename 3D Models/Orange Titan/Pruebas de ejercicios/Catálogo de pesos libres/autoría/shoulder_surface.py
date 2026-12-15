"""Reconcile the chest and arm skin in a common thorax frame."""
import numpy as np
from front_raise import skin_patch
from rig import REST,unit,F
from anatomy import smooth
from shoulder_fit import profile

def sculpt(rest,p,b,m,k):
    x,y,z=rest.T
    region=smooth(1.165,1.255,z)*(1-smooth(1.528,1.610,z))*smooth(.059,.134,abs(x))
    ix,w,A=skin_patch(rest,m,region,uniform=True)
    ref=rest[ix]
    x,y,z=ref.T
    x=abs(x)
    w=w[:,0]
    start=REST['Pelvis'][0]
    q=(p-b.hip)@b.torso+start
    # The arm and flank are separated by a narrow gap in the bind pose.
    # Preserve the serratus and the fold underneath the pectoral.
    ribs=(1-smooth(.153,.182,x))*(1-smooth(1.335,1.428,z))*w

    narrow=k in ('0574','0454')
    high=k in ('2137','1457','0405','0426')
    direction=unit(b.bonehead('Antebrazo.L')-b.bonehead('Brazo.L'))@b.torso
    reach=smooth(.48,.91,-direction[1])
    if not narrow:
        q[ix]+=ribs[:,None]*(ref-q[ix])*(1-.16*reach)
    zone=w*smooth(.109,.19,x)*(1-smooth(1.49,1.57,z))
    for _ in range(35 if narrow else 12):
        q[ix]+=.54*zone[:,None]*(A@q-q[ix])
    for s,sg in [('L',1),('R',-1)]:
        arm='Brazo.'+s
        sh=(b.bonehead(arm)-b.hip)@b.torso+start
        axis=unit(b.bonehead('Antebrazo.'+s)-b.bonehead(arm))@b.torso
        f=b.rot[arm]@F@b.torso
        f=unit(f-axis*(axis@f))
        lateral=sg*np.cross(f,axis)
        elev=smooth(.22,.91,axis[2]) if high else 0
        d=q[ix]-sh
        h=d@axis
        rad=d-axis*h[:,None]
        r=np.linalg.norm(rad,axis=1).clip(.0001)
        c=rad@f/r
        l=rad@lateral/r
        bi,tri,outer,inner=profile(h.clip(0,.235)).T
        goal=1/np.hypot(c/np.where(c>0,bi,tri),l/np.where(l>0,outer,inner))
        goal+=.008*np.exp(-((h-.119)/.062)**2)*(c**4)+.003
        goal+=elev*.010*np.exp(-((h-.053)/.123)**2)
        # Mark the insertion and restore posterior fullness.
        cap=np.exp(-((h-.018+.019*c)/.049)**2)
        groove=np.exp(-((h-.077+.02*c)/.019)**2)
        goal+=.008*cap-.005*groove+.005*np.maximum(-c,0)**3
        coverage=w*(sg*ref[:,0]>0)*smooth(.14,.20,x)
        coverage*=smooth(-.059,.024,h)*(1-smooth(.16,.218,h))*smooth(.014,.047,r)*(1-smooth(.099,.157,r))
        q[ix]+=rad*(coverage*(goal/r-1)*(.78 if narrow else .65)*(1-.70*reach if not narrow else 1))[:,None]
        # Move the axillary web up and back between chest and arm.
        ax,ay,az=q[ix].T
        lat=sg*ax
        gate=smooth(.108,.177,lat)*(1-smooth(.190,.287,lat))
        gate*=smooth(1.235,1.336,az)*(1-smooth(1.35,1.452,az))*w
        gate*=smooth(-.084,-.009,ay)*(1-smooth(.064,.144,ay))
        if not narrow:
            limit=(1-.84*elev)*(1-.42*reach)
            q[ix,1]+=.037*gate*limit
            q[ix,2]+=.036*gate*limit
            q[ix,0]-=sg*.015*gate*limit
        if high:
            # Shoulder blades and the back of the arm remain separate.
            ax,ay,az=q[ix].T
            lat=sg*ax
            outer=smooth(.133,.216,lat)*smooth(-.092,.007,ay)*w*elev
            q[ix,0]+=sg*outer*(.017*np.exp(-((az-1.40)/.076)**2)+.010*np.exp(-((az-1.60)/.096)**2))
            q[ix,1]+=outer*.009*np.exp(-((az-1.59)/.124)**2)
    for _ in range(18):
        q[ix]+=.54*zone[:,None]*(A@q-q[ix])
    # Relax compressed triangles inside the joint more than the cap.
    inner=(1-smooth(.185,.24,x))*smooth(.121,.173,x)*smooth(1.306,1.375,z)*(1-smooth(1.425,1.49,z))
    for _ in range(43):
        q[ix]+=.56*inner[:,None]*(A@q-q[ix])
    if high:
        # Keep a continuous mid-arm section as the humerus comes upright.
        # Only the shaft follows this profile. The cap, elbow and ribs are free.
        for s,sg in [('L',1),('R',-1)]:
            arm='Brazo.'+s
            sh=(b.bonehead(arm)-b.hip)@b.torso+start
            axis=unit(b.bonehead('Antebrazo.'+s)-b.bonehead(arm))@b.torso
            front=b.rot[arm]@F@b.torso
            front=unit(front-axis*(axis@front))
            d=q[ix]-sh
            h=d@axis
            radial=d-axis*h[:,None]
            radius=np.linalg.norm(radial,axis=1).clip(.0001)
            c=radial@front/radius
            lateral=radial@np.cross(front,axis)/radius
            bi,tri,outer,inner=profile(h.clip(0,.235)).T
            # Rounded belly and a slightly broader posterior compartment.
            belly=np.exp(-((h-.127)/.049)**2)
            depth=np.where(c>0,bi+.006*belly,tri+.009*belly)
            width=.5*(outer+inner)+.004
            target=1/np.hypot(c/depth,lateral/width)
            band=smooth(.014,.073,h)*(1-smooth(.164,.215,h))
            band*=smooth(.15,.193,sg*ref[:,0])*smooth(.022,.048,radius)*(1-smooth(.095,.12,radius))
            q[ix]+=(.90*band*(target/radius-1))[:,None]*radial
            # Separate the flexor and extensor bellies along the long axis.
            strength=smooth(-.52,.62,axis[2])
            relief=(.008*c**4-.0045*lateral**8)*np.exp(-((h-.119)/.062)**2)
            relief+=.007*np.exp(-((h-.056+.026*c)/.035)**2)*np.maximum(0,-c)**2
            relief-=.0038*np.exp(-((h-.075-.018*c)/.017)**2)
            q[ix]+=(strength*band*relief/radius)[:,None]*radial
            # Blend the shoulder cap into the rear wall of the axilla.
            px,py,pz=q[ix].T
            lat=sg*px
            cap=smooth(.207,.301,lat)*smooth(.40,.95,axis[2])*w
            q[ix,0]-=sg*cap*.017*np.exp(-((pz-1.534)/.041)**2)
            back=smooth(.11,.198,lat)*(1-smooth(.20,.29,lat))*smooth(-.06,.02,py)
            lat_fold=back*w*smooth(.25,.87,axis[2])
            q[ix,0]+=sg*lat_fold*(.012*np.exp(-((pz-1.379)/.081)**2)-.009*np.exp(-((pz-1.466)/.051)**2))
            q[ix,1]+=lat_fold*.012*np.exp(-((pz-1.409)/.083)**2)
        for _ in range(10):
            q[ix]+=.48*zone[:,None]*(A@q-q[ix])
    p[ix]=(q[ix]-start)@b.torso.T+b.hip

def corrected(key,base,p,n,body,mesh):
    """Pose delta for the two rigs. Leave the lighting outside the patch intact."""
    from anatomy import vertex_normals
    q=p.copy()
    sculpt(base,q,body,mesh,key)
    mask=np.linalg.norm(q-p,axis=1)
    amount=smooth(.00002,.002,mask)[:,None]
    normal=n+amount*(vertex_normals(q,mesh['tri'],n)-n)
    normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1.e-9)
    return q,normal

def export(key,steps,base,skin,make,deform,pack_transforms,zipped,mesh):
    """Match the rig's own interpolation clock for the geometry and ground shadows."""
    import struct
    frames=[]
    for i in range(steps//2+1):
        body,_=make(key,'barbell',i/steps)
        p,n=deform(base['p'],base['n'],skin['bones'],skin['w'],pack_transforms(body.transforms()))
        q,normal=corrected(key,base['p'],p,n,body,mesh)
        frames.append(np.rint(np.column_stack([q-p,normal-n])*10000).astype('<i2'))
    delta=np.array(frames)
    ids=np.flatnonzero(np.any(delta!=0,axis=(0,2))).astype('<u4')
    name='deltoides-'+key+'.bin'
    zipped(name,struct.pack('<II',len(ids),len(frames))+ids.tobytes()+delta[:,ids].tobytes())
    return dict(corrective=name,flexion=[2*min(i,steps-i)/steps for i in range(steps+1)])
