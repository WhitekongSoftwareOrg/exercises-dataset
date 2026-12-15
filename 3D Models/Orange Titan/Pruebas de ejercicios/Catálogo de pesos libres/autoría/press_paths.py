"""Press and elbow paths in world space. Keep the elbow plane throughout extension."""
import numpy as np
from rig import Pose, X, F, U, I, REST, GRIPS, unit, turn, joint
from props import Hardware
from review_motion import orient_arm,shoulder_frame,hand_rotation,length,reviewed_pose
from standing import dumbbell,SIDES
from anatomy import smooth
import lunge

FRENCH={'0060','1748'}
CHEST={'0047','0314','0289'}
MILITARY={'1457','0426','0405'}
CLIPS=FRENCH|CHEST|MILITARY|{'0437','2137','0292'}

def seat(g,tilt,arnold=False):
    flat=tilt==-90
    hip=np.array([0.,.012,.602 if flat else .578 if tilt<-40 else .555])
    b=Pose(hip,tilt,headtilt=-4.6 if tilt<-40 else 0)
    for s,sg in SIDES:
        ball=np.array([sg*(.294 if flat else .236),-.518 if flat else -.485,lunge.BALL_HEIGHT])
        lunge.leg(b,s,sg,ball,0,0,knee_height=.50)
    r=b.torso
    if flat:
        pad=np.array([0,.403,.392])
        g.add('respaldo',[g.box([.335,1.145,.083],[0,0,0],6)],I,pad)
        g.add("asiento",[g.box([.335,.387,.022],[0,0,0],6)],I,[0,.024,.4445])
        ends=[-.126,.826]
    else:
        depth=.210 if arnold else .209 if tilt<-40 else .207
        pad=hip+r@np.array([0,depth,.404 if tilt<-40 else .307])
        g.add('respaldo',[g.box([.316,.08,.932 if tilt<-40 else .72],[0,0,0],6)],r,pad)
        g.add('asiento',[g.box([.36,.34,.085],[0,0,0],6)],I,[0.,.005,.410 if tilt<-40 else .3875])
        ends=[-.117,pad[1]+.08]
    for j,y in enumerate(ends):
        h=.355
        g.add('soporte'+str(j),[g.box([.064,.075,h],[0,0,h/2],7),g.box([.49,.100,.055],[0,0,.0275],5)],I,[0,y,0])
    if not flat:
        a=np.array([0.,ends[1],.32]);c=pad+r@np.array([0,.025,.10])
        from rig import aim
        g.add('puntal',[g.box([.065,.065,length(c-a)],[0,0,0],7)],aim(U,c-a),(a+c)/2)
    g.add('viga',[g.box([.075,ends[1]-ends[0],.065],[0,0,0],7)],I,[0.,sum(ends)*.5,.319])
    return b

def press_frame(body,s,sg,upper,v,advance):
    frame=shoulder_frame(body,s,upper,advance)
    # The scapula rides over the rib cage while the upper arm rises.
    body.child('Escápula.'+s,'Pecho',body.torso@turn(F,sg*(5+7*v)))
    body.offset['Escápula.'+s]+=body.torso@U*.012*v
    return frame

def military(k,g,v):
    bar=k=='1457'
    if k=='0405':
        b=seat(g,-10)
    else:
        lean=(1-smooth(.32,.89,v)) if bar else 0
        b=Pose([0,.012,.895],-4*lean,headtilt=1.5*lean)
        for s,sg in SIDES:b.leg(s,[sg*.20,.06,.137],F+sg*.12*X)
    for s,sg in SIDES:
        lat=sg*X
        # The elbows start forward of the chest and travel in one arc.
        a=np.deg2rad((-46+121*v) if bar else (-20+105*v))
        az=np.deg2rad((49-27*smooth(0,.88,v)) if bar else (32-10*v))
        plane=lat*np.cos(az)+F*np.sin(az)
        upper=plane*np.cos(a)+U*np.sin(a)
        frame=press_frame(b,s,sg,upper,v,8-5*v)
        if bar:
            elbow=frame[0]+upper*.242
            dx=(.331-elbow@lat)/.238
            # Clear the nose before moving the bar over the shoulders.
            forward=.111+.071*np.sin(np.pi*v)-.12*smooth(.47,.94,v)
            reach=np.sqrt(.238**2-(.238*dx)**2)+length(GRIPS[s]-REST['Antebrazo.'+s][1])
            dy=(forward-elbow@F)/reach
            assert abs(dy)<1 and abs(dx)<1
            lower=lat*dx+np.sqrt(1-dx*dx)*(F*dy+U*np.sqrt(1-dy*dy))
            axis=X
        else:
            lower=unit(U-lat*(.05+.12*np.sin(v*np.pi))+.018*F)
            handle=unit(X-sg*F*(.38-.26*v))
            axis=unit(handle-lower*(lower@handle))
        tangent=U*np.cos(a)-plane*np.sin(a)
        across=F*np.cos(az)-lat*np.sin(az)
        roll=np.deg2rad(12+60*smooth(.17,1,v))
        front=tangent*np.cos(roll)+across*np.sin(roll)
        orient_arm(b,s,upper,lower,axis,front,frame=frame,upper_front=front)
        if not bar:dumbbell(b,g,s)
    if bar:g.add('barra',g.bar(),I,(b.grips['L']+b.grips['R'])*.5)
    return b,g

def french(k,g,v):
    # Both upper arms keep a backward bias. More shoulder flexion on the
    # descent lets the bar pass the crown without sweeping over the face.
    b=seat(g,-90)
    ez=k=='1748'
    a=np.deg2rad(17+37*v+4*np.sin(np.pi*v))
    bend=np.deg2rad(6+(80 if ez else 86)*v)
    lower=U*np.cos(a+bend)-F*np.sin(a+bend)
    rot=turn(X,np.rad2deg(a+bend)-90)
    for s,sg in SIDES:
        axis=unit(X+sg*.55*(rot@U)) if ez else X
        upper=unit(U*np.cos(a)-F*np.sin(a))
        frame=shoulder_frame(b,s,upper,4)
        hand=hand_rotation(s,lower,axis)
        offset=hand@(GRIPS[s]-REST['Antebrazo.'+s][1])
        x=(sg*(.236 if ez else .221)-offset[0]-frame[0][0])/.242
        upper=upper*np.sqrt(1-x*x)+X*x
        front=-F*np.cos(a)-U*np.sin(a)
        orient_arm(b,s,upper,lower,axis,front,frame=frame,upper_front=front)
    g.add('barra',g.curl_bar() if ez else g.bar(),rot,(b.grips['L']+b.grips['R'])*.5)
    return b,g

def chest(k,g,v):
    bar=k=='0047'
    incline=k!='0289'
    b=seat(g,-58 if incline else -90)
    # The elbows travel diagonally towards the torso during lowering.
    # Solve forward from the shoulder to avoid a pole flip at lockout.
    a=np.deg2rad((-39+107*v) if bar else -25+111*v)
    az=np.deg2rad((30 if incline else 36)-8*v)
    for s,sg in SIDES:
        lat=sg*X
        plane=lat*np.cos(az)+F*np.sin(az)
        upper=plane*np.cos(a)+U*np.sin(a)
        frame=shoulder_frame(b,s,upper,3+6*v)
        tangent=U*np.cos(a)-plane*np.sin(a)
        if bar:
            dx=(.377-(frame[0]+.242*upper)@lat)/.238
            lower=lat*dx+np.sqrt(1-dx*dx)*unit(U+F*(.035-.095*v))
            axis=X
        else:
            lower=unit(U-lat*(.018+.12*np.sin(np.pi*v)+.067*v)-F*.02)
            handle=unit(X-sg*F*(.48-.21*v))
            axis=unit(handle-lower*(handle@lower))
        # Keep the inner elbow facing the line of flexion, towards the head.
        across=lat*np.sin(az)-F*np.cos(az)
        roll=np.deg2rad(12+46*smooth(.05,1,v))
        front=tangent*np.cos(roll)+across*np.sin(roll)
        orient_arm(b,s,upper,lower,axis,front,frame=frame,upper_front=front)
        if not bar:dumbbell(b,g,s)
    if bar:g.add('barra',g.bar(),I,(b.grips['L']+b.grips['R'])*.5)
    return b,g

def upright(g,v):
    b=Pose([0,.012,.895],0)
    for s,sg in SIDES:
        b.leg(s,[sg*.2,.06,.137],F+sg*.12*X)
        lat=sg*X
        # Raise the elbows first. Both dumbbells remain below them at the top.
        a=np.deg2rad(17+79*v)
        plane=unit(lat+F*(.72-.24*v))
        upper=plane*np.sin(a)-U*np.cos(a)
        frame=shoulder_frame(b,s,upper,6+7*v)
        sh=frame[0]+U*.014*v
        elbow=sh+upper*.242
        dx=(.295+.017*v-elbow@lat)
        angle=np.deg2rad(40+30*v)
        lower=unit(-U*np.cos(angle)+F*np.sin(angle))
        axis=unit(X+.30*sg*v*F)
        for _ in range(8):
            offset=hand_rotation(s,lower,axis)@(GRIPS[s]-REST['Antebrazo.'+s][1])
            x=(dx-offset@lat)/.238
            lower=x*lat+np.sqrt(1-x*x)*(-U*np.cos(angle)+F*np.sin(angle))
        orient_arm(b,s,upper,lower,axis,F,frame=(sh,frame[1]),upper_front=F-.3*lat-.25*v*U)
        dumbbell(b,g,s)
    return b,g

def make(k,t):
    v=.5-.5*np.cos(2*np.pi*t)
    g=Hardware();g.start()
    if k in MILITARY:return military(k,g,v)
    if k in CHEST:return chest(k,g,v)
    if k in FRENCH:return french(k,g,v)
    if k=='0437':return upright(g,v)
    if k=='0292':
        from supported_row import row
        return row(g,v)
    from review_motion import arnold_press,press_progress
    b=seat(g,-10,arnold=True)
    for s,sg in SIDES:
        arnold_press(b,s,sg,press_progress(t))
        dumbbell(b,g,s)
    return b,g

def surface(k,p,b,rest,patch,elbows,v):
    import shoulder_fit,axilla
    from front_raise import fair_shoulders
    fair_shoulders(p,patch,.66,b)
    ix,w,links=elbows
    for _ in range(19):p[ix]+=.47*w*(links@p-p[ix])
    shoulder_fit.contour(p,b,patch,k)
    if k in MILITARY or k=='2137':
        # Recede into the chest in torso space. Keep the influence as the
        # arm approaches vertical, and taper it above the axillary fold.
        ix,w,links=patch
        q=(p[ix]-b.hip)@b.torso+REST['Pelvis'][0]
        x,y,z=q.T
        gate=smooth(.09,.18,abs(x))*smooth(1.16,1.30,z)*(1-smooth(1.45,1.60,z))
        gate*=smooth(-.115,-.004,y)*smooth(.08,.90,v)*w[:,0]
        q[:,0]-=np.sign(x)*gate*(.011+.051*smooth(.157,.261,abs(x)))
        q[:,2]+=gate*.042
        # Round the lower deltoid above a short axillary crease. Blend the
        # crease in only after the elbow has passed above the shoulder.
        fold=smooth(.55,.94,v)*w[:,0]*smooth(.117,.216,abs(x))*smooth(-.099,-.005,y)
        lift=.012*np.exp(-((z-1.534)/.061)**2)
        hollow=.018*np.exp(-((z-1.466)/.045)**2)
        q[:,0]+=np.sign(x)*fold*(lift-hollow)
        p[ix]=b.hip+(q-REST['Pelvis'][0])@b.torso.T
        for _ in range(26):p[ix]+=.55*gate[:,None]*(links@p-p[ix])
    elif k=='0437':
        axilla.fold(p,b,patch)
