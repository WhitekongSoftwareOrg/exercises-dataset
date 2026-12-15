from PIL import Image,ImageDraw,ImageFont,ImageFilter
import math,json,os,sys,functools,time
from timing import *
import numpy as np
D=os.path.dirname(os.path.abspath(__file__))+'/';meta=json.load(open(D+'meta.json'));W,H=1080,1920
navy=(16,26,36);white=(249,248,242);mint=(89,245,201);gold=(255,185,72);dim=(174,193,205);ink=(9,20,29)
@functools.lru_cache(None)
def font(size,weight='Bold'):return ImageFont.truetype('/usr/share/fonts/noto/NotoSans-'+weight+'.ttf',size)
@functools.lru_cache(6)
def source(f):
 path=D+'frames/%04d.png'%f
 while True:
  try:
   with open(path,'rb') as stream:
    stream.seek(-12,2)
    if stream.read()[4:8]!=b'IEND':time.sleep(.3);continue
   return Image.open(path).convert('RGB')
  except (OSError,ValueError,SyntaxError):time.sleep(.35)
def clamp(v):return min(1,max(0,v))
def blend(a,b,t):return a+(b-a)*t
def bez(t):return ease(clamp(t))
def fit(txt,size,maxw,weight):
 while font(size,weight).getlength(txt)>maxw:size-=1
 return font(size,weight)
def spaced(d,p,txt,size,color,tracking=3):
 x,y=p;ft=font(size)
 for ch in txt:
  d.text((x,y),ch,font=ft,fill=color,anchor='lm');x+=ft.getlength(ch)+tracking
def gradient():
 a=np.zeros((H,1),dtype=np.uint8)
 for y in range(300,1620):a[y,0]=round(255*min(bez((y-300)/102),bez((1620-y)/110)))
 return Image.fromarray(a).resize((W,H))
mask=gradient()
def frame(j,ref=None):
 m=meta[j];i=m['i'];f=m['f'];u=f/(length[i]-1);q=m['q'];p=m['p'];z=1;cx=540;cy=660
 # Editorial crops use the same camera projection as each tracked guide.
 if i==1:
  v=bez((u-.04)/.62);z=1.12+.49*v;cx=534-36*v;cy=1320-660/z
 elif i in (2,4):z=1.13+.07*bez(u);cy=660/z+30
 elif i==3:z=1.13+.06*bez(u);cx=558;cy=622
 elif i==5:z=1.13+.21*bez(u);cx=538;cy=690
 elif i==6:z=1.14-.10*bez(u);cx=548;cy=643
 elif i==7:z=1.015
 im=source(ref or m['ref']);rect=(cx-540/z,cy-660/z,cx+540/z,cy+660/z)
 im=im.transform((1080,1320),Image.Transform.EXTENT,rect,Image.Resampling.BICUBIC) if z!=1 else im
 canvas=Image.new('RGB',(W,H),navy);canvas.paste(im,(0,300),mask.crop((0,300,1080,1620)))
 d=ImageDraw.Draw(canvas)
 def xy(k,dx=0,dy=0):
  x,y=p[k];return (round(540+(x-cx)*z+dx),round(960+(y-cy)*z+dy))
 def line(pts,w=6,color=mint):
  d.line(pts,fill=ink,width=w+5,joint='curve');d.line(pts,fill=color,width=w,joint='curve')
 def ring(pt,r=24,color=mint,w=5):
  x,y=pt
  for R,col,ww in [(r+2,ink,w+4),(r,color,w)]:d.ellipse((x-R,y-R,x+R,y+R),outline=col,width=ww)
 def dot(pt,r=9):
  x,y=pt;d.ellipse((x-r,y-r,x+r,y+r),fill=mint,outline=ink,width=2)
 def arrow(a,b,w=7):
  x,y=b;th=math.atan2(y-a[1],x-a[0]);heads=[(round(x-26*math.cos(th+k)),round(y-26*math.sin(th+k))) for k in [-.59,.59]]
  line([a,b],w);line([heads[0],b,heads[1]],w)
 def tag(x,y,txt):
  ft=font(30);w=round(ft.getlength(txt))+38;d.rounded_rectangle((x-w/2,y-28,x+w/2,y+28),radius=13,fill=ink,outline=mint,width=2);d.text((x,y-1),txt,font=ft,anchor='mm',fill=mint)
 def guide(a,b,x,y,txt):
  line([a,b],4);dot(a);tag(x,y,txt)
 if i==1:
  foot=xy('sole',0,-3);pad=xy('pad')
  if f>6:
   x,y=foot;line([(x-71,y+11),(x+76,y+11)],6);guide((x+75,y+11),(x+151,y-64),x+215,y-79,'Pies firmes')
  if f>39:
   x,y=pad;ring(pad,43);guide((x-33,y-31),(x-105,y-117),x-148,y-137,'Rodillos')
 elif i==2:
  l=xy('hand.L');r=xy('hand.R');pulse=round(4*math.sin(f*.11))
  for a in [l,r]:ring(a,52+pulse)
  y=l[1]-90;line([(l[0],y+12),(l[0],y),(r[0],y),(r[0],y+12)],4);tag(540,y,'Agarre en pronación')
 elif i==3:
  a=xy('hip',150,-12);b=xy('neck',150,8)
  for y in range(b[1],a[1],26):d.line([(a[0],y),(a[0],y+12)],fill=dim,width=3)
  line([a,b],6);dot(a);dot(b);tag(min(912,b[0]+25),b[1]-55,'Tronco estable')
 elif i==4:
  for k,s in [('elbow.L',-1),('elbow.R',1)]:
   x,y=xy(k);ring((x,y),35);x+=s*85;arrow((x,y-66),(x-s*17,y+68))
 elif i==5:
  a=xy('bar');ring(a,34);x,y=a;guide((x-24,y-24),(x-135,y-132),max(162,x-192),y-151,'Pecho alto')
 elif i==6:
  x,y=xy('bar');arrow((x-125,y+88),(x-125,y-75));tag(x-196,y+148,'Sube despacio')
 # Header and coaching line
 phase=['TÉCNICA DE ESPALDA','PREPARACIÓN','PREPARACIÓN','POSTURA','TIRÓN','FINAL DEL TIRÓN','RETORNO','EN MOVIMIENTO'][i]
 d.rounded_rectangle((70,102,80,139),5,fill=gold);spaced(d,(102,119),phase,28,gold)
 d.text((1006,120),('%02d / 06'%i) if 0<i<7 else 'ORANGE TITAN',font=font(27),anchor='rm',fill=dim)
 title=titles[i];d.text((65,224),title,font=fit(title,94,944,'Black'),anchor='lm',fill=white)
 lines=[('La postura y el recorrido','paso a paso.'),('Pies apoyados y muslos sujetos','bajo los rodillos.'),('Palmas hacia delante. Separa las manos','un poco más que los hombros.'),('Eleva el pecho y mantén una ligera','inclinación hacia atrás.'),('Guía los codos hacia abajo mientras','la barra pasa por delante de la cara.'),('Acerca la barra a la parte alta del pecho','sin echar el cuerpo más atrás.'),('Extiende los brazos poco a poco.','Evita que las placas caigan de golpe.'),('Mantén los pies firmes y el tronco estable','durante todo el recorrido.')][i]
 if i==7:
  word='Prepárate' if f<28 else 'Tira hacia abajo' if f<67 else 'Pausa breve' if f<82 else 'Vuelve con control' if f<151 else 'Brazos extendidos'
  lines=(word,'Pies firmes y tronco estable.')
 for k,txt in enumerate(lines):
  d.text((540,1637+72*k),txt,font=fit(txt,57 if not (i==7 and k==0) else 65,935,'Bold'),anchor='mm',fill=mint if i==7 and k==0 else white)
 for ix in range(8):
  x=72+ix*118;d.rounded_rectangle((x,1812,x+107,1819),3,fill=(49,65,77));v=1 if ix<i else u if ix==i else 0
  if v>.018:d.rounded_rectangle((x,1812,x+round(107*v),1819),3,fill=gold)
 return canvas
if __name__=='__main__':
 if 'proof' in sys.argv:
  for i in range(8):
   j=starts[i]+length[i]//2;frame(j).resize((324,576)).save(D+'proof%d.png'%i)
 else:
  for j in range(total):
   sys.stdout.buffer.write(frame(j).tobytes())
   if j%48==0:print(j,flush=True,file=sys.stderr)
