"""Exportación glTF de la pista del visor sobre el esqueleto original de Titan."""
import json
import struct
import numpy as np
from scipy.spatial.transform import Rotation as R
from hip_thrust import AXES, FLOOR, ROOT, N, equipment, scene


def export():
    folder = ROOT.parent/"referencias/atleta/Titan"
    with (folder/"Titan.glb").open("rb") as f:
        f.seek(12)
        doc = json.loads(f.read(struct.unpack("<II",f.read(8))[0]))
        f.read(8)
        blob = bytearray(f.read())

    def accessor(values, kind, indices=False):
        a = np.asarray(values,dtype="<u4" if indices else "<f4")
        view = dict(buffer=0,byteOffset=len(blob),byteLength=a.nbytes)
        blob.extend(a.tobytes())
        doc["bufferViews"].append(view)
        doc["accessors"].append(dict(bufferView=len(doc["bufferViews"])-1,
            componentType=5125 if indices else 5126,count=len(a),type=kind,
            min=a.reshape(len(a),-1).min(0).tolist(),max=a.reshape(len(a),-1).max(0).tolist()))
        return len(doc["accessors"])-1

    nodes = doc["nodes"]
    joints = doc["skins"][0]["joints"]
    inv = doc["accessors"][doc["skins"][0]["inverseBindMatrices"]]
    offset = doc["bufferViews"][inv["bufferView"]]["byteOffset"]
    rest = np.linalg.inv(np.frombuffer(bytes(blob),"<f4",16*len(joints),offset).reshape(-1,4,4).transpose(0,2,1))
    clip = dict(name="Hip thrust con barra",samplers=[],channels=[])
    doc["animations"] = [clip]
    time = accessor(np.arange(N+1)/24,"SCALAR")

    def animate(node,key,a):
        if key=="rotation":
            for k in range(1,len(a)):
                if a[k]@a[k-1]<0:
                    a[k]*=-1
        nodes[node][key] = a[0].tolist()
        if np.max(abs(a-a[0]))<1e-6:
            return
        out = accessor(a,"VEC4" if key=="rotation" else "VEC3")
        clip["channels"].append(dict(sampler=len(clip["samplers"]),target=dict(node=node,path=key)))
        clip["samplers"].append(dict(input=time,output=out,interpolation="LINEAR"))

    _,track,_ = scene()
    q,d = np.concatenate((track,track[:1])).transpose(1,0,2,3)
    t = 2*(q[:,:,3:]*d[:,:,:3]-d[:,:,3:]*q[:,:,:3]+np.cross(q[:,:,:3],d[:,:,:3]))-FLOOR
    world = {}
    for i,node in enumerate(joints):
        transform = np.tile(np.eye(4),(N+1,1,1))
        transform[:,:3,:3] = (AXES.inv()*R.from_quat(q[:,i])*AXES).as_matrix()
        transform[:,:3,3] = AXES.inv().apply(t[:,i])
        world[node] = transform@rest[i]
    parents = {child:k for k in joints for child in nodes[k].get("children",[])}
    for node,m in world.items():
        local = np.linalg.inv(world[parents[node]])@m if node in parents else m
        animate(node,"rotation",R.from_matrix(local[:,:3,:3]).as_quat())
        animate(node,"translation",local[:,:3,3])

    v,f = equipment()
    colors = {2:[.021,.026,.034],3:[.48,.5,.53],4:[.009]*3,5:[.065,.075,.09],6:[.9,.48,.06]}
    for mat,color in colors.items():
        doc["materials"].append(dict(name="Equipo "+str(mat),pbrMetallicRoughness=dict(
            baseColorFactor=color+[1],metallicFactor=.78 if mat in (3,6) else 0,
            roughnessFactor=.29 if mat in (3,6) else .68)))
    for slot,name in [(38,"Banco"),(39,"Barra")]:
        prims = []
        for mat in colors:
            idx = f[(v[f,9]==slot)&(v[f,8]==mat)]
            if not len(idx):
                continue
            ids,relative = np.unique(idx,return_inverse=True)
            attr = dict(POSITION=accessor(AXES.inv().apply(v[ids,:3]),"VEC3"),
                        NORMAL=accessor(AXES.inv().apply(v[ids,3:6]),"VEC3"))
            prims.append(dict(attributes=attr,indices=accessor(relative,"SCALAR",True),material=mat-1))
        doc["scenes"][0]["nodes"].append(len(nodes))
        nodes.append(dict(name=name,mesh=len(doc["meshes"])))
        doc["meshes"].append(dict(name=name,primitives=prims))
        if slot==39:
            animate(len(nodes)-1,"translation",AXES.inv().apply(t[:,slot]))

    doc["buffers"][0]["byteLength"] = len(blob)
    h = json.dumps(doc,separators=(",",":")).encode()
    h += b" "*(-len(h)%4)
    with (folder/"Hip-thrust-barra.glb").open("wb") as out:
        out.write(struct.pack("<4s4I",b"glTF",2,28+len(h)+len(blob),len(h),0x4e4f534a))
        out.write(h)
        out.write(struct.pack("<II",len(blob),0x004e4942))
        out.write(blob)


if __name__=="__main__":
    export()
