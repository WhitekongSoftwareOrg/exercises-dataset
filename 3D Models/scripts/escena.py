"""Malla compartida y sombreado para OpenGL y el visor WebGL."""

from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

HERE = Path(__file__).resolve().parent
PROPS = ["barra", "pesa.L", "pesa.R", "banco", "base banco"]
VERT = """
in vec3 pos; in vec3 nor; in vec2 texcoord; in float kind; in vec4 joints; in vec4 weights;
uniform vec4 rotations[64]; uniform vec4 duals[64]; uniform vec3 rightV,upV,eye,center;uniform vec2 extent;
uniform float repairElbowPaint;
out float elbowPaint;out float clothingRegion;out vec3 normal;out vec2 uv;flat out int mat;out vec3 world;
vec4 product(vec4 a,vec4 b){return vec4(a.w*b.xyz+b.w*a.xyz+cross(a.xyz,b.xyz),a.w*b.w-dot(a.xyz,b.xyz));}
vec3 rotateV(vec4 q,vec3 v){return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);}
void main(){
 vec4 q=vec4(0.),d=vec4(0.),ref=rotations[int(joints.x)];
 for(int i=0;i<4;i++){int j=int(joints[i]);float w=weights[i]*(dot(ref,rotations[j])<0.?-1.:1.);q+=w*rotations[j];d+=w*duals[j];}
 float scale=max(.0001,length(q));q/=scale;d/=scale;vec3 shift=2.*product(d,vec4(-q.xyz,q.w)).xyz;
 clothingRegion=max(smoothstep(.687,.716,pos.z),smoothstep(.30,.34,abs(pos.x))*(1.-smoothstep(.105,.155,abs(pos.z-.04))));world=rotateV(q,pos)+shift; normal=rotateV(q,nor);uv=texcoord;mat=int(kind+.1);
 // Evitar que las sombras pintadas en el atlas parezcan surcos en el codo flexionado.
 elbowPaint=repairElbowPaint*(1.-smoothstep(.104,.175,length(vec3(abs(pos.x)-.314,pos.y-.048,pos.z-.263))))*smoothstep(.113,.155,pos.z);
 vec3 p=world-center;gl_Position=vec4(dot(p,rightV)/extent.x,dot(p,upV)/extent.y,-dot(p,eye)/4.,1.);
}"""
FRAG = """
in float elbowPaint;in float clothingRegion;in vec3 normal;in vec2 uv;flat in int mat;in vec3 world;
uniform sampler2D skin,cloth;uniform vec3 rightV,upV,eye;out vec4 frag;
void main(){
 vec3 n=normalize(normal),key=normalize(eye*.88-rightV*.72+upV*.98);
 vec3 b=mat==0?texture(skin,uv).rgb:mat==1?texture(cloth,uv).rgb:mat==2?vec3(.17,.175,.185):mat==3?vec3(.55,.56,.58):vec3(.14,.145,.15);
 if(mat==0){float textile=clothingRegion*(1.-smoothstep(.18,.40,b.r));float luminance=clamp(b.r,.68,1.);vec3 flesh=mix(vec3(.91,.56,.35)*luminance,vec3(b.r,max(b.g,.45*b.r),max(b.b,.25*b.r)),.23);b=mix(flesh,b,textile);}
 if(mat==0)b=mix(b,vec3(.88,.52,.31),elbowPaint);
 if(mat==5)b=vec3(.45,.47,.50);if(mat==6)b=vec3(.79,.53,.20);
 float k=max(dot(n,key),0.), fill=max(dot(n,normalize(eye*.35+rightV)),0.);
 float rim=pow(1.-abs(dot(n,eye)),2.4)*max(dot(n,normalize(rightV+upV)),0.);
 float spec=pow(max(dot(n,normalize(key+eye)),0.),34.);
 vec3 lit=b*(.60+.58*k+.13*fill)+vec3(.97,.86,.72)*(rim*.14+spec*(mat==0?.19:mat==3?.42:.055));
 frag=vec4(lit,1.);
}"""
BGVERT = """
out vec2 pt;
void main(){pt=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;gl_Position=vec4(pt,.9999,1.);}
"""
BGFRAG = """
in vec2 pt;uniform vec3 center,rightV,upV,eye;uniform vec2 extent;out vec4 frag;
void main(){vec3 base=mix(vec3(.075,.080,.089),vec3(.21,.211,.214),clamp(1.-length((pt-vec2(-.18,.36))*vec2(.56,.72)),0.,1.));
 vec3 ray=center+rightV*pt.x*extent.x+upV*pt.y*extent.y;
 if(eye.z>.02){vec2 floorXY=ray.xy-eye.xy*(ray.z+.952)/eye.z;float shadow=exp(-dot(floorXY*vec2(2.1,3.),floorXY*vec2(2.1,3.)));base*=1.-.55*shadow;}
 frag=vec4(base,1.);}
"""


def mesh(asset):
    def pack(p, n, uv, kind, j, w):
        return np.column_stack([p, n, uv, kind, j, w]).astype("f4")

    rows = [
        pack(
            asset["p"], asset["n"], asset["uv"], asset["cloth"], asset["j"], asset["w"]
        )
    ]
    faces = [asset["idx"].reshape(-1, 3)]
    offset = len(rows[0])

    def part(p, n, f, material):
        nonlocal offset
        cnt = len(p)
        j = np.zeros((cnt, 4))
        j[:, 0] = bone
        if name == "banco":
            j[np.asarray(p)[:, 2] < -0.25, 0] = len(asset["names"]) + PROPS.index(
                "base banco"
            )
        w = np.zeros_like(j)
        w[:, 0] = 1
        rows.append(pack(p, n, np.zeros((cnt, 2)), np.full(cnt, material), j, w))
        faces.append(np.array(f) + offset)
        offset += cnt

    def cylinder(x0, x1, r, mat):
        p = []
        n = []
        f = []
        sides = 32
        for x, rad, nx, nr in [
            (x0, 0, -1, 0),
            (x0, r * 0.90, -1, 0.12),
            (x0 + 0.004, r, -0.35, 0.94),
            (x1 - 0.004, r, 0.35, 0.94),
            (x1, r * 0.90, 1, 0.12),
            (x1, 0, 1, 0),
        ]:
            for i in range(sides):
                a = 2 * np.pi * i / sides
                c, s = np.cos(a), np.sin(a)
                p.append((x, rad * c, rad * s))
                n.append((nx, nr * c, nr * s))
        for k in range(5):
            for i in range(sides):
                a = k * sides + i
                b = k * sides + (i + 1) % sides
                f.extend([[a, b, b + sides], [a, b + sides, a + sides]])
        part(p, n, f, mat)

    def box(origin, size, mat):
        p = []
        n = []
        f = []
        o = np.array(origin)
        s = np.array(size) / 2
        for j in range(3):
            for sign in [-1, 1]:
                start = len(p)
                normal = np.eye(3)[j] * sign
                for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                    v = normal.copy()
                    v[(j + 1) % 3] = a
                    v[(j + 2) % 3] = b
                    p.append(o + v * s)
                    n.append(normal)
                f.extend([[start, start + 1, start + 2], [start, start + 2, start + 3]])
        part(p, n, f, mat)

    for k, name in enumerate(PROPS):
        bone = len(asset["names"]) + k
        if name == "base banco":
            continue
        if name == "banco":
            box((0, 0, -0.033), (0.40, 0.85, 0.066), 4)
            for y in (-0.28, 0.28):
                box((0, y, -0.20), (0.06, 0.06, 0.34), 3)
                box((0, y, -0.38), (0.40, 0.08, 0.05), 2)
        elif name == "barra":
            cylinder(-0.87, 0.87, 0.017, 3)
            for sg in [-1, 1]:
                c = sg * 0.67
                cylinder(c - 0.030, c + 0.030, 0.153, 2)
                cylinder(c - 0.05, c + 0.05, 0.035, 3)
        else:
            cylinder(-0.135, 0.135, 0.016, 3)
            for sg in [-1, 1]:
                c = sg * 0.098
                cylinder(c - 0.030, c + 0.030, 0.079, 2)
                cylinder(c - 0.039, c + 0.039, 0.027, 3)
    return np.vstack(rows), np.vstack(faces).astype("u4").ravel()


def palette(rot, shift, fixed):
    qs = [r.as_quat() for r in rot]
    ts = list(shift)
    for key in PROPS:
        p, r = fixed.get(key, ([0, 0, -20], R.identity()))
        qs.append(r.as_quat())
        ts.append(p)
    while len(qs) < 64:
        qs.append([0, 0, 0, 1])
        ts.append([0, 0, 0])
    q = np.array(qs)
    t = np.array(ts)
    d = (
        0.5
        * np.c_[
            q[:, 3, None] * t + np.cross(t, q[:, :3]), -np.sum(t * q[:, :3], axis=1)
        ]
    )
    return np.stack((q, d)).astype("f")


def bounds(asset, palettes):
    # Estimar el encuadre para el ciclo completo, incluyendo ambos lados de cada carga.
    pts = asset["p"][::8]
    j = asset["j"][::8, 0]
    clouds = []
    for q, d in palettes[::3]:
        trans = 2 * (
            q[:, 3, None] * d[:, :3]
            - d[:, 3, None] * q[:, :3]
            + np.cross(q[:, :3], d[:, :3])
        )
        rot = R.from_quat(q)
        clouds.append(rot[j].apply(pts) + trans[j])
        for i, key in enumerate(PROPS, len(asset["names"])):
            if trans[i, 2] < -8 or key == "base banco":
                continue
            w = 0.89 if key == "barra" else 0.15 if key != "banco" else 0.28
            clouds.append(rot[i].apply([[w, 0, 0.10], [-w, 0, -0.10]]) + trans[i])
    p = np.vstack(clouds)
    return p.min(0), p.max(0)
