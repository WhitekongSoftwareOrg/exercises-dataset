import bpy,os,json,numpy as np
from pathlib import Path
s=bpy.context.scene;k=Path(bpy.data.filepath).stem;t=Path.cwd()/k;t.mkdir(exist_ok=True)
objs=sorted([o for o in s.objects if o.type=='MESH' and not o.hide_render],key=lambda o:o.name)
lights=[dict(name=o.name,p=list(o.location),matrix=[list(x) for x in o.matrix_world.to_3x3()],size=[o.data.size,o.data.size_y if o.data.shape=='RECTANGLE' else o.data.size],color=list(o.data.color),energy=o.data.energy) for o in s.objects if o.type=='LIGHT']
materials=['Piel','Pantalón','Gorra','Muñequeras','Canto interior','Pespunte','Discos de caucho','Acero satinado','Aro de latón','Buje']
def arr(c,key,n,dtype=np.float32):
 x=np.empty(len(c)*n,dtype);c.foreach_get(key,x);return x.reshape(-1,n)
half={'0285':36,'0334':42,'0043':48}[k];steps=12;times=[(1+round(i*half/steps)+side*72) for side in range(2 if k=='0285' else 1) for i in range(0 if not side else 1,steps+1)]
maps={};tris=[];mats=[];offset=0
for j,f in enumerate(times):
 s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();pos=[];norm=[]
 for ob in objs:
  o=ob.evaluated_get(dg);m=o.data;M=np.array(o.matrix_world)
  if not j:
   ids=arr(m.loop_triangles,'vertices',3,np.int32);mi=arr(m.loop_triangles,'material_index',1,np.int32).ravel()
   palette=np.array([materials.index(a.name) for a in m.materials]);key=ids+len(m.vertices)*palette[mi,None];unique,inv=np.unique(key.ravel(),return_inverse=True)
   maps[ob.name]=unique%len(m.vertices);tris.append(inv.reshape(-1,3)+offset);offset+=len(unique);mats.extend(unique//len(m.vertices))
  ix=maps[ob.name];pos.append(arr(m.vertices,'co',3)[ix]@M[:3,:3].T+M[:3,3]);n=arr(m.vertices,'normal',3)[ix]@np.linalg.inv(M[:3,:3]);norm.append(n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8))
 if not j:
  np.savez(t/'mesh.npz',tri=np.vstack(tris).astype('i4'),mat=np.array(mats,'u1'));(t/'meta.json').write_text(json.dumps(dict(lights=lights,skin=list(bpy.data.materials['Piel'].diffuse_color),times=times,steps=steps,materials=materials)))
 np.savez(t/('%02d.npz'%j),p=np.vstack(pos).astype('f4'),n=np.vstack(norm).astype('f4'));print(k,j,f,offset,flush=True)
