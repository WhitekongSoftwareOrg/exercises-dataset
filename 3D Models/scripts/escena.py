"""Malla compartida y sombreado para OpenGL y el visor WebGL."""

from pathlib import Path

import json
import numpy as np
from scipy.spatial.transform import Rotation as R

HERE = Path(__file__).resolve().parent
PROPS = ["barra", "pesa.L", "pesa.R", "banco", "base banco"]
# Misma calibración lineal y luces de área que la colección de pesos libres.
def light_constants():
    config = json.loads((HERE.parent / "assets/luces.json").read_text())
    def vec(x):
        return "vec3(" + ",".join(str(float(v)) for v in x) + ")"
    values = {"lightPos": [], "lightAxis": [], "lightPower": [], "lightRadius": []}
    for l in config["lights"]:
        values["lightPos"].append(vec(l["p"]))
        values["lightAxis"].append(vec(np.array(l["matrix"])[:, 2]))
        values["lightPower"].append(vec(np.array(l["color"])*l["energy"]))
        values["lightRadius"].append(str(np.sqrt(np.prod(l["size"]))/2))
    source = "const vec3 skinColor=" + vec(config["skin"][:3]) + ";\n"
    for name, entries in values.items():
        t = "float" if name == "lightRadius" else "vec3"
        source += f"const {t} {name}[4]={t}[4](" + ",".join(entries) + ");\n"
    return source


VERT = """
in vec3 pos; in vec3 nor; in vec2 texcoord; in float kind; in vec4 joints; in vec4 weights;
uniform vec4 rotations[64]; uniform vec4 duals[64]; uniform vec3 rightV,upV,eye,center;uniform vec2 extent;
uniform float repairElbowPaint, gym;
uniform highp sampler2D shadows;
uniform int vertexBase, shadeRows, shadeFrames;
uniform float phase;
out vec4 visibleLight;
out float ambient;
void visibility(int frame,out vec4 direct,out float ao){
 int id=gl_VertexID+vertexBase;
 int width=textureSize(shadows,0).x;
 ivec2 uv=ivec2(id%width,id/width+frame*shadeRows);
 uvec4 b=uvec4(texelFetch(shadows,uv,0)*255.+.5);
 uint bits=b.r|(b.g<<8u)|(b.b<<16u)|(b.a<<24u);
 direct=vec4(uvec4(bits,bits>>6u,bits>>12u,bits>>18u)&63u)/63.;
 ao=float((bits>>24u)&63u)/63.;
}
out float elbowPaint;out float clothingRegion;out vec3 normal;out vec2 uv;flat out int mat;out vec3 world;
vec4 product(vec4 a,vec4 b){return vec4(a.w*b.xyz+b.w*a.xyz+cross(a.xyz,b.xyz),a.w*b.w-dot(a.xyz,b.xyz));}
vec3 rotateV(vec4 q,vec3 v){return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);}
void main(){
 visibleLight=vec4(1.);ambient=1.;
 if(gym>0.){
  float t=phase*float(shadeFrames);
  int i=int(floor(t))%shadeFrames;
  vec4 a,b;float u,v;
  visibility(i,a,u);visibility((i+1)%shadeFrames,b,v);
  visibleLight=mix(a,b,fract(t));ambient=mix(u,v,fract(t));
 }
 vec4 q=vec4(0.),d=vec4(0.),ref=rotations[int(joints.x)];
 for(int i=0;i<4;i++){int j=int(joints[i]);float w=weights[i]*(dot(ref,rotations[j])<0.?-1.:1.);q+=w*rotations[j];d+=w*duals[j];}
 float scale=max(.0001,length(q));q/=scale;d/=scale;vec3 shift=2.*product(d,vec4(-q.xyz,q.w)).xyz;
 clothingRegion=max(smoothstep(.687,.716,pos.z),smoothstep(.30,.34,abs(pos.x))*(1.-smoothstep(.105,.155,abs(pos.z-.04))));world=rotateV(q,pos)+shift; normal=rotateV(q,nor);uv=texcoord;mat=int(kind+.1);
 // Ajuste de la muñequera al eje local de cada empuñadura fija.
 if(gym==1. && (mat==10||mat==13) && abs(pos.x)>.27 && pos.z<.21){
  float side=sign(pos.x);
  int hand=side>0.?16:42;
  vec4 r=rotations[hand],inverseR=vec4(-r.xyz,r.w);
  vec3 grip=vec3(side*.302,.015,-.256);
  vec3 local=rotateV(inverseR,world-grip);
  if(mat==13){
   local.xy-=vec2(side*.011,.016);
   local.xy=vec2(side*.018,.015)+normalize(local.xy)*(.052+.035*(local.z-.05));
   local.z=clamp(local.z,.045,.155);
   normal=rotateV(r,vec3(normalize(local.xy-vec2(side*.018,.015)),0.));
  }else if(local.z>.022 && local.z<.19){
   vec2 axis=vec2(side*.018,.015);
   vec2 offset=local.xy-axis;
   float blend=smoothstep(.022,.055,local.z)*(1.-smoothstep(.148,.19,local.z));
   if(length(offset)<.115)local.xy=axis+offset*mix(1.,min(1.,.049/max(length(offset),.0001)),blend);
  }
  world=grip+rotateV(r,local);
 }
 // Evitar que las sombras pintadas en el atlas parezcan surcos en el codo flexionado.
 elbowPaint=repairElbowPaint*(1.-smoothstep(.104,.175,length(vec3(abs(pos.x)-.314,pos.y-.048,pos.z-.263))))*smoothstep(.113,.155,pos.z);
 vec3 p=world-center;gl_Position=vec4(dot(p,rightV)/extent.x,dot(p,upV)/extent.y,-dot(p,eye)/4.,gym>0.?(1.-dot(p,eye)/4.65)*(gym==2.?1.065:1.):1.);
}"""
FRAG = """
in float elbowPaint;in float clothingRegion;in vec3 normal;in vec2 uv;flat in int mat;in vec3 world;
uniform sampler2D skin,cloth,atleta;
uniform highp sampler3D agx;
uniform vec3 rightV,upV,eye,center;
uniform float gym;
in vec4 visibleLight;
in float ambient;
out vec4 frag;
""" + light_constants() + """
vec3 gymColor(){
 vec3 n=normalize(normal),v=normalize(center+eye*4.65-world);
 if(!gl_FrontFacing)n=-n;
 vec3 P=world+vec3(0.,0.,.952);
 bool metal=mat==3||mat==6;
 vec3 base=mat==10?skinColor:mat==15?vec3(.022):mat>=11?vec3(.008,.009,.011):
    mat==3?vec3(.39,.42,.45):mat==6?vec3(.9,.48,.06):mat==5?vec3(.065,.075,.09):
    mat==2?vec3(.021,.026,.034):vec3(.009);
 float rough=mat==10?.54:metal?.26:.68;
 if(mat==16){
  base=pow(texture(atleta,uv).rgb,vec3(2.2));
  rough=base.r>.22?.54:.77;
 }
 vec3 col=base*(.10+.16*max(n.z,0.))*ambient*ambient;
 vec3 f0=metal?base*.75:vec3(mat==10?.025:.024);
 for(int i=0;i<4;i++){
  vec3 l=lightPos[i]-P;
  float d2=dot(l,l);l=normalize(l);
  float facing=max(dot(l,lightAxis[i]),0.);
  float soft=lightRadius[i]/sqrt(d2),nd=dot(n,l);
  float diffuse=smoothstep(-soft,soft,nd)*max(nd,0.)+.19*soft*exp(-abs(nd)/max(soft,.01));
  vec3 h=normalize(l+v);float nh=max(dot(n,h),0.),nv=max(dot(n,v),.05);
  float a2=pow(rough,4.)+soft*soft*.20,den=nh*nh*(a2-1.)+1.;
  float spec=a2/(den*den*4.*max(nv,.27));
  vec3 F=f0+(1.-f0)*pow(1.-max(dot(v,h),0.),5.);
  col+=lightPower[i]*facing/(9.8696*d2)*visibleLight[i]*(base*(metal?.26:1.)*diffuse+F*spec*smoothstep(-soft,soft,nd));
 }
 col*=mix(.48,1.,ambient);
 if(metal)col+=base*(.08+.36*pow(1.-abs(n.z),4.))*ambient;
 vec3 coord=clamp(log2(1.+max(col,vec3(0.))*128.)/12.,0.,1.);
 float noise=fract(sin(dot(gl_FragCoord.xy,vec2(41.3,289.1)))*43758.54);
 return texture(agx,(coord*47.+.5)/48.).rgb+(noise-.5)*.006;
}
void main(){
 if(gym>0.){frag=vec4(gymColor(),1.);return;}
 vec3 n=normalize(normal),key=normalize(eye*.88-rightV*.72+upV*.98);
 vec3 b=mat==0?texture(skin,uv).rgb:mat==1?texture(cloth,uv).rgb:mat==2?vec3(.17,.175,.185):mat==3?vec3(.55,.56,.58):vec3(.14,.145,.15);
 if(mat==0){float textile=clothingRegion*(1.-smoothstep(.18,.40,b.r));float luminance=clamp(b.r,.68,1.);vec3 flesh=mix(vec3(.91,.56,.35)*luminance,vec3(b.r,max(b.g,.45*b.r),max(b.b,.25*b.r)),.23);b=mix(flesh,b,textile);}
 if(mat==0)b=mix(b,vec3(.88,.52,.31),elbowPaint);
 if(mat==5)b=vec3(.45,.47,.50);if(mat==6)b=vec3(.79,.53,.20);
 if(mat==10)b=vec3(.91,.646,.496);
 if(mat==11)b=vec3(.195,.204,.23);
 if(mat==12||mat==13)b=vec3(.091,.10,.118);
 if(mat==15)b=vec3(.14,.15,.17);
 float k=max(dot(n,key),0.), fill=max(dot(n,normalize(eye*.35+rightV)),0.);
 float rim=pow(1.-abs(dot(n,eye)),2.4)*max(dot(n,normalize(rightV+upV)),0.);
 float spec=pow(max(dot(n,normalize(key+eye)),0.),34.);
 vec3 lit=b*(.60+.58*k+.13*fill)+vec3(.97,.86,.72)*(rim*.14+spec*(mat==0?.19:mat==10?.105:mat==3?.42:.055));
 frag=vec4(lit,1.);
}"""
BGVERT = """
out vec2 pt;
void main(){pt=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;gl_Position=vec4(pt,.9999,1.);}
"""
BGFRAG = """
in vec2 pt;uniform vec3 center,rightV,upV,eye;uniform vec2 extent;out vec4 frag;
uniform float gym;
uniform sampler2D px,nx,py,ny,pz,nz;
vec3 interior(vec3 d){
 vec3 a=abs(d);
 if(a.x>=a.y && a.x>=a.z){
  vec2 uv=vec2(-sign(d.x)*d.y,d.z)/a.x*.5+.5;
  return d.x>0.?textureLod(px,uv,0.).rgb:textureLod(nx,uv,0.).rgb;
 }
 if(a.y>=a.z){
  vec2 uv=vec2(sign(d.y)*d.x,d.z)/a.y*.5+.5;
  return d.y>0.?textureLod(py,uv,0.).rgb:textureLod(ny,uv,0.).rgb;
 }
 vec2 uv=vec2(-sign(d.z)*d.x,d.y)/a.z*.5+.5;
 return d.z>0.?textureLod(pz,uv,0.).rgb:textureLod(nz,uv,0.).rgb;
}
float oval(vec2 p,vec2 size){vec2 q=p/size;return exp(-dot(q,q));}
vec3 gymView(){
 vec3 c=center+eye*4.65+vec3(0.,0.,.952);
 vec3 d=normalize((rightV*pt.x*extent.x+upV*pt.y*extent.y)*(gym==2.?1.065:1.)-eye*4.65);
 float a=dot(d.xy,d.xy), b=dot(c.xy,d.xy);
 float wall=(-b+sqrt(max(0.,b*b-a*(dot(c.xy,c.xy)-24.01))))/max(a,.000001);
 float floorT=d.z<0. && c.z>0.?-c.z/d.z:1000.;
 float roof=d.z>0.?(6.3-c.z)/d.z:1000.;
 vec3 p=c+d*min(wall,min(floorT,roof));
 vec3 v=p-vec3(0.,0.,1.32);
 float turn=-.55;
 v.xy=mat2(cos(turn),sin(turn),-sin(turn),cos(turn))*v.xy;
 vec3 col=interior(v);
 if(floorT<=min(wall,roof)){
  // Sombra bajo el bastidor y los cuatro puntos de apoyo.
  vec3 legs=gym==1.?vec3(.38,-.61,.46):gym==2.?vec3(.52,-.60,.48):vec3(.47,-1.06,.69);
  vec2 q=vec2(abs(p.x)-legs.x,p.y-(legs.y+legs.z)*.5);
  float span=(legs.z-legs.y)*.5;
  float shade=.42*oval(vec2(p.x,q.y),vec2(.65,span+.16));
  shade+=.48*oval(vec2(q.x,abs(q.y)-span),vec2(.105,.094));
  shade+=.24*oval(vec2(q.x,max(abs(q.y)-span,0.)),vec2(.07,.08));
  if(gym==1.)shade+=.49*oval(p.xy-vec2(-.64,.12),vec2(.24,.12));
  if(gym==2.)shade+=.39*oval(vec2(abs(p.x)-.17,p.y+.53),vec2(.09,.18));
  if(gym==4.){
   shade=.36*oval(p.xy,vec2(.65,.62));
   shade+=.58*oval(vec2(abs(p.x)-.185,p.y+.54),vec2(.10,.19));
   shade+=.58*oval(vec2(abs(p.x)-.47,p.y-.55),vec2(.09,.24));
   shade+=.28*oval(vec2(abs(p.x)-.76,p.y),vec2(.15,.26));
  }
  col*=1.-min(shade,.85);
 }
 return col;
}
void main(){
 if(gym>0.){frag=vec4(gymView(),1.);return;}
vec3 base=mix(vec3(.075,.080,.089),vec3(.21,.211,.214),clamp(1.-length((pt-vec2(-.18,.36))*vec2(.56,.72)),0.,1.));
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
    for key in PROPS[: max(0, 64 - len(qs))]:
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
