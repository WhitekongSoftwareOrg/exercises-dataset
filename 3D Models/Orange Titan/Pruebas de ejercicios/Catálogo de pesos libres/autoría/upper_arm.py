"""Pose corrective for the raised arm in the overhead extensions."""
import numpy as np
from scipy.interpolate import CubicSpline
from anatomy import smooth
from rig import X,unit

# Cross-sections in the humerus frame, in millimetres. Columns are
# height from shoulder, then lateral, posterior, medial and anterior radii.
_SECTIONS=np.array([
    [  0,74,114,100,63],
    [ 30,80, 95, 78,66],
    [ 55,81, 78, 66,68],
    [ 82,76, 65, 60,68],
    [105,71, 61, 58,67],
    [134,68, 61, 58,65],
    [158,64, 59, 55,59],
    [189,56, 53, 47,50],
    [220,52, 48, 44,46],
])/1000
_PROFILE=CubicSpline(_SECTIONS[:,0],_SECTIONS[:,1:],bc_type='natural')

def raised_arm(points,body,patch,progress,side='L',full=False):
    """Restore the posterior hollow between the deltoid and biceps after skinning."""
    sign=1 if side=='L' else -1
    shoulder=body.bonehead('Brazo.'+side)
    axis=unit(body.bonehead('Antebrazo.'+side)-shoulder)
    outer=sign*unit(X-axis*(axis@X))
    basis=np.column_stack((outer,sign*np.cross(axis,outer),axis))
    selected,_,links=patch
    local=(points[selected]-shoulder)@basis
    x,y,h=local.T
    radius=np.hypot(x,y)
    # Use an interior centre for the shrunken section, so the radial map
    # follows the contour in order even at the deepest point of the crease.
    dip=np.exp(-((h-.084)/.034)**2)
    u=x-.019*dip
    v=y+.014*dip
    theta=np.arctan2(v,u)
    c=np.cos(theta);s=np.sin(theta)
    lat,back,inside,front=_PROFILE(np.clip(h,0,.22)).T
    # A rounded deltoid tapers into the triceps. The biceps shortens
    # and fills out on the inside of the bend as the forearm folds.
    rx=np.where(c>=0,lat,inside)
    ry=np.where(s>=0,back,front)
    target=1/np.hypot(c/rx,s/ry)
    biceps=np.exp(-((h-.137)/.047)**2)*np.maximum(0,.82*s-.57*c)**5
    triceps=np.exp(-((h-.123)/.064)**2)*np.maximum(0,.62*c-.78*s)**6
    target+=(.003+.008*(1-progress))*biceps+(.002+.004*progress)*triceps
    contour=np.column_stack((target*c,target*s))
    # Restrict the corrective to the arm so the trapezius stays put.
    domain=smooth(-.102,-.065,x)*(1-smooth(.091,.130,radius))
    fade=smooth(.024,.072,h)*(1-smooth(.147,.206,h))*domain
    local[:,:2]+=(contour-local[:,:2])*(.94*fade[:,None])
    # Model the posterior cap along the line from scapula to humerus.
    # Carry separate lateral and long triceps heads towards the elbow.
    x,y,h=local.T
    r=np.hypot(x,y).clip(.001)
    c=x/r;s=y/r
    def lobe(direction,power):
        return np.maximum(0,c*np.cos(direction)+s*np.sin(direction))**power
    cap=np.exp(-((h-.013+.035*s)/.055)**2)
    belly=np.exp(-((h-.137)/.05)**2)
    ridge=np.exp(-((h-.073+.027*s)/.021)**2)
    relief=cap*(.010*lobe(.65,5)+.007*lobe(-.45,5))-.0025*ridge*lobe(.5,3)
    relief+=belly*(.006*lobe(.37,9)+.006*lobe(-.65,7)-.0025*lobe(-.12,26))
    relief*=smooth(-.108,-.052,h)*(1-smooth(.154,.204,h))*smooth(.028,.057,r)*domain
    local[:,:2]+=np.column_stack((c,s))*relief[:,None]
    if full:
        # Keep the seated two-hand pose as full as the relaxed arm. Blend
        # through the shoulder and elbow instead of scaling the entire limb.
        band=smooth(-.065,.047,h)*(1-smooth(.16,.233,h))
        envelope=band*smooth(.018,.049,r)*(1-smooth(.086,.124,r))*smooth(-.108,-.056,x)
        local[:,:2]*=1+envelope[:,None]*np.array([.14,.20])
    points[selected]=shoulder+local@basis.T
    # Relax the boundary on the skin, never across the armpit.
    amount=(.50*fade)[:,None]
    for _ in range(10):
        points[selected]+=amount*(links@points-points[selected])


def press_contour(points,body,patch,progress):
    """Fill the compressed fold under each deltoid as the elbows open."""
    selected,falloff,links=patch
    for side in 'LR':
        shoulder=body.bonehead('Brazo.'+side)
        axis=unit(body.bonehead('Antebrazo.'+side)-shoulder)
        delta=points[selected]-shoulder
        height=delta@axis
        radial=delta-height[:,None]*axis
        r=np.linalg.norm(radial,axis=1).clip(.001)
        weight=smooth(.008,.065,height)*(1-smooth(.137,.208,height))
        weight*=smooth(.20,.68,progress)*(1-smooth(.077,.109,r))*falloff[:,0]
        radius=.068-.009*smooth(.074,.17,height)
        gain=.007*np.logaddexp(0.,(radius-r)/.007)
        points[selected]+=radial*(weight*gain/r)[:,None]
        for _ in range(13):
            points[selected]+=.5*weight[:,None]*(links@points-points[selected])
