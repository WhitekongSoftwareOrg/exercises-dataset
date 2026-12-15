import bpy, numpy as np, json, gzip,struct, collections
s=bpy.context.scene
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
body=bpy.data.objects['Titán naranja']
def root(a):
 while a:
  if a.animation_data:return a
  a=a.parent
def attr(x,field,n=3,dtype='f'):
 a=np.empty(len(x)*n,dtype);x.foreach_get(field,a);return a.reshape(-1,n)
def save(file,groups):
 path='dist/body.gz' if file=='body' else '/tmp/'+file+'Hi.gz'
 with gzip.open(path,'wb',compresslevel=5) as w:
  for name,arrays in groups.items():
   h=json.dumps([name,[a.size for a in arrays]]).encode()
   w.write(struct.pack('<I',len(h)));w.write(h)
   for a in arrays:
    assert np.isfinite(a).all()
    w.write(a.tobytes())
m=body.data;m.calc_loop_triangles()
indices=attr(m.loop_triangles,'vertices',3,'i')
ids=attr(m.loop_triangles,'material_index',1,'i').flatten()
k=np.zeros(len(m.vertices),'B'); k[indices]=ids[:,None]
masks=[np.clip(attr(m.attributes[n].data,'value',1)*255,0,255).astype('B') for n in ('Aviso','Zona escapular')]
print('Mask',[(a.max(),(a>0).sum()) for a in masks])
act=bpy.data.actions['PielAction'].layers[0].strips[0].channelbags[0].fcurves
lights=np.array([[next(f for f in act if t in f.data_path).evaluate(i) for t in ['roja','escapular']] for i in range(1,1113)],'f')
print(lights.max(0))
save('body',{'skin':[indices.astype('I'),k,*masks,lights]})
cache={}
def col(mat):
 if mat in cache:return cache[mat]
 n=mat.name if mat else ''
 b=next((x for x in mat.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None) if mat and mat.node_tree else None
 rgb=b.inputs[0].default_value[:3] if b else (.06,.065,.07)
 metal=b.inputs['Metallic'].default_value if b else 0
 if n=='Piel':rgb=(.78,.40,.22)
 if n=='Muñequeras':rgb=(.017,.016,.018)
 if 'Espejo' in n:rgb=(.038,.052,.065)
 if 'Césped' in n:rgb=(.066,.12,.02)
 if 'Cromo' in n:rgb=(.43,.47,.51)
 if 'reciclado' in n:rgb=np.array(rgb)*.68
 if 'Champán' in n:rgb=(.86,.455,.115)
 cache[mat]=np.round(np.array([*np.sqrt(rgb),metal])*255).clip(0,255).astype('B')
 return cache[mat]
for gym in [False,True]:
 groups=collections.defaultdict(list)
 for c in s.collection.children:
  if ('GIMNASIO' in c.name)!=gym or 'ESTUDIO' in c.name:continue
  for a in c.all_objects:
   if a==body or a.hide_render or a.type not in ['MESH','CURVE','FONT']:continue
   cat=a.users_collection[0].name[:2]
   if gym and (cat in ('13','07') or a.type=='FONT' or max(a.dimensions)<.073):continue
   r=root(a) if not gym else None
   group=r.name if r else ('g'+cat if gym else 'fixed')
   z=a.evaluated_get(dg)
   M=np.array(z.matrix_world)
   if r:M=np.linalg.inv(np.array(r.matrix_world))@M
   if gym and cat in ['05','06']:
    M[:2,3]+=([-1.9,.45] if cat=='05' else [2.4,-1.7])
   if gym and a.type=='MESH' and cat!='14':me=a.data
   elif a.type=='MESH':me=z.data
   else:me=z.to_mesh()
   if not me or not len(me.polygons):continue
   me.calc_loop_triangles()
   I=attr(me.loop_triangles,'vertices',3,'i')
   if np.linalg.det(M[:3,:3])<0:I=I[:,::-1]
   p=attr(me.vertices,'co')@M[:3,:3].T+M[:3,3]
   N=attr(me.vertices,'normal')@np.linalg.pinv(M[:3,:3])
   N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),.00001)
   if len(me.vertices)<=24 or (not gym and len(me.vertices)<2000 and a.type=='MESH' and a.modifiers.get('Bevel')):
    loops=attr(me.loop_triangles,'loops',3,'i')
    if np.linalg.det(M[:3,:3])<0:loops=loops[:,::-1]
    N=attr(me.corner_normals,'vector')@np.linalg.pinv(M[:3,:3]);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),.00001)
    p=p[attr(me.loops,'vertex_index',1,'i').ravel()];I=loops
   color=np.tile(col(a.active_material),(len(p),1))
   if gym and cat=='01':color[:,3]=254
   groups[group].append((p,N,color,I))
   if a.type!='MESH':z.to_mesh_clear()
 out={}
 for group,parts in groups.items():
  pp,nn,cc,ii=zip(*parts);offset=np.cumsum([0]+[len(p) for p in pp])
  P=np.concatenate(pp);N=np.concatenate(nn);C=np.concatenate(cc);I=np.concatenate([f+x for x,f in zip(offset,ii)])
  assert I.max()<len(P) and I.min()>=0
  print(group,len(P),len(I),P.min(0).round(2),P.max(0).round(2))
  out[group]=[P.astype('f'),(N*127).round().astype('b'),C,I.astype('I')]
 save('gym' if gym else 'machine',out)
