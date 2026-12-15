"""Constrained arm trajectories and equipment contacts for the reviewed clips."""
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.interpolate import CubicSpline
from rig import Pose,REST,AXES,GRIPS,X,F,U,I,unit,turn,basis,aim,joint
from props import Hardware
from anatomy import smooth

REVIEWED={'0351','0396','0406','2188','0320','0041','0447','0454','0834','0310','0323','0423','0116','0085','0521','2137'}
TWO_SIDES={'0323','0423','0521'}
def length(v):return np.linalg.norm(v)

def shoulder_frame(pose,side,direction,advance=0):
    """Raise the clavicle and turn the scapula around the thorax before humeral elevation."""
    sign=1 if side=='L' else -1
    T=pose.torso
    elev=np.rad2deg(np.arccos(np.clip((-T@U)@unit(direction),-1,1)))
    lift=np.clip((elev-28)*.18,0,26)
    clav=T@turn(U,-sign*advance)@turn(F,sign*lift)
    pose.child('Clavicula.'+side,'Pecho',clav)
    shoulder=pose.point('Clavicula.'+side,REST['Brazo.'+side][0])
    scap=T@turn(U,-sign*(advance*.65))@turn(F,sign*min(42,lift*1.52))
    pose.child('Escápula.'+side,'Pecho',scap)
    return shoulder,clav

def hand_rotation(side,lower,handle):
    # The marked axis is mirrored in the two source hand meshes.
    offset=GRIPS[side]-REST['Antebrazo.'+side][1]
    return basis(handle,lower)@basis(AXES[side],offset).T

def orient_arm(pose,side,upper,lower,axis,flex_direction,advance=0,frame=None,upper_front=None,hand_frame=None):
    """Pose rigid shafts and let forearm twist increase gradually towards the wrist."""
    upper=unit(upper);lower=unit(lower);axis=unit(axis)
    shoulder,clav=frame if frame is not None else shoulder_frame(pose,side,upper,advance)
    arm='Brazo.'+side;fore='Antebrazo.'+side
    rest_upper=unit(REST[arm][1]-REST[arm][0])
    rest_fore=unit(REST[fore][1]-REST[fore][0])
    if upper_front is not None:
        # The bind elbow already has a carrying angle. Use the actual front of
        # the upper arm as a roll reference instead of treating it as a hinge axis.
        ru=basis(upper,upper_front)@basis(rest_upper,F).T
    else:
        swing=aim(clav@rest_upper,upper)@clav
        old=swing@rest_fore;old=unit(old-upper*(upper@old))
        want=unit(flex_direction-upper*(upper@flex_direction))
        twist=np.rad2deg(np.arctan2(np.cross(old,want)@upper,old@want))
        # Limit axial twist of the humerus, particularly near full extension.
        ru=turn(upper,np.clip(twist,-58,58))@swing
    elbow=shoulder+upper*length(REST[arm][1]-REST[arm][0])
    rf=aim(ru@rest_fore,lower)@ru
    wrist=elbow+lower*length(REST[fore][1]-REST[fore][0])
    rh=hand_rotation(side,lower,axis) if hand_frame is None else hand_frame
    marked=rf@AXES[side]
    a=unit(marked-lower*(lower@marked));b=unit(axis-lower*(lower@axis))
    roll=np.rad2deg(np.arctan2(np.cross(a,b)@lower,a@b))
    pose.put(arm,shoulder,ru);pose.put(fore,elbow,rf)
    pose.put('Pronación.'+side,elbow,turn(lower,np.clip(roll,-85,85)*.85)@rf)
    deltoid=Rotation.from_quat(Pose._mid(clav,ru,.62 if upper_front is not None else .52)).as_matrix()
    pose.put('Deltoides.'+side,shoulder,deltoid)
    pose.put('Mano.'+side,wrist,rh)
    for name in ['puño.','manga.']:
        pose.rot[name+side]=rh;pose.offset[name+side]=wrist-rh@REST[fore][1]
    pose.wrists[side]=wrist
    pose.grips[side]=wrist+rh@(GRIPS[side]-REST[fore][1])
    return pose.grips[side]

def reach(pose,side,goal,axis,pole,advance=0):
    """Solve for the centre of the closed fingers, including the wrist-to-grip offset."""
    arm='Brazo.'+side;fore='Antebrazo.'+side
    la=length(REST[arm][1]-REST[arm][0]);lb=length(REST[fore][1]-REST[fore][0])
    shoulder0=pose.point('Pecho',REST[arm][0])
    frame=shoulder_frame(pose,side,goal-shoulder0,advance)
    sh=frame[0];delta=GRIPS[side]-REST[fore][1];lower=unit(goal-sh)
    for _ in range(10):
        wrist=goal-hand_rotation(side,lower,axis)@delta
        elbow,wrist=joint(sh,wrist,la,lb,pole)
        lower=unit(wrist-elbow)
    return orient_arm(pose,side,elbow-sh,lower,axis,lower,frame=frame)

def plate_mesh():
    """Rounded solid plate with a bore and two open slots around narrow outer grips."""
    from shapely import Point,box,constrained_delaunay_triangles
    radius=.185
    shape=Point(0,0).buffer(radius,quad_segs=48).difference(Point(0,0).buffer(.020,quad_segs=24))
    for sign in (-1,1):
        # The outer 24 mm of the rim forms the handhold.
        slot=box(-.021,-.054,.021,.054).buffer(.023,quad_segs=10)
        from shapely.affinity import translate
        shape=shape.difference(translate(slot,xoff=sign*.113))
    points=[];normals=[];tri=[]
    for face in constrained_delaunay_triangles(shape).geoms:
        edge=np.array(face.exterior.coords[:3])
        for sign in (-1,1):
            vertices=np.column_stack([edge[:,0],np.full(3,sign*.015),edge[:,1]])
            if np.cross(vertices[1]-vertices[0],vertices[2]-vertices[0])[1]*sign<0:vertices=vertices[::-1]
            off=len(points);points.extend(vertices);normals.extend([[0,sign,0]]*3);tri.append([off,off+1,off+2])
    for ring in [shape.exterior,*shape.interiors]:
        contour=list(ring.coords)
        for a,b in zip(contour,contour[1:]):
            vertices=np.array([[a[0],-.015,a[1]],[a[0],.015,a[1]],[b[0],.015,b[1]],[b[0],-.015,b[1]]])
            normal=unit(np.cross(vertices[1]-vertices[0],vertices[2]-vertices[0]))
            from shapely.geometry import Point as Pt
            mid=(np.array(a)+b)*.5
            if shape.contains(Pt(*(mid+normal[[0,2]]*.0001))):vertices=vertices[::-1];normal=-normal
            off=len(points);points.extend(vertices);normals.extend([normal]*4);tri.extend([[off,off+1,off+2],[off,off+2,off+3]])
    return [(np.array(points),np.array(normals),np.array(tri),6)]
from functools import lru_cache
plate_mesh=lru_cache(maxsize=1)(plate_mesh)

def horizontal_pad(hardware,center,rotation,dimensions=(.09,.34,1.02)):
    hardware.add('respaldo', [hardware.box(dimensions,[0,0,0],6)],rotation,center)
    for j,z in enumerate([-.311,.305]):
        foot=center+rotation@(U*z);height=foot[2]-.035
        hardware.add('soporte'+str(j),[hardware.box([.06,.07,height],[0,0,height*.5],7),
            hardware.box([.10,.42,.055],[0,0,.0275],5)],I,[foot[0],foot[1],0])

def forward_arc(degrees):
    """Direction along the forearm and its perpendicular, pointing towards the thumb."""
    angle=np.deg2rad(degrees)
    return F*np.sin(angle)-U*np.cos(angle), F*np.cos(angle)+U*np.sin(angle)

def fixed_width_arm(body,side,width,upper,lower,handle,flex,advance=0,upper_front=None):
    """Place both grips on one rigid implement without bending the wrist to reach it."""
    frame=shoulder_frame(body,side,upper,advance)
    arm=REST['Brazo.'+side]
    x=((width if side=='L' else -width)-frame[0][0])/length(arm[1]-arm[0])
    direction=X*x+upper*np.sqrt(1-x*x)
    orient_arm(body,side,direction,lower,handle,flex,frame=frame,upper_front=upper_front)

def supporting_arm(body,side,gear):
    """Rest the arm along the accessible edge, clear of the pad and of its upright."""
    lateral=X if side=='L' else -X
    upper=body.torso@unit(.39*lateral+.40*F-U)
    lower=body.torso@unit(-.17*lateral+.56*F-U)
    tangent=unit(F-lower*(lower@F))
    axis=-tangent if side=='L' else tangent
    orient_arm(body,side,upper,lower,axis,body.torso@(F-.50*lateral))
    grip=body.grips[side]
    gear.add('asa de apoyo',[gear.cyl(.16,.015,0,7)],aim(X,tangent),grip)
    # Anchor the rear end of the handle to the side of the cushion.
    end=grip-.074*tangent
    anchor=body.hip+body.torso@(.261*lateral-.075*F+.102*U)
    gear.add('unión del asa',[gear.cyl(length(anchor-end),.014,0,7)],
             aim(X,anchor-end),(anchor+end)*.5)
    return axis

# Seated Arnold press, timed to the opening, turn and overhead reach.
# Elevation from down, opening from the front, elbow-to-grip offsets
# (outward and forward, metres) and handle rotation from palms-in.
_PRESS=CubicSpline([0,.17,.36,.55,.77,1],[
    [ 51,-5,-.001,.032,  4],
    [ 64,13,-.023,.022, 41],
    [ 78,43,-.028,.002, 92],
    [ 98,68,-.042,.002,142],
    [134,72,-.052,.010,166],
    [174,70,-.018,.010,177],
],bc_type='natural')

def arnold_press(body,s,sg,v):
    lat=sg*X
    elev,az,dx,forward,angle=_PRESS(v)
    elev,az,angle=np.deg2rad([elev,az,angle])
    plane=lat*np.sin(az)+F*np.cos(az)
    upper=plane*np.sin(elev)-U*np.cos(elev)
    frame=shoulder_frame(body,s,upper,14-10*v)
    body.child('Escápula.'+s,'Pecho',body.torso@turn(U,-sg*(9-6*v))@turn(F,sg*(4+7*v)))
    body.offset['Escápula.'+s]+=body.torso@U*.014*v
    fore=REST['Antebrazo.'+s]
    reach=length(fore[1]-fore[0])+length(GRIPS[s]-fore[1])
    horizontal=(lat*dx+F*forward)/reach
    lower=horizontal+U*np.sqrt(1-horizontal@horizontal)
    # Pass through palms facing each other. Keep each bar perpendicular
    # to its forearm so pronation never pulls the hand away from the wrist.
    axis=-X*np.cos(angle)+sg*F*np.sin(angle)
    axis=unit(axis-lower*(axis@lower))
    tangent=plane*np.cos(elev)+U*np.sin(elev)
    across=F*np.sin(az)-lat*np.cos(az)
    roll=np.deg2rad(77*smooth(.29,1.,v))
    front=tangent*np.cos(roll)+across*np.sin(roll)
    orient_arm(body,s,upper,lower,axis,front,frame=frame,upper_front=front)
    return axis

def press_progress(phase):
    """Use a steady middle turn with eased starts and stops."""
    u=2*min(phase,1-phase)
    if u<.20:return u*u/.32
    if u>.80:return 1-(1-u)**2/.32
    return (u-.10)/.80

def reviewed_pose(key,equipment,time):
    alternating=key in TWO_SIDES
    segment=int(time>=.5) if alternating else 0
    phase=time*2-segment if alternating else time
    v=.5-.5*np.cos(phase*2*np.pi)
    if key=='2137':v=press_progress(phase)
    work='R' if segment else 'L';sign=1 if work=='L' else -1
    hip=np.array([0.,.012,.895]);tilt=roll=head=0
    feet={s:np.array([.20*sg,.06,.137]) for s,sg in [('L',1),('R',-1)]}
    foot_pitch=0
    gear=Hardware();gear.start()
    if key in ['0116','0085']:
        romanian=key=='0085'
        hip+=np.array([0,.27 if romanian else .24,-.125 if romanian else -.082])*v
        tilt=(68 if romanian else 79)*v;head=-tilt*.38
    elif key=='0351':
        hip=np.array([0.,-.285,.59]);tilt=-90;head=8
        for p in feet.values():p[1]=hip[1]-.41;p[0]*=1.25
        horizontal_pad(gear,hip+[0,.283,-.185],turn(X,90),(.34,.085,1.19))
    elif key in ('0396','2188'):
        hip[2]=.555
        for p in feet.values():p[1]=-.335
        if key=='0396':
            tilt=4
            horizontal_pad(gear,hip+[0,.24,-.095],turn(X,90),(.34,.085,1.04))
        else:
            tilt=-6;head=20
            gear.bench(hip,tilt)
            # A short upright pad leaves the head and the descending weight clear.
            rot,center=gear.groups['respaldo']
            gear.groups['respaldo']=(rot,center-rot@U*.228)
            gear.first['respaldo']=[gear.box([.32,.08,.684],[0,0,0],6)]
    elif key=='0454':
        hip[2]=.71;tilt=47;head=-20
        for p in feet.values():p[1]=.43
        # The pad ends under the sternum. Keep the strut behind the hanging bar.
        r=turn(X,tilt)
        gear.add('respaldo',[gear.box([.302,.08,.473],[0,0,0],6)],r,hip+r@np.array([0,-.201,.2945]))
        front=hip+r@np.array([0,-.236,.25])
        rear=hip+r@np.array([0,-.236,.056])
        for i,(anchor,y) in enumerate([(front,-.29),(rear,.110)]):
            foot=np.array([0,y,.034])
            gear.add('soporte'+str(i),[gear.box([.062,.062,length(anchor-foot)],[0,0,0],7)],
                     aim(U,anchor-foot),.5*(anchor+foot))
            gear.add('base'+str(i),[gear.box([.46,.082,.068],[0,0,0],5)],I,foot)
        gear.add('larguero',[gear.box([.06,.404,.055],[0,0,0],7)],I,[0,-.09,.096])
    elif key=='0320':
        hip[2]=.555;tilt=-34;head=12
        for p in feet.values():p[1]=-.335
        gear.bench(hip,tilt)
        # Tangent to the shoulder blades. The original surface sat 75 mm
        # inside the back and the seat intersected the upper thighs.
        r=turn(X,tilt)
        gear.groups['respaldo']=(r,hip+r@np.array([0,.206,.36]))
        gear.first['respaldo']=[gear.box([.316,.08,.75],[0,0,0],6)]
        gear.groups['asiento']=(I,np.array([0.,.025,.400]))
        gear.first['asiento']=[gear.box([.338,.33,.085],[0,0,0],6)]
        gear.groups['soporte0']=(I,np.array([0.,-.102,0.]))
    elif key=='2137':
        hip[2]=.555;tilt=-9;head=8
        for p in feet.values():p[1]=-.30
        gear.bench(hip,tilt)
        # Support the shoulder blades, leaving the reversed cap clear.
        rot=turn(X,tilt)
        gear.groups['respaldo']=(rot,hip+rot@np.array([0,.202,.274]))
        gear.first['respaldo']=[gear.box([.32,.08,.72],[0,0,0],6)]
        gear.first['asiento']=[gear.box([.37,.59,.085],[0,.12,0],6)]
    if key in ('0320','2188','2137'):
        # Carry the angled backrest on a connected steel frame.
        rear=gear.groups['soporte1'][1]
        lower=rear+U*(hip[2]-.16)
        upper=hip+turn(X,tilt)@np.array([0,.232 if key=='2137' else .24 if key=='0320' else .16,.51 if key=='0320' else .31])
        gear.add('puntal',[gear.box([.06,.06,length(upper-lower)],[0,0,0],7)],
                 aim(U,upper-lower),(lower+upper)*.5)
        front=gear.groups['soporte0'][1]+U*(hip[2]-.16)
        gear.add('larguero',[gear.box([.075,length(front-lower),.068],[0,0,0],7)],
                 I,(front+lower)*.5)
    if key=='0323':
        hip[2]=.565;roll=sign*48
        back=turn(F,roll)
        # Pad sits on the passive flank. Shift its front edge behind the passive arm.
        middle=hip+back@np.array([-.253*sign,.157,0])
        horizontal_pad(gear,middle,back,(.068,.252,.73))
        for side,p in feet.items():p[0]+=(.395 if side==work else .56)*sign;p[1]=-.16
    elif key=='0521':
        hip=np.array([0.,.16,.487]);tilt=64;head=-2
    body=Pose(hip,tilt,0,roll,head)
    for s,sg in [('L',1),('R',-1)]:
        if key=='0521':
            from lunge import leg,BALL_HEIGHT
            leg(body,s,sg,np.array([sg*.263,.863,BALL_HEIGHT]),62,0.)
        else:body.leg(s,feet[s],F+X*.09*sg,foot_pitch)
    axes={}
    for s,sg in [('L',1),('R',-1)]:
        active=s==work;lat=X*sg
        sh=body.point('Pecho',REST['Brazo.'+s][0])
        if key in ['0116','0085']:
            # Keep the entire shaft forward of the leg envelope at lockout.
            # Follow the measured front silhouette at shaft height, with clearance
            # for the 34 mm shaft and the nearest points between sampled poses.
            phases=[0,.038,.146,.309,.5,.691,.854,.962,1]
            envelope=([-.169,-.151,-.109,-.081,-.062,-.067,-.054,-.021,-.003]
                      if key=='0085' else [-.169,-.155,-.114,-.086,-.068,-.064,-.042,.005,.008])
            y=np.interp(v,phases,envelope)-.042
            goal=np.array([.274*sg,y,sh[2]-.502])
            axis=X;reach(body,s,goal,axis,-F*.8+lat*.22)
        elif key=='0406':
            # Elevate the shoulder girdle without winding up the wrists.
            clav=turn(F,sg*17*v)
            body.child('Clavicula.'+s,'Pecho',clav)
            body.child('Escápula.'+s,'Pecho',turn(F,sg*12*v))
            frame=(body.point('Clavicula.'+s,REST['Brazo.'+s][0]),clav)
            upper=unit(-U+.255*lat-.06*F)
            lower=unit(-U+.165*lat+.075*F)
            axis=-sg*unit(F-lower*(lower@F))
            orient_arm(body,s,upper,lower,axis,F,frame=frame,upper_front=F)
        elif key=='0351':
            # Neutral grip. Keep the two palms facing each other through
            # elbow flexion, carrying the thumb axis with each forearm.
            upper=body.torso@unit(F+.16*U+.087*lat)
            a=np.deg2rad(109-95*v)
            lower=body.torso@unit(F*np.cos(a)+U*np.sin(a)+.045*lat)
            axis=-sg*(body.torso@(U*np.cos(a)-F*np.sin(a)))
            orient_arm(body,s,upper,lower,axis,body.torso@U,advance=10,
                       upper_front=body.torso@(U-.23*lat))
        elif key=='0396':
            # Raise just forward of the frontal plane, with a soft elbow.
            a=np.deg2rad(13+76*v)
            plane=unit(lat+.19*F)
            upper=plane*np.sin(a)-U*np.cos(a)
            lower=unit(lat*np.sin(a-.08)-U*np.cos(a-.08)+F*.46)
            axis=-sg*unit(F-lower*(lower@F))
            frame=shoulder_frame(body,s,upper,3+6*v)
            # Keep the lower scapular skin close to the rib cage while
            # the clavicle and humerus complete the abduction.
            body.child('Escápula.'+s,'Pecho',body.torso@turn(F,sg*(1+7*v)))
            body.offset['Escápula.'+s]+=body.torso@U*.012*v
            orient_arm(body,s,upper,lower,axis,F,frame=frame,upper_front=F-.14*v*U)
        elif key in ('0041','0834','0310'):
            # Both elbows describe a wider arc than the hands near shoulder height.
            plate=key=='0834'
            dumbbells=key=='0310'
            if plate:
                elevation,lower_elevation,elbow_width=34+54*v,44+47*v,.222+.022*v
            elif dumbbells:
                elevation,lower_elevation,elbow_width=29+59*v,39+52*v,.273+.012*v
            else:
                elevation,lower_elevation,elbow_width=22+66*v,32+59*v,.256+.026*v
            upper,front=forward_arc(elevation)
            frame=shoulder_frame(body,s,upper,3+17*v)
            shoulder,_=frame
            body.child('Escápula.'+s,'Pecho',turn(U,-sg*(3+18*v))@turn(F,sg*(5+25*v)))
            upper_length=length(REST['Brazo.'+s][1]-REST['Brazo.'+s][0])
            outward=(elbow_width-shoulder@lat)/upper_length
            upper=upper*np.sqrt(1-outward*outward)+lat*outward
            lower,tangent=forward_arc(lower_elevation)
            forearm_length=length(REST['Antebrazo.'+s][1]-REST['Antebrazo.'+s][0])
            if plate:
                # The hand extends along the forearm with the thumb towards the top
                # of the slot. Include its length when solving for the handle centre.
                plate_rot=turn(X,90-lower_elevation)
                axis=-sg*tangent
                hand=length(GRIPS[s]-REST['Antebrazo.'+s][1])
                inward=(elbow_width-.171)/(forearm_length+hand)
                roll=np.deg2rad(15+24*smooth(0,1,v))
            else:
                axis=X
                grip_width=.292-.04*v if dumbbells else .252
                inward=(elbow_width-grip_width)/forearm_length
                roll=np.deg2rad(22+25*smooth(0,1,v))
            lower=lower*np.sqrt(1-inward*inward)-lat*inward
            upper_front=front*np.cos(roll)-lat*np.sin(roll)
            orient_arm(body,s,upper,lower,axis,front,frame=frame,upper_front=upper_front)
        elif key in ('0447','0454'):
            # Same supinated grip on the sloping EZ segments in both curls.
            spider=key=='0454'
            upper,flex=forward_arc(4+3*v if spider else 10+5*v)
            bend=16+115*v if spider else 38+94*v
            lower,tangent=forward_arc(bend)
            bar_rot=turn(X,90-bend-9)
            axis=-unit(X+sg*.55*(bar_rot@U))
            # Offset the wrist by the axial component introduced by the angled knurl.
            wrist_to_grip=hand_rotation(s,lower,axis)@(GRIPS[s]-REST['Antebrazo.'+s][1])
            fixed_width_arm(body,s,.236-wrist_to_grip@lat,upper,lower,axis,flex)
        elif key=='0320':
            # The elbows hang beneath the shoulders as the back reclines.
            upper,flex=forward_arc(1+4*v)
            lower,tangent=forward_arc(12+113*v)
            axis=-sg*tangent
            orient_arm(body,s,unit(upper+.365*lat),unit(lower+.145*lat),axis,flex)
        elif key in ('0423','2188'):
            paired=key=='2188'
            if active or paired:
                # The humerus stays up as the forearm folds behind the head.
                if paired:
                    # Slight opening in the deep bend, elbows back in line at the top.
                    upper=unit(U+(.115-.20*v)*lat-.26*F)
                else:
                    upper=unit(U+.155*lat+.012*F)
                frame=shoulder_frame(body,s,upper,10)
                body.child('Escápula.'+s,'Pecho',body.torso@turn(U,-sg*6)@turn(F,sg*9))
                body.offset['Escápula.'+s]+=body.torso@U*.018
                if paired:
                    # Both hands cradle the same end. Solve for a fixed distance
                    # from the shaft throughout the elbow arc.
                    pitch=np.deg2rad(107-94*v)
                    arc=U*np.cos(pitch)-F*np.sin(pitch)
                    arm=REST['Brazo.'+s]
                    elbow=frame[0]+upper*length(arm[1]-arm[0])
                    fore=REST['Antebrazo.'+s]
                    # The wrist flexes to support the underside of the plate.
                    # Solve the lateral reach including that separate hand angle.
                    hand_pitch=np.deg2rad(92-46*v)
                    palm=unit((U*np.cos(hand_pitch)-F*np.sin(hand_pitch))*.73-lat*.68)
                    axis=sg*(U*np.sin(hand_pitch)+F*np.cos(hand_pitch))
                    axis=turn(palm,sg*(58+15*v))@axis
                    hand=hand_rotation(s,palm,axis)
                    contact=hand@(GRIPS[s]-fore[1])
                    inward=((elbow+contact)@lat-.048)/length(fore[1]-fore[0])
                    lower=arc*np.sqrt(1-inward*inward)-lat*inward
                else:
                    back=unit(-F-.32*lat)
                    hinge=turn(unit(np.cross(upper,back)),113-104*v)
                    lower=hinge@upper
                    # The thumb leads the return. The palm faces the head.
                    axis=-sg*(hinge@unit(back-upper*(upper@back)))
                orient_arm(body,s,upper,lower,axis,-F,frame=frame,upper_front=-F*.48-lat*.88,
                           hand_frame=hand if paired else None)
                # The deltoid travels around the shoulder cap before the
                # humerus completes its axial turn.
                body.put('Deltoides.'+s,frame[0],turn(U,-sg*23)@turn(F,sg*89))
            else:
                upper=unit(-U+.23*lat+.06*F);lower=unit(-U+.22*F)
                axis=-sg*unit(F-lower*(lower@F))
                orient_arm(body,s,upper,lower,axis,F,upper_front=F)
        elif key=='2137':
            axis=arnold_press(body,s,sg,v)
        elif key=='0323':
            if active:
                # The free arm begins beside the outer thigh, then rises in abduction.
                a=np.deg2rad(12+78*v)
                upper=body.torso@unit(-U*np.cos(a)+lat*np.sin(a)+.21*F)
                lower=body.torso@unit(-U*np.cos(a+.10)+lat*np.sin(a+.10)+.30*F)
                axis=-sg*unit(F-lower*(lower@F))
                orient_arm(body,s,upper,lower,axis,F)
            else:
                axis=supporting_arm(body,s,gear)
        else:
            # Closed neutral grip, thumbs towards the camera-facing end of each handle.
            anchor=np.array([.255*sg,-.365,.202])
            goal=anchor+(np.array([.045*sg,.242,.25])*v if active else 0)
            axis=-sg*F
            reach(body,s,goal,axis,-F+.18*lat)
        axes[s]=axis
    if key=='2188':
        # Gravity keeps the shaft vertical below the two cupped hands.
        shaft=U
        middle=(body.grips['L']+body.grips['R'])*.5
        compact=[(p*.8,n,t,m) for p,n,t,m in gear.dumbbell()]
        from plate_grip import add_palms
        center=middle-.047*shaft
        gear.add('copa',compact,basis(shaft,X)@basis(X,U).T,center)
        add_palms(body,gear,center)
    elif key=='0834':
        gear.add('disco',plate_mesh(),plate_rot,(body.grips['L']+body.grips['R'])*.5)
    elif key in ('0447','0454'):
        gear.add('barra',gear.curl_bar(),bar_rot,(body.grips['L']+body.grips['R'])*.5)
    elif key in ['0116','0085','0041']:
        gear.add('barra',gear.bar(),aim(X,body.grips['L']-body.grips['R']),(body.grips['L']+body.grips['R'])*.5)
    else:
        for s in ('L','R'):
            if key in ['0423','0323'] and s!=work:continue
            if key in ('0320','0351','0396','0406','0423','2137'):
                # Bind the dumbbell to the palm. Switching world up vectors
                # near vertical made the handle spin half a turn in the grip.
                to_wrist=REST['Antebrazo.'+s][1]-GRIPS[s]
                mount=basis(AXES[s],to_wrist)@basis(X,U).T
                rotation=body.rot['Mano.'+s]@mount
            else:
                axis=axes[s];reference=F if abs(axis@U)>.95 else U
                rotation=basis(axis,reference)@basis(X,U).T
            mesh=gear.kb() if key=='0521' else gear.dumbbell()
            gear.add('carga' if key in ['0423','0323'] else 'carga.'+s,mesh,rotation,body.grips[s])
    return body,gear
