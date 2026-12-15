"""Sample the edited Blender scenes. Keep a material boundary when reducing the mesh."""
import bpy,numpy as np,sys,json,os
from pathlib import Path
out=Path(os.environ.get('WK_SAMPLE_DIR',Path(__file__).resolve().parent/'raw'))
out.mkdir(parents=True,exist_ok=True)
corrected='--arm-volume' in sys.argv
neutral='--neutral' in sys.argv
def read(collection,key,n,dtype=np.float32):
 a=np.empty(len(collection)*n,dtype);collection.foreach_get(key,a);return a.reshape(-1,n)
def material_id(name):
 if name=='Piel':return 0
 if 'Gorra' in name:return 2
 if 'Muñequer' in name:return 3
 if 'Pantal' in name:return 1
 if any(n in name.lower() for n in ('latón','amarill','dorado','ribete','acento')):return 8
 if any(n in name.lower() for n in ('acero','metal','crom','aluminio','plata')):return 7
 if any(n in name.lower() for n in ('caucho','disco','tapiz','acolchado')):return 6
 return 5
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-8)
def extract():
 s=bpy.context.scene;k=Path(bpy.data.filepath).stem
 folder=out/('neutral' if neutral else k);folder.mkdir(exist_ok=True)
 def evaluate(frame):
  s.frame_set(int(frame),subframe=float(frame%1))
  if k=='0339' and not neutral:
   from prone_curl import correct
   correct()
 sys.path.insert(0,str(Path(__file__).resolve().parent))
 evaluate(1);rig=bpy.data.objects['ARM_Titan'];names=[b.name for b in rig.pose.bones]+['puño.L','puño.R','manga.L','manga.R']
 dg=bpy.context.evaluated_depsgraph_get();meshes=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not any(w in o.name.lower() for w in ('suelo','sombra','pavimento'))]
 if neutral:meshes=[o for o in meshes if o.name.startswith(('Titán','Mano en pronación','Muñequera','Base de la palma'))]
 maps={};tris=[];materials=[];skin=[];weights=[];offset=0
 for o in meshes:
  m=o.evaluated_get(dg).data;m.calc_loop_triangles()
  if not len(m.loop_triangles):continue
  p=read(m.vertices,'co',3);M=np.array(o.matrix_world);p=p@M[:3,:3].T+M[:3,3]
  # Decimate by clustering in space, preserving seams and disconnected equipment.
  ids=read(m.loop_triangles,'vertices',3,np.int32);mi=read(m.loop_triangles,'material_index',1,np.int32).ravel()
  palette=np.array([material_id(v.name) if v else 5 for v in m.materials] or [5]);size=(.0028 if neutral else .0045 if corrected else .008) if o.name.startswith('Titán') else (.0025 if neutral else .004) if o.name.startswith('Mano') else .005
  unique,inv=np.unique((ids+len(p)*palette[mi,None]).ravel(),return_inverse=True)
  ix=unique%len(p);mat=unique//len(p);keys=np.column_stack([np.rint(p[ix]/size).astype('i4'),mat]);_,first,mapping=np.unique(keys,axis=0,return_index=True,return_inverse=True)
  # Do not weld the moving ankle or loose surface folds by proximity.
  preserve_hand=k in ('0372','1627') and o.name.startswith(('Mano','Base de la palma'))
  if not neutral and (preserve_hand or (k in ('0315','0339','0372','1627') and o.name=='Titán naranja')):
   first=mapping=np.arange(len(ix))
  tri=mapping[inv.reshape(-1,3)];tri=tri[(tri[:,0]!=tri[:,1])&(tri[:,1]!=tri[:,2])&(tri[:,0]!=tri[:,2])]
  if not len(tri):continue
  kept,invtri=np.unique(tri.ravel(),return_inverse=True);keep=first[kept];ix=ix[keep];maps[o.name]=ix;materials.append(mat[keep].astype('u1'));tris.append(invtri.reshape(-1,3)+offset);offset+=len(ix)
  if neutral:
   bones=np.zeros((len(ix),4),'u1');w=np.zeros((len(ix),4),'f')
   if o.name.startswith('Titán'):
    table={g.index:names.index(g.name) for g in o.vertex_groups if g.name in names}
    for i,vi in enumerate(ix):
     groups=sorted([(g.weight,table[g.group]) for g in o.data.vertices[int(vi)].groups if g.group in table],reverse=True)[:4] or [(1,names.index('Pecho'))]
     for j,(weight,idx) in enumerate(groups):bones[i,j]=idx;w[i,j]=weight
    w/=np.maximum(w.sum(1,keepdims=True),.00001)
   else:
    side='L' if p[ix,0].mean()>0 else 'R';bones[:,0]=names.index(('puño.' if o.name.startswith('Mano') else 'manga.')+side);w[:,0]=1
   skin.append(bones);weights.append(w)
 if corrected:
  body_name='Titán naranja';start=sum(len(arr) for name,arr in list(maps.items())[:list(maps).index(body_name)])
  np.savez(folder/'body-map.npz',indices=maps[body_name],start=start)
 tri=np.vstack(tris).astype('<u4');mat=np.concatenate(materials)
 np.savez(folder/'mesh.npz',tri=tri,kind=mat)
 frames=[1] if neutral else np.unique(np.linspace(1,s.frame_end,17).round().astype(int)).tolist()
 if k=='0339' and not neutral:
  # Evaluate at even phase intervals, including the wrap to the start.
  frames=np.linspace(1,s.frame_end+1,33).tolist()
 for j,f in enumerate(frames):
  evaluate(1 if f>s.frame_end else f);dg=bpy.context.evaluated_depsgraph_get();ps=[];ns=[]
  for name,ix in maps.items():
   o=s.objects[name].evaluated_get(dg);m=o.data;M=np.array(o.matrix_world);p=read(m.vertices,'co',3)[ix]@M[:3,:3].T+M[:3,3];n=norm(read(m.vertices,'normal',3)[ix]@np.linalg.pinv(M[:3,:3]));ps.append(p);ns.append(n)
  if corrected:
   world=np.stack([np.array(rig.matrix_world@rig.pose.bones[name].matrix) if name in rig.pose.bones else np.eye(4) for name in names])
   np.save(folder/('rig-%02d.npy'%j),world)
  np.savez(folder/(str(j)+'.npz'),p=np.vstack(ps).astype('f'),n=np.vstack(ns).astype('f'))
 if neutral:
  bones={b.name:[list(b.head),list(b.tail)] for b in rig.pose.bones}
  grips={side:list(s.objects[name].matrix_world.translation) for side,name in [('L','Agarre izquierdo'),('R','Agarre derecho')]}
  axes={side:list(s.objects[name].matrix_world.to_3x3().col[0]) for side,name in [('L','Agarre izquierdo'),('R','Agarre derecho')]}
  (folder/'bones.json').write_text(json.dumps(dict(bones=bones,names=names,grips=grips,axes=axes)))
  np.savez(folder/'weights.npz',bones=np.vstack(skin),w=np.vstack(weights))
 (folder/'info.json').write_text(json.dumps(dict(frames=frames,duration=s.frame_end/s.render.fps)))
 if k in ('0315','0372','1627') and not neutral:
  # The repair uses SciPy in the packing environment, outside Blender.
  (folder/"repair-curl").touch()
 print('EXPORTED',k,offset,len(tri),len(frames),flush=True)
extract()
