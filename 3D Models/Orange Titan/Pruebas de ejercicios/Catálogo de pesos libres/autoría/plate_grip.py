"""Paired open palms bearing the upper end of the vertical dumbbell."""
from functools import lru_cache
import numpy as np
from anatomy import smooth,vertex_normals
from rig import U,I

RIM=.0736
UNDER=.0652

@lru_cache(maxsize=1)
def palm():
    """Left palm in millimetres. Origin on the underside of the top plate."""
    from mcubes import marching_cubes
    step=2.2
    origin=np.array([-12.,-118.,-92.])
    xyz=np.mgrid[-12:154:step,-118:112:step,-92:56:step].astype('f')
    field=np.full(xyz.shape[1:],1000.,dtype='f')
    def merge(d,k):
        nonlocal field
        h=np.maximum(k-np.abs(field-d),0)/k
        field=np.minimum(field,d)-.25*k*h*h
    def pad(center,axes,k=6):
        merge((np.sqrt(sum(((c-o)/a)**2 for c,o,a in zip(xyz,center,axes)))-1)*min(axes),k)
    def segment(start,end,r0,r1,k=4):
        axis=np.subtract(end,start)
        t=np.clip(sum((c-o)*a for c,o,a in zip(xyz,start,axis))/(axis@axis),0,1)
        merge(np.sqrt(sum((c-o-t*a)**2 for c,o,a in zip(xyz,start,axis)))-r0-(r1-r0)*t,k)
    # The heel of the hand continues into the wrist under the cuff.
    pad((101,-62,-40),(31,31,29))
    segment((98,-61,-39),(62,-26,-21),28,24,10)
    pad((53,-14,-19),(42,44,21),10)
    pad((50,8,-14),(41,26,17),7)
    pad((41,-32,-14),(29,27,19),6)
    # Thumb pads meet in front of the handle.
    segment((54,-46,-22),(28,-42,-13),19,14,7)
    segment((28,-42,-13),(10.9,-31,-10),14,11,4)
    # Four fingers bear the plate with their proximal segments, then
    # curve around its far rim. Index to little finger.
    fingers=[
        ((23,17),(14,49),(12,72),(11,84),14,10.8),
        ((43,15),(35,46),(33,69),(34,79),19,11.1),
        ((63,9),(56,39),(55,55),(56,65),16,10.6),
        ((81,-4),(76,20),(72,34),(74,44),8,9.3)]
    for root,mid,dist,tip,h,r in fingers:
        a=(*root,-14);b=(*mid,-9);c=(*dist,-7)
        d=(*tip,3);e=(*tip,h)
        segment((root[0]+12,root[1]-35,-23),a,r+3,r+1.6,6)
        segment(a,b,r+1.5,r,3.8)
        segment(b,c,r,r-.6,2.1)
        segment(c,d,r-.6,r-1,2.7)
        segment(d,e,r-1,r-2,2.1)
    # Constrain the signed field before polygonisation, retaining a broad
    # bearing surface and a rounded edge where the fingers curl upward.
    x,y,z=xyz
    rho=np.hypot(x,y)
    def cut(d,k):
        nonlocal field
        h=np.maximum(k-np.abs(field-d),0)/k
        field=np.maximum(field,d)+.25*k*h*h
    cut(14.9-rho,3)
    cut(.45-x,2)
    cut(np.minimum(z+.22,74.18-rho),2.6)
    v,t=marching_cubes(-field,0.)
    v=(origin+v*step)*.001
    a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]
    if np.sum(a*np.cross(b,c))<0:t=t[:,::-1]
    return v,t.astype('i4')

def add_palms(body,gear,center):
    # Index every frame by the same vertices. Only the heel flexes as
    # the wrists come under the plate. Fingers stay fixed to its rim.
    plate=center+UNDER*U
    rest,tri=palm()
    x,y,z=rest.T
    heel=smooth(.075,.118,np.hypot(x,y))*(1-smooth(-.04,.002,y))
    for side,sg in [('L',1),('R',-1)]:
        v=rest.copy()
        v[:,0]*=sg
        wrist=body.wrists[side]-plate
        v+=heel[:,None]*(wrist-[sg*.101,-.062,-.040])
        faces=tri if sg>0 else tri[:,::-1]
        gear.add('palma.'+side,[(v,vertex_normals(v,faces),faces,0)],I,plate)
