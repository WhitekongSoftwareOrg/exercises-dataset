"""Run inside the neutral 0285 Blender scene to store unscaled bind geometry."""
import bpy,numpy as np,sys
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
import json
names=json.loads((src/'raw/neutral/bones.json').read_text())['names']
scene=bpy.context.scene;scene.frame_set(1)
body=scene.objects['Titán naranja'];mesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
p=np.empty(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('co',p);p=p.reshape(-1,3)
ids=np.zeros((len(p),4),'u1');weights=np.zeros_like(ids,'f')
table={g.index:names.index(g.name) for g in body.vertex_groups if g.name in names}
for i,vertex in enumerate(body.data.vertices):
    groups=sorted([(g.weight,table[g.group]) for g in vertex.groups if g.group in table],reverse=True)[:4] or [(1,names.index('Pecho'))]
    for j,(w,b) in enumerate(groups):ids[i,j]=b;weights[i,j]=w
weights/=np.maximum(weights.sum(1,keepdims=True),1e-8)
rig=scene.objects['ARM_Titan']
matrix=np.stack([np.array(rig.matrix_world@rig.pose.bones[name].matrix) if name in rig.pose.bones else np.eye(4) for name in names])
np.savez_compressed(src/'raw/neutral/bind.npz',p=p,b=ids,w=weights,mat=matrix)
