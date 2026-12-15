"""Static seated-leg corrective for 0320, in Blender metres."""
from anatomy import smooth,vertex_normals
from front_raise import skin_patch
from rig import NAMES

def seated_patch(base,skin,geo,posed,normal):
    # Sculpt only the posterior leg surfaces. The seat, ankles and front of
    # the knee stay in the original pose throughout the hammer curl.
    rest=base['p']
    _,y,z=rest.T
    rear=smooth(-.038,.059,y)*(geo['kind']==0)
    band=smooth(.24,.45,z)*(1-smooth(.685,.78,z))*rear
    ix,fade,links=skin_patch(rest,geo,band,uniform=True)
    # Approach the underside of the hamstring in small increments, tapering
    # toward its surface to preserve a crease between the two skin layers.
    contact=posed.copy()
    for _ in range(16):
        _,depth,height=contact[ix].T
        calf=smooth(.24,.409,height)*(1-smooth(.474,.508,height))
        calf*=smooth(-.32,-.24,depth)*(1-smooth(-.155,-.086,depth))
        fold=smooth(.38,.505,height)*(1-smooth(.52,.61,height))
        fold*=smooth(-.35,-.245,depth)*(1-smooth(-.216,-.136,depth))
        contact[ix,2]+=.068*calf*fade[:,0]/16
        contact[ix,1]+=.025*fold*fade[:,0]/16
    for _ in range(23):
        contact[ix]+=.55*fade*(links@contact-contact[ix])
    # Blend back the rounded calf profile, using only neighbours on the
    # original surface, never stitching across the crease.
    belly=posed.copy()
    gate=smooth(.285,.475,z)*(1-smooth(.655,.766,z))*rear
    section,weight,adj=skin_patch(rest,geo,gate,uniform=True)
    lift=smooth(.28,.473,z)*(1-smooth(.486,.614,z))*smooth(-.015,.094,y)
    belly[ix,2]+=.031*lift[ix]
    belly[ix,1]+=.018*gate[ix]*smooth(.435,.585,z[ix])*(1-smooth(.60,.71,z[ix]))
    for _ in range(22):
        belly[section]+=.55*weight*(adj@belly-belly[section])
    points=.4*contact+.6*belly
    # Round off the end of the crease without pushing the muscle bellies
    # through one another. Approach the contact surface in small steps.
    for _ in range(12):
        _,depth,height=points[ix].T
        calf=smooth(.24,.416,height)*(1-smooth(.46,.51,height))
        calf*=smooth(-.32,-.24,depth)*(1-smooth(-.17,-.09,depth))
        fold=smooth(.445,.514,height)*(1-smooth(.514,.61,height))
        fold*=smooth(-.31,-.235,depth)*(1-smooth(-.226,-.156,depth))
        points[ix,2]+=.012*calf*fade[:,0]/12
        points[ix,1]+=.028*fold*fade[:,0]/12
    for _ in range(18):
        points[ix]+=.55*fade*(links@points-points[ix])
    # Ease the material edge at the upper thigh before quantization.
    edge=(geo['kind']==0)*smooth(.762,.8,z)*(1-smooth(.81,.845,z))*smooth(.03,.085,y)
    patch,f,adj=skin_patch(rest,geo,edge,uniform=True)
    for _ in range(4):
        points[patch]+=.32*f*(adj@points-points[patch])
    ix,fade,_=skin_patch(rest,geo,band+edge,uniform=True)
    normals=vertex_normals(points,geo['tri'],normal)
    # The legs never move in this clip. Store the patch in the fixed root
    # frame on its own mesh instead of changing the shared bind pose.
    result={k:v.copy() for k,v in base.items()}
    rig={k:v.copy() for k,v in skin.items()}
    result['p'][ix]=points[ix]
    result['n'][ix]=normal[ix]+smooth(0,.15,fade)*(normals[ix]-normal[ix])
    rig['bones'][ix]=[NAMES.index('Raiz'),0,0,0]
    rig['w'][ix]=[1,0,0,0]
    from seated_waist import seated_waist
    seated_waist(rest,skin,geo,points,normal,result,rig)
    return result,rig

def soften_occlusion(shade,rest):
    # The viewer squares indirect visibility. Preserve some bounced light
    # between the opposing skin surfaces instead of a black cavity.
    _,y,z=rest.T
    mask=smooth(.36,.475,z)*(1-smooth(.66,.745,z))*smooth(-.01,.058,y)
    ao=shade[:len(rest),4]
    ao+=mask*.66*(1-ao)**2
