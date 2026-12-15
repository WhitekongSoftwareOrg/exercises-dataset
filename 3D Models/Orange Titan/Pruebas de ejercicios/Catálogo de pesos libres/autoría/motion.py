"""Movement constraints for retargeting the landmarks to Orange Titan's proportions."""
from rig import *
from props import Hardware
from lunge import lunge
from review_motion import reviewed_pose, REVIEWED, TWO_SIDES, orient_arm
import functools
import standing,press_paths
from pathlib import Path
POSES=Path('Pruebas de ejercicios/Catálogo de pesos libres/poses')
FAMILIES={
 'hinge':'0300 0085 0074 1459 0117 0116','plank':'0521','overhead':'2137 1457 0426 0405',
 'benchpress':'0030 0033 0301 0025 0047 0314 0289','skull':'0060 1748','bridge':'1409',
 'pullover':'3010 0375','upright':'0120 0437','row':'0027 0292 0064 0574','twist':'0846',
 'split':'0099 0410','squat':'0413 0042 1760','sissy':'0851','step':'0114 0431',
 'rear':'0380','lunge':'0054 0336','curl':'0454 0447','shrug':'0406','calf':'1379',
 'front':'0310','lateral':'0323','extension':'0423','walk':'2133'}
family={k:f for f,ids in FAMILIES.items() for k in ids.split()}
alternating=set('0521 0292 0064 0099 0410 0114 0431 0054 0336 0323 0423 0310'.split())
alternating.difference_update(REVIEWED)
alternating.update(TWO_SIDES)
alternating.update(standing.SWITCH)
def angle(a,b):return np.rad2deg(np.arccos(np.clip(unit(a)@unit(b),-1,1)))
@functools.lru_cache(maxsize=None)
def measured(key):
 doc=json.loads((POSES/(key+'.json')).read_text());data={k:[] for k in ['bend','elevation','knee','hip']}
 for frame in doc['poses']:
  p=np.array(frame['body']);trunk=p[11:13,:3].mean(0)-p[23:25,:3].mean(0)
  sides=[]
  for j in (0,1):
   sh,el,wr,hip,kn,ank=[p[i+j,:3] for i in [11,13,15,23,25,27]]
   sides.append([angle(el-sh,wr-el),angle(el-sh,-trunk),angle(kn-hip,ank-kn),angle(kn-hip,-trunk)])
  for name,values in zip(data,np.array(sides).T):
   data[name].append(float(max(values) if key in alternating else np.mean(values)))
 return data
@functools.lru_cache(maxsize=None)
def capture_details(key):
 poses=json.loads((POSES/(key+'.json')).read_text())['poses']
 stride=[];ankle=[];lift=[]
 for frame in poses:
  p=np.array(frame['body'])[:,:3]
  stride.append(np.linalg.norm(p[27]-p[28]))
  ankle.append(np.mean([angle(p[25+i]-p[27+i],p[31+i]-p[27+i]) for i in [0,1]]))
  lift.append(np.mean([np.linalg.norm(p[7+i]-p[11+i]) for i in [0,1]]))
 return np.array(stride),np.array(ankle),np.array(lift)
def calibrated(key,var,nominal,tolerance=15):
 a=measured(key)[var];return np.clip(max(a),nominal-tolerance,nominal+tolerance)
def between(a,b,t):return (1-t)*a+t*b
def cyc(t):return .5-.5*np.cos(2*np.pi*t)
def make(key,equipment,time):
 if key in press_paths.CLIPS:return press_paths.make(key,time)
 if key in standing.REVISED:return standing.make(key,time)
 if key=='0054':return lunge(time)
 if key in REVIEWED:return reviewed_pose(key,equipment,time)
 f=family[key];change=key in alternating;side_index=int(time>=.5) if change else 0
 phase=(time*2-side_index) if change else time;v=cyc(phase);work='R' if side_index else 'L'
 sign=1 if work=='L' else -1
 hip=np.array([0.,.012,.895]);tilt=roll=yaw=head=shrug=0.;feet={'L':np.array([.20,.06,.137]),'R':np.array([-.20,.06,.137])};footpitch={s:0 for s in feet};seat=None;static=Hardware();static.start()
 if f=='hinge':
  depth={'0300':.30,'0117':.30,'0085':.115,'1459':.115,'0116':.075,'0074':.13}[key]
  v*=calibrated(key,'hip',68,9)/68;hip[2]-=depth*v;hip[1]+=.22*v;tilt=(51 if key in ['0300','0117'] else 72 if key!='0074' else 49)*v;head=-tilt*.35
  if key=='0117':
   for s in feet:feet[s][0]*=1.8
 elif f in ['benchpress','pullover','skull']:
  tilt=-56 if key in ['0314','0047'] else -106 if key in ['0033','0301'] else -90
  hip[2]=.70 if tilt<-95 else .56 if tilt>-75 else .60;seat=(hip.copy(),tilt)
  for s in feet:feet[s][1]=-.45 if tilt>=-95 else -.37;feet[s][0]*=1.26
 elif f=='overhead' and key in ['2137','0405']:
  hip[2]=.55;tilt=-8;seat=(hip.copy(),tilt)
  for s in feet:feet[s][1]=-.29
 elif f=='bridge':
  # Back of the head and shoulder blades stay on the mat as the hips extend.
  tilt=-74-np.clip(np.ptp(measured(key)['hip']),26,38)*v;hip[2]=.15+.34*v;hip[1]=.055+.032*v
  for s in feet:feet[s][1]=-.47
  head=-(tilt+90)*.80
 elif f in ['row','rear']:
  tilt=64 if key in ['0292','0380'] else 52;hip[2]=.77;hip[1]=.14;head=-tilt*.48
  if key=='0292':
   feet[work][0]=.31*sign;feet[work][1]=.28
   other='L' if work=='R' else 'R';feet[other]=np.array([-.10*sign,.38,.55]);footpitch[other]=-35
   static.add('banco',[static.box([.31,1.37,.08],[0,0,.44],6)],I,[-.10*sign,-.04,0])
   for j,yy in enumerate([-.51,.47]):static.add('pata'+str(j),[static.box([.065,.08,.42],[0,0,.21],7),static.box([.40,.085,.05],[0,0,.025],5)],I,[-.10*sign,yy,0])
 elif f=='plank':
  tilt=67;hip[2]=.46;hip[1]=.14;head=-13
  for s in feet:feet[s][1]=.86;feet[s][0]*=1.28;feet[s][2]=.17;footpitch[s]=42
 elif f=='twist':
  hip[2]=.17;tilt=-34;yaw=34*np.cos(time*2*np.pi);head=-6
  for s in feet:feet[s][1]=-.61
 elif f in ['squat','split','lunge','step','sissy']:
  depth=calibrated(key,'knee',90,16)/90
  if f=='squat':
   hip[2]-=.33*v*depth;hip[1]+=.17*v;tilt=(19 if key in ['0042','1760'] else 30)*v
   for s in feet:feet[s][0]*=1.25
  if f=='split':
   hip[2]=.81-.25*v*depth;hip[1]=-.03;tilt=10+12*v
   feet[work][1]=-.24;other='R' if work=='L' else 'L';feet[other][1]=.53;feet[other][2]=.40;footpitch[other]=48
   static.block('banco',[0,.60,.155],[.98,.32,.31])
  if f=='lunge':
   hip[2]-=.33*v*depth;hip[1]-=.18*v;feet[work][1]-=.47*v;other='R' if work=='L' else 'L';feet[other][1]+=.17*v;feet[other][2]+=.07*v;footpitch[other]=38*v;tilt=10*v
  if f=='step':
   hip[2]=.86+.31*v;hip[1]=.06-.30*v;tilt=np.clip(max(measured(key)['hip'])*.2,9,16)*(1-v)
   feet[work]=np.array([.15*sign,-.29,.447]);other='R' if work=='L' else 'L'
   feet[other]=np.array([-.15*sign,.12-.40*v,.137+.31*v+.09*np.sin(v*np.pi)])
   static.block('cajón',[0,-.36,.155],[.84,.5,.31])
  if f=='sissy':
   hip[2]=.89-.29*v;hip[1]=.01-.18*v;tilt=-np.clip(max(measured(key)['knee'])*.39,35,44)*v;footpitch={s:24*v for s in feet}
   for s in feet:feet[s][2]+=.025*v
   static.block('apoyo',[-.49,-.23,.54],[.055,.055,1.08])
 elif f=='curl' and key=='0454':
  hip[2]=.71;tilt=47;head=-20;seat=(hip.copy(),tilt)
  for s in feet:feet[s][1]=.43
 elif f=='calf':
  hip[2]=.55;seat=(hip.copy(),-4)
  for s in feet:feet[s][1]=-.31;feet[s][2]=.171+.058*v;footpitch[s]=np.clip(np.ptp(capture_details(key)[1])*1.15,18,28)*v
  static.block('escalón',[0,-.43,.026],[.62,.17,.052])
 elif f=='lateral':
  hip[2]=.58;roll=sign*50;tilt=0;head=0
  back=turn(F,roll);middle=hip+back@np.array([-.157*sign,.005,.22])
  static.add('banco inclinado',[static.box([.085,.36,1.18],[0,0,0],6)],back,middle)
  for j,along in enumerate([-.42,.39]):
   foot=middle+back@(along*U);h=foot[2]-.04
   static.add('pata'+str(j),[static.box([.06,.08,h],[0,0,h*.5],7),static.box([.09,.49,.055],[0,0,.028],5)],I,[foot[0],foot[1],0])
  for s in feet:feet[s][0]+=.54*sign;feet[s][1]=-.15
 elif f=='walk':
  for s,d in [('L',0),('R',.5)]:
   a=2*np.pi*(time+d);feet[s][1]-=np.clip(capture_details(key)[0].max()/2,.17,.25)*np.sin(a);feet[s][2]+=.08*max(0,np.cos(a));footpitch[s]=12*np.sin(a)
  hip[2]=.86+.018*np.cos(4*np.pi*time);yaw=4*np.sin(2*np.pi*time)
 elif f=='shrug':shrug=np.clip(np.ptp(capture_details(key)[2])*420,10,17)*v
 body=Pose(hip,tilt,yaw,roll,head,shrug)
 for s in feet:
  pitch=footpitch[s];surface=.064 if f=='calf' else .31 if f=='split' and s!=work else 0
  # The toe stays on its support as the heel lifts.
  min_ankle=.137*np.cos(np.deg2rad(pitch))+.232*max(0,np.sin(np.deg2rad(pitch)))+.072*max(0,-np.sin(np.deg2rad(pitch)))
  feet[s][2]=max(feet[s][2],surface+min_ankle)
  body.leg(s,feet[s],F+(X*(.12 if s=='L' else -.12)),footpitch[s])
 T=body.torso;hands={};axes={}
 for side,sg in [('L',1),('R',-1)]:
  active=not change or side==work;u=v if active else 0;sh=body.point('Clavicula.'+side,REST['Brazo.'+side][0]);lateral=X*sg
  pole=T@(lateral*.25-F*.65-U*.6);axis=F if equipment=='dumbbell' else X
  target=sh+U*(-.54)+lateral*.055+F*.035
  if f in ['squat','split','lunge','step'] and equipment=='barbell':
   if key=='0042':target=sh+T@(F*.13+U*.015+lateral*.075);pole=T@(F+.25*lateral)
   else:target=sh+T@(-F*.095+U*.082+lateral*.17);pole=T@(-F*.45-U*.7+lateral)
   axis=X
  elif f=='squat' and key=='1760':
   target=sh+T@(F*.21-U*.085-lateral*.13);pole=T@(lateral*.3-U);axis=X
  elif f=='sissy':
   target=sh+T@(F*.14-U*.135-lateral*.14) if side=='L' else np.array([-.49,-.23,1.055]);axis=X
  elif f=='benchpress':
   close=key=='0030';low=sh+T@(F*.12-U*.13+lateral*(0 if close else .15));high=sh+U*.54+lateral*(0 if close else .05)
   target=between(low,high,v);pole=T@(lateral*(.36 if close else .92)-U*.66-F*.2);axis=X
  elif f=='overhead':
   low=sh+T@(F*(.19 if key=='2137' else .095)-U*.045+lateral*(.015 if key=='2137' else .13))
   high=sh+U*.54+lateral*.07;target=between(low,high,v);pole=T@(lateral-U*.55+F*.10)
   axis=turn(U,sg*(160*(1-v) if key=='2137' else 0))@X
  elif f in ['skull','pullover']:
   if f=='pullover':
    ang=np.deg2rad(92*v);target=sh+U*(.48*np.cos(ang))+T@U*(.48*np.sin(ang))+T@(-lateral*(.155 if key=='0375' else .038))
    pole=T@(lateral*.6+U*.7-F*.35)
   else:
    target=sh+between(U*.53,U*.14+T@U*(.29 if key=='1748' else .21),v);pole=T@(F*.95+U*.30+lateral*.14)
   axis=X
  elif f=='bridge':
   target=hip+np.array([.34*sg,-.025,.11]);pole=T@(lateral-F);axis=X
  elif f=='twist':
   target=sh+T@(F*.36-U*.17-lateral*.12);pole=T@(lateral-U*.7);axis=T@X
  elif f=='hinge':
   target=sh-U*.535+F*.024+lateral*(.052 if equipment=='dumbbell' else .008);axis=F if equipment=='dumbbell' else X
  elif f=='row' or f=='plank':
   if f=='plank':
    target=sh+between(-U*.48,-U*.14-F*.19,u);pole=-F*.8+lateral*.3;axis=F
   elif key=='0292' and not active:
    target=np.array([-.09*sign,-.54,.50]);pole=-F+lateral*.1;axis=F
   elif key=='0064' and not active:
    target=hip+F*.16+lateral*.13-U*.11;pole=-F+lateral;axis=F
   else:
    target=sh+between(-U*.535,-U*.19-F*.20,u)+lateral*(-.14 if key=='0574' else .03);pole=-F+lateral*.12
    axis=F if key in ['0292','0064','0574'] else X
  elif f=='rear':
   target=sh+between(-U*.53+lateral*.025,lateral*.48-U*.12-F*.08,v);pole=-F+lateral*.35;axis=F
  elif f=='upright':
   target=sh+T@(F*(.10+.10*v)+U*(-.51+.46*v)-lateral*.045);pole=T@(lateral+U*.15);axis=X
  elif f=='curl':
   bend=np.deg2rad(calibrated(key,'bend',125,14)*v+8)
   target=sh+(-U*.24+F*.035)+.31*(-U*np.cos(bend)+F*np.sin(bend));pole=-F-U*.4;axis=X
  elif f=='front':
   a=np.deg2rad(calibrated(key,'elevation',90,12)*u+4);target=sh+lateral*.025+.545*(-U*np.cos(a)+F*np.sin(a));pole=-F-U;axis=X
  elif f=='lateral':
   target=sh+T@(lateral*(.06+.45*u)-U*(.53-(.54+.12*np.sin(np.deg2rad(calibrated(key,'elevation',95,12)-55)))*u)) if active else sh+T@(-U*.36+F*.18);pole=T@(-F+lateral*.1);axis=T@F
  elif f=='extension':
   target=sh+T@(U*(.16+.38*u)-F*(.17*(1-u)) -lateral*(.12*(1-u))) if active else sh-U*.52+lateral*.05
   pole=T@(U-F*.1+lateral*.2);axis=F
  elif f=='calf':
   thigh=REST['Muslo.'+side];knee=body.point('Muslo.'+side,thigh[1]);target=knee+np.array([.01*sg,-.01,.092]);pole=-F+lateral*.5;axis=X
  elif f=='walk':
   # Both thumbs lead. Swing from the shoulder and let the two bells
   # stay clear of the thighs, aligned with the closed hands.
   swing=sg*.077*np.cos(2*np.pi*time)
   upper=T@unit(-U+.28*lateral+F*(swing-.065))
   lower=T@unit(-U+.195*lateral+F*(swing+.118))
   axis=-sg*unit(T@F-lower*(lower@(T@F)))
   orient_arm(body,side,upper,lower,axis,T@F,upper_front=T@F)
   axes[side]=axis
   continue
  # Limit the end range against the elbow flexion measured in the source.
  if f in ['benchpress','overhead','row','skull','pullover','upright','extension','rear','plank','twist']:
   lo,hi={'benchpress':(78,116),'overhead':(90,135),'row':(80,125),'skull':(95,145),'pullover':(20,65),'upright':(73,125),'extension':(105,145),'rear':(18,55),'plank':(80,132),'twist':(55,105)}[f]
   bend=np.deg2rad(np.clip(max(measured(key)['bend']),lo,hi))
   minimum=np.sqrt(.242**2+.318**2+2*.242*.318*np.cos(bend))
   reach=target-sh
   if np.linalg.norm(reach)<minimum:target=sh+unit(reach)*minimum
  body.arm(side,target,pole,axis,relative=False);axes[side]=unit(axis)
 grips=body.grips;middle=(grips['L']+grips['R'])*.5
 if seat:
  static.bench(*seat)
  if key=='0454':
   r,o=static.groups['respaldo'];static.groups['respaldo']=(r,o+turn(X,tilt)@(F*.265))
   # Front strut directly under the chest pad.
   static.add('soporte anterior',[static.box([.075,.075,.72],[0,0,.36],7),static.box([.50,.085,.05],[0,0,.025],5)],I,[0,-.38,0])
 if f=='benchpress' and equipment=='barbell':
  rack_y=hip[1]+abs(np.sin(np.deg2rad(tilt)))*.77+.075
  rack_h=max(.86,body.bonehead('Brazo.L')[2]+.48)
  for sg in (-1,1):
   static.add('montante'+str(sg),[static.box([.055,.055,rack_h],[0,0,rack_h/2],7),static.box([.17,.49,.055],[0,0,.0275],5),static.box([.075,.11,.036],[0,-.045,rack_h-.115],5)],I,[sg*.57,rack_y,0])
 if key=='0074':
  for sg in (-1,1):
   static.add('rack'+str(sg),[static.box([.055,.055,1.43],[0,0,.715],7),static.box([.09,.55,.055],[0,0,.40],7),static.box([.22,.66,.05],[0,0,.025],5)],I,[sg*.58,-.04,0])
 if key in ['0064','0574']:
  grasp=grips[work] if key=='0064' else middle;anchor=np.array([0.,1.24,.095]);delta=grasp-anchor;length=1.8;axis=unit(delta);rot=aim(X,axis)
  static.add('barra en T',[static.cyl(length,.021,length*.5,7),static.cyl(.078,.19,1.59,6),static.cyl(.012,.103,1.637,8)],rot,anchor)
  static.block('anclaje',[0,1.24,.052],[.23,.24,.104])
  if key=='0574':
   width=np.linalg.norm(grips['L']-grips['R']);static.add('agarre V',[static.cyl(width+.035,.016,0,7)],aim(X,grips['L']-grips['R']),grasp)
 elif equipment in ['barbell','ez barbell']:
  static.add('barra',static.bar(equipment=='ez barbell'),aim(X,grips['L']-grips['R']),middle)
 elif key in ['0375','1760']:
  static.add('mancuerna vertical',static.dumbbell(),aim(X,U),middle-U*.07)
 elif equipment=='weighted':
  p=grips['L'] if key=='0851' else middle
  static.add('disco',[static.cyl(.045,.15,0,6),static.cyl(.05,.037,0,7)],aim(X,body.torso@F),p)
 else:
  for side in ['L','R']:
   if key in ['0292','0323','0423'] and side!=work:continue
   static.add('carga' if key in ['0292','0323','0423'] else 'carga.'+side,static.kb() if equipment=='kettlebell' else static.dumbbell(),basis(axes[side],U if abs(axes[side]@U)<.98 else F)@basis(X,U).T,grips[side])
 return body,static
