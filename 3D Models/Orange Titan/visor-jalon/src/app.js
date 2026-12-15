import {build,url} from './scene.js';
import captions from './captions.json';
const $=q=>document.querySelector(q), all=q=>[...document.querySelectorAll(q)];
const icons={
 cube:'<path d="M12 2 3 7v10l9 5 9-5V7ZM3 7l9 5 9-5M12 12v10"/>',
 gym:'<path d="M3 21V7l9-4 9 4v14H3Zm4 0V10h10v11M7 14h10m-5 0v7"/>',
 help:'<circle cx="12" cy="12" r="9.5"/><path d="M9 9a3 3 0 1 1 4.5 2.6C12 12.5 12 13 12 14m0 3v.1"/>',
 list:'<path d="M8 5h13M8 12h13M8 19h13M3 5h.2M3 12h.2M3 19h.2"/>',
 chevron:'<path d="m6 9 6 6 6-6"/>',
 plus:'<path d="M5 12h14M12 5v14"/>',minus:'<path d="M5 12h14"/>',
 focus:'<path d="M4 9V5q0-1 1-1h4m6 0h4q1 0 1 1v4m0 6v4q0 1-1 1h-4m-6 0H5q-1 0-1-1v-4"/><circle cx="12" cy="12" r="3"/>',
 orbit:'<path d="M15 5C7 4 2 8 2 12s6 7 11 7q8 0 9-6M15 2l3 4-5 2"/><circle cx="12" cy="12" r="2"/>',
 play:'<path fill="currentColor" stroke-linejoin="round" d="M7 4.5 19 12 7 19.5Z"/>',pause:'<path stroke-width="4" d="M8 5v14m8-14v14"/>',
 back:'<path d="M3.3 10a9 9 0 1 1 1.8 8M3 5v5h5"/><text x="12.5" y="16.5" text-anchor="middle" fill="currentColor" font-weight="bold" font-size="12" stroke="none">5</text>',
 volume:'<path d="M3 9h4l5-4v14l-5-4H3Zm13 0q3 3 0 6m3-9q5 6 0 12"/>',mute:'<path d="M3 9h4l5-4v14l-5-4H3Zm13 1 5 5m0-5-5 5"/>',
 cc:'<rect x="2" y="4.5" width="20" height="15" rx="3"/><path d="M10 10a2.5 2.5 0 1 0 0 4m8-4a2.5 2.5 0 1 0 0 4"/>',
 full:'<path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/>',exit:'<path d="M4 9h5V4m6 0v5h5m0 6h-5v5m-6 0v-5H4"/>',
 close:'<path d="M6 6l12 12M6 18 18 6"/>'
};
function icon(e,n){e.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icons[n]+'</svg>'}
all('[data-i]').forEach(e=>icon(e,e.dataset.i));
const audio=$('audio'),seek=$('#seek'),play=$('#play'),tip=$('#tip'),caption=$('#caption'),total=1112/24;
audio.src=url('audio.mp3');
const mobile=matchMedia('(max-width:800px),(max-height:560px)');
const chapters=[[0,'Posición inicial'],[5,'Codos y muñecas'],[13.79,'Retracción escapular'],[15.71,'Recorrido de la barra'],[25.375,'Inclinación del tronco'],[35.625,'Control de la subida'],[40.167,'Repeticiones finales']];
const clock=x=>'0:'+String(Math.floor(x)).padStart(2,'0');
let world,cc=true,env=true,current=-1,rate=0;
function select(view){all('[data-view]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.view===view))}
function closeList(hide){$('#items').hidden=hide;$('#chapters').setAttribute('aria-expanded',!hide)}
closeList(mobile.matches);mobile.onchange=()=>closeList(mobile.matches);
$('#chapters').onclick=()=>closeList(!$('#items').hidden);
function jump(t){audio.currentTime=Math.max(0,Math.min(total,t));tip.hidden=true;sync()}
chapters.forEach(([t,name],i)=>{
 const b=document.createElement('button');b.innerHTML='<span>'+name+'<small>'+clock(t)+'</small></span>';b.onclick=()=>{jump(t);if(mobile.matches)closeList(true)};$('#items').append(b);
 if(i)$('#marks').insertAdjacentHTML('beforeend','<b style="left:'+t/total*100+'%"></b>');
});
function sync(){
 const t=audio.currentTime;
 const index=chapters.findLastIndex(([start])=>start<=t);
 if(current!==index){current=index;all('#items button').forEach((b,i)=>b.setAttribute('aria-current',i===index))}
 seek.value=t;seek.style.setProperty('--progress',t/total*100+'%');$('#elapsed').textContent=clock(t);
 const line=cc&&captions.find(([a,b])=>t>=a&&t<b)?.[2];
 caption.hidden=!line;if(line&&caption.textContent!==line)caption.textContent=line;
}
function toggle(){if(!world)return;if(audio.paused){tip.hidden=true;if(audio.ended||audio.currentTime>=total-.01)jump(0);audio.play().catch(e=>{console.error(e);tip.hidden=false;tip.textContent='Pulsa para activar el audio.'})}else audio.pause()}
function label(b,text,n){b.title=text;b.setAttribute('aria-label',text);icon(b.firstElementChild,n)}
play.onclick=toggle;audio.onplay=()=>label(play,'Pausar','pause');audio.onpause=()=>label(play,'Reproducir','play');
seek.oninput=()=>jump(+seek.value);$('#replay').onclick=()=>jump(audio.currentTime-5);
$('#sound').onclick=()=>{audio.muted=!audio.muted;label($('#sound'),audio.muted?'Activar sonido':'Silenciar',audio.muted?'mute':'volume')};
$('#cc').onclick=()=>{$('#cc').setAttribute('aria-pressed',cc=!cc);sync()};
$('#rate').onclick=()=>{rate=(rate+1)%5;audio.playbackRate=[1,1.25,1.5,.5,.75][rate];$('#rate').textContent=String(audio.playbackRate).replace('.',',')+'×'};
$('#full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
document.onfullscreenchange=()=>label($('#full'),document.fullscreenElement?'Salir de pantalla completa':'Pantalla completa',document.fullscreenElement?'exit':'full');
$('#help').onclick=()=>$('dialog').showModal();$('#close').onclick=()=>$('dialog').close();
$('#room').onclick=()=>{world.gym(env=!env);$('#room').setAttribute('aria-pressed',env)};
all('[data-view]').forEach(b=>b.onclick=()=>{select(b.dataset.view);world.go(b.dataset.view);tip.hidden=true});
$('#reset').onclick=()=>{select('free');world.go('free')};$('#plus').onclick=()=>world.zoom(.8);$('#minus').onclick=()=>world.zoom(1.25);
window.addEventListener('keydown',e=>{
 if($('dialog').open||e.altKey||e.ctrlKey||e.metaKey||!world)return;
 if(e.code==='Space'){e.preventDefault();toggle()}
 if(e.code==='ArrowRight'||e.code==='ArrowLeft'){e.preventDefault();jump(audio.currentTime+(e.code==='ArrowRight'?5:-5))}
 if(e.code==='KeyR')$('#reset').click();if(e.code==='KeyC')$('#cc').click()
});
function frame(){world.tick(audio.currentTime);if(!audio.paused)sync();requestAnimationFrame(frame)}
audio.onended=sync;sync();
build($('canvas'),()=>{select('free');tip.hidden=true;if(mobile.matches)closeList(true)}).then(w=>{
 world=w;frame();play.disabled=false;$('#load').hidden=true;if(mobile.matches&&innerHeight>560)tip.textContent='Arrastra para girar · Pellizca para ampliar';
}).catch(e=>{console.error(e);$('#load span').textContent='No se pudo abrir la escena. Comprueba que WebGL 2 esté activo.';$('.spin').hidden=true});
