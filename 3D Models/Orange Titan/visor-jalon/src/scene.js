import * as T from 'three';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';

export function url(name){return window.files?.[name]||name}
async function load(file,types){
 const resp=await fetch(url(file+'.gz'));
 if(!resp.ok)throw Error('No se pudo cargar '+file);
 const buf=await new Response(resp.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 const data=new DataView(buf),obj={};let offset=0;
 while(offset<buf.byteLength){
  const n=data.getUint32(offset,true);offset+=4;
  const [name,sizes]=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,offset,n)));offset+=n;
  obj[name]=sizes.map((len,i)=>{const Type=types[i]||Float32Array;const start=offset;offset+=len*Type.BYTES_PER_ELEMENT;return new Type(buf.slice(start,offset))});
 }
 return obj
}
const rad=Math.PI/180, V=T.Vector3;
export async function build(canvas,onMove){
 const renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'});
 renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=.96;
 renderer.shadowMap.enabled=true;
 const gl=renderer.getContext(),info=gl.getExtension('WEBGL_debug_renderer_info'),soft=info&&/swiftshader|llvmpipe/i.test(gl.getParameter(info.UNMASKED_RENDERER_WEBGL));
 renderer.localClippingEnabled=true;renderer.shadowMap.type=soft?T.BasicShadowMap:T.PCFSoftShadowMap;
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(36,1,.032,48);
 camera.up.set(0,0,1);
 const controls=new OrbitControls(camera,canvas);
 controls.minDistance=.6;controls.maxDistance=7.6;controls.maxPolarAngle=1.69;controls.minPolarAngle=.14;controls.enableDamping=true;controls.dampingFactor=.15;controls.rotateSpeed=.66;controls.zoomSpeed=.94;
 const center=new V(0,-.87,1.09);controls.target.copy(center);
 scene.background=new T.Color('#14171c');scene.fog=new T.FogExp2(0x15181d,.103);
 const pm=new T.PMREMGenerator(renderer),env=new RoomEnvironment();
 scene.environment=pm.fromScene(env,.04).texture;env.dispose();pm.dispose();scene.environmentIntensity=.43;
 const hemi=new T.HemisphereLight(0xfff4e7,0x939eb7,.84);hemi.position.set(0,0,5);scene.add(hemi);
 function light(col,p,x,y,z){const l=new T.DirectionalLight(col,p);l.position.set(x,y,z);l.target.position.copy(center);scene.add(l,l.target);return l}
 const key=light(0xffebdc,2.28,-3,1.2,5.6);light(0xfff8ec,1.63,2,-3.3,3.8);light(0xc8ddff,.57,-2,-4,2.5);
 key.castShadow=true;key.shadow.mapSize.set(soft?512:1024,soft?512:1024);Object.assign(key.shadow.camera,{left:-1.85,right:1.85,top:1.85,bottom:-1.85,near:.2,far:10});key.shadow.normalBias=.007;key.shadow.bias=-.00016;
 const rigid=[Float32Array,Int8Array,Uint8Array,Uint32Array];
 const [bodyData,animation,machine,gym,lod]=await Promise.all([load('body',[Uint32Array,Uint8Array,Uint8Array,Uint8Array,Float32Array]),load('animation',[Float32Array,Int16Array,Float32Array]),load('machine',rigid),load('gym',rigid),soft?load('lod',[Uint32Array]):null]);
 const [mean,basis,coeff]=animation.motion,[indices,kind,red,green,lights]=bodyData.skin;
 const geo=new T.BufferGeometry(),pos=mean.slice(),rgb=new Float32Array(pos.length),skinMat=new T.MeshStandardMaterial({vertexColors:true,roughness:.65,fog:false,side:T.DoubleSide});
 const attr=(name,array,size,norm=false)=>new T.BufferAttribute(array,size,norm);
 geo.setIndex(attr('',indices,1));geo.setAttribute('position',attr('',pos,3).setUsage(T.DynamicDrawUsage));geo.setAttribute('color',attr('',rgb,3).setUsage(T.DynamicDrawUsage));
 const fullIndex=geo.index,lower=soft?attr('',lod.skin[0],1):null;
 const body=new T.Mesh(geo,skinMat);body.castShadow=body.receiveShadow=true;body.frustumCulled=false;scene.add(body);
 const stage=new T.Group(),room=new T.Group(),rigs=[];scene.add(stage,room);
 const material=new T.MeshStandardMaterial({vertexColors:true,roughness:.38,metalness:.4,fog:false,side:T.DoubleSide});
 const hands=new T.MeshStandardMaterial({vertexColors:true,roughness:.65,fog:false,side:T.DoubleSide});
 const barrier=new T.Plane(),background=new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide,clippingPlanes:[barrier]});
 const floorMat=new T.MeshLambertMaterial({vertexColors:true});
 for(const [data,holder] of [[machine,stage],[gym,room]]){
  for(const [name,[p,n,c,idx]] of Object.entries(data)){
   const g=new T.BufferGeometry(),isGym=holder===room,isHand=/Agarre|Unión/.test(name),floor=name==='g01',colors=new Float32Array(p.length);
   for(let j=0;j<p.length/3;j++)for(let k=0;k<3;k++){
    let f=(c[j*4+k]/255)**2;
    if(isGym)f*=floor?[.47,.5,.56][k]:.42;
    else if(isHand&&c[j*4]>145)f=[.68,.284,.142][k];
    else if(!isHand)f*=1.1;
    colors[j*3+k]=f;
   }
   g.setIndex(attr('',idx,1));g.setAttribute('position',attr('',p,3));g.setAttribute('normal',attr('',n,3,true));g.setAttribute('color',attr('',colors,3));
   const mesh=new T.Mesh(g,floor?floorMat:isGym?background:isHand?hands:material);
   mesh.name=name;mesh.castShadow=!isGym;mesh.receiveShadow=floor||!isGym;holder.add(mesh);
   if(animation[name]){
    const [mat]=animation[name];mesh.matrixAutoUpdate=false;rigs.push([mesh,mat]);
   }
   if(floor)scene.add(mesh)
  }
 }
 const blob=document.createElement('canvas');blob.width=blob.height=128;
 const ctx=blob.getContext('2d'),gradient=ctx.createRadialGradient(64,64,0,64,64,64);
 gradient.addColorStop(0,'rgba(0,0,0,.84)');gradient.addColorStop(.55,'rgba(0,0,0,.45)');gradient.addColorStop(1,'rgba(0,0,0,0)');ctx.fillStyle=gradient;ctx.fillRect(0,0,128,128);
 const shade=new T.MeshBasicMaterial({map:new T.CanvasTexture(blob),transparent:true,depthWrite:false,opacity:.88});
 for(const [x,y,w,h] of [[0,-.6,1.65,3.3],[0,-.05,1.4,1.2],[0,-1.23,.84,.9],[-.21,-.74,.35,.55],[.21,-.74,.35,.55]]){
  const m=new T.Mesh(new T.PlaneGeometry(w,h),shade);m.position.set(x,y,.021);scene.add(m)
 }
 const palette=[[.68,.284,.142],[.015,.014,.017],[.019,.02,.023],[.016,.016,.02],[.009,.008,.01],[.065,.058,.052]];
 let dirty=true,last=-1,forced=true,tween=null;
 const ghost=material.clone();ghost.transparent=true;ghost.opacity=.1;ghost.depthWrite=false;ghost.side=T.FrontSide;
 const upright=stage.children.filter(m=>/Control de recorrido|Carga móvil|Cable de carga|Roldana/.test(m.name));
 const modes=coeff.length/1112;
 function update(t){
  const frame=Math.min(1111,Math.max(0,Math.floor(t*24+.0001)));
  if(frame===last)return;
  let changed=last<0;
  for(let i=0;i<modes;i++)if(coeff[modes*frame+i]!==coeff[modes*last+i])changed=true;
  if(changed){
   pos.set(mean);
   for(let b=0;b<modes;b++){
    const scale=coeff[frame*modes+b],offset=b*pos.length;
    for(let i=0;i<pos.length;i++)pos[i]+=basis[offset+i]*scale;
   }
   geo.attributes.position.needsUpdate=true;geo.setIndex(fullIndex);geo.computeVertexNormals();if(soft)geo.setIndex(lower);
  }
  const changeLight=last<0||lights[frame*2]!==lights[last*2]||lights[frame*2+1]!==lights[last*2+1];if(changeLight){
   const warn=lights[frame*2],glow=lights[frame*2+1];
   for(let i=0;i<kind.length;i++){
    const q=palette[kind[i]],r=red[i]/255*warn,b=green[i]/255*glow,a=1-r-b;
    rgb[i*3]=q[0]*a+1.23*r+.026*b;rgb[i*3+1]=q[1]*a+.01*r+.89*b;rgb[i*3+2]=q[2]*a+.04*r+.19*b;
   }
   geo.attributes.color.needsUpdate=true;
  }
  for(const [obj,mat] of rigs){obj.matrix.fromArray(mat,frame*16).transpose();obj.matrixWorldNeedsUpdate=true}
  last=frame;dirty=dirty||changed||changeLight
 }
 function distance(){return Math.max(innerHeight<561?5.84:5.26,Math.min(7.55,3.06/camera.aspect))}
 const angles={free:-126,side:-90,back:-180,front:-44};
 function go(view,instant=false){
  const d=camera.position.clone().sub(controls.target),to=angles[view]*rad,from=Math.atan2(d.x,d.y),angle=from+Math.atan2(Math.sin(to-from),Math.cos(to-from));
  tween={start:performance.now(),from,angle,e:Math.asin(d.z/d.length())||0,r:d.length(),target:controls.target.clone(),view};
  if(instant)advance(1);dirty=true
 }
 function advance(u){
  const v=tween,part=u*u*(3-2*u),a=T.MathUtils.lerp(v.from,v.angle,part),e=T.MathUtils.lerp(v.e,v.view==='free'?.155:.08,part),r=T.MathUtils.lerp(v.r,distance()*(v.view==='free'?1:.81),part);
  controls.target.lerpVectors(v.target,v.view==='free'?(camera.aspect<.82?new V(0,-.655,1.05):center):new V(0,-1.1,1.04),part);
  camera.position.set(Math.sin(a)*Math.cos(e),Math.cos(a)*Math.cos(e),Math.sin(e)).multiplyScalar(r).add(controls.target);
  if(u>=1)tween=null;
 }
 function clampCam(){
  controls.target.x=T.MathUtils.clamp(controls.target.x,-1.3,1.3);controls.target.y=T.MathUtils.clamp(controls.target.y,-2.5,.7);controls.target.z=T.MathUtils.clamp(controls.target.z,.06,2.45);camera.position.z=Math.max(.08,camera.position.z)
 }
 controls.addEventListener('start',()=>{tween=null;onMove()});controls.addEventListener('change',()=>dirty=true);
 function resize(){
  camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setPixelRatio(Math.min(soft?1:1.75,devicePixelRatio,Math.sqrt((soft?940000:2400000)/(innerWidth*innerHeight))));renderer.setSize(innerWidth,innerHeight,false);
  dirty=true
 }
 resize();go('free',true);controls.update();update(0);
 addEventListener('resize',()=>{const r=distance();resize();camera.position.sub(controls.target).multiplyScalar(distance()/r).add(controls.target)});
 return {go,zoom(f){if(tween)advance(1);camera.position.sub(controls.target).multiplyScalar(f).add(controls.target);dirty=true},gym(v){room.visible=v;dirty=true},tick(t){
   update(t);if(tween)advance(Math.min(1,(performance.now()-tween.start)/550));clampCam();controls.update();
   if(dirty||forced){
    const toward=camera.getWorldDirection(new V());toward.z=0;toward.normalize();
    barrier.setFromNormalAndCoplanarPoint(toward,center.clone().addScaledVector(toward,-1.23));
    const obscured=toward.y<-.837&&camera.position.y>-.36;
    for(const tower of upright){tower.material=obscured?ghost:material;tower.castShadow=!obscured}
    renderer.render(scene,camera);dirty=forced=false
   }
 }}
}
