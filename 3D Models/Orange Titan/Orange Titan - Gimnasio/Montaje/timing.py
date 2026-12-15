import math
length=[120,132,108,132,120,144,132,156]
starts=[sum(length[:i]) for i in range(8)]
total=sum(length)
titles=['Jalón al pecho','Ajusta los rodillos','Coloca las manos','Estabiliza el tronco','Baja los codos','Pausa en el pecho','Controla la vuelta','Repetición completa']
def interp(f,a,b):return max(0,min(1,(f-a)/(b-a)))
def ease(x):return (1-math.cos(math.pi*x))/2
def timeline(frame):
 i=max(j for j,a in enumerate(starts) if frame>=a);f=frame-starts[i];cam=[2,0,1,0,1,3,0,2][i]
 # 72 equally timed steps per half-cycle, with the same pose on the way back.
 if i==0:q=interp(f,4,40)-interp(f,49,115)
 if i==1:q=0
 if i==2:q=.43*(interp(f,30,63)-interp(f,68,105))
 if i==3:q=interp(f,9,51)-interp(f,62,128)
 if i==4:q=interp(f,15,102)
 if i==5:q=.59+.41*interp(f,6,58)
 if i==6:q=1-interp(f,11,117)
 if i==7:q=interp(f,28,67)-interp(f,82,151)
 return i,f,cam,ease(q)
