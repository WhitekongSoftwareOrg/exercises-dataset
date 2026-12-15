"""Shape the shorts between the thigh and waistband for the fixed seat in 0320."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree
from anatomy import smooth,vertex_normals
from rig import NAMES

# Rest height, front depth, seated depth and height (mm), then the two
# components of the local depth direction, from thigh to lower abdomen.
_profile=PchipInterpolator(
    [720,785,827,866,908,955,1000,1040,1080,1120],
    [[-125,-145,716,0,-1],
     [-135,-88,720,.055,-.95],
     [-143,-67,721,.09,-.9],
     [-146,-47,723,.19,-.82],
     [-148,-31,728,.31,-.74],
     [-147,-20,737,.48,-.64],
     [-146,-11,752,.65,-.56],
     [-143,-6,769,.79,-.56],
     [-140,-2,791,.82,-.56],
     [-140,13,826,.83,-.56]])

def seated_waist(rest,skin,mesh,posed,normal,base,rig):
    # The hands overlap this region in the rest pose. Select by joint too.
    names=('Pelvis','Lumbar','Muslo.L','Muslo.R','Pierna.L','Pierna.R','Pecho')
    body=np.isin(skin['bones'][:,0],[NAMES.index(k) for k in names])
    _,y,z=rest.T
    gate=body*smooth(.719,.819,z)*(1-smooth(1.05,1.128,z))*(1-smooth(-.074,.042,y))
    ix=np.flatnonzero(gate>0)
    w=gate[ix,None]
    x,y,z=rest[ix].T
    depth,front,height,dy,dz=_profile(z*1000).T
    offset=y-.001*depth
    width=x*(1-.09*smooth(.77,.85,z)*(1-smooth(.9,1.05,z)))
    target=np.column_stack([width,.001*front+offset*dy,.001*height+offset*dz])
    q=posed.copy()
    q[ix]+=w*(target-q[ix])

    # The skin, hem and cloth have duplicate vertices at material seams.
    # Give those vertices a shared neighbourhood without joining nearby folds.
    _,first,group=np.unique(rest[ix],axis=0,return_index=True,return_inverse=True)
    ids=np.arange(len(rest))
    ids[ix]=ix[group]
    tri=mesh['tri']
    a,b=tri.ravel(),np.roll(tri,1,axis=1).ravel()
    links=csr_matrix((np.ones(len(a)),(ids[a],b)),shape=(len(q),len(q)))
    links+=csr_matrix((np.ones(len(b)),(ids[b],a)),shape=links.shape)
    links=links[ids[ix]]
    links=links.multiply(1/np.asarray(links.sum(1)).clip(1)).tocsr()
    mapped=q[ix].copy()
    for _ in range(32):
        q[ix]+=.55*w*(links@q-q[ix])
    # Average the *displacement* across the narrow trim. The hem has
    # separate fabric and skin edges, which otherwise shrink apart.
    trim=ix[mesh['kind'][ix]==5]
    distance=cKDTree(rest[trim]).query(rest[ix])[0]
    blend=(1-smooth(.002,.016,distance))*np.maximum(smooth(.08,.58,w[:,0]),smooth(1.055,1.09,z)*(1-smooth(.036,.073,abs(x))))
    near=np.flatnonzero(blend>0)
    d,neighbours=cKDTree(rest[ix]).query(rest[ix[near]],k=55)
    kernel=np.exp(-(d/.006)**2)
    kernel/=kernel.sum(1,keepdims=True)
    shift=(kernel[:,:,None]*(q[ix]-mapped)[neighbours]).sum(1)
    q[ix[near]]+=(mapped[near]+shift-q[ix[near]])*blend[near,None]
    q[ix]=q[ix[first[group]]]
    normals=vertex_normals(q,tri,normal)
    base['p'][ix]=q[ix]
    base['n'][ix]=normal[ix]+smooth(0,.15,w)*(normals[ix]-normal[ix])
    rig['bones'][ix]=[NAMES.index('Raiz'),0,0,0]
    rig['w'][ix]=[1,0,0,0]
