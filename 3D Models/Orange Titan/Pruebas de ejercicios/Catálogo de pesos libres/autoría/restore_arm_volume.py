"""Preserve the authored grip and bench animation while rebinding the arm surface."""
from animate import deform,pack_transforms
from anatomy import arm_skin,smooth,vertex_normals
from pack_auth import BASE
from rig import ROOT, NAMES, REST
import numpy as np
from scipy.spatial.transform import Rotation
import sys,json

def reshape_baked(folder, source, mapping):
    """Sculpt the seated scene in its own topology. Its body uses baked shape keys."""
    start=int(mapping['start']);count=len(mapping['indices']);body=slice(start,start+count)
    m=np.load(folder/'mesh.npz');materials=m['kind'][body]
    tri=m['tri'].astype('i4');tri=tri[((tri>=start)&(tri<start+count)).all(axis=1)]-start
    bind_inverse=np.linalg.inv(source['mat'])
    def joint_line(world,name):
        matrix=world[NAMES.index(name)]
        return REST[name]@matrix[:3,:3].T+matrix[:3,3]
    def segment(points,line):
        head,tail=line;direction=tail-head;axis=direction/np.linalg.norm(direction)
        along=(points-head)@axis
        radial=points-head-along[:,None]*axis
        return along/np.linalg.norm(direction),radial,np.linalg.norm(radial,axis=1)
    # Choose the arm vertices when the hands are highest and clear of the head.
    ref=np.load(folder/'8.npz')['p'][body]
    reference_world=np.load(folder/'rig-08.npy')@bind_inverse
    parts=[]
    for side in ('L','R'):
        sign=1 if side=='L' else -1
        for bone in ('Brazo','Antebrazo'):
            name=bone+'.'+side
            fraction,radial,r=segment(ref,joint_line(reference_world,name))
            upper=bone=='Brazo'
            lateral=smooth(.08,.13,sign*ref[:,0]) if upper else np.ones(count)
            membership=(1-smooth(.10,.145,r))*lateral*(materials==0)
            membership*=smooth(-.06,.08,fraction)*(1-smooth(.90,1.04,fraction))
            parts.append((name,membership,-.17 if upper else .24))
    for j in range(len(json.loads((folder/'info.json').read_text())['frames'])):
        world=np.load(folder/f'rig-{j:02d}.npy')@bind_inverse
        path=folder/f'{j}.npz';sample=np.load(path);vertices=sample['p'];normals=sample['n']
        points=vertices[body].copy()
        for name,membership,change in parts:
            fraction,radial,r=segment(points,joint_line(world,name))
            belly=smooth(.01,.30,fraction)*(1-smooth(.69,.98,fraction))
            vertices[body]+=radial*(membership*belly*change)[:,None]
        normals[body]=vertex_normals(vertices[body],tri,normals[body])
        np.savez(path,p=vertices,n=normals)

def restore(key):
    folder=BASE/key
    source=np.load(ROOT/'raw/neutral/bind.npz')
    mapping=np.load(folder/'body-map.npz')
    if key=='2188':
        return reshape_baked(folder,source,mapping)
    ix=mapping['indices']
    p,b,w=arm_skin(source['p'][ix],source['b'][ix],source['w'][ix])
    arm_names=[i for i,n in enumerate(NAMES) if n.startswith(('Brazo.','Antebrazo.','Pronación.','Deltoides.','Clavicula.'))]
    amount=smooth(.03,.70,(np.isin(b,arm_names)*w).sum(axis=1))[:,None]
    start=int(mapping['start']);body=slice(start,start+len(p))
    tri=np.load(folder/'mesh.npz')['tri'].astype('i4')
    tri=tri[((tri>=start)&(tri<start+len(p))).all(axis=1)]-start
    bind_inverse=np.linalg.inv(source['mat'])
    for j in range(len(json.loads((folder/'info.json').read_text())['frames'])):
        world=np.load(folder/f'rig-{j:02d}.npy')@bind_inverse
        transforms=[]
        for i,matrix in enumerate(world):
            u,_,v=np.linalg.svd(matrix[:3,:3]);rot=u@v
            if np.linalg.det(rot)<0:u[:,-1]*=-1;rot=u@v
            h=REST.get(NAMES[i],np.zeros((2,3)))[0]
            translation=matrix[:3,:3]@h+matrix[:3,3]-rot@h
            transforms.append((rot,translation))
        positions,_=deform(p,np.zeros_like(p),b,w,pack_transforms(transforms))
        path=folder/f'{j}.npz';sample=np.load(path);vertices=sample['p'];normals=sample['n']
        vertices[body]+=amount*(positions-vertices[body])
        normals[body]=vertex_normals(vertices[body],tri,normals[body])
        np.savez(path,p=vertices,n=normals)
if __name__=='__main__':restore(sys.argv[1])
