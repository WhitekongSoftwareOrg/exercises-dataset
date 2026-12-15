"""One arm dumbbell row, working left arm. Mirror one complete side in the viewer."""
import numpy as np
from functools import lru_cache
from rig import Pose, X, F, U, I, REST, GRIPS, AXES, unit, turn, joint
from review_motion import orient_arm,shoulder_frame
from standing import dumbbell
import lunge

PAD=.3844
def row(g,v):
    b=Pose([0,.045,.824],84,headtilt=-17)
    # Left foot outboard of the bench. Right shin extends along the pad.
    lunge.leg(b,'L',1,[.347,.095,lunge.BALL_HEIGHT],0.,0.,F+.24*X,knee_height=.50)
    pitch=117
    ankle=np.array([-.129,.400,.537])
    ball=ankle-turn(X,pitch)@np.array([0,.147,.108442])
    lunge.leg(b,'R',-1,ball,pitch,pitch,-U+.34*F,knee_height=.50)
    g.add('banco',[g.box([.337,1.43,.08],[0,0,0],6)],I,[-.156,-.044,PAD-.04])
    for j,y in enumerate([-.597,.478]):
        height=PAD-.08
        g.add('soporte'+str(j),[g.box([.064,.075,height],[0,0,height/2],7),
               g.box([.43,.077,.055],[0,0,.0275],5)],I,[-.156,y,0.])
    g.add('viga',[g.box([.073,1.075,.055],[0,0,0],7)],I,[-.156,-.0595,PAD-.113])
    frame=shoulder_frame(b,'R',-U,5)
    sh=frame[0]
    target=np.array([-.183,-.558,PAD+.049])
    elbow,wrist=joint(sh,target,.242,.238,-F-.28*X)
    orient_arm(b,'R',elbow-sh,wrist-elbow,F,F,frame=frame,upper_front=F-.33*X)
    g.add('palma',open_hand(),I,b.wrists['R'])
    # Retract the working shoulder towards the spine as the elbow travels
    # towards the hip. The forearm hangs under the elbow on the return.
    a=np.deg2rad(-5+102*v)
    upper=unit(-U*np.cos(a)-F*np.sin(a)+X*(.24+.12*v))
    frame=shoulder_frame(b,'L',upper,12-16*v)
    frame=(frame[0]+U*(-.028+.057*v),frame[1])
    lower=unit(-U+F*(.19-.24*v)+X*(.18-.25*v))
    axis=-unit(F-lower*(lower@F))
    orient_arm(b,'L',upper,lower,axis,F,frame=frame,upper_front=F*np.cos(a)-U*np.sin(a))
    dumbbell(b,g,'L')
    return b,g

@lru_cache(maxsize=1)
def open_hand():
    # A prone right hand. Blend rounded palm pads, metacarpals and tapered
    # phalanges into one surface. Dimensions are millimetres from wrist.
    from mcubes import marching_cubes
    from anatomy import vertex_normals
    step=2.
    origin=np.array([-62,-204,-58])
    xyz=np.mgrid[-62:94:step,-204:46:step,-58:58:step].astype('f')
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
    pad((0,1,1),(32,30,31))
    pad((0,-34,-19),(43,56,26),10)
    pad((1,-73,-28),(47,36,19),9)
    pad((20,-37,-31),(23,38,19),6)
    pad((-20,-45,-33),(20,38,16),6)
    for x,end in zip((-32,-11,11,33),(143,165,177,166)):
        dx=x*.28
        tip=(x+dx,-end,-41)
        root=(x,-87,-30);mid=(x+.42*dx,-(end*.52+42),-35)
        joint=(x+.76*dx,-end+17,-39)
        segment((x*.6,-35,-16),root,10,12,6)
        segment(root,mid,10.5,9.3,3)
        segment(mid,joint,9.3,8.2,2)
        segment(joint,tip,8.2,7.7,2)
    segment((24,-39,-25),(53,-68,-35),18,13,7)
    segment((53,-68,-35),(68,-89,-39),13,10)
    segment((68,-89,-39),(73,-108,-40),10,9)
    v,t=marching_cubes(-field,0)
    v=origin+v*step
    v[:,2]=np.maximum(v[:,2],-48.5)
    a,c,d=v[t[:,0]],v[t[:,1]],v[t[:,2]]
    if np.sum(a*np.cross(c,d))<0:t=t[:,::-1]
    return [(v*.001,vertex_normals(v,t),t.astype('i4'),0)]
