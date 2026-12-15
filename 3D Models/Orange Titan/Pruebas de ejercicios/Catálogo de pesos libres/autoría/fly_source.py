"""Export the undegraded surface and static supports of the flat or inclined fly from Blender."""
import bpy
import numpy as np
from pathlib import Path
src=Path(__file__).resolve().parent
scene=bpy.context.scene
key=Path(bpy.data.filepath).stem
assert key in ('0319','0308')
source='flat.npz' if key=='0308' else 'incline.npz'
scene.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
body=scene.objects['Titán naranja']
grips=[scene.objects['Agarre '+s] for s in ('izquierdo','derecho')]
rig=scene.objects['ARM_Titan']
def kind(name):
    if name=='Piel':return 0
    if 'Gorra' in name:return 2
    if 'Muñequer' in name:return 3
    if 'Pantal' in name:return 1
    if any(n in name.lower() for n in ('latón','amarill','dorado','ribete','acento')):return 8
    if any(n in name.lower() for n in ('acero','metal','crom','aluminio','plata')):return 7
    if any(n in name.lower() for n in ('caucho','disco','tapiz','acolchado')):return 6
    return 5
def arr(verts,prop,dtype=np.float32,size=3):
    a=np.empty(len(verts)*size,dtype)
    verts.foreach_get(prop,a)
    return a.reshape(-1,size)
points=[];normals=[];tri=[];material=[];group=[]
start=0
for obj in [body]+[o for o in scene.objects if o.type=='MESH' and o!=body and not o.hide_render and not o.name.startswith('Suelo')]:
    target=obj.evaluated_get(dg)
    m=target.data;m.calc_loop_triangles()
    mat=np.array([kind(v.name) for v in m.materials] or [5])
    faces=arr(m.loop_triangles,'vertices',np.int32)
    ids=mat[arr(m.loop_triangles,'material_index',np.int32,1).ravel()]
    # Keep every vertex and the original face connectivity. At material seams
    # duplicate indices only for display, after computing the smooth normals.
    if obj==body:
        original=faces.copy()
        unique,inv=np.unique((faces+ids[:,None]*len(m.vertices)).ravel(),return_inverse=True)
        mapping=unique%len(m.vertices)
        face=inv.reshape(-1,3)
        surface=unique//len(m.vertices)
        raw=arr(m.vertices,'co')
        assert len(raw)==73842
        p=raw[mapping];n=arr(m.vertices,'normal')[mapping]
        g=0
    else:
        matrix=np.array(target.matrix_world)
        g=3
        if obj.parent:
            g=1 if matrix[0,3]>0 else 2
            matrix=np.linalg.inv(np.array(grips[g-1].matrix_world))@matrix
        p=arr(m.vertices,'co')@matrix[:3,:3].T+matrix[:3,3]
        n=arr(m.vertices,'normal')@np.linalg.inv(matrix[:3,:3])
        n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-9)
        face=faces;surface=np.full(len(p),ids[0])
    points.append(p);normals.append(n);tri.append(face+start)
    material.append(surface);group.append(np.full(len(p),g))
    start+=len(p)
rest=np.load(src/'raw/neutral/bind.npz')
import json
names=json.loads((src/'raw/neutral/bones.json').read_text())['names']
chest=np.array(rig.matrix_world@rig.pose.bones['Pecho'].matrix)@np.linalg.inv(rest['mat'][names.index('Pecho')])
np.savez_compressed(src/'raw'/source,p=np.vstack(points).astype('f'),n=np.vstack(normals).astype('f'),
    kind=np.concatenate(material).astype('u1'),tri=np.vstack(tri).astype('u4'),group=np.concatenate(group).astype('u1'),
    raw=raw,faces=original.astype('u4'),mapping=mapping.astype('u4'),chest=chest)
print('Incline',start,np.unique(np.concatenate(group),return_counts=True),chest)
