"""Pack the shared mesh, clip transforms, accessory geometry and sampled visibility."""
from rig import *
import shoulder_surface,lunge,standing,shoulder_fit,axilla,press_paths
from anatomy import arm_skin,vertex_normals,shoulder_weights
from front_raise import shoulder_patch,fair_shoulders,elbow_patch,fit_cuffs,overhead_contour,cup_contact
from upper_arm import raised_arm,press_contour
from review_motion import REVIEWED,press_progress
from functools import lru_cache
from motion import make,family,alternating,measured
from pack_auth import shadows,adjacency,pack,BASE
import json,gzip,struct,sys
D=Path('visor-pesos-libres/dist/assets')
raw=ROOT/'raw/neutral'
geo=np.load(raw/'mesh.npz');neutral=np.load(raw/'0.npz');skin=np.load(raw/'weights.npz')
BAKED={'0120':3.8,'0521':7.,'1760':3.8,'1457':3.8,'0426':3.8,'2133':2.8,'2137':3.8,'0351':3.,'0041':3.0,'0834':3.8,'0310':3.8,'0396':3.,'0406':3.8,'0423':7.,'2188':3.}
BAKED.update({k:3.8 for k in press_paths.CLIPS})
BAKED['0292']=3.5
@lru_cache(maxsize=3)
def anatomical_base(raised_profile=False,full_forearm=False,support_ribs=False):
 p,b,w=arm_skin(neutral['p'],skin['bones'],skin['w'],raised_profile=raised_profile,full_forearm=full_forearm)
 b,w=shoulder_weights(p,b,w,geo['kind'],geo['tri'])
 if support_ribs:b,w=axilla.bind(p,b,w,geo['kind'])
 n=vertex_normals(p,geo['tri'],neutral['n'])
 return {'p':p,'n':n},{'bones':b,'w':w}
@lru_cache(maxsize=1)
def standing_mesh():
    # Keep both cuffs rigid on the forearm, independent of the grip rotation.
    base,sk=anatomical_base(True)
    p=base['p'].copy()
    rig=Pose(REST['Pelvis'][0],0)
    bones,w=lunge.weights(p,sk['bones'],sk['w'])
    for side in 'LR':
        fore='Antebrazo.'+side
        rig.put(fore,REST[fore][0],I)
        rig.wrists[side]=REST[fore][1]
        cuff=sk['bones'][:,0]==NAMES.index('manga.'+side)
        bones[cuff]=[NAMES.index(fore),0,0,0];w[cuff]=[1,0,0,0]
    fit_cuffs(p,base['p'],geo['kind'],rig)
    return {'p':p,'n':vertex_normals(p,geo['tri'],base['n'])},{'bones':bones,'w':w}

@lru_cache(maxsize=1)
def split_mesh():
    from anatomy import smooth
    base,sk=standing_mesh()
    bones=sk['bones'].copy()
    weights=sk['w'].copy()
    z=base['p'][:,2]
    for side in 'LR':
        shin,thigh=[NAMES.index(n+side) for n in ('Pierna.','Muslo.')]
        m=np.isin(bones[:,0],[shin,thigh])&(z>.37)&(z<.74)
        f=smooth(.417,.587,z[m])
        bones[m]=[shin,thigh,0,0]
        weights[m]=0
        weights[m,0]=1-f
        weights[m,1]=f
    return base,{'bones':bones,'w':weights}

@lru_cache(maxsize=1)
def seated_mesh():
    from seated_knee import seated_patch
    base,skin=standing_mesh()
    body,_=make('0320','dumbbell',0)
    p,n=deform(base['p'],base['n'],skin['bones'],skin['w'],pack_transforms(body.transforms()))
    return seated_patch(base,skin,geo,p,n)

@lru_cache(maxsize=1)
def split_rack():
    # Keep exactly the split squat leg binding and the loaded lunge torso.
    rack,upper=lunge_mesh()
    # The loaded upper body never rotates relative to the chest.
    # Retain the grip, wristbands, rack height and both leg bindings.
    from shoulder_surface import sculpt
    rest=anatomical_base(True)[0]['p']
    p=rack['p'].copy()
    sculpt(rest,p,lunge.rack(),geo,'0099')
    rack={'p':p,'n':vertex_normals(p,geo['tri'],rack['n'])}
    legs,lower=split_mesh()
    mask=np.isin(lower['bones'][:,0],[i for i,n in enumerate(NAMES) if n.startswith(('Muslo.','Pierna.','Pie.','DedosPie.'))])
    merge=lambda a,b:{k:np.where(mask[:,None],b[k],v) for k,v in a.items()}
    return merge(rack,legs),merge(upper,lower)

def body_mesh(key):
 if key in press_paths.CLIPS:
  base,sk=anatomical_base(True,support_ribs=True)
  bi,w=lunge.weights(base['p'],sk['bones'],sk['w'])
  z=base['p'][:,2]
  from anatomy import smooth
  for s in 'LR':
   thigh,shin=[NAMES.index(n+s) for n in ('Muslo.','Pierna.')]
   m=np.isin(bi[:,0],[thigh,shin])&(z>.36)&(z<.74)
   f=smooth(.417,.587,z[m])
   bi[m]=[shin,thigh,0,0]
   w[m]=0;w[m,0]=1-f;w[m,1]=f
  return base,{'bones':bi,'w':w}
 if key=='0099':return split_rack()
 if key=='0320':return seated_mesh()
 if key in ('0410','0851'):return split_mesh()
 if key in ('0396','2137'):return anatomical_base(True,support_ribs=True)
 if key=='0054' or key in standing.RACK:return lunge_mesh()
 if key in standing.PRESS or key=='1760':return anatomical_base(True)
 if key in standing.REVISED or key in ('0447','0454','0521'):return standing_mesh()
 if key=='2133':return anatomical_base(True)
 if key=='2188':return anatomical_base(True,True)
 return anatomical_base(key in BAKED) if key in REVIEWED else (neutral,skin)

def zipped(name,data):
 data=gzip.compress(data,compresslevel=5,mtime=0);(D/name).write_bytes(data);return len(data)
def geometry(tri,mat,p,n,bones,weights):
 # Unaligned byte fields are decoded independently in the browser.
 return b''.join([struct.pack('<II',len(p),tri.size),tri.astype('<u4').tobytes(),mat.astype('u1').tobytes(),np.rint(p*10000).astype('<i2').tobytes(),np.rint(n*127).astype('i1').tobytes(),bones.astype('u1').tobytes(),np.rint(weights*255).astype('u1').tobytes()])
def multiply(a,b):
 v=np.cross(a[...,:3],b[...,:3])+a[...,:3]*b[...,3:]+b[...,:3]*a[...,3:];return np.concatenate((v,a[...,3:]*b[...,3:]-(a[...,:3]*b[...,:3]).sum(-1,keepdims=True)),axis=-1)
def pack_transforms(trans):
 rot=np.array([r for r,p in trans]);q=Rotation.from_matrix(rot).as_quat();t=np.array([p for r,p in trans]);dual=multiply(np.column_stack((t,np.zeros(len(t)))),q)*.5
 return np.column_stack((q,dual)).astype('f')
def deform(p,n,b,w,pal,shoulder_refs=None):
 pq=pal[b]
 reference=pq[:,:1,:4]
 if shoulder_refs is not None:
  # Near 180 degrees the chest and arm can disagree on the shortest
  # quaternion arc. Give every vertex of a shoulder the same midpoint.
  reference=reference.copy()
  for mask,anchor in shoulder_refs:
   reference[mask,0]=pal[anchor,:4]
 weights=w*np.where((pq[:,:,:4]*reference).sum(-1)<0,-1,1)
 blended=(weights[:,:,None]*pq).sum(1);blended/=np.maximum(1e-8,np.linalg.norm(blended[:,:4],axis=1,keepdims=True))
 q,d=blended[:,:4],blended[:,4:];t=2*(q[:,3:]*d[:,:3]-d[:,3:]*q[:,:3]+np.cross(q[:,:3],d[:,:3]))
 def rotate(x):return x+2*np.cross(q[:,:3],np.cross(q[:,:3],x)+q[:,3:]*x)
 return (rotate(p)+t).astype('f'),rotate(n).astype('f')

@lru_cache(maxsize=1)
def lunge_mesh():
    # Keep the hands and the bar in a single rigid chest frame, even when
    # the spine inclines. Only the legs, pelvis and neck articulate separately.
    base,sk=anatomical_base(True)
    rack=lunge.rack()
    p,n=deform(base['p'],base['n'],sk['bones'],sk['w'],pack_transforms(rack.transforms()))
    fair_shoulders(p,shoulder_patch(base['p'],geo),.30,rack)
    selected,falloff,links=elbow_patch(base['p'],geo)
    for _ in range(24):
        p[selected]+=.5*falloff*(links@p-p[selected])
    fit_cuffs(p,base['p'],geo['kind'],rack)
    bones,w=lunge.weights(base['p'],sk['bones'],sk['w'])
    upper=[i for i,name in enumerate(NAMES) if name.startswith(('Brazo.','Antebrazo.','Pronación.',
           'Clavicula.','Escápula.','Deltoides.','Mano.','puño.','manga.'))]
    bones[np.isin(bones,upper)]=NAMES.index('Pecho')
    return {'p':p,'n':vertex_normals(p,geo['tri'],n)},{'bones':bones,'w':w}

def capture_surface(key,equipment,folder,neutral,skin):
    """Bake the corrected 3D surface and normals into the viewer's mesh sequence."""
    steps=48 if key in ('2137','0521') else 32
    fitted=key in ('0120','0521','0426')
    folder.mkdir(exist_ok=True,parents=True)
    overhead=key in ('0423','2188')
    press=key in press_paths.CLIPS
    full_cycle=key in ('2133','0521')
    shoulder_refs=None
    if key=='2188' or press:
        shoulder_refs=[]
        for side in 'LR':
            arm,cap=[NAMES.index(n+side) for n in ('Brazo.','Deltoides.')]
            mask=(np.isin(skin['bones'],[arm,cap])&(skin['w']>0)).any(axis=1)&(geo['kind']==0)
            # Elbow vertices also use Brazo, but share no torso bones.
            # Let them use the local forearm reference throughout flexion.
            trunk=[NAMES.index(n) for n in ('Pecho','Clavicula.'+side,'Escápula.'+side)]
            mask&=(np.isin(skin['bones'],trunk)&(skin['w']>0)).any(axis=1)
            shoulder_refs.append((mask,cap))
    patch=shoulder_patch(neutral['p'],geo,overhead or press or fitted or key=='0396')
    if overhead or press or fitted or key=='0351':elbows=elbow_patch(neutral['p'],geo)
    if key=='1760':
        hands=[skin['bones'][:,0]==NAMES.index('puño.'+side) for side in 'LR']
    if key=='0423':
        # The viewer reflects one whole rep for the opposite side.
        for selected,weight,_ in (patch,elbows):
            weight[neutral['p'][selected,0]<0]=0
    for index in range(steps if full_cycle else steps//2+1):
        phase=index/steps
        body,gear=make(key,equipment,phase*.5 if key=='0423' else phase)
        positions,normals=deform(neutral['p'],neutral['n'],skin['bones'],skin['w'],
                                 pack_transforms(body.transforms()),shoulder_refs)
        progress=press_progress(phase) if key=='2137' else .5-.5*np.cos(phase*2*np.pi)
        if key in press_paths.CLIPS:
            from press_paths import surface
            surface(key,positions,body,neutral['p'],patch,elbows,progress)
            if key in press_paths.CHEST | press_paths.MILITARY | {'2137'}:
                from shoulder_surface import sculpt
                sculpt(neutral['p'],positions,body,geo,key)
        elif fitted:
            shoulder_fit.adjust(positions,neutral['p'],body,patch,elbows,key,phase)
        else:
            fair_shoulders(positions,patch,1. if overhead or press or key=='0351' else progress,body)
        if overhead:
            overhead_contour(positions,body,patch)
        if not fitted and (overhead or key=='0351'):
            selected,falloff,links=elbows
            for _ in range(25):
                positions[selected]+=(.54-.29*progress)*falloff*(links@positions-positions[selected])
        if overhead:
            for side in ('LR' if key=='2188' else 'L'):
                raised_arm(positions,body,patch,progress,side,full=key=='2188')
        if key=='0396':axilla.fold(positions,body,patch)
        # The standing mesh already carries both cuffs in forearm space.
        if key not in ('0041','0834','0120','0521'):
            fit_cuffs(positions,neutral['p'],geo['kind'],body)
        if key=='1760':
            for hand,sign in zip(hands,(1,-1)):
                cup_contact(positions,hand,gear,sign)
        normals=vertex_normals(positions,geo['tri'],normals)
        points=[positions];directions=[normals]
        count=len(positions)
        triangles=[geo['tri']];kinds=[geo['kind']]
        for name,(rotation,origin) in gear.groups.items():
            for p,n,tri,kind in gear.first[name]:
                points.append(p@rotation.T+origin)
                directions.append(n@rotation.T)
                triangles.append(tri+count)
                kinds.append(np.full(len(p),kind,dtype='u1'))
                count+=len(p)
        vertices=np.vstack(points).astype('f')
        normals=np.vstack(directions).astype('f')
        if index==0:
            all_tri=np.vstack(triangles)
            all_kind=np.concatenate(kinds)
            if key in ('0292','2188'):
                # Replace closed fists under the cuffs with open support palms.
                keep=np.ones(len(vertices),bool)
                sides='LR' if key=='2188' else 'R'
                keep[:len(positions)]=~np.isin(skin['bones'][:,0],[NAMES.index('puño.'+s) for s in sides])
                remap=np.cumsum(keep)-1
                all_tri=remap[all_tri[keep[all_tri].all(axis=1)]]
                all_kind=all_kind[keep]
            np.savez(folder/'mesh.npz',tri=all_tri.astype('<u4'),kind=all_kind)
        if key in ('0292','2188'):
            vertices=vertices[keep]
            normals=normals[keep]
        for frame in ({index,steps-index} if not full_cycle or index==0 else {index}):
            np.savez(folder/f'{frame}.npz',p=vertices,n=normals)
    (folder/'info.json').write_text(json.dumps(dict(frames=list(range(steps+1)),duration=BAKED[key],reverseReturn=overhead or key in press_paths.CLIPS)))

def export(key,record):
 neutral,skin=body_mesh(key)
 two=key in alternating
 steps=32 if key in standing.SWITCH else 24 if key in REVIEWED or key in standing.REVISED else 16
 if key=='0320':
  zipped('titan-0320.bin',geometry(geo['tri'],geo['kind'],neutral['p'],neutral['n'],skin['bones'],skin['w']))
 if key in ('0410','0099'):
  import hip_fold
  steps=108;flexion=[]
  zipped('titan-'+key+'.bin',geometry(geo['tri'],geo['kind'],neutral['p'],neutral['n'],skin['bones'],skin['w']))
 if key=='0054':
  steps=lunge.STEPS
  zipped('titan-zancada.bin',geometry(geo['tri'],geo['kind'],neutral['p'],neutral['n'],skin['bones'],skin['w']))
 if key in BAKED:
  capture_surface(key,record['equipment'],BASE/key,neutral,skin)
  pack(key)
  return
 if key=='0323':
  from lateral_raise import LateralRaise
  shoulder=LateralRaise(neutral['p'],geo)
 palettes=[];shade_frames=[];bounds=[]
 for side in range(2 if two else 1):
  for frame in range(steps+1):
   t=(side+min(frame/steps,1-1.e-7))/(2 if two else 1)
   body,gear=make(key,record['equipment'],t)
   if not palettes:
    props=list(gear.first);pp=[];nn=[];tt=[];mm=[];bb=[];ww=[];count=0
    for j,keyname in enumerate(props):
     for p,n,tri,kind in gear.first[keyname]:
      pp.append(p);nn.append(n);tt.append(tri+count);mm.extend([kind]*len(p));count+=len(p);b=np.zeros((len(p),4),'u1');b[:,0]=len(NAMES)+j;w=np.zeros_like(b,dtype='f');w[:,0]=1;bb.append(b);ww.append(w)
    p,n,tri,mat,b,w=np.vstack(pp),np.vstack(nn),np.vstack(tt),np.array(mm),np.vstack(bb),np.vstack(ww)
    payload=geometry(tri,mat,p,n,b,w);p=np.vstack((neutral['p'],p));n=np.vstack((neutral['n'],n));b=np.vstack((skin['bones'],b));w=np.vstack((skin['w'],w));tri=np.vstack((geo['tri'],tri+len(neutral['p'])));adj=adjacency(tri,len(p))
   assert set(props)==set(gear.groups),(key,props,gear.groups.keys())
   palette=pack_transforms(body.transforms()+[gear.groups[g] for g in props]);palettes.append(palette)
   if key in ('0410','0099'):flexion.append(float(body.flexion))
   if frame%4==0:
    ps,ns=deform(p,n,b,w,palette)
    if key in ('0454','0574'):
     cut=len(neutral['p'])
     ps[:cut],ns[:cut]=shoulder_surface.corrected(key,neutral['p'],ps[:cut],ns[:cut],body,geo)
    if key=='0323':
     cut=len(neutral['p'])
     ps[:cut],ns[:cut]=shoulder.adjust(ps[:cut],ns[:cut],body,'LR'[side])
    if key in ('0410','0099'):
     cut=len(neutral['p'])
     ps[:cut],ns[:cut]=hip_fold.adjust(body,ps[:cut],ns[:cut])
    bounds.append([ps.min(0).tolist(),ps.max(0).tolist()]);sh=np.clip(adj@(adj@shadows(ps,ns,tri)),0,1)
    if key=='0320':
     from seated_knee import soften_occlusion
     soften_occlusion(sh,standing_mesh()[0]['p'])
    shade_frames.append(np.rint(sh*31).astype('u1').T)
 pal=np.ascontiguousarray(palettes,dtype='<f4');payload+=pal.tobytes()
 last=np.zeros_like(shade_frames[0])
 for sh in shade_frames:payload+=(sh-last).tobytes();last=sh
 name='ej-'+key+'.bin';size=zipped(name,payload)
 meta=dict(rig=True,clipCount=(2 if two else 1),steps=steps,bones=pal.shape[1],duration=7 if two else 3.0 if key in ('0320','0041') else 2.8 if key=='2133' else 3.8,bytes=size,bounds=[np.min(np.array(bounds)[:,0,:],axis=0).tolist(),np.max(np.array(bounds)[:,1,:],axis=0).tolist()],skin=lighting['skin'],lights=lighting['lights'])
 if key=='0054':meta.update(base='titan-zancada.bin',duration=lunge.DURATION,floorPhases=lunge.FLOOR_PHASES)
 if key in ('0410','0099'):
  crease='pliegue-0410.bin' if key=='0099' and (D/'pliegue-0410.bin').exists() else hip_fold.export()
  meta.update(duration=standing.SPLIT_DURATION,floorPhases=standing.SPLIT_SHADOWS,corrective=crease,flexion=flexion)
 if key in ('0454','0574'):
  meta.update(shoulder_surface.export(key,steps,neutral,skin,make,deform,pack_transforms,zipped,geo))
 if key=='0323':meta.update(shoulder.export(steps,neutral,skin,make,deform,pack_transforms,zipped))
 if key in REVIEWED:meta['base']='titan-brazos.bin'
 if key in standing.GRIPS_UP:meta['duration']={'0285':6.,'0313':4.}.get(key,3.)
 if key in standing.RACK:meta['base']='titan-zancada.bin'
 elif key in standing.REVISED or key in ('0447','0454','0521'):meta['base']='titan-agarres.bin'
 if key=='0320':meta['base']='titan-0320.bin'
 if key=='0851':meta['base']='titan-0410.bin'
 if key in ('0410','0099'):meta['base']='titan-'+key+'.bin'
 (D/(key+'.json')).write_text(json.dumps(meta,separators=(',',':')));print('READY',key,size,flush=True)
lighting=json.loads((D/'0285.json').read_text())
if __name__=='__main__':
 catalog=json.loads((ROOT/'catalog.json').read_text())
 if sys.argv[1]=='agarres':
  neutral,skin=standing_mesh();zipped('titan-agarres.bin',geometry(geo['tri'],geo['kind'],neutral['p'],neutral['n'],skin['bones'],skin['w']))
 elif sys.argv[1]=='brazos':
  neutral,skin=anatomical_base();zipped('titan-brazos.bin',geometry(geo['tri'],geo['kind'],neutral['p'],neutral['n'],skin['bones'],skin['w']))
 elif sys.argv[1]=='base':
  zipped('titan-base.bin',geometry(geo['tri'],geo['kind'],neutral['p'],neutral['n'],skin['bones'],skin['w']))
 else:export(sys.argv[1],catalog[sys.argv[1]])
