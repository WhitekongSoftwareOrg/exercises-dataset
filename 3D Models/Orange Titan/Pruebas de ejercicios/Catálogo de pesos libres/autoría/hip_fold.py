"""Local deformation of the leading thigh, hem and hip crease in the Bulgarian split squat."""
from anatomy import smooth,vertex_normals
from rig import NAMES
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.sparse import csr_matrix
from functools import lru_cache

@lru_cache(maxsize=1)
def setup():
 from animate import split_mesh,geo
 base,sk=split_mesh()
 p=base['p']
 yarn=np.isin(sk['bones'][:,0],[NAMES.index(a) for a in ('Pelvis','Lumbar','Muslo.L','Muslo.R','Pierna.L','Pierna.R')])
 def relaxer():
  tri=geo['tri']
  a,b=tri.ravel(),np.roll(tri,1,axis=1).ravel()
  from scipy.spatial import cKDTree
  ids=np.flatnonzero(yarn&(p[:,2]>.5)&(p[:,2]<1.13))
  pairs=ids[cKDTree(p[ids]).query_pairs(.001,output_type='ndarray')]
  a=np.r_[a,pairs[:,0]];b=np.r_[b,pairs[:,1]]
  l=csr_matrix((np.ones(len(a)),(a,b)),shape=(len(p),len(p)))
  l=l+l.T
  return l.multiply(1/np.asarray(l.sum(1)).clip(1)).tocsr()
 
 return p,yarn,relaxer(),geo['tri']

# Bind Z, front, back, flexed front (y,z), flexed back (y,z) at half and full depth.
table=np.array([
 [525,-42,120, -424,-30,-278,-114,-364,185,-278,38],
 [555,-53,116, -392,10,-278,-107,-338,186,-274,29],
 [585,-65,104, -357,41,-275,-103,-312,185,-262,8],
 [625,-81,93, -302,60,-252,-95,-275,181,-227,-16],
 [675,-105,102, -248,82,-206,-97,-233,176,-180,-40],
 [735,-118,110, -204,98,-144,-109,-193,169,-118,-67],
 [790,-135,111, -181,104,-88,-112,-165,156,-67,-93],
 [830,-141,113, -167,106,-40,-117,-148,141,-23,-104],
 [880,-145,119, -143,99,36,-103,-123,123,48,-91],
 [915,-144,140, -122,97,96,-53,-103,109,98,-42],
 [950,-139,145, -103,104,125,1,-89,107,128,10],
 [990,-140,147, -104,126,133,78,-95,124,134,75],
 [1040,-123,134, -108,151,121,133,-106,147,122,130],
 [1080,-106,110, -112,176,98,173,-112,176,98,173]
])/1000
grid=PchipInterpolator(table[:,0],table[:,1:])
def adjust(b,q,n):
 v,sg=b.flexion,b.lead
 if v<=.04:return q,n
 p,yarn,links,tri=setup()
 t=(q-b.hip)@b.torso
 x,y,z=p.T;x=x*sg
 gate=smooth(-.004,.07,x)*smooth(.49,.595,z)*(1-smooth(1.017,1.08,z))*yarn
 ix=np.flatnonzero(gate>0)
 lo,hi,*curves=grid(z[ix].clip(.525,1.08)).T
 h=np.clip((y[ix]-lo)/(hi-lo),-.08,1.08)[:,None]
 near=np.column_stack(curves[:4]);far=np.column_stack(curves[4:])
 line=near+(far-near)*(2*v-1)
 coords=(1-h)*line[:,:2]+h*line[:,2:]
 fall=smooth(.04,.66,v)
 # Preserve the shape of the free quadriceps. Only the proximal,
 # medial part needs clearance as the thigh approaches the abdomen.
 proximal=smooth(.55,.835,z[ix])
 medial=1-.5*smooth(.145,.26,x[ix])
 contact=smooth(.22,.87,v)
 f=gate[ix]*fall*(.07+.56*proximal*medial*contact)
 t[ix,1:]+=(coords-t[ix,1:])*f[:,None]
 tx=x[ix]+(.01+.027*v)*smooth(1.02,.58,z[ix])+.018*(1-h[:,0])
 t[ix,0]+=(sg*tx-t[ix,0])*f
 q=t@b.torso.T+b.hip
 alpha=(.54*f)[:,None]
 l=links[ix]
 for i in range(11):q[ix]+=alpha*(l@q-q[ix])
 # Ease the skin behind the trailing knee, keeping the kneecap fixed.
 rear=smooth(.04,.13,-x)*smooth(.315,.445,z)*(1-smooth(.565,.68,z))*yarn
 ix=np.flatnonzero(rear>0)
 l=links[ix]
 alpha=(.63*rear[ix]*smooth(-.015,.08,y[ix])*fall)[:,None]
 for _ in range(60):q[ix]+=alpha*(l@q-q[ix])
 gate=np.maximum(gate,rear)
 # Recompute the lighting normals on the moving patch only.
 corrected=vertex_normals(q,tri,n)
 n=n+(corrected-n)*(smooth(0,.35,gate)*fall)[:,None]
 return q,n

def export():
    """Sample offsets in world space at equal increments of hip flexion."""
    from animate import split_mesh,make,deform,pack_transforms,zipped
    from scipy.optimize import brentq
    import struct
    base,sk=split_mesh()
    data=[]
    for side in range(2):
        poses=[]
        for depth in np.linspace(0,1,11):
            sec=brentq(lambda t:smooth(.14,1.64,t)-depth,.14,1.64)
            body,_=make('0410','dumbbell',(side+sec/9)/2)
            p,n=deform(base['p'],base['n'],sk['bones'],sk['w'],pack_transforms(body.transforms()))
            target,normal=adjust(body,p,n)
            poses.append(np.column_stack(((target-p)*10000,(normal-n)*10000)))
        data.append(poses)
    samples=np.rint(data)
    assert np.abs(samples).max()<32768
    indices=np.flatnonzero(np.any(samples!=0,axis=(0,1,3)))
    raw=struct.pack('<II',len(indices),len(poses))+indices.astype('<u4').tobytes()
    raw+=samples[:,:,indices,:].astype('<i2').tobytes()
    name='pliegue-0410.bin'
    zipped(name,raw)
    return name
