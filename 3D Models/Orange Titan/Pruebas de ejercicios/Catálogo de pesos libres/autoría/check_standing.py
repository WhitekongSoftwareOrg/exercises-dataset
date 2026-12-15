"""Regression checks for the revised free-standing clips and baked surfaces."""
import json,gzip,struct
import numpy as np
from animate import D,BASE,BAKED,geo,skin,body_mesh,deform,standing,make,pack_transforms
from rig import NAMES,GRIPS,AXES,unit
from check_arms import clearance
from check_lunge import check as rack_contacts

def check(k):
    item=json.loads((D/(k+'.json')).read_text())
    base,sk=body_mesh(k)
    steps=len(item['frames'])-1 if k in BAKED else item['steps']
    count=item.get('clipCount',1)
    if k in BAKED:
        assert item['sequence'] and item['frames']==list(range(steps+1))
    else:
        raw=gzip.decompress((D/('ej-'+k+'.bin')).read_bytes())
        n,nt=struct.unpack_from('<II',raw)
        shape=(count,steps+1,item['bones'],8)
        pal=np.frombuffer(raw,'<f4',int(np.prod(shape)),8+nt*4+18*n).reshape(shape)
        assert np.isfinite(pal).all()
        for i in range(count):
            assert np.allclose(pal[i,-1],pal[(i+1)%count,0],atol=.00005),(k,'discontinuous cycle')
    primary=skin['bones'][:,0]
    core=np.isin(primary,[j for j,n in enumerate(NAMES) if n.startswith(('Muslo','Pech','Lumbar','Pelvis',
         'Pierna','Cabeza','Cuello','Clavicula','Escápula','Pie','DedosPie'))])|(geo['kind']==2)
    cuffs=(geo['kind']==3)&np.isin(primary,[NAMES.index('manga.'+s) for s in 'LR'])
    gap=np.inf
    for i in range(steps+1):
        phase=min(i/steps,.9999999)/count
        body,gear=make(k,'dumbbell',phase)
        if k in BAKED:
            p=np.load(BASE/k/f'{i}.npz')['p'][:len(primary)]
        else:
            assert np.allclose(pack_transforms(body.transforms()),pal[0,i,:len(NAMES)],atol=.00005),(k,i,'mismatched export')
            p=deform(base['p'][core],base['n'][core],sk['bones'][core],sk['w'][core],pal[0,i])[0]
        if k in BAKED:
            sleeves=p[cuffs]
            p=p[core]
        else:
            sleeves=deform(base['p'][cuffs],base['n'][cuffs],sk['bones'][cuffs],sk['w'][cuffs],pal[0,i])[0]
        if k=='0521':
            assert abs(body.grips['R' if phase<.5 else 'L'][2]-.202)<.0002 and abs(p[:,2].min())<.002
        if k in ('0447','0454'):
            rot,o=gear.groups['barra']
            local=(p-o)@rot
            for x0,x1,z0,z1 in [(0,.073,.012,.012),(.073,.156,.012,-.044),(.156,.316,-.044,.044),(.316,.394,.044,0)]:
                x=np.abs(local[:,0]);u=np.clip(((x-x0)*(x1-x0)+(local[:,2]-z0)*(z1-z0))/((x1-x0)**2+(z1-z0)**2),0,1)
                gap=min(gap,np.sqrt((x-x0-u*(x1-x0))**2+local[:,1]**2+(local[:,2]-z0-u*(z1-z0))**2).min()-.016)
        if k=='0846':
            assert abs(p[p[:,1]>-.23,2].min())<.003
        for s in 'LR':
            if k in standing.RACK:continue
            axis=unit(body.bonehead('Antebrazo.'+s)-body.wrists[s])
            section=sleeves[primary[cuffs]==NAMES.index('manga.'+s)]
            h=(section-body.wrists[s])@axis
            assert np.allclose([h.min(),h.max()],[-.00764,.08564],atol=.0002),(k,i,s,'cuff')
            rot=body.rot['Mano.'+s]
            assert np.linalg.norm(body.point('Mano.'+s,GRIPS[s])-body.grips[s])<.0002,(k,i,s)
            if 'carga.'+s in gear.groups:
                rotation,center=gear.groups['carga.'+s]
                assert np.linalg.norm(center-body.grips[s])<.0001
                assert abs((rot@AXES[s])@rotation[:,0])>.999
            if k in ('0064','0574') and (s=='L' or k=='0574'):
                assert np.linalg.norm(gear.groups['asa.'+s][1]-body.grips[s])<.001,(k,i,s)
        if k!='0521':gap=min(gap,clearance(p,gear))
        if 'barra' in gear.groups and k not in ('0447','0454') and k not in standing.RACK:
            rot,o=gear.groups['barra']
            gap=min(gap,np.linalg.norm(((p-o)@rot)[:,1:],axis=1).min()-.017)
        if 'barra en T' in gear.groups:
            rot,o=gear.groups['barra en T'];r=(p-o)@rot
            gap=min(gap,np.linalg.norm(r[:,1:],axis=1).min()-.016,
                    np.maximum(abs(r[:,0]-1.836)-.0325,np.linalg.norm(r[:,1:],axis=1)-.16).min())
        if 'disco' in gear.groups:
            rot,o=gear.groups['disco'];r=(p-o)@rot
            gap=min(gap,np.maximum(abs(r[:,1])-.015,np.linalg.norm(r[:,[0,2]],axis=1)-.185).min())
    print(k,'minimum sampled clearance (mm)',round(float(gap*1000),2) if np.isfinite(gap) else 'special grip',flush=True)
    assert gap>0,(k,gap)

if __name__=='__main__':
    rack_contacts()
    for key in sorted(standing.REVISED|{'0447','0521'}):check(key)
