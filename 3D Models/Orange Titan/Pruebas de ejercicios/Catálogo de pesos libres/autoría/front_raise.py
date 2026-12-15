"""Pose-space shoulder, elbow and wrist corrections for free-weight exercises."""
import numpy as np
from scipy.sparse import csr_matrix
from anatomy import smooth
from rig import REST, unit

def shoulder_patch(rest, mesh, overhead=False):
    """Select a continuous patch on the skin, excluding disconnected props and the neck."""
    distance=np.minimum.reduce([np.linalg.norm(rest-REST['Brazo.'+s][0],axis=1) for s in 'LR'])
    skin_mask=(mesh['kind']==0)
    influence=(1-smooth(.155,.245,distance))*smooth(.125,.184,abs(rest[:,0]))*skin_mask
    if overhead:
        influence=(1-smooth(.16,.27,distance))*smooth(.082,.154,abs(rest[:,0]))*skin_mask
    return skin_patch(rest,mesh,influence,uniform=overhead)

def skin_patch(rest,mesh,influence,uniform=False):
    skin_mask=mesh['kind']==0
    patch=np.flatnonzero(influence>0)
    tri=mesh['tri']
    faces=tri[skin_mask[tri].all(1)]
    a,b=faces.ravel(),np.roll(faces,1,axis=1).ravel()
    weight=1/np.maximum(np.linalg.norm(rest[a]-rest[b],axis=1),.0025)
    if uniform:weight=np.ones_like(weight)
    links=csr_matrix((weight,(a,b)),shape=(len(rest),len(rest)))
    links=(links+links.T)[patch]
    links=links.multiply(1/np.asarray(links.sum(1)).clip(1e-8)).tocsr()
    return patch,influence[patch,None],links

def fair_shoulders(points,patch,progress,body):
    selected,falloff,links=patch
    # Diffuse over the posed skin surface, so opposite sides of the armpit stay separate.
    amount=(.22+.55*progress)*falloff
    for _ in range(38):
        points[selected]+=amount*(links@points-points[selected])

    # Preserve the shape of the muscle belly as the axillary fold opens.
    for side in 'LR':
        shoulder=body.bonehead('Brazo.'+side)
        elbow=body.bonehead('Antebrazo.'+side)
        axis=unit(elbow-shoulder)
        delta=points[selected]-shoulder
        axial=delta@axis
        radial=delta-axial[:,None]*axis
        belly=smooth(.033,.115,axial)*(1-smooth(.135,.225,axial))
        envelope=1-smooth(.078,.110,np.linalg.norm(radial,axis=1))
        points[selected]+=.07*progress*radial*falloff*(belly*envelope)[:,None]

def elbow_patch(rest,mesh):
    """Relax only the skin around the elbow crease, leaving both shafts intact."""
    distance=np.minimum.reduce([np.linalg.norm(rest-REST['Antebrazo.'+s][0],axis=1) for s in 'LR'])
    skin=(mesh['kind']==0)
    influence=(1-smooth(.065,.14,distance))*skin*smooth(.153,.215,abs(rest[:,0]))
    return skin_patch(rest,mesh,influence)

def fit_cuffs(points,rest,materials,body):
    """Seat the tapered wristbands on the forearm, independent of wrist flexion."""
    for side,sg in [('L',1),('R',-1)]:
        cuff=(materials==3)&(sg*rest[:,0]>0)
        fore='Antebrazo.'+side
        wrist=body.wrists[side]
        axis=unit(body.bonehead(fore)-wrist)
        v=(rest[cuff]-REST[fore][1])@body.rot[fore].T
        points[cuff]=wrist+v-axis*.006
        # The original hand and forearm are separate shells. Tuck both inside
        # the sleeve, blending out above its wide rim and below the narrow one.
        selection=(sg*rest[:,0]>.182)&(np.linalg.norm(rest-REST[fore][1],axis=1)<.168)&np.isin(materials,[0,5])
        d=points[selection]-wrist
        h=d@axis
        radial=d-h[:,None]*axis
        radius=np.linalg.norm(radial,axis=1)
        fade=smooth(-.035,-.007,h)*(1-smooth(.086,.145,h))*(1-smooth(.069,.095,radius))
        limit=.037+.010*np.clip(h/.085,0,1)
        scale=np.clip(1-limit/np.maximum(radius,1.e-6),0,1)*fade
        points[selection]-=radial*scale[:,None]

def overhead_contour(points,body,patch):
    # At full elevation the lateral deltoid rolls down and the skin of the
    # axillary fold stretches. Soften the crease towards the chest and back.
    selected,falloff,links=patch
    for side,sg in [('L',1),('R',-1)]:
        shoulder=body.bonehead('Brazo.'+side)
        axis=unit(body.bonehead('Antebrazo.'+side)-shoulder)
        if axis[2]<.8:continue
        lat=np.array([sg,0.,0.])
        lat=unit(lat-axis*(lat@axis))
        delta=points[selected]-shoulder
        axial=delta@axis
        radial=delta-axial[:,None]*axis
        outside=radial@lat
        weight=smooth(-.065,.016,axial)*(1-smooth(.09,.196,axial))*smooth(.012,.083,outside)
        points[selected]-=.012*(weight[:,None]*falloff)*lat
        amount=.65*falloff*(1-smooth(.06,.17,axial))[:,None]*smooth(-.18,-.10,delta[:,0:1]*sg)
        for _ in range(52):
            points[selected]+=amount*(links@points-points[selected])

def cup_contact(points,hand_mask,gear,sign):
    """Cup one side of the upper plate without crossing the other hand."""
    rotation,origin=gear.groups['copa']
    local=(points[hand_mask]-origin)@rotation
    height,depth,lateral=local.T
    # Keep the curvature of each knuckle while flattening the closed
    # grip under the plate. Ease out to the unchanged wrist.
    width=sign*lateral
    weight=(1-smooth(.067,.115,width))*(1-smooth(.046,.089,abs(depth)))
    height+=(.047-height)*.34*weight
    width=.0004+.005*np.logaddexp(0.,(width-.0004)/.005)
    # The thumbs flank the shaft, the other fingers meet behind it.
    shaft=.0145*np.sqrt(np.maximum(0.,1-(depth/.015)**2))
    lateral[:]=sign*(shaft+.0025*np.logaddexp(0.,(width-shaft)/.0025))
    radius=np.hypot(depth,lateral)
    rim=1-smooth(.073,.092,radius)
    height-=rim*np.logaddexp(0.,(height-.0653)/.003)*.003
    points[hand_mask]=local@rotation.T+origin


def lateral_back(points,body,patch,progress):
    """Limit outward drag below the armpit as the arm rises."""
    selected,falloff,links=patch
    rest_hip=REST['Pelvis'][0]
    local=(points[selected]-body.hip)@body.torso+rest_hip
    x,y,z=local.T
    flank=smooth(.064,.163,abs(x))*(1-smooth(.234,.33,abs(x)))
    band=smooth(1.17,1.30,z)*(1-smooth(1.33,1.445,z))
    weight=flank*band*smooth(-.087,.026,y)*progress*falloff[:,0]
    points[selected,0]-=.032*np.sign(x)*weight
    for _ in range(10):
        points[selected]+=.5*weight[:,None]*(links@points-points[selected])
