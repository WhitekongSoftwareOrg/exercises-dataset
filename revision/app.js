const $ = id => document.getElementById(id)
const labels = {all:'Todos',pending:'Pendientes de validar',titan:'Titan pendientes',missing:'Faltantes',valid:'Validados',notes:'Con notas'}
const badges = {pending:'Pendiente',missing:'Faltante',valid:'Validado'}
const cube = '<svg viewBox="0 0 24 24"><path d="M12 2 2 7.5v10L12 23l10-5.5v-10L12 2zM2 7.5 12 13l10-5.5M12 13v10"/></svg>'
const clean = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim()
const esc = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const source = key => key.startsWith('app-')?'Between Irons':'Dataset'
const code = key => key.slice(4)
const badge = r => '<span class="badge '+r.status+'">'+badges[r.status]+'</span>'
const thumb = key => key?'<img loading="lazy" class="thumb" src="'+esc(models[key].thumb)+'" alt="">':'<span class="thumb">'+cube+'</span>'
let rows,models,visible,active,tab=location.hash==='#notas'?'notes':location.hash.startsWith('#titan')?'titan':'all',timer,busy=false
const drafts = new Map()
function toast(msg) {
  $('toast').textContent=msg
  $('toast').hidden=false
  clearTimeout(timer)
  timer=setTimeout(()=>$('toast').hidden=true,3500)
}
function matches(text,query) {
  const full=clean(text)
  return clean(query).split(/\s+/).every(word=>full.includes(word))
}
function render(wanted=active, reveal=false) {
  const inTab = (r,key) => key==='titan' ? r.status==='pending'&&models[r.model]?.atleta : key==='notes' ? !!r.note.trim() : key==='all'||r.status===key
  const count = key => rows.filter(r=>inTab(r,key)).length
  $('summary').textContent=rows.length+' ejercicios del gimnasio · '+(rows.length-count('missing'))+' con modelo 3D'
  $('meter').max=rows.length
  $('meter').value=count('valid')
  $('percent').textContent=count('valid')+' / '+rows.length
  $('tabs').innerHTML=Object.entries(labels).map(([k,v])=>'<button data-tab="'+k+'" aria-pressed="'+(k===tab)+'">'+v+' <b>'+count(k)+'</b></button>').join('')
  visible=rows.filter(r=>inTab(r,tab)&&(!$('group').value||(r.group||'Sin grupo')===$('group').value)&&
    matches([r.name,r.group,r.equipment,code(r.model),models[r.model]?.name,r.note].join(' '),$('query').value))
  active=visible.includes(wanted)?wanted:visible[0]
  if(tab==='titan') history.replaceState(null,'',active?'#titan-fila-'+active.row:'#titan')
  else if(tab!=='notes' && active) history.replaceState(null,'','#fila-'+active.row)
  $('results').textContent=visible.length===1?'1 ejercicio':visible.length+' ejercicios'
  $('list').innerHTML=visible.map(r=>'<button class="row" data-row="'+r.row+'" aria-current="'+(r===active)+'">'+thumb(r.model)+
    '<span class="info">'+esc(r.name)+'<small>'+[r.model?'ID '+code(r.model):'Fila '+r.row,r.group,r.model&&source(r.model),r.note&&'Con notas'].filter(Boolean).map(esc).join(' · ')+'</small></span>'+badge(r)+'</button>').join('')||
    '<div class="empty">No hay ejercicios con estos filtros.<button id="clear">Quitar filtros</button></div>'
  if(reveal) {
    const el=$('list').querySelector('[aria-current=true]')
    if(el) $('list').scrollTop+=el.getBoundingClientRect().top-$('list').getBoundingClientRect().top
  }
  detail()
}
function detail() {
  const r=active, box=$('review')
  if(!r){box.innerHTML='<div class="empty">'+cube+'Sin selección</div>';return}
  const model=models[r.model]
  const old=$('stage')?.querySelector('iframe')
  if(old && box.dataset.key===r.row+':'+r.model && box.dataset.rev===String(r.revision)) return
  box.dataset.key=r.row+':'+r.model
  box.dataset.rev=r.revision
  box.innerHTML='<div class="line"><div class="meta">Fila '+r.row+(model?' &nbsp; / &nbsp; '+source(r.model)+' &nbsp; / &nbsp; ID '+code(r.model):'')+'</div>'+badge(r)+'</div>'+
    '<h2>'+esc(r.name)+'</h2><p class="meta">'+esc([r.group,r.equipment&&'Material del CSV: '+r.equipment,r.changed&&'Revisar versión'].filter(Boolean).join(' · '))+'</p>'+
    '<div id="stage">'+(model?'<iframe title="Modelo 3D" allowfullscreen src="'+esc(model.url)+'"></iframe>':
    '<div class="empty">'+cube+'<h2>Sin modelo vinculado</h2><p>Busca otra denominación o deja una nota para la conversión.</p><button id="link">Vincular modelo 3D</button></div>')+'</div>'+
    (model?'<div class="line"><a class="link" target="_blank" rel="noopener" href="'+esc(model.url)+'">Abrir visor ↗</a><button class="subtle" id="link">Cambiar modelo</button><button class="subtle" id="unlink">Desvincular</button></div>':'')+
    '<div class="line"><label for="notes">Notas de revisión</label><button class="subtle" id="save">Guardar nota</button></div>'+
    '<textarea id="notes" rows="2" maxlength="2000" placeholder="Indica qué falta o qué habría que corregir…"></textarea>'+
    '<div class="actions"><button id="next">Siguiente →</button>'+(model?'<button class="primary" id="validate">'+(r.status==='valid'?'Volver a pendiente':'✓ Validar y seguir')+'</button>':'')+'</div>'
  if(r.model.startsWith('lab-')){
    const frame=box.querySelector('iframe')
    if(['lab-0032','lab-0043'].includes(r.model)) frame.parentElement.style.aspectRatio='1 / 1.12'
    if(r.model!=='lab-0043') frame.onload=()=>{
      const doc=frame.contentDocument
      const style=doc.createElement('style')
      style.textContent=`
        body{padding:0;overflow:hidden}
        header,main>:not(.focus),.info>:not(.controls){display:none}
        .focus{display:block;padding:0}
        .stage{aspect-ratio:auto;height:calc(100vh - 44px)}
        .controls{justify-content:center;padding:5px;font-size:12px}
        button{padding:6px 8px}`
      doc.head.append(style)
    }
  }
  $('notes').value=drafts.get(r.row)??r.note
  $('notes').oninput=()=>drafts.set(r.row,$('notes').value)
  $('save').onclick=()=>save(r.model,r.status==='valid',false,'Nota guardada')
  $('next').disabled=visible.length<2
  $('next').onclick=()=>navigate(visible[(visible.indexOf(r)+1)%visible.length],true)
  $('link').onclick=()=>{ $('find').value='';options();$('picker').showModal();$('find').focus() }
  if(model) {
    $('unlink').onclick=()=>save('',false,false,'Modelo desvinculado')
    $('validate').onclick=()=>save(r.model,r.status!=='valid',r.status!=='valid',r.status==='valid'?'Pendiente de validar':'Ejercicio validado')
  }
}
async function save(model,valid,advance,message) {
  if(busy)return false
  const r=active, idx=visible.indexOf(r)
  busy=true
  try {
    const res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({row:r.row,revision:r.revision,model,valid,note:drafts.get(r.row)??r.note,version:models[model]?.version??null})})
    if(!res.ok)throw Error(res.status===409?'Hay cambios en otra sesión. Recarga la página.':'No se pudo guardar.')
    Object.assign(r,await res.json())
    drafts.delete(r.row)
    const next=visible.slice(idx+1).concat(visible.slice(0,idx)).find(x=>x.status==='pending')
    render(advance&&next?next:r,advance)
    toast(message+' · Fila '+r.row)
    return true
  } catch(e){toast(e.message);return false}
  finally{busy=false}
}
async function navigate(r,reveal=false){
  if(busy)return
  if(active&&drafts.has(active.row)&&!await save(active.model,active.status==='valid',false,'Nota guardada'))return
  render(r,reveal)
  if(innerWidth<=790)$('review').scrollIntoView({behavior:'smooth'})
}
function options(){
  $('options').innerHTML=Object.entries(models).filter(([k,m])=>matches(k+' '+m.name+' '+source(k),$('find').value))
    .map(([k,m])=>'<button class="row" data-model="'+k+'">'+thumb(k)+'<span class="info">'+esc(m.name)+'<small>'+source(k)+' · '+code(k)+'</small></span></button>').join('')||'<p>Sin coincidencias</p>'
}
$('options').onclick=e=>{
  const key=e.target.closest('button')?.dataset.model
  if(key){$('picker').close();if(key!==active.model)save(key,false,false,'Modelo vinculado')}
}
$('find').oninput=options
$('close').onclick=()=>$('picker').close()
async function filter(){
  if(active&&drafts.has(active.row)&&!busy) {
    if(!await save(active.model,active.status==='valid',false,'Nota guardada'))return
  }
  render(null)
  $('list').scrollTop=0
}
$('tabs').onclick=e=>{const key=e.target.closest('button')?.dataset.tab;if(key){tab=key;history.replaceState(null,'',key==='notes'?'#notas':location.pathname);filter()}}
$('query').oninput=filter
$('group').onchange=filter
$('list').onclick=e=>{
  if(e.target.id==='clear'){tab='all';$('query').value=$('group').value='';filter();return}
  const id=Number(e.target.closest('button')?.dataset.row)
  if(id)navigate(rows.find(r=>r.row===id))
}
window.onbeforeunload=e=>{if(drafts.size||busy){e.preventDefault();e.returnValue=true}}
$('export').onclick=()=>{
  const values=[['Fila','Ejercicio','Grupo muscular','Material','Estado','Origen','ID 3D','Notas'],
    ...rows.slice().sort((a,b)=>a.row-b.row).map(r=>[r.row,r.name,r.group,r.equipment,badges[r.status],r.model&&source(r.model),code(r.model),drafts.get(r.row)??r.note])]
  const csv=values.map(line=>line.map(v=>'"'+String(v).replace(/^[\s]*[=+@-]/,"'$&").replaceAll('"','""')+'"').join(';')).join('\r\n')
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'}))
  a.download='revision-ejercicios.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
async function init(){
  const data=await (await fetch('/api')).json()
  models=data.models
  const rank={pending:0,valid:1,missing:2}
  rows=data.rows.sort((a,b)=>rank[a.status]-rank[b.status]||a.name.localeCompare(b.name,'es'))
  for(const name of [...new Set(rows.map(r=>r.group||'Sin grupo'))].sort())$('group').add(new Option(name,name))
  const id=Number(location.hash.match(/^#(?:titan-)?fila-(\d+)$/)?.[1])
  const requested=rows.find(r=>r.row===id)
  render(requested,!!requested)
  if(requested) $('review').scrollIntoView({block:'start'})
}
init().catch(()=>toast('No se pudo cargar el catálogo. Comprueba el servidor local.'))
