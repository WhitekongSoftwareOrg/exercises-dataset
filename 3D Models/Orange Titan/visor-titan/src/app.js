import * as T from 'three';
const $=q=>document.querySelector(q),all=q=>[...document.querySelectorAll(q)],canvas=$('canvas'),loading=$('#loading'),poster=$('#poster'),seek=$('#seek'),play=$('#play'),D=Math.PI/180;
const icons={orbit:'<ellipse cx="12" cy="12" rx="10" ry="4"/><ellipse cx="12" cy="12" rx="4" ry="10" transform="rotate(30 12 12)"/>',zoom:'<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M7 10h6m-3-3v6"/>',move:'<path d="M12 2v20M2 12h20M9 5l3-3 3 3M5 9l-3 3 3 3m14-6 3 3-3 3m-10 4 3 3 3-3"/>',info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v.2"/>',reset:'<path d="M3 11a9 9 0 1 1 2 7M3 4v7h7"/>',full:'<path d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/>',exit:'<path d="M9 3v6H3m12-6v6h6m0 6h-6v6m-6 0v-6H3"/>',pause:'<path stroke-width="4" d="M8 5v14M16 5v14"/>',play:'<path fill="currentColor" d="M6 4l13 8-13 8z"/>',close:'<path d="m5 5 14 14M19 5 5 19"/>'};
function icon(el,n){el.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icons[n]+'</svg>'}
all('[data-icon]').forEach(e=>icon(e,e.dataset.icon));$('#info').onclick=()=>$('dialog').showModal();
const settings={'0285':[28,6,.25],'0334':[12,3.5,.5],'0043':[50,4,.5]};
let id='0285',phase=.25,playing=true,rate=1,az=-28*D,el=.07,zoom=1,pan=new T.Vector3(),dirty=true,mesh,renderer,bg,material,serial=0,scene=new T.Scene(),camera=new T.PerspectiveCamera(26,1,.02,100),last=0,active,ready=false;
camera.up.set(0,0,1);
const url=n=>window.inlineAssets?.[n]||'assets/'+n;
async function bytes(n){let r=await fetch(url(n));if(!r.ok)throw Error(n+' '+r.status);return new Uint8Array(await r.arrayBuffer())}
async function unzip(n){let b=await bytes(n);return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())}
const cameraVS=`varying vec3 ray;uniform mat4 invProj,camWorld;void main(){gl_Position=vec4(position.xy,1.,1.);ray=mat3(camWorld)*(invProj*vec4(position.xy,1.,1.)).xyz;}`;
const cameraFS=`varying vec3 ray;uniform sampler2D px,nx,py,ny,pz,nz;uniform float turn;
vec3 room(vec3 d){
 vec3 a=abs(d);vec2 uv;
 if(a.x>=a.y&&a.x>=a.z){uv=vec2(-sign(d.x)*d.y,d.z)/a.x*.5+.5;return d.x>0.?texture2D(px,uv).rgb:texture2D(nx,uv).rgb;}
 if(a.y>=a.z){uv=vec2(sign(d.y)*d.x,d.z)/a.y*.5+.5;return d.y>0.?texture2D(py,uv).rgb:texture2D(ny,uv).rgb;}
 uv=vec2(-sign(d.z)*d.x,d.y)/a.z*.5+.5;return d.z>0.?texture2D(pz,uv).rgb:texture2D(nz,uv).rgb;
}
float oval(vec2 p,vec2 c,vec2 s){vec2 q=(p-c)/s;return exp(-dot(q,q));}
void main(){
 vec3 d=normalize(ray);vec3 c=cameraPosition;float b=dot(c.xy,d.xy),a=dot(d.xy,d.xy);
 float wall=(-b+sqrt(max(0.,b*b-a*(dot(c.xy,c.xy)-24.01))))/max(a,.000001);
 if(wall<=0.)wall=1000.;float floorT=d.z<0.?-c.z/d.z:1000.;float roof=d.z>0.?(6.3-c.z)/d.z:1000.;
 float t=min(wall,min(floorT,roof));vec3 p=c+d*t;vec3 v=p-vec3(0.,0.,1.32);
 v.xy=mat2(cos(turn),sin(turn),-sin(turn),cos(turn))*v.xy;
 vec3 col=room(v);float shade=0.;
 if(floorT<=wall){
  shade=.21*oval(p.xy,vec2(.03,.07),vec2(.49,.29))+.15*oval(p.xy,vec2(.29,.39),vec2(.41,.44));
  for(int j=0;j<2;j++){float s=j==0?1.:-1.;vec2 q=p.xy-vec2(s*.208,-.013);q.x+=s*.1*q.y;
   shade+=.55*oval(q,vec2(0.,-.015),vec2(.056,.136))+.31*oval(q,vec2(0.),vec2(.10,.19));}
 }
 col*=1.-min(shade,.86);gl_FragColor=vec4(col,1.);
}`;
const vs=`attribute vec3 pB,nA,nB;attribute vec4 lA,lB;attribute float aoA,aoB,kind;uniform float blend;
varying vec3 P,N;varying vec4 light;varying float ao,matID;
void main(){P=mix(position,pB,blend)/12000.;N=normalize(mix(nA,nB,blend));light=mix(lA,lB,blend)/63.;ao=mix(aoA,aoB,blend)/63.;matID=kind;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}`;
const fs=`precision highp sampler3D;uniform sampler3D lut;uniform vec3 pos[4],power[4],axis[4],skin;uniform float radius[4];varying vec3 P,N;varying vec4 light;varying float ao,matID;
float noise(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.54);}
void main(){
 int m=int(matID+.5);bool metal=m>=7;vec3 base=m==0?skin:m==7?vec3(.39,.42,.45):m==8?vec3(.9,.48,.06):m==9?vec3(.065,.075,.09):m==6?vec3(.021,.026,.034):m==5?vec3(.022):vec3(.008,.009,.011);
 vec3 n=normalize(N),v=normalize(cameraPosition-P);if(!gl_FrontFacing)n=-n;
 if(metal||m==6){vec3 flatN=normalize(cross(dFdx(P),dFdy(P)));if(dot(flatN,n)>.45)n=normalize(mix(n,flatN,.65));}
 float rough=m==0?.54:metal?.26:m==6?.47:.68;
 vec3 col=base*(.10+.16*max(n.z,0.))*ao*ao;
 vec3 f0=metal?base*.75:vec3(m==0?.025:.024);
 for(int i=0;i<4;i++){
  vec3 l=pos[i]-P;float d2=dot(l,l);l=normalize(l);float facing=max(dot(l,axis[i]),0.);
  float soft=radius[i]/sqrt(d2);float nd=dot(n,l);float diffuse=smoothstep(-soft,soft,nd)*max(nd,0.)+.19*soft*exp(-abs(nd)/max(soft,.01));
  vec3 h=normalize(l+v);float nh=max(dot(n,h),0.);float nv=max(dot(n,v),.05);
  float a2=pow(rough,4.)+soft*soft*.20;float den=nh*nh*(a2-1.)+1.;float spec=a2/(den*den*4.*max(nv,.27));
  vec3 F=f0+(1.-f0)*pow(1.-max(dot(v,h),0.),5.);
  col+=power[i]*facing/(9.8696*d2)*light[i]*(base*(metal?.26:1.)*diffuse+F*spec*smoothstep(-soft,soft,nd));
 }
 col*=mix(.48,1.,ao);if(metal)col+=base*(.08+.36*pow(1.-abs(n.z),4.))*ao;
 vec3 coord=clamp(log2(1.+max(col,vec3(0.))*128.)/12.,0.,1.);
 vec3 rgb=texture(lut,(coord*47.+.5)/48.).rgb;
 gl_FragColor=vec4(rgb+(noise(gl_FragCoord.xy)-.5)*.006,1.);
}`;
const U=v=>({value:v}),vec=a=>new T.Vector3(...a);
async function setup(){
 renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'});renderer.debug.onShaderError=(gl,p,v,f)=>{console.error(gl.getProgramInfoLog(p),gl.getShaderInfoLog(v),gl.getShaderInfoLog(f));fail('El navegador no ha podido dibujar el modelo 3D.')};
 let loader=new T.TextureLoader(),faces=await Promise.all(Array.from({length:6},(_,i)=>loader.loadAsync(url('room'+i+'.webp'))));
 let uniforms={invProj:U(camera.projectionMatrixInverse),camWorld:U(camera.matrixWorld),turn:U(0)};
 ['px','nx','py','ny','pz','nz'].forEach((n,i)=>uniforms[n]=U(faces[i]));
 bg=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({vertexShader:cameraVS,fragmentShader:cameraFS,uniforms,depthWrite:false,depthTest:false}));bg.frustumCulled=false;bg.renderOrder=-10;scene.add(bg);
 let lut=new T.Data3DTexture(await bytes('agx.bin'),48,48,48);lut.minFilter=lut.magFilter=T.LinearFilter;lut.needsUpdate=true;
 material=new T.ShaderMaterial({vertexShader:vs,fragmentShader:fs,side:T.DoubleSide,uniforms:{lut:U(lut),blend:U(0),pos:U([]),axis:U([]),power:U([]),radius:U([]),skin:U(new T.Vector3())}});
 resize();new ResizeObserver(resize).observe($('#stage'));requestAnimationFrame(tick)
}
const cache=new Map();
async function model(key){
 let meta=JSON.parse(new TextDecoder().decode(await bytes(key+'.json'))),done=0,total=meta.chunks.reduce((s,c)=>s+c[1],0);
 let parts=await Promise.all(meta.chunks.map(async ([name,size])=>{let b=await unzip(name);done+=size;if(id===key)loading.textContent='Cargando modelo 3D · '+Math.round(done/total*100)+' %';return b}));
 let first=parts[0], [n,nt,count]=new Uint32Array(first.buffer,0,3),tri=new Uint32Array(first.buffer,12,nt).slice(),kind=first.slice(12+4*nt,12+4*nt+n),last=new Uint8Array(n*14),poses=[];
 parts.forEach((b,j)=>{for(let off=j?0:12+4*nt+n;off<b.length;off+=14*n){
  for(let i=0;i<last.length;i++)last[i]+=b[off+i];
  let p=new Int16Array(3*n),normal=new Int8Array(3*n),light=new Uint8Array(4*n),ao=last.slice(13*n);
  for(let i=0;i<n;i++){for(let c=0;c<3;c++){p[3*i+c]=last[2*c*n+i]|(last[(2*c+1)*n+i]<<8);normal[3*i+c]=last[(6+c)*n+i]}for(let c=0;c<4;c++)light[4*i+c]=last[(9+c)*n+i]}
  poses.push({p,normal,light,ao});
 }});
 if(poses.length!==count)throw Error('Captura incompleta');return {meta,tri,kind,poses,n}
}
function display(data){
 if(mesh){scene.remove(mesh);mesh.geometry.dispose()}
 active=data;let g=new T.BufferGeometry(),n=data.n;g.setIndex(new T.BufferAttribute(data.tri,1));g.setAttribute('kind',new T.BufferAttribute(data.kind,1));
 for(let name of ['position','pB','nA','nB','lA','lB','aoA','aoB']){
  let C=name.startsWith('p')?Int16Array:name[0]==='n'?Int8Array:Uint8Array,size=name[0]==='l'?4:name[0]==='a'?1:3;
  g.setAttribute(name,new T.BufferAttribute(new C(n*size),size).setUsage(T.DynamicDrawUsage))
 }
 let u=material.uniforms,L=data.meta.lights;u.pos.value=L.map(l=>vec(l.p));u.axis.value=L.map(l=>vec(l.matrix.map(r=>r[2])));u.power.value=L.map(l=>vec(l.color).multiplyScalar(l.energy));u.radius.value=L.map(l=>Math.sqrt(l.size[0]*l.size[1])/2);u.skin.value=vec(data.meta.skin);
 mesh=new T.Mesh(g,material);mesh.frustumCulled=false;scene.add(mesh);bg.material.uniforms.turn.value=(settings[id][0]-28)*D;ready=dirty=true;poster.hidden=loading.hidden=true
}
function pose(){
 let alt=id==='0285',side=alt&&phase>=.5?1:0,t=phase*(alt?2:1)-side,h=active.meta.steps,x=Math.min(h,Math.max(0,(1-Math.abs(t*2-1))*h)),a=Math.min(h-1,Math.floor(x)),b=a+1;
 material.uniforms.blend.value=x-a;if(side){a=a?a+h:0;b+=h}
 if(mesh.userData.a===a&&mesh.userData.b===b)return;mesh.userData={a,b};
 for(let [key,ix,field] of [['position',a,'p'],['pB',b,'p'],['nA',a,'normal'],['nB',b,'normal'],['lA',a,'light'],['lB',b,'light'],['aoA',a,'ao'],['aoB',b,'ao']]){
  let attr=mesh.geometry.attributes[key];attr.array.set(active.poses[ix][field]);attr.needsUpdate=true
 }
}
function fail(msg){ready=false;loading.hidden=false;poster.hidden=false;loading.textContent=msg}
async function choose(key){
 let token=++serial;id=key;ready=false;phase=settings[key][2];reset();poster.src=url(key+'.webp');poster.hidden=loading.hidden=false;loading.textContent='Cargando modelo 3D…';
 all('[data-id]').forEach(e=>e.setAttribute('aria-pressed',e.dataset.id===key));updateTime();
 try{await init;if(!cache.has(key))cache.set(key,model(key));let data=await cache.get(key);if(token===serial)display(data)}
 catch(e){cache.delete(key);console.error(e);if(token===serial)fail('No se pudo cargar el modelo. Comprueba que WebGL 2 esté activo y vuelve a seleccionar el ejercicio.')}
}
function resize(){let {clientWidth:w,clientHeight:h}=canvas;if(!w||!h)return;renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.7,1750/Math.max(w,h)));renderer.setSize(w,h,false);camera.aspect=w/h;dirty=true}
function view(){
 let h=canvas.clientHeight,short=h<480,margin=short?100:Math.min(190,h*.30),span=Math.max(2.12*h/(h-margin),2.27/camera.aspect)/zoom;
 camera.fov=2*Math.atan(span/10.9)/D;camera.updateProjectionMatrix();let target=vec([0,-.045,.95]).add(pan);camera.position.set(Math.sin(az)*Math.cos(el),-Math.cos(az)*Math.cos(el),Math.sin(el)).multiplyScalar(5.45).add(target);camera.lookAt(target);
 camera.setViewOffset(canvas.clientWidth,h,0,short?0:Math.min(23,h*.035),canvas.clientWidth,h);
 all('[data-angle]').forEach(e=>e.setAttribute('aria-pressed',Math.cos(az+Number(e.dataset.angle)*D)>.9999))
}
function format(t){return t.toFixed(1).replace('.',',')+' s'}
function updateTime(){let dur=settings[id][1];$('#time').textContent=format(phase*dur);$('#duration').textContent=format(dur);seek.value=Math.round(phase*1000);seek.style.setProperty('--progress',seek.value/10+'%');seek.setAttribute('aria-valuetext',format(phase*dur))}
function tick(now){requestAnimationFrame(tick);let dt=Math.min(.10,(now-last)/1000);last=now;if(!ready||document.hidden)return;
 if(playing){phase=(phase+dt*rate/settings[id][1])%1;dirty=true}
 if(dirty){view();pose();updateTime();renderer.render(scene,camera);dirty=false}
}
function reset(){az=-settings[id][0]*D;el=.07;zoom=1;pan.set(0,0,0);dirty=true}
function toggle(on){playing=on;icon(play,on?'pause':'play');play.title=on?'Pausar':'Reproducir';play.setAttribute('aria-label',play.title);dirty=true}
play.onclick=()=>toggle(!playing);seek.oninput=()=>{toggle(false);phase=Number(seek.value)/1000;updateTime()};$('#speed').onchange=e=>rate=Number(e.target.value);
all('[data-id]').forEach(e=>e.onclick=()=>choose(e.dataset.id));all('[data-angle]').forEach(e=>e.onclick=()=>{reset();az=-Number(e.dataset.angle)*D;el=.025});
$('#reset').onclick=reset;canvas.ondblclick=reset;$('#full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await $('#viewer').requestFullscreen()}catch{document.body.classList.toggle('expanded');resize()}};
document.onfullscreenchange=()=>{let on=!!document.fullscreenElement;icon($('#full'),on?'exit':'full');$('#full').title=on?'Salir de pantalla completa':'Pantalla completa';$('#full').setAttribute('aria-label',$('#full').title);resize()};
function rotate(x,y){az-=x*.007;el=T.MathUtils.clamp(el+y*.006,-.15,1.28);dirty=true}
function magnify(f){zoom=T.MathUtils.clamp(zoom*f,.68,3.8);dirty=true}
function move(x,y){let v=2*5.45*Math.tan(camera.fov*D/2)/canvas.clientHeight;pan.addScaledVector(new T.Vector3().setFromMatrixColumn(camera.matrixWorld,0),-x*v).addScaledVector(new T.Vector3().setFromMatrixColumn(camera.matrixWorld,1),y*v);pan.clampLength(0,1.3);dirty=true}
let points=new Map();const pair=()=>{let [a,b]=points.values();return [(a.x+b.x)/2,(a.y+b.y)/2,Math.max(1,a.distanceTo(b))]};
canvas.oncontextmenu=e=>e.preventDefault();canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);points.set(e.pointerId,new T.Vector2(e.clientX,e.clientY))};
canvas.onpointermove=e=>{let p=points.get(e.pointerId);if(!p)return;let dx=e.clientX-p.x,dy=e.clientY-p.y,old=points.size===2?pair():null;p.set(e.clientX,e.clientY);if(old){let q=pair();move(q[0]-old[0],q[1]-old[1]);magnify(q[2]/old[2])}else if(e.buttons===2||e.shiftKey)move(dx,dy);else rotate(dx,dy)};
canvas.onlostpointercapture=canvas.onpointercancel=e=>points.delete(e.pointerId);canvas.addEventListener('wheel',e=>{e.preventDefault();magnify(Math.exp(-.0014*e.deltaY*(e.deltaMode===1?18:1)))},{passive:false});
document.addEventListener('keydown',e=>{if($('dialog').open||e.target.matches('select,input'))return;if(e.code==='Space'&&!e.target.matches('button')){e.preventDefault();toggle(!playing)}else if(e.key.toLowerCase()==='r')reset();else if(e.key.startsWith('Arrow')){e.preventDefault();rotate(({ArrowLeft:15,ArrowRight:-15})[e.key]||0,({ArrowUp:13,ArrowDown:-13})[e.key]||0)}});
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();fail('Se ha perdido la conexión gráfica. Recarga la página para continuar.')});
const init=setup();choose(id);
