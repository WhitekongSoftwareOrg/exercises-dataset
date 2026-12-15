"""Common shoulder-girdle binding for the neutral character and Blender body."""
import numpy as np
from rig import NAMES,REST,unit
from anatomy import smooth

def bind(rest,indices,weights,materials):
    # Bound to the rib cage up to the lower edge of the axilla. At this
    # height even a small humerus weight drags the latissimus outwards.
    x,y,z=rest.T
    keep=smooth(.087,.137,abs(x))*(1-smooth(.147,.176,abs(x)))
    keep*=smooth(1.15,1.255,z)*(1-smooth(1.305,1.395,z))*(materials==0)
    keep*=smooth(-.095,-.02,y)
    bi=indices.copy();w=weights.copy()
    ix=np.flatnonzero(keep>0)
    lookup=np.zeros((len(ix),len(NAMES)))
    np.add.at(lookup,(np.arange(len(ix))[:,None],bi[ix]),w[ix]*(1-keep[ix,None]))
    lookup[:,NAMES.index('Pecho')]+=keep[ix]
    bi[ix]=np.argsort(lookup,axis=1)[:,-4:][:,::-1]
    raw=np.take_along_axis(lookup,bi[ix],axis=1)
    w[ix]=raw/raw.sum(1,keepdims=True)
    return bi,w

def fold(points,body,patch,*,horizontal_sweep=False):
    ix,weight,links=patch
    T=body.torso
    local=(points[ix]-body.hip)@T+REST['Pelvis'][0]
    for s,sg in [('L',1),('R',-1)]:
        sh=body.bonehead('Brazo.'+s)
        d=unit(body.bonehead('Antebrazo.'+s)-sh)@T
        # The opening is driven by the direction of the humerus in the
        # thorax frame, independent of the bench or the exercise clock.
        # In a horizontal fly the arm stays elevated throughout adduction.
        # Its lateral projection shrinks without any change in rib support.
        reach=np.hypot(d[0],d[1]) if horizontal_sweep else d[0]*sg
        strength=smooth(.18,.86,reach)*smooth(-.85,-.16,d[2])
        if strength==0:continue
        x,y,z=local.T
        lateral=sg*x
        chest=smooth(-.09,-.02,y)
        fold=smooth(.125,.203,lateral)*(1-smooth(.218,.30,lateral))
        arch=smooth(1.214,1.33,z)*(1-smooth(1.35,1.448,z))
        under=fold*arch*strength*chest*weight[:,0]
        posterior=smooth(-.035,.10,y)
        local[:,0]-=sg*(.022+.007*posterior)*under
        local[:,2]+=(.025+.012*posterior)*under
        # Pectoral insertion moves with the arm while the belly stays put.
        ridge=smooth(.108,.158,lateral)*(1-smooth(.19,.254,lateral))
        front=(1-smooth(-.068,.022,y))*smooth(1.325,1.4,z)*(1-smooth(1.441,1.49,z))
        local[:,1]-=.010*ridge*front*strength*weight[:,0]
        points[ix]=body.hip+(local-REST['Pelvis'][0])@T.T
        for _ in range(10):
            points[ix]+=.48*under[:,None]*(links@points-points[ix])
        local=(points[ix]-body.hip)@T+REST['Pelvis'][0]
