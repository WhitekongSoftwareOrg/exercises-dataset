"""Soft floor shadows sampled from the mesh at each phase of the exercise."""
from animate import *
from pack_auth import BASE as SAMPLES
from PIL import Image
from scipy.ndimage import gaussian_filter,maximum_filter
def footprint(p,tri):
 # Four height bands give contact shadows sharp edges and soften raised limbs.
 grid=128;shade=np.zeros((grid,grid),'f');points=np.vstack((p,p[tri].mean(axis=1)))
 for low,high,blur,density in [(-1.,.07,.6,.70),(.07,.22,1.3,.52),(.22,.6,2.1,.38),(.6,3.,3.7,.26)]:
  pts=points[(points[:,2]>=low)&(points[:,2]<high)]
  if not len(pts):continue
  xy=(pts[:,:2]+pts[:,2,None]*np.array([.19,.25])+2.)*32
  xy=np.rint(xy).astype(int).clip(0,127);mask=np.zeros((grid,grid),'f');mask[127-xy[:,1],xy[:,0]]=1
  mask=gaussian_filter(maximum_filter(mask,size=3),blur);shade=1-(1-shade)*(1-mask*density)
 return Image.fromarray(np.rint(shade*255).astype('u1'))
def shadows_for(key,rec):
 neutral,skin=body_mesh(key)
 meta=json.loads((D/(key+'.json')).read_text());tiles=[]
 if key=='0323':
  from lateral_raise import LateralRaise
  shoulder=LateralRaise(neutral['p'],geo)
 if meta.get('sequence'):
  folder=SAMPLES/key;tri=np.load(folder/'mesh.npz')['tri']
  for ix in np.linspace(0,len(meta["frames"])-1,5,dtype=int):tiles.append(footprint(np.load(folder/f'{ix}.npz')['p'],tri))
 elif meta.get('rig'):
  for side in range(meta['clipCount']):
   for v in np.minimum(meta.get("floorPhases",[0,.25,.5,.75,1]),.9999999):
    body,gear=make(key,rec['equipment'],(side+v)/meta['clipCount'])
    p,n=deform(neutral['p'],neutral['n'],skin['bones'],skin['w'],pack_transforms(body.transforms()))
    if key in ('0454','0574'):
     p,_=shoulder_surface.corrected(key,neutral['p'],p,n,body,geo)
    if key=='0323':p,_=shoulder.adjust(p,n,body,'LR'[side])
    if key in ('0410','0099'):
     from hip_fold import adjust
     p,_=adjust(body,p,n)
    ps=[p];ts=[geo['tri']];size=len(p)
    for k,(r,o) in gear.groups.items():
     for pt,n,t,mt in gear.first[k]:ps.append(pt@r.T+o);ts.append(t+size);size+=len(pt)
    tiles.append(footprint(np.vstack(ps),np.vstack(ts)))
 else:return
 sheet=Image.new('L',(len(tiles)*128,128))
 for j,tile in enumerate(tiles):sheet.paste(tile,(128*j,0))
 sheet.save(D/('suelo-'+key+'.webp'),method=4,quality=90)
if __name__=='__main__':
 catalog=json.loads((ROOT/'catalog.json').read_text());key=sys.argv[1];shadows_for(key,catalog[key])
