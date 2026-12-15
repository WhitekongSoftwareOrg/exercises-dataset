"""Fair isolated slivers in the incline and Scott curls, using one mask over the whole cycle."""
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix,diags
from anatomy import vertex_normals

def repair(folder):
    mesh=np.load(folder/'mesh.npz')
    mat=mesh['kind']
    tri=mesh['tri']
    faces=tri[(mat[tri]==0).all(1)]
    a,b=faces.ravel(),np.roll(faces,1,axis=1).ravel()
    links=csr_matrix((np.ones(len(a)),(a,b)),shape=(len(mat),len(mat)))
    links=links+links.T
    links=diags(1/np.asarray(links.sum(1)).ravel().clip(1))@links
    bad=np.zeros(len(mat))
    paths=list(folder.glob('[0-9]*.npz'))
    for path in paths:
        f=np.load(path)
        # Inspect the same coordinate precision as the viewer.
        p=np.rint(f['p']*8000)/8000
        u,v,w=p[faces].transpose(1,0,2)
        n=np.cross(v-u,w-u)
        bad[faces[(n*f['n'][faces].mean(1)).sum(1)<=0]]=1
    mask=bad
    for _ in range(3):mask=np.maximum(mask,2*links@mask).clip(0,1)
    ix=np.flatnonzero(mask)
    for path in paths:
        f=np.load(path)
        p,n=f['p'],f['n']
        blend=mask[ix,None]
        for _ in range(6):p[ix]+=.48*blend*(links[ix]@p-p[ix])
        n[ix]+=blend*(vertex_normals(p,tri,n)[ix]-n[ix])
        n[ix]/=np.maximum(1e-8,np.linalg.norm(n[ix],axis=1,keepdims=True))
        np.savez(path,p=p,n=n)
    if folder.name in ('1627','0372'):
        support_folds(sorted(paths,key=lambda path:int(path.stem)),faces)

def support_folds(paths,faces):
    """Keep slivers in the forearm and axilla folds facing out after encoding."""
    # Use one patch for the entire cycle so the boundary never steps between poses.
    first=np.load(paths[0])['p']
    faces=faces[(first[faces,2]>.73).all(1)]
    patch=np.zeros(len(first),bool)
    for path in paths:
        f=np.load(path)
        a,b,c=(np.rint(f['p']*8000)/8)[faces].transpose(1,0,2)
        normal=(np.rint(f['n']*127)/127)[faces].mean(1)
        patch[faces[(np.cross(b-a,c-a)*normal).sum(1)<=0]]=True
    if not patch.any():return
    patch[faces[patch[faces].any(1)]]=True
    adjacent=faces[patch[faces].any(1)]
    region=np.flatnonzero(patch)
    ix,remap=np.unique(adjacent.ravel(),return_inverse=True)
    adjacent=remap.reshape(-1,3)
    region=np.searchsorted(ix,region)
    for path in paths:
        f=np.load(path)
        p,n=f['p'],f['n']
        points=p[ix]*1000.
        q=points.copy()
        normals=n[ix]
        # Raise projected triangle altitude just above the 0.125 mm grid.
        # Project along the signed area gradient and cap travel per vertex.
        for _ in range(36):
            a,b,c=q[adjacent].transpose(1,0,2)
            normal=normals[adjacent].mean(1)
            normal/=np.maximum(1.e-6,np.linalg.norm(normal,axis=1,keepdims=True))
            area=(np.cross(b-a,c-a)*normal).sum(1)
            grad=np.cross(np.stack((b-c,c-a,a-b),axis=1),normal[:,None])
            scale=(grad**2).sum((1,2))
            gap=np.maximum(0,.125*np.sqrt(scale)-area)
            np.add.at(q,adjacent,grad*(.68*gap/scale.clip(.0001))[:,None,None])
            delta=q-points
            q=points+delta/np.maximum(1.,np.linalg.norm(delta,axis=1,keepdims=True)/.55)
            normals[region]=vertex_normals(q,adjacent,normals)[region]
        p[ix]=q*.001
        n[ix[region]]=normals[region]
        np.savez(path,p=p,n=n)
