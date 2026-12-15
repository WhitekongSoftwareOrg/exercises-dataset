"""Fit the neutral Orange Titan skeleton to a pose. Coordinates are Blender metres."""
from pathlib import Path
import numpy as np,json
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parent
source=json.loads((ROOT/'raw/neutral/bones.json').read_text())
NAMES=source['names']
REST={k:np.array(v) for k,v in source['bones'].items()}
GRIPS={k:np.array(v) for k,v in source['grips'].items()}
AXES={k:np.array(v) for k,v in source['axes'].items()}
X=np.array([1.,0,0]);F=np.array([0.,-1,0]);U=np.array([0.,0,1.]);I=np.eye(3)
def unit(v):
 v=np.asarray(v,dtype=float);return v/max(np.linalg.norm(v),1e-8)
def turn(axis,degrees):return Rotation.from_rotvec(unit(axis)*np.deg2rad(degrees)).as_matrix()
def aim(a,b):
 a=unit(a);b=unit(b);cross=np.cross(a,b)
 if np.linalg.norm(cross)<1e-7:return I if a@b>0 else turn(X if abs(a@X)<.8 else U,180)
 return Rotation.from_rotvec(unit(cross)*np.arccos(np.clip(a@b,-1,1))).as_matrix()
def basis(v,up):
 v=unit(v);u=unit(up-v*(v@up));return np.column_stack((v,u,np.cross(v,u)))
def joint(start,end,upper,lower,pole):
 v=end-start;d=np.linalg.norm(v);v=unit(v);dist=np.clip(d,abs(upper-lower)+.0001,upper+lower-.0001)
 along=(dist**2+upper**2-lower**2)/(2*dist);h=np.sqrt(max(0,upper**2-along**2));normal=pole-v*(v@pole)
 if np.linalg.norm(normal)<1e-5:normal=F-v*(v@F)
 return start+v*along+unit(normal)*h,start+v*dist
def sidekey(base,side):return base+'.'+side
class Pose:
 def __init__(self,hip,tilt,twist=0,roll=0,headtilt=0,shrug=0):
  self.rot={};self.offset={};self.grips={};self.wrists={};self.ankles={}
  self.hip=np.array(hip,float);self.torso=turn(U,twist)@turn(F,roll)@turn(X,tilt);self.headtilt=headtilt
  self.put('Raiz',np.zeros(3),I)
  self.put('Pelvis',self.hip,self.torso)
  self.child('Lumbar','Pelvis',self.torso);self.child('Pecho','Lumbar',self.torso)
  self.child('Cuello','Pecho',self.torso@turn(X,headtilt*.45));self.child('Cabeza','Cuello',self.torso@turn(X,headtilt))
  for side,sign in [('L',1),('R',-1)]:
   self.child('Clavicula.'+side,'Pecho',self.torso@turn(F,shrug*sign))
   self.child('Escápula.'+side,'Pecho',self.torso)
 def put(self,name,head,rotation):
  self.rot[name]=rotation;self.offset[name]=head-rotation@REST[name][0]
 def child(self,name,parent,rotation):self.put(name,self.point(parent,REST[name][0]),rotation)
 def point(self,name,p):return self.rot[name]@p+self.offset[name]
 def bonehead(self,name):return self.point(name,REST[name][0])
 def align(self,name,head,direction,initial):
  r=aim(initial@(REST[name][1]-REST[name][0]),direction)@initial;self.put(name,head,r);return r
 def leg(self,side,ankle,pole=F,footrot=0):
  thigh='Muslo.'+side;shin='Pierna.'+side;foot='Pie.'+side;toe='DedosPie.'+side
  start=self.point('Pelvis',REST[thigh][0]);knee,ankle=joint(start,np.array(ankle),np.linalg.norm(np.diff(REST[thigh],axis=0)),np.linalg.norm(np.diff(REST[shin],axis=0)),unit(pole))
  self.align(thigh,start,knee-start,I);self.align(shin,knee,ankle-knee,I);self.put(foot,ankle,turn(X,footrot));self.child(toe,foot,turn(X,footrot));self.ankles[side]=ankle
 def arm(self,side,target,pole,axis,relative=True):
  s=1 if side=='L' else -1
  up='Brazo.'+side;fore='Antebrazo.'+side;hand='Mano.'+side
  shoulder=self.point('Clavicula.'+side,REST[up][0])
  dst=shoulder+self.torso@target if relative else np.array(target)
  la=np.linalg.norm(REST[up][1]-REST[up][0]);lb=np.linalg.norm(REST[fore][1]-REST[fore][0]);reach=np.linalg.norm(GRIPS[side]-REST[fore][1])
  elbow,grip=joint(shoulder,dst,la,lb+reach,unit(pole));v=unit(grip-elbow);wrist=elbow+lb*v
  r=self.align(up,shoulder,elbow-shoulder,self.torso);rf=self.align(fore,elbow,v,r)
  self.child('Pronación.'+side,fore,rf);self.put('Deltoides.'+side,shoulder,Rotation.from_quat(self._mid(self.torso,r,.7)).as_matrix())
  a=unit(axis);delta=GRIPS[side]-REST[fore][1];rh=basis(a,v)@basis(AXES[side],delta).T if abs(a@v)<.985 else rf
  self.put(hand,wrist,rh);self.rot['puño.'+side]=rh;self.offset['puño.'+side]=wrist-rh@REST[fore][1];self.rot['manga.'+side]=rh;self.offset['manga.'+side]=self.offset['puño.'+side]
  self.grips[side]=wrist+rh@delta;self.wrists[side]=wrist
 @staticmethod
 def _mid(a,b,t):
  a,b=Rotation.from_matrix(a).as_quat(),Rotation.from_matrix(b).as_quat()
  return unit((1-t)*a+t*(b if a@b>=0 else -b))
 def transforms(self):
  return [(self.rot.get(n,I),self.offset.get(n,np.zeros(3))) for n in NAMES]
