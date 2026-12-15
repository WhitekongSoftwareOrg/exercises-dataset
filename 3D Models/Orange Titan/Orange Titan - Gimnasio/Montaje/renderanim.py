import bpy,json,os,sys,time
B=bpy.data;S=bpy.context.scene;D=os.path.dirname(os.path.abspath(__file__))+'/';meta=json.load(open(D+'meta.json'));S.render.use_sequencer=False;S.render.use_compositing=False;S.render.image_settings.file_format='PNG';S.eevee.taa_render_samples=12;S.render.image_settings.compression=10
refs=sorted(set(x['ref'] for x in meta));order=[]
for i in range(8):
 a=[x['ref'] for x in meta if x['i']==i];order.extend([a[0],a[len(a)//2],a[-1]])
order=list(dict.fromkeys(order+refs))
print('RENDERS',len(order),flush=True)
for f in order:
 path=D+'frames/%04d.png'%f
 if os.path.exists(path):continue
 S.frame_set(f);m=meta[f-1];assert S.camera.name=='Toma '+str(m['c']+1),(f,S.camera.name)
 z=B.objects['Manguito central'].matrix_world.translation.z
 assert abs(z-(1.733-.598*m['q']))<.001,(f,z,m['q'])
 S.render.filepath=path;bpy.ops.render.render(write_still=True)
