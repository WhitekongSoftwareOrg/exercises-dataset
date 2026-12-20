"use strict";
const $=id=>document.getElementById(id);
const canvas=document.querySelector("canvas"), video=document.querySelector("video");
const gl=canvas.getContext("webgl2",{antialias:true,alpha:false});
const maxBufferSide=gl?gl.getParameter(gl.MAX_RENDERBUFFER_SIZE):1;
const waiting=new Map(), blobs=new Map();
window.recibir=(id,base64)=>{const bytes=Uint8Array.from(atob(base64),c=>c.charCodeAt(0));
 const data=new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
 blobs.set(id,data);waiting.get(id)?.(data);waiting.delete(id);};
function load(id){
 if(blobs.has(id))return blobs.get(id);
 return new Promise((ok,fail)=>{waiting.set(id,ok);const s=document.createElement("script");s.src="visor/"+id+".js";s.onerror=()=>fail(Error("Archivo inaccesible: "+id));document.body.append(s);});
}
let pg,bg,vao,empty,num,active,track,mode="3D",paused=false,play=0,prev=0,yaw=0,pitch=0,zoom=1,revision=0,ready=false,filter="Todos";
let baseVertices,vertexBuffer,currentCorrection=null;
function program(v,f){const p=gl.createProgram();for(const [src,type] of [[v,gl.VERTEX_SHADER],[f,gl.FRAGMENT_SHADER]]){
 const sh=gl.createShader(type);gl.shaderSource(sh,"#version 300 es\nprecision highp float;precision highp int;\n"+src);gl.compileShader(sh);
 if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));gl.attachShader(p,sh);}
 gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
const titanIds=new Set(["0032","0585","0576","0739","0662"]);
let titan=null, titanGuide=null, roomReady;
const gymScenes={"0032":5,"0662":5,"0585":1,"0576":2,"0739":3,"9286":4};
let atletaTexture, femaleBody;
const femaleMeshes=new Map();
for(const row of catalogo)if(row.atleta)gymScenes[row.id]=5;
function loadRoom(){
 if(!roomReady)roomReady=new Promise((resolve,reject)=>{
  const script=document.createElement("script");
  script.src="visor/gimnasio.js";
  script.onerror=()=>reject(Error("No se pudo cargar el gimnasio"));
  script.onload=()=>resolve(window.gimnasioDO);
  document.body.append(script);
 }).then(faces=>Promise.all(faces.map(async(url,i)=>{
  const img=new Image();img.src=url;await img.decode();
  gl.activeTexture(gl.TEXTURE0+2+i);
  gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,img);
  for(const param of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,param,gl.CLAMP_TO_EDGE);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.useProgram(bg);
  gl.uniform1i(gl.getUniformLocation(bg,["px","nx","py","ny","pz","nz"][i]),2+i);
 })));
 return roomReady;
}
let agxTexture,shadowTexture,machineOffset,floorTexture;
function bindLighting(lut,shade){
 gl.useProgram(pg);
 gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
 if(!agxTexture){
  agxTexture=gl.createTexture();
  gl.activeTexture(gl.TEXTURE8);
  gl.bindTexture(gl.TEXTURE_3D,agxTexture);
  gl.texImage3D(gl.TEXTURE_3D,0,gl.RGBA8,48,48,48,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(lut));
  gl.texParameteri(gl.TEXTURE_3D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_3D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 }
 const [offset,frames,rows,width]=new Uint32Array(shade,0,4);
 machineOffset=offset;
 gl.activeTexture(gl.TEXTURE9);
 if(!shadowTexture)shadowTexture=gl.createTexture();
 gl.bindTexture(gl.TEXTURE_2D,shadowTexture);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,width,frames*rows,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(shade,16,width*frames*rows*4));
 if(gymScenes[active.id]===5){
   if(!floorTexture)floorTexture=gl.createTexture();
   gl.activeTexture(gl.TEXTURE11);
   gl.bindTexture(gl.TEXTURE_2D,floorTexture);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,128,128,0,gl.RED,gl.UNSIGNED_BYTE,new Uint8Array(shade,16+width*frames*rows*4));
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
   for(const param of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,param,gl.CLAMP_TO_EDGE);
   gl.activeTexture(gl.TEXTURE9);
 }
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
 gl.uniform1i(gl.getUniformLocation(pg,"shadeFrames"),frames);
 gl.uniform1i(gl.getUniformLocation(pg,"shadeRows"),rows);
}
const machines=new Map();let selectedMachine=null;
function createGeometry(buf){
 const [vertices,count]=new Uint32Array(buf,0,2);
 const target=gl.createVertexArray();gl.bindVertexArray(target);
 const vbo=gl.createBuffer(),ibo=gl.createBuffer(),data=new Float32Array(buf,8,vertices*17);
 gl.bindBuffer(gl.ARRAY_BUFFER,vbo);gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);
 gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ibo);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(buf,8+vertices*68,count),gl.STATIC_DRAW);
 for(const [name,size,offset] of [["pos",3,0],["nor",3,3],["texcoord",2,6],["kind",1,8],["joints",4,9],["weights",4,13]]){
 const loc=gl.getAttribLocation(pg,name);gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,size,gl.FLOAT,false,68,offset*4);}
 return {vao:target,count,vbo,vertices:data};
}
async function init(){
 if(!gl)throw Error("WebGL 2 no está disponible");
 pg=program(shaderModelo.vert,shaderModelo.frag);bg=program(shaderModelo.bv,fondoAtleta);gl.useProgram(bg);gl.uniform1i(gl.getUniformLocation(bg,"huella"),11);empty=gl.createVertexArray();
 const base=createGeometry(await load("malla"));vao=base.vao;num=base.count;vertexBuffer=base.vbo;baseVertices=base.vertices;
 gl.useProgram(pg);await Promise.all(window.texturasDO.slice(0,2).map((url,i)=>new Promise((ok,fail)=>{
 const img=new Image();img.onload=()=>{gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,img);gl.generateMipmap(gl.TEXTURE_2D);gl.uniform1i(gl.getUniformLocation(pg,i?"cloth":"skin"),i);ok();};img.onerror=fail;img.src=url;})));
 gl.uniform1i(gl.getUniformLocation(pg,"agx"),8);
 gl.uniform1i(gl.getUniformLocation(pg,"shadows"),9);
 ready=true;
}
function reset(){if(!active)return;const e=active.cam.eye;yaw=Math.atan2(e[0],-e[1]);pitch=Math.asin(e[2]);zoom=1;}
function render(timestamp){
 requestAnimationFrame(render);const dt=Math.min(active?.id==="0032" ? 1 : .1,(timestamp-prev)/1000);prev=timestamp;
 if(!ready||!track||!active||mode!=="3D")return;
 const guide=active.id==="0032"?pesoMuerto.tick(dt,track,canvas.clientWidth/canvas.clientHeight):null;
 if(guide)play=guide.frame;else if(!paused)play=(play+dt*active.fps)%active.frames;
 const cw=Math.max(1,canvas.clientWidth),ch=Math.max(1,canvas.clientHeight);
 const dpr=Math.min(devicePixelRatio*1.75,3,Math.sqrt(8294400/(cw*ch)),maxBufferSide/cw,maxBufferSide/ch);
 const w=Math.max(1,Math.round(cw*dpr)),h=Math.max(1,Math.round(ch*dpr));
 if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;} gl.viewport(0,0,w,h);
 const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
 const eye=[sy*cp,-cy*cp,sp],right=[cy,sy,0],up=[-sy*sp,cy*sp,cp];
 const cam=active.cam,ext=(guide?guide.extent:cam.extent[1]*Math.max(1,1.0625*h/w))/zoom;

 function place(p){gl.useProgram(p);gl.uniform1f(gl.getUniformLocation(p,"gym"),gymScenes[active.id]||0);for(const [n,v] of [["eye",eye],["upV",up],["rightV",right],["center",guide?.center||cam.center]])gl.uniform3fv(gl.getUniformLocation(p,n),v);
 gl.uniform2f(gl.getUniformLocation(p,"extent"),ext*w/h,ext);}
 gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.disable(gl.DEPTH_TEST);place(bg);gl.bindVertexArray(empty);gl.drawArrays(gl.TRIANGLES,0,3);
 place(pg);gl.enable(gl.DEPTH_TEST);gl.bindVertexArray(active.atleta?femaleBody.vao:guide?titanGuide.vao:titanIds.has(active.id)?titan.vao:vao);const idx=guide?0:Math.floor(play)*512, pose=guide?.sample||track;
 gl.uniform1f(gl.getUniformLocation(pg,"phase"),(guide?play:Math.floor(play))/active.frames);
 gl.uniform1i(gl.getUniformLocation(pg,"vertexBase"),0);
 gl.uniform1f(gl.getUniformLocation(pg,"repairElbowPaint"),active.id==="0739"?1:0);
 gl.uniform4fv(gl.getUniformLocation(pg,"rotations[0]"),pose.subarray(idx,idx+256));
 gl.uniform4fv(gl.getUniformLocation(pg,"duals[0]"),pose.subarray(idx+256,idx+512));
 if(titanIds.has(active.id)){
   // Shared body, then closed grips, then open palms for floor contact.
   const [body,gripsEnd]=titan.ranges;
   if(active.id==="0662"){
     gl.drawElements(gl.TRIANGLES,body,gl.UNSIGNED_INT,0);
     gl.drawElements(gl.TRIANGLES,titan.count-gripsEnd,gl.UNSIGNED_INT,gripsEnd*4);
   }else gl.drawElements(gl.TRIANGLES,gripsEnd,gl.UNSIGNED_INT,0);
 }else gl.drawElements(gl.TRIANGLES,selectedMachine?active.indicesCuerpo:num,gl.UNSIGNED_INT,0);
 if(selectedMachine){gl.uniform1i(gl.getUniformLocation(pg,"vertexBase"),machineOffset||0);gl.bindVertexArray(selectedMachine.vao);gl.drawElements(gl.TRIANGLES,selectedMachine.count,gl.UNSIGNED_INT,0);}
}
let drag=null;canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY];};
canvas.onpointermove=e=>{if(drag){pesoMuerto.manual();yaw-=(e.clientX-drag[0])*.009;pitch=Math.max(gymScenes[active?.id]?-.09:-1.28,Math.min(1.4,pitch+(e.clientY-drag[1])*.008));drag=[e.clientX,e.clientY];}};
canvas.onpointerup=canvas.onpointercancel=()=>drag=null;canvas.onwheel=e=>{e.preventDefault();pesoMuerto.manual();zoom=Math.max(.65,Math.min(2.7,zoom*Math.exp(-e.deltaY*.001)));};
canvas.onkeydown=e=>{if(["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"].includes(e.key)){e.preventDefault();pesoMuerto.manual();yaw+=(e.key==="ArrowLeft"?-.13:e.key==="ArrowRight"?.13:0);pitch=Math.max(gymScenes[active?.id]?-.09:-1.28,Math.min(1.4,pitch+(e.key==="ArrowUp"?.09:e.key==="ArrowDown"?-.09:0)));}};
function switchMode(next){
 mode=next;const three=next==="3D";pesoMuerto.set(three&&active?.id==="0032");canvas.hidden=!three;video.hidden=three;$("mode").textContent=three?"Ver vídeo":"Girar en 3D";$("pause").hidden=$("reset").hidden=!three;
 if(three)video.pause();else video.play().catch(()=>{});$("hint").textContent=three?"Arrastra para girar. Usa la rueda para acercarte.":active?.id==="0032"?"Guía de peso muerto en cinco pasos.":"El vídeo incluye el GIF original a la izquierda.";
}
$("mode").onclick=()=>switchMode(mode==="3D"?"vídeo":"3D");$("pause").onclick=()=>{paused=!paused;pesoMuerto.resume();$("pause").textContent=paused?"Reproducir":"Pausar";};$("reset").onclick=()=>{reset();pesoMuerto.auto();};
const reviewLink=document.createElement("a");
if(location.pathname.startsWith("/lab/")&&window.self===window.top){
 reviewLink.hidden=true;
 reviewLink.textContent="Revisar y validar";
 $("pause").parentElement.append(reviewLink);
 fetch("/api").then(r=>r.json()).then(({rows})=>{
   reviewRows=rows;
   showReviewLink(active);
 }).catch(()=>{reviewLink.hidden=true;});
}
let reviewRows=[];
function showReviewLink(row){
 const matches=reviewRows.filter(r=>r.model==="lab-"+row?.id);
 reviewLink.hidden=!matches.length;
 if(matches.length){
   const target=matches.find(r=>r.status==="pending")||matches[0];
   reviewLink.href="/#fila-"+target.row;
   reviewLink.textContent=matches.length>1?"Revisar fila "+target.row:"Revisar y validar";
 }
}
async function select(row){
 pesoMuerto.set(false);
 showReviewLink(row);
 const token=++revision;active=row;track=null;play=0;paused=false;$("pause").textContent="Pausar";reset();
 $("title").textContent=row.titulo;$("tag").textContent=row.grupo+" · "+row.id;video.src=row.id==="0032"?"mp4/guia-0032.mp4":row.video;$("mp4").href=video.src;$("ref").href=row.source;$("ref").textContent=(row.atleta||row.id==="9286")?"Ver imagen":"Abrir GIF original";$("gif").href=row.gif;
 document.querySelectorAll(".card").forEach(b=>b.setAttribute("aria-pressed",b.dataset.id===row.id));
 try{await startup;
 const useTitan=titanIds.has(row.id);
 const machineId=row.id==="0032"?"barra-guia-0032":row.maquina;
 if(row.atleta){
   const key=row.articulada?"titan-articulada":"titan-atleta";
   if(!femaleMeshes.has(key)){
     const buffer=await load(key);
     if(token!==revision)return;
     femaleMeshes.set(key,createGeometry(buffer));
   }
   femaleBody=femaleMeshes.get(key);
 }
 if((row.atleta||row.id==="9286")&&!atletaTexture){
   const rgb=await load("atleta");
   if(token!==revision)return;
   gl.useProgram(pg);
   gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
   gl.activeTexture(gl.TEXTURE10);
   atletaTexture=gl.createTexture();
   gl.bindTexture(gl.TEXTURE_2D,atletaTexture);
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,2048,2048,0,gl.RGB,gl.UNSIGNED_BYTE,new Uint8Array(rgb));
   gl.generateMipmap(gl.TEXTURE_2D);
   gl.uniform1i(gl.getUniformLocation(pg,"atleta"),10);
 }
 if(gymScenes[row.id]){
   const [lut,shade]=await Promise.all([load("agx"),load("sombras-"+row.id),loadRoom()]);
   if(token!==revision)return;
   bindLighting(lut,shade);
 }
 if(token!==revision)return;
 if(useTitan&&!titan){
   const buffer=await load("titan");
   if(token!==revision)return;
   titan=createGeometry(buffer);
   titan.ranges=new Uint32Array(buffer,buffer.byteLength-8,2);
 }
 if(row.id==="0032"&&!titanGuide){
   const [original,patch]=await Promise.all([load("titan"),load("palmas-0032")]);
   if(token!==revision)return;
   const buffer=original.slice(0),verts=new Float32Array(buffer,8),changes=new Float32Array(patch);
   for(let i=0;i<changes.length;i+=4)verts.set(changes.subarray(i+1,i+4),17*changes[i]);
   titanGuide=createGeometry(buffer);
 }
 const key=useTitan?null:row.correctivo||null;
 const [buffer,patch,machine]=await Promise.all([load(row.id==="0032"?"guia-0032":row.id),key?load(key):null,machineId?load(machineId):null]);
 if(token!==revision)return;
 if(machine&&!machines.has(machineId))machines.set(machineId,createGeometry(machine));
 selectedMachine=machine?machines.get(machineId):null;
 if(currentCorrection!==key){
   const vertices=patch?baseVertices.slice():baseVertices;
   if(patch){const changes=new Float32Array(patch);
     for(let i=0;i<changes.length;i+=7)vertices.set(changes.subarray(i+1,i+7),17*changes[i]);}
   gl.bindBuffer(gl.ARRAY_BUFFER,vertexBuffer);gl.bufferSubData(gl.ARRAY_BUFFER,0,vertices);currentCorrection=key;
 }
 track=new Float32Array(buffer);switchMode(mode);
 if(row.id==="0032")$("hint").textContent="Elige un paso o arrastra el modelo para explorar la postura.";}
 catch(e){if(token!==revision)return;switchMode("vídeo");$("mode").hidden=true;$("hint").textContent="Vídeo comparativo · "+(e.message||"Visor 3D no disponible");}
}
const normalizar=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
$("buscar").oninput=list;
function list(){
 const terms=normalizar($("buscar").value).trim().split(/\s+/);
 const rows=catalogo.filter(r=>(filter==="Todos"||r.grupo===filter)&&terms.every(term=>normalizar(r.titulo+" "+r.id).includes(term)));
 $("sinResultados").hidden=rows.length>0;
 $("grid").replaceChildren();for(const row of rows){
 const b=document.createElement("button");b.className="card";b.dataset.id=row.id;b.setAttribute("aria-pressed",active?.id===row.id);
 const img=new Image();img.src="visor/"+(row.id==="0032"?"guia-0032":row.id)+".jpg";img.alt="";img.loading="lazy";const span=document.createElement("span"),small=document.createElement("small");
 small.textContent=row.grupo+" · "+row.id;span.append(small,document.createTextNode(row.titulo));b.append(img,span);
 b.onclick=()=>{select(row);document.querySelector(".focus").scrollIntoView({behavior:"smooth"});};$("grid").append(b);}}
const requestedExercise=catalogo.find(row=>row.id===location.hash.slice(1));
if(requestedExercise)filter=requestedExercise.grupo;
else if(location.hash==="#maquinas")filter="Máquinas";
for(const name of ["Todos","Máquinas","Barra","Mancuernas","Peso corporal","Bandas","Discos","Kettlebell"]){const b=document.createElement("button");b.textContent=name+" ("+catalogo.filter(r=>name==="Todos"||r.grupo===name).length+")";
 b.setAttribute("aria-pressed",name===filter);b.onclick=()=>{filter=name;Array.from($("filters").children).forEach(el=>el.setAttribute("aria-pressed",el===b));list();};$("filters").append(b);}
const startup=init();list();select(requestedExercise||catalogo.find(r=>r.grupo===filter)||catalogo[0]);requestAnimationFrame(render);
window.addEventListener("hashchange",()=>{
 const requested=catalogo.find(row=>row.id===location.hash.slice(1));
 filter=requested?.grupo||(location.hash==="#maquinas"?"Máquinas":"Todos");
 $("buscar").value="";
 for(const b of $("filters").children)b.setAttribute("aria-pressed",b.textContent.startsWith(filter+" ("));
 switchMode("3D");$("mode").hidden=false;
 list();select(requested||catalogo.find(row=>row.grupo===filter)||catalogo[0]);
});
