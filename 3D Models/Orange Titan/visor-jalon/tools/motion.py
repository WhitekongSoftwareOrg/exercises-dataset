import bpy,numpy as np,time,json
s=bpy.context.scene
for c in bpy.context.view_layer.layer_collection.children:
 if 'GIMNASIO' in c.name:c.exclude=True
o=bpy.data.objects['Titán naranja']
def root(a):
 if a==o:return None
 while a:
  if a.animation_data:return a
  a=a.parent
roots=sorted({b.name for c in s.collection.children if 'GIMNASIO' not in c.name for a in c.all_objects if a.type in ['MESH','CURVE','FONT'] and (b:=root(a))})
print(roots,flush=True)
mat=[]; t=time.time();frames=[]
with open('/tmp/jalpos','wb') as f:
 for i in range(1,1113):
  s.frame_set(i);dg=bpy.context.evaluated_depsgraph_get(); z=o.evaluated_get(dg);ar=np.empty(len(z.data.vertices)*3,'f');z.data.vertices.foreach_get('co',ar)
  p=ar.reshape(-1,3)@np.array(z.matrix_world.to_3x3(),'f').T+np.array(z.matrix_world.translation,'f')
  if not frames or abs(old-p).max()>0.00004:
   p.tofile(f);frames.append(i);old=p
  mat.append([np.array(bpy.data.objects[n].matrix_world).tolist() for n in roots])
  if i%100==0:print(i,len(frames),time.time()-t,flush=True)
json.dump([roots,mat,frames],open('/tmp/jalmat.json','w'))
