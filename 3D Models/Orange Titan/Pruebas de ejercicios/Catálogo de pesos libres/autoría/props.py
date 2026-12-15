"""Machine-independent free weights and supports, with local X as the handle axis."""
import numpy as np
from rig import *
class Hardware:
 def __init__(self):self.meshes=[];self.xforms=[];self.groups={}
 def add(self,key,primitives,rotation,position):
  self.groups[key]=(rotation,np.asarray(position))
  if key not in self.first:self.first[key]=primitives
 def start(self):
  self.first={};self.groups={}
 def box(self,size,center,mat):
  size=np.array(size)*.5;points=[];normals=[];tri=[]
  for axis in range(3):
   for s in (-1,1):
    a=(axis+1)%3;b=(axis+2)%3;offset=len(points)
    for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]:
     p=np.zeros(3);p[axis]=s;p[a]=u;p[b]=v;points.append(p*size+center);n=np.zeros(3);n[axis]=s;normals.append(n)
    face=np.array([[0,1,2],[0,2,3]])+offset;tri.extend(face if s>0 else face[:,::-1])
  return np.array(points),np.array(normals),np.array(tri),mat
 def cyl(self,length,radius,x,mat,segments=32):
  ps=[];ns=[];ts=[]
  for j in range(segments):
   a=np.pi*2*j/segments;b=np.pi*2*(j+1)/segments;off=len(ps);n1=np.array([0,np.cos(a),np.sin(a)]);n2=np.array([0,np.cos(b),np.sin(b)])
   for xx,n in [(-1,n1),(-1,n2),(1,n2),(1,n1)]:ps.append((x+xx*length/2)*X+radius*n);ns.append(n)
   ts.extend([[off,off+1,off+2],[off,off+2,off+3]])
   for sign in (-1,1):
    off=len(ps);center=X*(x+sign*length/2);ps.extend([center,center+radius*n1,center+radius*n2]);ns.extend([sign*X]*3);ts.append([off,off+1,off+2] if sign>0 else [off,off+2,off+1])
  return np.array(ps),np.array(ns),np.array(ts),mat
 def dumbbell(self):return [self.cyl(.34,.018,0,7)]+[self.cyl(.065,.092,s*.114,6) for s in [-1,1]]+[self.cyl(.006,.077,s*.148,8) for s in [-1,1]]+[self.cyl(.008,.066,s*.153,6) for s in [-1,1]]
 def bar(self,ez=False):
  if ez:
   main=[];v=[[-.62,0,0],[-.34,0,0],[-.25,-.045,0],[-.14,.005,0],[.14,.005,0],[.25,-.045,0],[.34,0,0],[.62,0,0]]
   for a,b in zip(np.array(v)[:-1],np.array(v)[1:]):
    p,n,t,m=self.cyl(np.linalg.norm(b-a),.016,0,7);r=aim(X,b-a);main.append((p@r.T+(a+b)*.5,n@r.T,t,m))
   half=.48
  else:main=[self.cyl(1.86,.017,0,7)];half=.72
  return main+[self.cyl(.074,.16 if ez else .195,s*half,6) for s in (-1,1)]+[self.cyl(.009,.10,s*(half+.042),7) for s in (-1,1)]+[self.cyl(.014,.07,s*(half+.05),8) for s in (-1,1)]
 def curl_bar(self):
  """Bent steel shaft with a continuous round cross-section and angled grip lands."""
  profile=[(0,.012),(.073,.012),(.156,-.044),(.316,.044),(.394,0),(.62,0)]
  path=[(-x,z) for x,z in profile[:0:-1]]+profile
  points=[];normals=[];tri=[];sides=32
  # The miter at each bend shares one ring of vertices with both tube sections.
  for i,(x,z) in enumerate(path):
   x0,z0=path[max(0,i-1)];x1,z1=path[min(len(path)-1,i+1)]
   before=unit((x-x0)*X+(z-z0)*U);after=unit((x1-x)*X+(z1-z)*U)
   tangent=unit(before+after)
   perpendicular=np.cross(F,tangent)
   scale=1/max(tangent@before,tangent@after)
   for j in range(sides):
    a=j*2*np.pi/sides
    points.append(x*X+z*U+.016*(np.cos(a)*F+np.sin(a)*perpendicular*scale))
    normals.append(np.cos(a)*F+np.sin(a)*perpendicular)
    if i:
     a0=(i-1)*sides+j;a1=(i-1)*sides+(j+1)%sides
     tri.extend([[a0,a0+sides,a1],[a1,a0+sides,a1+sides]])
  parts=[(np.array(points),np.array(normals),np.array(tri),7)]
  for sign in (-1,1):
   parts.extend([self.cyl(.222,.024,sign*.511,7),self.cyl(.022,.048,sign*.413,7),
                 self.cyl(.072,.155,sign*.470,6),self.cyl(.014,.092,sign*.511,7),
                 self.cyl(.018,.058,sign*.526,8)])
  return parts
 def kb(self):
  # Cast bell with a flattened base and continuous arched handle.
  points=[];normals=[];tri=[];parts=[]
  for row,phi in enumerate(np.linspace(-np.pi/2,np.pi/2,15)):
   for col,theta in enumerate(np.linspace(0,2*np.pi,33)):
    normal=np.array([np.cos(phi)*np.cos(theta),np.cos(phi)*np.sin(theta),np.sin(phi)])
    pt=normal*np.array([.093,.082,.092])+np.array([0,0,-.116]);pt[2]=max(-.202,pt[2])
    points.append(pt);normals.append(normal if pt[2]>-.202 else -U)
    if row and col:
     v=row*33+col;tri.extend([[v-34,v-33,v],[v-34,v,v-1]])
  parts.append((np.array(points),np.array(normals),np.array(tri),6))
  curve=[[-.056,0,-.082],[-.078,0,-.046],[-.074,0,-.014],[-.056,0,0],[.056,0,0],[.074,0,-.014],[.078,0,-.046],[.056,0,-.082]]
  for a,b in zip(np.array(curve)[:-1],np.array(curve)[1:]):
   p,n,t,m=self.cyl(np.linalg.norm(b-a)+.003,.014,0,7);r=aim(X,b-a);parts.append((p@r.T+(a+b)/2,n@r.T,t,m))
  return parts
 def bench(self,hip,tilt,style='seat'):
  # Upper surface follows the torso, with padding below the back.
  center=np.array(hip);r=turn(X,tilt);length=1.14;top=center+r@np.array([0,.13,.43])
  self.add('respaldo',[self.box([.32,.08,length],[0,0,0],6)],r,top)
  self.add('asiento',[self.box([.37,.35,.085],[0,0,0],6)],I,center+[0,-.12,-.095])
  for i,yy in enumerate([-.21,max(.16,float(top[1]-center[1])+.19)]):
   h=max(.16,center[2]-.16);self.add('soporte'+str(i),[self.box([.075,.075,h],[0,0,h/2],7),self.box([.53,.1,.065],[0,0,.033],5)],I,[0,center[1]+yy,0])
 def block(self,key,pos,size):
  self.add(key,[self.box(size,[0,0,0],5),self.box([size[0]+.012,size[1]+.012,.025],[0,0,size[2]/2-.01],6)],I,pos)
