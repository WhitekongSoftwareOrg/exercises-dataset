"""Rest-space rib cage lock and pose-space upper arm contour."""
import numpy as np
from rig import REST,unit,F,X,U
from anatomy import smooth
from scipy.interpolate import CubicSpline

def rib_lock(rest,body,points,patch):
    ix,_,links=patch
    x,y,z=rest[ix].T
    # Mask in bind space. On the inner biceps and the adjacent latissimus,
    # points only millimetres apart must still follow different bones.
    rib=(1-smooth(.153,.183,abs(x)))*(1-smooth(1.31,1.425,z))
    target=(rest[ix]-REST['Pelvis'][0])@body.torso.T+body.hip
    points[ix]+=(target-points[ix])*rib[:,None]*.97

# Radii along the original arm. Flex side, triceps, lateral and medial.
profile=CubicSpline(np.array([0,31,60,86,120,145,174,205,235])*.001,
    np.array([[83,88,91,92],[80,82,87,84],[73,76,80,74],
              [68,70,72,65],[70,69,67,61],[68,67,65,58],
              [61,62,60,53],[51,55,53,49],[47,51,48,46]])*.001,bc_type='natural')

def contour(points,body,patch,key):
    ix,w,links=patch
    for s,sg in [('L',1),('R',-1)]:
        arm='Brazo.'+s
        sh=body.bonehead(arm)
        axis=unit(body.bonehead('Antebrazo.'+s)-sh)
        front=body.rot[arm]@F
        front=unit(front-axis*(axis@front))
        out=sg*np.cross(front,axis)
        delta=points[ix]-sh
        h=delta@axis
        radial=delta-h[:,None]*axis
        r=np.linalg.norm(radial,axis=1).clip(.0001)
        c=(radial@front)/r;d=(radial@out)/r
        b,t,l,m=profile(np.clip(h,0,.235)).T
        radius=1/np.hypot(c/np.where(c>0,b,t),d/np.where(d>0,l,m))
        domain=smooth(-.035,.068,h)*(1-smooth(.163,.221,h))
        domain*=(1-smooth(.092,.135,r))*smooth(.006,.034,r)
        # Follow the deltoid insertion and the two muscle bellies without
        # collapsing the whole cross section into a smooth cylinder.
        strength=.70 if key=='0521' else .84
        cap=np.exp(-((h-.021+.021*c)/.054)**2)
        belly=np.exp(-((h-.136)/.046)**2)
        groove=np.exp(-((h-.086+.017*c)/.021)**2)
        relief=cap*(.011*np.maximum(0,d)**4+.008*np.maximum(0,c)**4)
        relief-=.0038*groove*(.4+.6*np.maximum(0,c)**3)
        relief+=belly*(.008*np.maximum(0,c)**6+.006*np.maximum(0,-c)**4-.003*np.maximum(0,d)**12)
        fade=smooth(-.065,.003,h)*(1-smooth(.16,.218,h))*smooth(.032,.058,r)*(1-smooth(.096,.132,r))
        correction=strength*domain*(radius-r)+relief*fade
        points[ix]+=radial*(correction/r)[:,None]
        for _ in range(10):
            points[ix]+=.45*fade[:,None]*(links@points-points[ix])

def side_wall(points,body,patch,progress):
    ix,w,links=patch
    q=(points[ix]-body.hip)@body.torso+REST['Pelvis'][0]
    x,y,z=q.T
    # Carry the fold up towards the armpit, preserving the chest at the front.
    band=smooth(1.17,1.33,z)*(1-smooth(1.35,1.485,z))
    gate=smooth(.12,.199,abs(x))*smooth(-.125,-.025,y)*band
    q[:,0]-=np.sign(x)*gate*(.040*progress)
    points[ix]=body.hip+(q-REST['Pelvis'][0])@body.torso.T
    for _ in range(12):
        points[ix]+=.54*gate[:,None]*(links@points-points[ix])

def lift_fold(points,body,patch):
    ix,_,links=patch
    q=(points[ix]-body.hip)@body.torso+REST['Pelvis'][0]
    x,y,z=q.T
    band=smooth(1.235,1.355,z)*(1-smooth(1.384,1.49,z))
    gate=smooth(.105,.195,abs(x))*smooth(-.1,-.005,y)*band
    # Do not pull up the underside of the humerus in the low press.
    for side in 'LR':
        shoulder=body.bonehead('Brazo.'+side)
        axis=unit(body.bonehead('Antebrazo.'+side)-shoulder)
        gate*=1-smooth(-.015,.075,(points[ix]-shoulder)@axis)
    q[:,0]-=np.sign(x)*gate*.016
    q[:,2]+=gate*.021
    points[ix]=body.hip+(q-REST['Pelvis'][0])@body.torso.T
    for _ in range(24):
        points[ix]+=.56*gate[:,None]*(links@points-points[ix])

def adjust(points,rest,body,patch,elbows,key,phase):
    from front_raise import fair_shoulders
    rib_lock(rest,body,points,patch)
    fair_shoulders(points,patch,.48 if key=='0521' else .85,body)
    if key!='0521':
        side_wall(points,body,patch,1. if key=='0426' else smooth(.02,.38,phase))
    if key=='0426':
        lift_fold(points,body,patch)
    sel,fall,links=elbows
    for _ in range(18):
        points[sel]+=.48*fall*(links@points-points[sel])
    contour(points,body,patch,key)
