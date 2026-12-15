"""Rebind the middle of each arm segment and distribute the elbow transition."""
import numpy as np
from rig import NAMES, REST

def smooth(a, b, x):
    u = np.clip((x-a)/(b-a), 0, 1)
    return u*u*(3-2*u)

def arm_skin(points, indices, weights, raised_profile=False, full_forearm=False):
    points = points.copy()
    dense = np.zeros((len(points), len(NAMES)), dtype=np.float32)
    np.add.at(dense, (np.arange(len(points))[:,None], indices), weights)
    for side in ('L','R'):
        names = [name+'.'+side for name in ('Brazo','Antebrazo','Pronación','Deltoides')]
        upper, fore, twist, delt = [NAMES.index(name) for name in names]
        shoulder, elbow = REST[names[0]]
        wrist = REST[names[1]][1]
        lower_axis = (wrist-elbow)/np.linalg.norm(wrist-elbow)
        upper_axis = (elbow-shoulder)/np.linalg.norm(elbow-shoulder)
        distance = (points-elbow)@lower_axis
        is_arm = dense[:,[upper,fore,twist,delt]].sum(axis=1)
        influence = smooth(.40,.95,is_arm)*smooth(-.175,-.10,distance)
        # Along the shaft every section follows one rigid transform. At the elbow
        # blend rotation over a short band around the joint, not the entire biceps.
        target = np.zeros_like(dense)
        lower = smooth(-.033,.035,distance)
        roll = smooth(.04,.19,distance)*.76
        target[:,upper]=1-lower
        target[:,fore]=lower*(1-roll)
        target[:,twist]=lower*roll
        dense = dense*(1-influence[:,None])+target*influence[:,None]
        # Match the character's relaxed arm profile. The wrist opening stays fitted.
        radial = points-elbow-distance[:,None]*lower_axis
        belly = smooth(.006,.060,distance)*(1-smooth(.155,.222,distance))
        forearm_gain = (.095 if full_forearm else .015) if raised_profile else .15
        points += radial*(forearm_gain*belly*influence)[:,None]
        axial = (points-shoulder)@upper_axis
        shaft = smooth(.15,.37,axial/np.linalg.norm(elbow-shoulder))*(1-smooth(.68,.91,axial/np.linalg.norm(elbow-shoulder)))
        upper_weight = dense[:,upper]+dense[:,delt]
        follow = shaft*smooth(.08,.38,upper_weight)
        dense *= (1-follow[:,None])
        dense[:,upper] += follow
        radial = points-shoulder-axial[:,None]*upper_axis
        belly = smooth(.042,.095,axial)*(1-smooth(.178,.222,axial))
        points -= radial*(.05*belly*smooth(.5,.95,is_arm))[:,None]
        if raised_profile:
            # The outer edge of the relaxed deltoid becomes the upper silhouette
            # during the raise. Blend its protruding tip into the upper arm.
            lateral = np.array([1. if side=='L' else -1.,0.,0.])
            outside = radial@lateral
            taper = smooth(.045,.115,axial)*(1-smooth(.125,.206,axial))
            bulge = smooth(.024,.081,outside)*smooth(.45,.95,is_arm)
            points -= lateral*(.013*taper*bulge)[:,None]
    strongest=np.argsort(dense,axis=1)[:,-4:][:,::-1].copy()
    w=np.take_along_axis(dense,strongest,axis=1)
    return points,strongest.astype('u1'),w/np.maximum(w.sum(1,keepdims=True),1e-8)

def shoulder_weights(points, indices, weights, materials, triangles):
    """Diffuse shoulder influences along the skin, keeping the ribs and forearm separate."""
    from scipy.sparse import csr_matrix
    dense = np.zeros((len(points),len(NAMES)),dtype=np.float32)
    np.add.at(dense,(np.arange(len(points))[:,None],indices),weights)
    skin_faces=triangles[(materials[triangles]==0).all(axis=1)]
    a=skin_faces.ravel()
    b=np.roll(skin_faces,1,axis=1).ravel()
    links=csr_matrix((np.ones(len(a),dtype=np.float32),(a,b)),shape=(len(points),len(points)))
    links=links+links.T
    neighbors=np.asarray(links.sum(axis=1)).clip(1)
    distance=np.minimum.reduce([np.linalg.norm(points-REST['Brazo.'+s][0],axis=1) for s in ('L','R')])
    amount=((1-smooth(.16,.23,distance))*(materials==0)*.65)[:,None]
    for _ in range(18):
        dense += amount*((links@dense)/neighbors-dense)
    strongest=np.argsort(dense,axis=1)[:,-4:][:,::-1].copy()
    blend=np.take_along_axis(dense,strongest,axis=1)
    return strongest.astype('u1'),blend/np.maximum(blend.sum(1,keepdims=True),1e-8)

def vertex_normals(points, triangles, original=None):
    a,b,c=triangles.T
    normal=np.cross(points[b]-points[a],points[c]-points[a])
    result=np.zeros_like(points)
    for index in (a,b,c):np.add.at(result,index,normal)
    length=np.linalg.norm(result,axis=1,keepdims=True)
    result/=np.maximum(length,1e-12)
    if original is not None: result[length[:,0]<1e-10]=original[length[:,0]<1e-10]
    return result
