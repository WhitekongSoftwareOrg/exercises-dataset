"""Check the arm sequences in WK_SAMPLE_DIR before packaging the offline viewer."""
import json
import numpy as np
from animate import BASE, D, geo, skin, neutral, body_mesh
from motion import make
from rig import NAMES, GRIPS, AXES, REST, U, unit

def clearance(points,gear):
    """Minimum signed margin of the shaft, plates and collars against the body."""
    gap=np.inf
    for name,(rotation,origin) in gear.groups.items():
        if not (name.startswith('carga') or name=='copa'):
            continue
        scale=.8 if name=='copa' else 1.
        local=(points-origin)@rotation
        axial=abs(local[:,0])
        radius=np.linalg.norm(local[:,1:],axis=1)
        for start,end,r in [(0,.17,.018),(.0815,.1465,.092),(.1465,.157,.077)]:
            distance=np.maximum.reduce([start*scale-axial,axial-end*scale,radius-r*scale])
            gap=min(gap,distance.min())
    return gap

def check_upper_arm(body,points):
    """Guard against the inner fold collapsing onto the upper arm bone."""
    shoulder=body.bonehead('Brazo.L')
    axis=unit(body.bonehead('Antebrazo.L')-shoulder)
    delta=points-shoulder
    axial=delta@axis
    band=(geo['kind']==0)&(axial>.07)&(axial<.12)
    radial=delta[band]-axial[band,None]*axis
    # In the previous pose the skin pinched to 12 mm from the bone.
    # Check all directions, including the side hidden from the front camera.
    assert np.linalg.norm(radial,axis=1).min()>.040

def check(key):
    meta=json.loads((D/(key+'.json')).read_text())
    frames=meta['frames']
    steps=48 if key=='2137' else 32
    assert meta['sequence'] and frames==list(range(steps+1))
    primary=skin['bones'][:,0]
    core=('Muslo','Pech','Lumbar','Pelvis','Pierna','Cabeza','Cuello','Clavicula','Escápula')
    mask=np.isin(primary,[j for j,n in enumerate(NAMES) if n.startswith(core)]) | (geo['kind']==2)
    minimum=np.inf
    if key=='2188':
        from plate_grip import palm,RIM,UNDER
        keep=~np.isin(body_mesh(key)[1]['bones'][:,0],[NAMES.index('puño.'+s) for s in 'LR'])
        count=len(palm()[0])
        shoulder=(geo['kind']==0)&(np.minimum.reduce([
            np.linalg.norm(neutral['p']-REST['Brazo.'+s][0],axis=1) for s in 'LR'])<.167)
    for i in range(steps+1 if key=='2133' else steps//2+1):
        body,gear=make(key,'dumbbell',i/(64 if key=='0423' else steps))
        with np.load(BASE/key/f'{i}.npz') as frame, np.load(BASE/key/f'{steps-i}.npz') as reverse:
            for field in ('p','n'):
                assert np.isfinite(frame[field]).all(),(key,i,field)
                if key!='2133' or i==0:
                    assert np.array_equal(frame[field],reverse[field]),(key,i,field)
            vertices=frame['p']
            if key=='2188':
                # Restore body indexing for the shoulder and cuff checks.
                points=np.zeros_like(neutral['p'])
                points[keep]=vertices[:keep.sum()]
                palms=vertices[-2*count:].reshape(2,count,3)
            else:
                points=vertices[:len(mask)]
        if key in ('0423','2188'):check_upper_arm(body,points)
        if key=='2188':
            if i:
                step=points-previous
                assert np.linalg.norm(step[shoulder],axis=1).max()<.005,(key,i,'shoulder jump')
                if i>1:
                    assert np.linalg.norm(step-last,axis=1).max()<.012,(key,i,'elbow jump')
                last=step
            previous=points
        if key=='2137':
            rot,center=gear.groups['carga.L']
            assert min((p@rot.T+center)[:,0].min() for p,*_ in gear.first['carga.L'])>.01

        if key=='0396':
            # Half-width just below the axilla in the thorax frame.
            local=(points[mask]-body.hip)@body.torso+REST['Pelvis'][0]
            flank=local[abs(local[:,2]-1.31)<.010,0]
            if i==0:rest_width=np.array([-flank.min(),flank.max()])
            assert np.all(np.abs([-flank.min(),flank.max()]-rest_width)<.012),(key,i)

        gap=clearance(points[mask],gear)
        assert np.isfinite(gap) and gap>0,(key,i,gap)
        minimum=min(minimum,gap)
        for s in 'LR':
            wrist=body.wrists[s]
            axis=unit(body.bonehead('Antebrazo.'+s)-wrist)
            cuff=(geo['kind']==3)&(primary==NAMES.index('manga.'+s))
            h=(points[cuff]-wrist)@axis
            assert np.allclose([h.min(),h.max()],[-.00764,.08564],atol=.0001),(key,i,s)
            if key=='2188':
                assert abs(abs(body.grips[s][0])-.048)<.0001
                rot,center=gear.groups['copa']
                assert np.allclose(rot[:,0],U)
                surface=palms['LR'.index(s)]
                name='palma.'+s
                assert np.allclose(surface,gear.first[name][0][0]+gear.groups[name][1],atol=1.e-6)
                hand=(surface-center)@rot
                assert (hand[:,2]*(1 if s=='L' else -1)>0).all()
                radius=np.linalg.norm(hand[:,1:],axis=1)
                under=hand[radius<RIM,0]
                assert radius.min()>.0144 and under.max()<=UNDER,(key,i,s)
                assert np.count_nonzero(under>UNDER-.001)>800,(key,i,s,'palm support')
                assert np.max(hand[:,0])>UNDER+.020,(key,i,s,'fingertips')
                assert abs(body.bonehead('Antebrazo.'+s)[0]-body.bonehead('Brazo.'+s)[0])<.03
            elif key!='0423' or s=='L':
                if key in ('0351','2133','2137'):
                    shaft=body.rot['Mano.'+s]@AXES[s]
                    palm=np.cross(shaft,unit(body.grips[s]-wrist))
                    sign=1 if s=='L' else -1
                    if key=='2137':
                        assert palm[0]*sign<0 and -axis[2]>.96,(key,i,s)
                        if i==0:assert palm[1]>.95
                        if i==steps//2:assert palm[1]<-.95
                    else:
                        assert palm[0]*sign<-.96,(key,i,s)
                if key=='0423':
                    shaft=body.rot['Mano.'+s]@AXES[s]
                    assert np.cross(shaft,unit(body.grips[s]-wrist))[0]<-.9,(key,i,s)
                name='carga' if key=='0423' else 'carga.'+s
                assert np.linalg.norm(body.point('Mano.'+s,GRIPS[s])-gear.groups[name][1])<.0001
    print(key, 'OK',round(minimum*1000,1),'mm')

if __name__=='__main__':
    for key in ('0310','0351','0396','0406','0423','2133','2137','2188'):
        check(key)
