"""Stationary barbell lunges. World Y points behind the athlete, Z is height."""
import numpy as np
from rig import Pose, X, F, U, REST, GRIPS, NAMES, joint, aim, turn, unit
from anatomy import smooth
from props import Hardware
from review_motion import length, shoulder_frame, orient_arm

# Two 3-second repetitions per side, then a 2-second step-through.
DURATION=16.
STEPS=96
# Concentrate floor-shadow samples around the moving feet.
FLOOR_PHASES=[t/8 for t in (0,1.5,3,4.5,6,6.25,6.42,6.58,6.75,7,7.25,7.42,7.58,7.75,8)]
FRONT_Y=-.34
REAR_BALL_Y=.31
BALL_Y=-.086
BALL_HEIGHT=.029
STANCE=.153
BAR=np.array([0.,.1745,1.521])
GRIP=.384

def rack():
    """Solve both hands to one shaft across the traps in chest coordinates."""
    pose=Pose(REST['Pelvis'][0],0)
    for s,sg in [('L',1),('R',-1)]:
        frame=shoulder_frame(pose,s,-U,-5)
        shoulder=frame[0]
        goal=BAR+sg*GRIP*X
        arm=REST['Brazo.'+s];fore=REST['Antebrazo.'+s]
        x=sg*.315
        # The hand extends normal to the bar. Solve in the sagittal plane
        # after subtracting the lateral component of each bone.
        a=np.sqrt(length(arm[1]-arm[0])**2-(x-shoulder[0])**2)
        b=np.sqrt(length(fore[1]-fore[0])**2-(goal[0]-x)**2)
        hand=length(GRIPS[s]-fore[1])
        start=shoulder.copy();end=goal.copy()
        start[0]=end[0]=x
        elbow,_=joint(start,end,a,b+hand,-U)
        wrist=goal-unit(end-elbow)*hand
        orient_arm(pose,s,elbow-shoulder,wrist-elbow,X,F,frame=frame,upper_front=sg*X+.18*F)
        assert length(pose.grips[s]-goal)<1.e-6
    return pose

def weights(points,bones,values):
    """Bind the ball of the foot separately so the toes can stay flat."""
    bones=bones.copy();values=values.copy()
    # The upper surface of the foot covers more of the bend than the sole.
    arch=smooth(.008,.066,points[:,2])
    roll=smooth(BALL_Y-.032*arch,BALL_Y+.045+.045*arch,points[:,1])
    for s in 'LR':
        thigh,shin,foot,toe=[NAMES.index(n+'.'+s) for n in ('Muslo','Pierna','Pie','DedosPie')]
        leg=np.isin(bones[:,0],[thigh,shin,foot])
        for sel,a,b,blend in [
            (leg&(points[:,2]<.115),toe,foot,roll),
            (leg&(points[:,2]>=.115)&(points[:,2]<.21),foot,shin,smooth(.115,.187,points[:,2])),
            (leg&(points[:,2]>.37)&(points[:,2]<.74),shin,thigh,smooth(.49,.65,points[:,2]))]:
            bones[sel]=[a,b,0,0]
            values[sel]=0
            values[sel,0]=1-blend[sel]
            values[sel,1]=blend[sel]
    return bones,values

def leg(pose,s,sg,ball,pitch,toe_pitch,pole=None,knee_height=.57):
    foot='Pie.'+s;toe='DedosPie.'+s
    pivot=np.array([REST[foot][0][0],BALL_Y,BALL_HEIGHT])
    # Both matrices rotate about the same contact patch, not the ankle.
    for name,degrees in [(foot,pitch),(toe,toe_pitch)]:
        pose.rot[name]=turn(X,degrees)
        pose.offset[name]=ball-pose.rot[name]@pivot
    ankle=pose.point(foot,REST[foot][0])
    thigh='Muslo.'+s;shin='Pierna.'+s
    hip=pose.point('Pelvis',REST[thigh][0])
    # The visible kneecap lies below the stock guide on this character.
    bind_knee=np.array([sg*.145,.024,knee_height])
    a=bind_knee-REST[thigh][0];b=REST[foot][0]-bind_knee
    knee,reached=joint(hip,ankle,length(a),length(b),F+sg*X*.055 if pole is None else pole)
    if length(reached-ankle)>.0001:raise ValueError((s,'unreachable ankle',length(reached-ankle)))
    pose.put(thigh,hip,aim(a,knee-hip))
    pose.rot[shin]=aim(b,ankle-knee)
    pose.offset[shin]=knee-pose.rot[shin]@bind_knee
    pose.ankles[s]=ankle

def lunge(time):
    half=(time%1)*2
    lead='L' if half<1 else 'R'
    seconds=(half%1)*DURATION/2
    step=0.
    if seconds<=6:
        depth=.5-.5*np.cos(2*np.pi*seconds/3)
    else:
        depth=0.
        step=1-abs(seconds-7.)
        if seconds>=7:lead='R' if lead=='L' else 'L'
    sg=1 if lead=='L' else -1
    shift=smooth(.08,.94,step)
    swing=smooth(.19,.97,step)
    stride=np.sin(np.pi*swing)
    x=sg*.076*np.sin(np.pi*shift)
    y=-.043-.036*depth-.293*shift
    z=.831-.357*depth+.060*shift
    tilt=5+13*depth-4*shift
    pose=Pose([x,y,z],tilt,headtilt=-tilt*.5)
    front_ball=FRONT_Y+BALL_Y-REST['Pie.L'][0][1]
    for s,side in [('L',1),('R',-1)]:
        ball=np.array([side*STANCE,front_ball,BALL_HEIGHT])
        pitch=toe=0.
        if s!=lead:
            pitch=(34+30*depth)*(1-swing)+19*stride+22*smooth(0,.28,step)*(1-swing)
            toe=11*stride
            ball[1]=REAR_BALL_Y+(front_ball-REAR_BALL_Y)*swing
            ball[2]+=.102*stride
        leg(pose,s,side,ball,pitch,toe)
        pose.grips[s]=pose.point('Pecho',BAR+X*side*GRIP)
    gear=Hardware();gear.start()
    gear.add('barra',gear.bar(),pose.torso,pose.point('Pecho',BAR))
    return pose,gear
