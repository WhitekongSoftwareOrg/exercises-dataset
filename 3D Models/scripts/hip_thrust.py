"""Hip thrust con barra, fila 286. Generación local con EGL y FFmpeg."""
import io
import json
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as R

import generar_lote as g
from bastidores import Builder, CHROME, FRAME, GOLD, RUBBER, PLATE
from escena import palette
from iluminacion import bake
from movimiento import X, Y, Z, I, basis, swing, unit

ROOT = g.OUT
VIEW = ROOT / "visor"
CODE = "9286"
N = 96
FLOOR = -.952*Z
AXES = R.from_euler("x",90,degrees=True)


def titan():
    path = ROOT.parent/"referencias/atleta/Titan/Titan.glb"
    with path.open("rb") as f:
        f.seek(12)
        doc = json.loads(f.read(struct.unpack("<II",f.read(8))[0]))
        f.read(8)
        data = f.read()

    def view(index):
        v = doc["bufferViews"][index]
        start = v.get("byteOffset",0)
        return data[start:start+v["byteLength"]]

    def array(index):
        a = doc["accessors"][index]
        dtype = {5121:"B",5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]]
        return np.frombuffer(view(a["bufferView"]),dtype).reshape(a["count"],-1)

    skin = doc["skins"][0]
    assert len(skin["joints"]) == 38
    bind = np.linalg.inv(array(skin["inverseBindMatrices"]).reshape(-1,4,4).transpose(0,2,1))
    joints = AXES.apply(bind[:,:3,3])
    prim = doc["meshes"][0]["primitives"][0]
    def attr(name):
        return array(prim["attributes"][name])
    p = AXES.apply(attr("POSITION"))
    vertices = np.column_stack((p,AXES.apply(attr("NORMAL")),attr("TEXCOORD_0"),
                                np.full(len(p),16),attr("JOINTS_0"),attr("WEIGHTS_0"))).astype("f")
    index = doc["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    image = doc["images"][doc["textures"][index]["source"]]
    atlas = Image.open(io.BytesIO(view(image["bufferView"]))).convert("RGB")
    assert atlas.size == (2048,2048)
    return joints, vertices, array(prim["indices"]).ravel(), atlas


def equipment():
    # 38 es el banco fijo, 39 traslada la barra y su acolchado.
    b = Builder(38)
    b.box([0,.55,.348],[1.23,.29,.074],RUBBER)
    b.box([0,.55,.282],[1.15,.095,.065],FRAME)
    for s in (-1,1):
        b.box([s*.47,.55,.155],[.075,.075,.22],FRAME)
        b.box([s*.47,.55,.04],[.08,.42,.065],FRAME)
        for y in (.36,.74):
            b.box([s*.47,y,.025],[.095,.075,.05],RUBBER)
    def shaft(x,h,r,mat):
        b.cylinder([x-h,0,0],[x+h,0,0],r,mat,1,sides=64)
    shaft(0,1.05,.015,CHROME)
    shaft(0,.202,.057,RUBBER)
    for s in (-1,1):
        shaft(s*.18,.004,.058,GOLD)
        shaft(s*.86,.195,.025,CHROME)
        shaft(s*.68,.018,.042,FRAME)
        for x in (.732,.803):
            shaft(s*x,.034,.225,PLATE)
            shaft(s*x,.035,.194,RUBBER)
            shaft(s*x,.036,.172,PLATE)
            shaft(s*x,.037,.060,GOLD)
            shaft(s*x,.038,.054,FRAME)
        shaft(s*.867,.025,.04,CHROME)
    return b.finish()


def hinge(a,b,l1,l2,pole):
    axis = unit(b-a)
    dist = np.linalg.norm(b-a)
    reach = (dist**2+l1**2-l2**2)/(2*dist)
    assert abs(reach) <= l1
    return a+axis*reach+unit(pole-axis*(axis@pole))*np.sqrt(l1*l1-reach*reach)


def pose(j,t):
    # Pivote en las escápulas. Los tobillos no se trasladan durante la repetición.
    u = np.clip((t-.05)/.39,0,1) if t<.5 else np.clip((.97-t)/.45,0,1)
    lift = u*u*(3-2*u)
    trunk = R.from_euler("x",-53-37*lift,degrees=True)
    pivot = np.array([0,.445,.43+.013*lift])
    shift = pivot-trunk.apply([0,.11,1.45])
    rotations = [trunk]*38+[I,I]
    offsets = [shift]*38+[np.zeros(3),np.zeros(3)]
    def at(k):
        return rotations[k].apply(j[k])+offsets[k]
    def set_joint(k,r,p):
        rotations[k],offsets[k] = r,p-r.apply(j[k])
    def limb(k,goal,pole):
        a = at(k)
        v,w = np.diff(j[k:k+3],axis=0)
        joint = hinge(a,goal,np.linalg.norm(v),np.linalg.norm(w),pole)
        for i,p,d,rest in [(k,a,joint-a,v),(k+1,joint,goal-joint,w)]:
            if k>=28:
                r = basis(X,-d)*basis(X,-rest).inv()
            else:
                r = swing(trunk.apply(rest),d)*trunk
            set_joint(i,r,p)
    neck = R.from_euler("x",-30-14*lift,degrees=True)
    set_joint(4,neck,at(4))
    for k in (5,6,7):
        rotations[k],offsets[k] = neck,offsets[4]
    hip = at(0)
    bar = hip + np.array([0,-.076+.034*(1-lift),.179+.034*(1-lift)**4])
    offsets[39] = bar
    for s,leg,arm in [(1,28,9),(-1,33,19)]:
        ankle = np.array([s*.18,-.45,j[leg+2,2]])
        limb(leg,ankle,Z+s*.085*X)
        foot = R.from_euler("z",s*7,degrees=True)
        for k in range(leg+2,leg+5):
            set_joint(k,foot,ankle+foot.apply(j[k]-j[leg+2]))
        wrist = bar + [s*.31,.078,.043]
        limb(arm,wrist,s*X-.5*Z)
        hand = basis(s*Z,Y)
        k = arm+2
        set_joint(k,hand,wrist)
        for i,angle in enumerate([45,99,150],1):
            joint = j[k+i]
            p = rotations[k+i-1].apply(joint)+offsets[k+i-1]
            set_joint(k+i,R.from_euler("x",angle,degrees=True)*hand,p)
        for i in range(4,7):
            set_joint(k+i,hand,wrist+hand.apply(j[k+i]-j[k]))
    return palette(rotations,np.array(offsets)+FLOOR,{})


def scene():
    j,v,f,atlas = titan()
    props,idx = equipment()
    mesh = np.vstack([v,props]), np.r_[f,idx+len(v)].astype("<u4")
    track = np.stack([pose(j,i/N) for i in range(N)])
    return mesh,track,atlas


def camera(eye):
    eye = unit(np.array(eye))
    right = unit(np.cross(Z,eye))
    up = np.cross(eye,right)
    return dict(eye=eye.tolist(),rightV=right.tolist(),upV=up.tolist(),
                center=[0,.035,-.49],extent=[1.17,1.10])


def studio(folder,mesh,atlas):
    st = g.Studio(np.load(ROOT/"assets/modelo.npz"),folder)
    st.select_body(CODE,folder)
    st.body_count = 0
    st.set_machine(mesh)
    st.atlas = st.ctx.texture(atlas.size,3,atlas.tobytes())
    st.atlas.build_mipmaps()
    st.atlas.use(10)
    st.pg["atleta"].value = 10
    return st


def generate(folder):
    mesh,track,atlas = scene()
    v,f = mesh
    machine = "maquina-"+CODE
    g.bundle(folder/(machine+".js"),np.array([len(v),len(f)],"<u4").tobytes()+v.tobytes()+f.tobytes())
    g.bundle(folder/"atleta.js",atlas.tobytes())
    g.bundle(folder/(CODE+".js"),track.tobytes())
    bake(CODE,track,mesh,folder)
    st = studio(folder,mesh,atlas)
    cam = camera([1,-.60,.53])
    video = folder/(CODE+".mp4")
    gif = folder/(CODE+".gif")
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",
           "%dx%d"%g.SIZE,"-r","24","-i","-","-c:v","libx264","-pix_fmt","yuv420p",
           "-preset","veryfast","-crf","17","-movflags","+faststart",str(video)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i,pal in enumerate(track):
            im = st.render(cam,pal,i/N)
            if i==12:
                im.resize(g.POSTER_SIZE,Image.Resampling.LANCZOS).save(folder/(CODE+".jpg"),quality=94)
            proc.stdin.write(im.tobytes())
    if proc.returncode:
        raise RuntimeError("FFmpeg no pudo codificar el vídeo")
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(video),"-vf",
                    "fps=12,scale=360:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                    "-loop","0",str(gif)],check=True)
    for name in (machine,"atleta",CODE,"sombras-"+CODE,"shaders"):
        g.shutil.copyfile(folder/(name+".js"),VIEW/(name+".js"))
    g.shutil.copyfile(folder/(CODE+".jpg"),VIEW/(CODE+".jpg"))
    for path in (video,gif):
        g.shutil.copyfile(path,ROOT/(path.suffix[1:]+"s" if path==gif else "mp4")/path.name)
    catalog = VIEW/"catalogo.js"
    rows = json.loads(catalog.read_text().split("=",1)[1].strip().rstrip(";"))
    rows = [r for r in rows if r["id"]!=CODE]
    rows.append(dict(id=CODE,correctivo=None,maquina=machine,indicesCuerpo=0,
                     titulo="Hip thrust con barra",video="mp4/"+video.name,gif="gifs/"+gif.name,
                     source="visor/"+CODE+".jpg",grupo="Barra",frames=N,fps=24,cam=cam,anclas=2,palmas=0))
    catalog.write_text("const catalogo="+json.dumps(rows,ensure_ascii=False)+";")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        generate(Path(folder))
