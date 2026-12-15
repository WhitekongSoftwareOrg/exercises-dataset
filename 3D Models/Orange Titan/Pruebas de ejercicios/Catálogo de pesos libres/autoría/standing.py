"""Reviewed standing movements and hand contacts. Distances in metres."""
import numpy as np
from rig import Pose, X, F, U, I, REST, GRIPS, AXES, unit, turn, basis, joint, aim
from review_motion import hand_rotation, length, orient_arm, shoulder_frame, reach, plate_mesh
from props import Hardware
from anatomy import smooth
import lunge

SIDES=(('L',1),('R',-1))
PRESS={'0426','1457'}
RACK={'0099','0114'}
CARRY={'0413','0410','0431','0336'}
ROWS={'0027','0064','0574','0380'}
UPRIGHT={'0120','0437'}
SQUAT={'0042','1760','0851'}
OTHER={'0846'}
GRIPS_UP={'0417','0095','0031','0294','0285','0313'}
REVISED=GRIPS_UP|PRESS|RACK|CARRY|ROWS|UPRIGHT|SQUAT|OTHER
SWITCH={'0285','0313','0099','0410','0114','0431','0336','0064'}

def dumbbell(body,gear,s):
    mount=basis(AXES[s],REST['Antebrazo.'+s][1]-GRIPS[s])@basis(X,U).T
    gear.add('carga.'+s,gear.dumbbell(),body.rot['Mano.'+s]@mount,body.grips[s])

def press(key,v,gear):
    bar=key=='1457'
    body=Pose([0,.012,.895],-3*(1-v),headtilt=2*v)
    for s,sg in SIDES:
        body.leg(s,[sg*.20,.06,.137],F+sg*.12*X)
        lat=sg*X
        if bar:
            # One shaft. Keep the bar in front of the face until it clears the cap.
            goal=.344*lat+U*(1.532+.517*v)+F*(.151+.054*np.sin(v*np.pi)-.131*smooth(.57,1,v))
            frame=shoulder_frame(body,s,unit(F*(1-v)+U*v),7-5*v)
            sh=frame[0]
            arm=REST['Brazo.'+s];fore=REST['Antebrazo.'+s]
            elbow,_=joint(sh,goal,length(arm[1]-arm[0]),length(fore[1]-fore[0])+length(GRIPS[s]-fore[1]),
                          lat*(.79+.20*v)-U+F*(1.10-1.08*v))
            upper=unit(elbow-sh);lower=unit(goal-elbow)
            for _ in range(10):
                hand=unit(lower-lat*(lower@lat))
                wrist=goal-length(GRIPS[s]-fore[1])*hand
                elbow,wrist=joint(sh,wrist,length(arm[1]-arm[0]),length(fore[1]-fore[0]),
                                  lat*(.79+.20*v)-U+F*(1.10-1.08*v))
                upper=unit(elbow-sh);lower=unit(wrist-elbow)
            axis=X
        else:
            angle=np.deg2rad(66+106*v)
            plane=unit(lat+F*(.51-.25*v))
            upper=plane*np.sin(angle)-U*np.cos(angle)
            frame=shoulder_frame(body,s,upper,6-4*v)
            frame=(frame[0]+U*(.016-.008*v),frame[1])
            lower=unit(U-lat*(.106+.042*np.sin(np.pi*v)-.062*v)+F*.04)
            axis=unit(X-lower*(lower@X))
        front=unit(U*(1-v)+F*(.48+.65*v)-lat*.12)
        body.child('Escápula.'+s,'Pecho',body.torso@turn(F,sg*(5+6*v)))
        body.offset['Escápula.'+s]+=body.torso@U*.014*v
        orient_arm(body,s,upper,lower,axis,front,frame=frame,upper_front=front)
        if not bar:dumbbell(body,gear,s)
    if bar:gear.add('barra',gear.bar(),I,(body.grips['L']+body.grips['R'])*.5)
    return body,gear

def make(key,t):
    gear=Hardware();gear.start()
    half=t*2 if key in SWITCH else t
    side='L' if half<1 else 'R'
    phase=half%1
    if key in ('0410','0099'):return bulgarian(side,phase,gear,bar=key=='0099')
    v=.5-.5*np.cos(phase*2*np.pi)
    if key in RACK|CARRY and key in SWITCH:
        # Even the tempo of the preparatory step and the descent.
        u=2*min(phase,1-phase)
        v=.46*u+.54*v
    if key in GRIPS_UP:return standing_grips(key,side,v,gear)
    if key in PRESS:return press(key,v,gear)
    if key in RACK|CARRY|SQUAT:return lower_body(key,side,v,gear)
    if key in ROWS|UPRIGHT:return pull(key,side,v,gear)
    if key=='0846':return twist(v,gear)

def carry(body,s,sg,gear,width=.27):
    lat=sg*X
    upper=unit(-U+width*lat-.045*F)
    lower=unit(-U+(width-.07)*lat+.14*F)
    axis=-sg*unit(F-lower*(lower@F))
    orient_arm(body,s,upper,lower,axis,F,upper_front=F)
    dumbbell(body,gear,s)

def lower_body(key,side,v,gear):
    # Ball-of-foot contacts in world space, separate from the pitching heels.
    step=key in ('0114','0431')
    stride=key=='0336'
    side_sign=1 if side=='L' else -1
    stance=.154 if stride or step else .202
    balls={s:np.array([sg*stance,-.101,lunge.BALL_HEIGHT]) for s,sg in SIDES}
    pitches={'L':0.,'R':0.}
    back='R' if side=='L' else 'L'
    tilt=0;hip=np.array([0.,.012,.887])
    if step:
        gear.block('cajón',[0,-.483,.155],[.84,.5,.31])
        front=smooth(.08,.38,v);rise=smooth(.36,.87,v);follow=smooth(.54,1,v)
        balls[side][1]-=.388*front
        balls[side][2]+=.3125*smooth(0,.16,v)+.095*np.sin(np.pi*front)
        balls[back][1]-=.388*follow
        balls[back][2]+=.3125*smooth(.37,.70,v)+.076*np.sin(np.pi*follow)
        hip[0]=-.045*side_sign*np.sin(np.pi*front)+.073*side_sign*np.sin(np.pi*rise)
        hip[1]-=.394*smooth(.20,.87,v)
        hip[2]+=.3125*rise-.091*np.sin(np.pi*rise)-.022*np.sin(np.pi*front)
        tilt=14*np.sin(np.pi*smooth(.15,.92,v))
    elif stride:
        move=smooth(0,.48,v);depth=smooth(.40,1,v)
        balls[side][1]-=.616*move
        balls[side][2]+=.112*np.sin(np.pi*move)
        pitches[back]=35*move+28*depth
        hip[1]-=.278*move+.026*depth
        hip[2]-=.06*move+.32*depth
        tilt=5*move+9*depth
    elif key=='0851':
        # Roll about the forefoot. Solve the hip from shin and thigh
        # angles so the torso stays aligned with the thighs throughout.
        pitch=56*v
        pitches={s:pitch for s,_ in SIDES}
        ankle=balls['L']+turn(X,pitch)@np.array([0,.147,.108442])
        shin=np.deg2rad(10+63*v)
        thigh=np.deg2rad(5+51*v)
        hip[1]=ankle[1]-.362*np.sin(shin)+.393*np.sin(thigh)
        hip[2]=ankle[2]+.362*np.cos(shin)+.393*np.cos(thigh)
        tilt=-np.rad2deg(thigh)
    else:
        hip[2]-=.347*v;hip[1]+=.178*v
        tilt=(27 if key=='0413' else 17)*v
    body=Pose(hip,tilt,headtilt=-.58*tilt)
    for s,sg in SIDES:
        lunge.leg(body,s,sg,balls[s],pitches[s],0.,knee_height=.50 if key=='0851' else .57)
    if key in RACK:
        for s,sg in SIDES:body.grips[s]=body.point('Pecho',lunge.BAR+sg*lunge.GRIP*X)
        gear.add('barra',gear.bar(),body.torso,body.point('Pecho',lunge.BAR))
    elif key in CARRY:
        for s,sg in SIDES:carry(body,s,sg,gear,.352 if key=='0413' else .298)
    else:front_load(body,key,gear)
    return body,gear

def front_load(body,key,gear):
    T=body.torso
    if key=='1760':
        # Support the top bell in both palms rather than gripping two
        # invisible handles on either side of the dumbbell.
        center=body.hip+T@(F*.293+U*.429)
        for s,sg in SIDES:
            lat=sg*X
            palm=unit(.53*F-.77*lat+.37*U)
            axis=sg*unit(F-palm*(palm@F))
            hand=hand_rotation(s,palm,axis)
            arm=REST['Brazo.'+s];fore=REST['Antebrazo.'+s]
            target=center+.048*lat
            wrist=target-hand@(GRIPS[s]-fore[1])
            frame=shoulder_frame(body,s,T@(F-U),10)
            elbow,wrist=joint(frame[0],wrist,length(arm[1]-arm[0]),length(fore[1]-fore[0]),-U+.36*lat)
            orient_arm(body,s,elbow-frame[0],wrist-elbow,axis,F,frame=frame,upper_front=T@F,hand_frame=hand)
        compact=[(p*.8,n,t,m) for p,n,t,m in gear.dumbbell()]
        gear.add('copa',compact,basis(U,X)@basis(X,U).T,center-.047*U)
    elif key=='0042':
        center=body.hip+T@(F*.14+U*.59)
        for s,sg in SIDES:
            frame=shoulder_frame(body,s,T@F,10)
            fore=REST['Antebrazo.'+s];arm=REST['Brazo.'+s]
            hand=hand_rotation(s,T@unit(U-.57*F),X)
            wrist=center+.295*sg*X-hand@(GRIPS[s]-fore[1])
            elbow,wrist=joint(frame[0],wrist,length(arm[1]-arm[0]),length(fore[1]-fore[0]),T@(F-U*.87+sg*.69*X))
            orient_arm(body,s,elbow-frame[0],wrist-elbow,X,T@U,frame=frame,upper_front=T@F,hand_frame=hand)
        gear.add('barra',gear.bar(),T,center)
    else:
        center=body.hip+T@(F*.224+U*.424)
        reach(body,'L',center+.171*X,-T@U,-U+.62*X,9)
        gear.add('disco',plate_mesh(),T,center)
        # Fixed rail for the free hand.
        grip=np.array([-.48,-.062,1.032])
        # Keep the palm seated against a fixed vertical support even at full depth.
        frame=shoulder_frame(body,'R',grip-body.point('Pecho',REST['Brazo.R'][0]))
        hand=hand_rotation('R',unit(-.52*X+F),U)
        wrist=grip-hand@(GRIPS['R']-REST['Antebrazo.R'][1])
        elbow,end=joint(frame[0],wrist,.242,.238,-X-.55*U)
        orient_arm(body,'R',elbow-frame[0],end-elbow,U,F,frame=frame,hand_frame=hand,upper_front=F)
        assert length(body.grips['R']-grip)<.0001
        gear.add('apoyo',[gear.cyl(1.23,.017,0,7)],aim(X,U),[-.48,-.062,.615])
        gear.block('base',[-.48,-.062,.025],[.24,.24,.05])

def twist(v,gear):
    body=Pose([0,.012,.1118],-29,headtilt=17)
    # Keep the pelvis and both feet still. Only the spine carries the plate.
    for s,sg in SIDES:body.leg(s,[.185*sg,-.627,.137],U+.14*sg*X)
    T=turn(X,-29)@turn(U,37*(1-2*v))
    body.child('Pecho','Lumbar',T)
    body.child('Cuello','Pecho',T@turn(X,9))
    body.child('Cabeza','Cuello',T@turn(X,17))
    body.torso=T
    center=body.point('Pecho',REST['Pelvis'][0]+F*.415+U*.363)
    for s,sg in SIDES:reach(body,s,center+sg*.171*(T@X),-sg*(T@U),-U+.50*sg*X,12)
    gear.add('disco',plate_mesh(),T,center)
    return body,gear

def pull(key,side,v,gear):
    upright=key in UPRIGHT
    landmine=key in ('0064','0574')
    rear=key=='0380'
    body=Pose([0,.012,.895],0) if upright else Pose([0,.14,.77],64 if rear else 52,headtilt=-27)
    for s,sg in SIDES:
        lunge.leg(body,s,sg,np.array([.204*sg,-.086,lunge.BALL_HEIGHT]),0,0)
    if landmine:
        # Keep the lever length constant. The loaded end is beyond the
        # grip, so neither the disc nor the shaft passes through the torso.
        anchor=np.array([0.,1.076,.071])
        # Ease the lever out of near-extension without snapping the elbow.
        angle=18.68+9.82*v*(.4+.6*v) if key=='0574' else 20.7+7.7*v
        rot=turn(X,-angle)
        shaft=rot@F
        pivot=anchor+shaft*1.57
        gear.add('barra en T',[gear.cyl(1.94,.016,.97,7),gear.cyl(.065,.16,1.836,6),
                 gear.cyl(.023,.055,1.88,8)],basis(shaft,X)@basis(X,U).T,anchor)
        gear.block('anclaje',anchor-U*.031,[.32,.16,.08])
        width=.095
        gear.add('travesaño',[gear.cyl(width*2,.015,0,7)],I,pivot-shaft*.086)
        for s,sg in SIDES:
            gear.add('asa.'+s,[gear.cyl(.18,.015,0,7)],basis(shaft,X)@basis(X,U).T,pivot+width*sg*X)
    for s,sg in SIDES:
        lat=sg*X
        if rear:
            a=np.deg2rad(9+74*v)
            upper=unit(-U*np.cos(a)+lat*np.sin(a)+.11*F)
            lower=unit(-U*np.cos(a-.10)+lat*np.sin(a-.10)+.42*F)
            axis=-sg*unit(F-lower*(lower@F))
            orient_arm(body,s,upper,lower,axis,F,upper_front=unit(F+.16*U))
            dumbbell(body,gear,s)
        elif upright:
            db=key=='0437'
            width=(.252+.031*v) if db else .266
            target=width*lat+U*((.972+.411*v) if db else (.943+.44*v))+F*((.285 if db else .208)+.045*v)
            if db:
                reach(body,s,target,X,lat+.38*U-.23*F,5+7*v)
            else:
                # The elbow leads the lift. Estimate clavicle elevation from
                # the humerus, then solve the arm back to the fixed bar.
                frame=shoulder_frame(body,s,unit(lat*np.sin(1.35*v)-U*np.cos(1.35*v)),5+7*v)
                frame=(frame[0]+U*(.008+.015*v),frame[1])
                arm=REST['Brazo.'+s];fore=REST['Antebrazo.'+s]
                lower=unit(target-frame[0])
                for _ in range(12):
                    wrist=target-hand_rotation(s,lower,X)@(GRIPS[s]-fore[1])
                    elbow,wrist=joint(frame[0],wrist,length(arm[1]-arm[0]),length(fore[1]-fore[0]),lat+.37*U-.17*F)
                    lower=unit(wrist-elbow)
                orient_arm(body,s,elbow-frame[0],lower,X,lower,frame=frame,upper_front=F-.38*lat-.25*v*U)
            if db:dumbbell(body,gear,s)
        elif landmine:
            goal=pivot+lat*width
            if key=='0064' and s!=side:
                # The free hand stays outside the bar path. Both hands
                # return to the handles to change sides at the low point.
                away=smooth(0,.64,v)
                goal+=away*(lat*.223+F*.018)-U*.164*v
            reach(body,s,goal,-sg*shaft,-F+.36*lat,8)
        else:
            goal=lat*.285+F*(.331-.081*v)+U*(.585+.268*v)
            reach(body,s,goal,X,-F+.42*lat,6)
    if key in ('0027','0120'):
        gear.add('barra',gear.bar(),I,(body.grips['L']+body.grips['R'])*.5)
    return body,gear

def standing_grips(key,side,v,gear):
    from review_motion import forward_arc
    calf=key=='0417'
    shrug=key=='0095'
    pitch=28*v if calf else 0
    lift=.147*np.sin(np.deg2rad(pitch))+.108*(np.cos(np.deg2rad(pitch))-1)
    body=Pose([0,.012,.891+(.070 if calf else 0)+lift],0)
    if calf:gear.block('escalón',[0,-.139,.034],[.76,.188,.068])
    for s,sg in SIDES:
        lunge.leg(body,s,sg,np.array([.197*sg,-.086,lunge.BALL_HEIGHT+(.0705 if calf else 0)]),pitch,0.)
        lat=sg*X
        if calf:
            carry(body,s,sg,gear)
            continue
        if shrug:
            clav=turn(F,sg*19*v)
            body.child('Clavicula.'+s,'Pecho',clav)
            body.child('Escápula.'+s,'Pecho',turn(F,sg*10*v))
            frame=(body.point('Clavicula.'+s,REST['Brazo.'+s][0]),clav)
            upper=unit(-U+.30*lat+.37*F)
            lower=unit(-U+.095*lat+.52*F)
            orient_arm(body,s,upper,lower,X,F,frame=frame,upper_front=F)
        elif key=='0031':
            upper,flex=forward_arc(17+1*v)
            lower,_=forward_arc(32+100*v)
            orient_arm(body,s,unit(upper+.158*lat),lower,-X,flex,upper_front=flex)
        else:
            u=v if key=='0294' or side==s else 0
            upper,flex=forward_arc(1+7*u)
            lower,tangent=forward_arc(14+115*u)
            upper=unit(upper+.38*lat)
            lower=unit(lower+(.158-.12*u)*lat)
            roll=0 if key=='0313' else np.deg2rad(86*smooth(.13,.75,u))
            axis=-sg*tangent*np.cos(roll)-X*np.sin(roll)
            axis=unit(axis-lower*(axis@lower))
            orient_arm(body,s,upper,lower,axis,flex,upper_front=flex)
            dumbbell(body,gear,s)
    if key in ('0031','0095'):
        gear.add('barra',gear.bar(),I,(body.grips['L']+body.grips['R'])*.5)
    return body,gear

SPLIT_DURATION=18.
SPLIT_SHADOWS=[t/9 for t in (0,.8,1.58,2.4,3.3,4.52,5.25,6.52,6.8,7.05,7.32,7.6,7.85,8.1,8.38,8.64,9.)]

def bulgarian(side,phase,gear,bar=False):
    """Two paused reps, then put the rear foot down and change sides."""
    from anatomy import smooth
    t=phase*SPLIT_DURATION/2
    gear.block('banco',[0,.675,.145],[.98,.32,.29])
    change=0.
    if t<6.6:
        r=t%3.3
        depth=smooth(.14,1.64,r)*(1-smooth(1.94,3.08,r))
    else:
        depth=0.
        change=1-abs(t-7.8)/1.2
        if t>=7.8:side='R' if side=='L' else 'L'
    sign=1 if side=='L' else -1
    swing=smooth(.04,.96,change)
    transfer=smooth(0,.92,change)
    stride=np.sin(np.pi*swing)
    tilt=8+depth-7*transfer
    hip=[.055*sign*np.sin(np.pi*transfer),-.025+.085*depth-.351*transfer,
         .804-.381*depth+.082*transfer-.024*stride]
    body=Pose(hip,tilt,headtilt=-.58*tilt)
    body.flexion=depth
    body.lead=sign
    for s,sg in SIDES:
        front=np.array([.152*sg,-.497,lunge.BALL_HEIGHT])
        if s==side:
            lunge.leg(body,s,sg,front,0,0,F+sg*(.055+.065*depth)*X,knee_height=.50)
        else:
            # One rigid foot through the instep. Roll over the distal toe
            # contact on the pad, with all plantar flexion at the ankle.
            pitch=116+30*depth
            tip=np.array([sg*.152,.646,.2926])
            rear=tip-turn(X,pitch)@np.array([0.,-.07978,-.00330])
            rear[2]+=.0017*(1-smooth(116,125,pitch))
            ball=(1-swing)*rear+swing*front+U*(.155*stride+.035*np.sin(2*np.pi*swing))
            angle=pitch*(1-smooth(.16,.97,change))
            lunge.leg(body,s,sg,ball,angle,angle,F-1.25*(1-swing)*U+.04*sg*X,knee_height=.50)
        if bar:
            body.grips[s]=body.point('Pecho',lunge.BAR+sg*lunge.GRIP*X)
        else:
            carry(body,s,sg,gear,.31)
    if bar:
        gear.add('barra',gear.bar(),body.torso,body.point('Pecho',lunge.BAR))
    return body,gear
