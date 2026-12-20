"""Visibilidad de cuatro luces y oclusión ambiental del visor de pesos libres."""
import base64
import gzip
import json
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.stats import qmc

from titan import titan_geometry

ROOT = Path(__file__).resolve().parents[1]
VISOR = ROOT / "visor"
STEP = 4
WIDTH = 1024
LIGHTS = json.loads((ROOT / "assets/luces.json").read_text())["lights"]


def read_asset(path):
    return gzip.decompress(base64.b64decode(path.read_text().split('"')[3]))


def posed(vertices, palette, wrist):
    joints = vertices[:, 9:13].astype(int)
    q, d = palette[:, joints]
    weights = vertices[:, 13:] * np.where((q*q[:, :1]).sum(2) < 0, -1., 1.)
    q = (q * weights[:, :, None]).sum(1)
    d = (d * weights[:, :, None]).sum(1)
    length = np.linalg.norm(q, axis=1, keepdims=True)
    q, d = q / length, d / length
    v, w = q[:, :3], q[:, 3:]

    def rotate(a):
        return a + 2*np.cross(v, np.cross(v, a)+w*a)

    p = rotate(vertices[:, :3])+2*(w*d[:, :3]-d[:, 3:]*v+np.cross(v,d[:, :3]))
    n = rotate(vertices[:, 3:6])
    if wrist:
        from scipy.spatial.transform import Rotation
        for sign, bone in [(1, 16), (-1, 42)]:
            grip = np.array([sign*.302, .015, -.256])
            mask = (vertices[:, 8] == 13) & (vertices[:, 0]*sign > 0)
            r = Rotation.from_quat(palette[0, bone])
            local = r.inv().apply(p[mask]-grip)
            radial = local[:, :2]-[sign*.011,.016]
            radial /= np.linalg.norm(radial, axis=1, keepdims=True)
            local[:, :2] = [sign*.018,.015]+radial*(.052+.035*(local[:, 2:]-.05))
            local[:, 2] = local[:, 2].clip(.045,.155)
            p[mask] = grip+r.apply(local)
            n[mask] = r.apply(np.column_stack([radial,np.zeros(len(local))]))
    p[:, 2] += .952
    n /= np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
    return p.astype('f'), n.astype('f')


def visibility(p, n, faces, adjacency):
    from embreex import rtcore_scene
    from embreex.mesh_construction import TriangleMesh
    scene = rtcore_scene.EmbreeScene()
    geometry = TriangleMesh(scene, p, faces)
    origin = p + .0012*n

    def sample(directions):
        visible = np.zeros(len(p), 'f')
        total = visible.copy()
        for direction in directions:
            d = np.broadcast_to(direction, p.shape).copy()
            cosine = np.maximum(0 if direction.ndim==1 else .015, (n*d).sum(1))
            visible += cosine * (scene.run(origin, d) < 0)
            total += cosine
        return visible / np.maximum(total, 1.e-8)

    def rays(light):
        basis = np.array(light["matrix"])[:, :2]
        for uv in qmc.Sobol(2, scramble=False).random_base2(3)+.0625:
            d = (light["p"]+basis@((uv-.5)*light["size"])-p).astype('f')
            yield d / np.linalg.norm(d, axis=1, keepdims=True)

    def ambient():
        for i in range(32):
            z = 1-(2*i+1)/32
            r = np.sqrt(1-z*z)
            yield np.array([r*np.cos(i*2.39996),r*np.sin(i*2.39996),z], 'f')

    values = np.column_stack([sample(rays(l)) for l in LIGHTS]+[sample(ambient())])
    smooth = adjacency @ (adjacency @ values)
    # Cinco canales de seis bits en un texel RGBA8.
    six = np.rint(smooth.clip(0,1)*63).astype('<u4')
    return np.bitwise_or.reduce(six << np.arange(0,30,6,dtype='<u4'), axis=1)


def bake(code, palettes, machine, folder, athlete=False, *, body_patch=None, symmetric=False):
    if code == "9286" or athlete:  # La escena ya incluye la atleta y el equipo.
        v, f, grips = b"", b"", 0
    else:
        v, f, torso, grips = titan_geometry(VISOR)
        if code == "0662":
            # Las flexiones usan las palmas abiertas, situadas después de los puños.
            f = f[:4*torso] + f[4*grips:]
            grips = len(f)//4
    body = np.frombuffer(v, '<f4').reshape(-1,17)
    if body_patch is not None:
        body = body.copy()
        body[body_patch[:, 0].astype(int), :3] = body_patch[:, 1:]
    vertices = np.vstack([body,machine[0]])
    faces = np.r_[np.frombuffer(f,'<u4')[:grips], machine[1].ravel()+len(body)].astype('i').reshape(-1,3)
    count = len(vertices)
    edges = (faces.ravel(),np.roll(faces,1,axis=1).ravel())
    adj = sparse.csr_matrix((np.ones(faces.size,'f'),edges),shape=(count,count))
    adj = adj+adj.T+3*sparse.eye(count,dtype='f')
    adj = sparse.diags(1/np.asarray(adj.sum(1)).ravel()) @ adj
    step = len(palettes)//8 if athlete else STEP
    assert len(palettes)%step == 0
    data = np.zeros((len(palettes)//step, (count+WIDTH-1)//WIDTH, WIDTH),'<u4')
    for i, pal in enumerate(palettes[::step]):
        if (athlete or symmetric) and i > len(data)//2:
            data[i] = data[len(data)-i]
            continue
        p,n = posed(vertices,pal,code=="0585")
        data[i].ravel()[:count] = visibility(p,n,faces,adj)
        print(code,i+1,len(data),flush=True)
    name = "sombras-"+code
    raw = np.array([len(body),len(data),data.shape[1],WIDTH],'<u4').tobytes()+data.tobytes()
    if code == "0662":
        from suelo_atleta import footprint
        used, indices = np.unique(faces, return_inverse=True)
        raw += footprint((body[used], indices), palettes).tobytes()
    encoded = base64.b64encode(gzip.compress(raw,compresslevel=5,mtime=0)).decode()
    (folder/(name+".js")).write_text(f'recibir("{name}","{encoded}");')


if __name__ == "__main__":
    import sys
    for code in sys.argv[1:] or ("0585","0576","0739"):
        if code == "0662":
            bake(code, np.frombuffer(read_asset(VISOR/"0662.js"),"<f4").reshape(-1,2,64,4),
                 (np.empty((0,17), "f"), np.empty(0, "i")), VISOR)
            continue
        buf = read_asset(VISOR / ("maquina-"+code+".js"))
        n,m = map(int,np.frombuffer(buf,'<u4',2))
        mesh = np.frombuffer(buf,'<f4',n*17,8).reshape(n,17), np.frombuffer(buf,'<u4',m,8+n*68)
        bake(code,np.frombuffer(read_asset(VISOR/(code+".js")),'<f4').reshape(-1,2,64,4),mesh,VISOR)
