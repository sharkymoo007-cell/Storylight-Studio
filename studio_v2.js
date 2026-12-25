'use strict'
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)]
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const cap=s=>s?s[0].toUpperCase()+s.slice(1):'',pad=n=>String(n).padStart(2,'0')
const time=t=>pad(Math.floor(t/60))+':'+pad(Math.floor(t%60)),frame=f=>String(f).padStart(5,'0')+'.png'
const icons={
Studio:'M3 5h18v14H3z M10 9l5 3-5 3z',Storyboard:'M3 4h7v7H3z M14 4h7v7h-7z M3 15h7v5H3z M14 15h7v5h-7z',
Characters:'M5 21v-2a7 6 0 0 1 14 0v2 M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0',Worlds:'M2 19l7-13 5 9 3-5 5 9H2 M18 3a2 2 0 1 0 .1 0',
Timeline:'M3 5h18 M3 10h6v3H3z M13 16h8v3h-8z M11 2v20',
Renders:'M5 5h14v14H5z M9 9h6v6H9z M9 2v3 M15 2v3 M9 19v3 M15 19v3 M2 9h3 M2 15h3 M19 9h3 M19 15h3',
Review:'M4 4h16v13H9l-5 4z M8 10l3 3 5-6',
Crew:'M2 20v-2q6-8 12 0v2 M11 7a3 3 0 1 1-6 0 3 3 0 0 1 6 0 M16 4q6 3 0 6 M17 14q5 1 5 6',
Library:'M2 6h8l2 2h10v12H2z M3 4h6',
Cube:'M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10',
Compare:'M3 5h18v14H3z M12 2v20',Download:'M12 3v12 M7 10l5 5 5-5 M4 17v4h16v-4',
Voice:'M4 10v4 M8 6v12 M12 2v20 M16 6v12 M20 10v4',
Note:'M4 20l4-1L21 6l-3-3L5 16z M14 7l3 3'}
function icon(n){return '<svg viewBox="0 0 24 24"><path d="'+icons[n]+'"/></svg>'}
const btn=(label,cmd,cls='',symbol='',extra='')=>'<button type="button" class="'+cls+'" data-do="'+esc(cmd)+'" '+extra+'>'+(symbol?icon(symbol):'')+esc(label)+'</button>'
const link=(label,path)=>'<a class="btn" href="'+esc(path)+'" download>'+icon('Download')+esc(label)+'</a>'
const chip=s=>'<span class="chip '+esc(s)+'">'+esc(cap(s))+'</span>'
const opt=(items,chosen)=>items.map(v=>'<option '+(v==chosen?'selected':'')+' value="'+esc(v)+'">'+esc(cap(v))+'</option>').join('')
const facts=kv=>'<dl class="facts">'+Object.entries(kv).map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd>').join('')+'</dl>'
let data,pr,p,shots,chosen=new URLSearchParams(location.search).get('project')||'',page='Studio',idx=0,tab='Shot',asset='',rect,drag,draw=false,oldSig='',notice,submitter,viewing=0,follow=true
const media=(name,v=pr.selected,id=pr.id)=>'media/'+encodeURIComponent(id)+'/'+Number(v)+'/'+name
const timed=()=>Boolean(p.fps&&shots.at(-1)?.last)
const has=f=>data.media.includes(f)
const selected=()=>data.jobs.find(j=>j.id===pr.selected)
const screenFrame=()=>Math.min(shots.at(-1).last,Math.floor(($('#player')?.currentTime||0)*p.fps)+1)
const versions=()=>data.jobs.filter(j=>j.state==='complete'&&j.result.file==='film.mp4')
const jobMode=j=>(j.options.mode==='shot'?'revision':j.options.mode)+(j.options.mode==='shot'||j.options.mode==='preview'?' · shot '+pad(j.options.shot):'')
const progress=f=>'<div class="track"><span style="width:'+Math.round(f*100)+'%"></span></div>'
function toast(text){clearTimeout(notice);$('#toast').textContent=text;$('#toast').hidden=false;notice=setTimeout(()=>$('#toast').hidden=true,4400)}
async function call(name,args={}){
 const res=await fetch(name,{method:'POST',headers:{'Content-Type':'application/json','X-Studio':'1'},body:JSON.stringify(args)})
 const o=await res.json();if(o.error)throw Error(o.error);return o.result
}
const act=(name,args={})=>call(name,{project:pr.id,...args})
const pages=['Studio','Storyboard','Characters','Worlds','Timeline','Renders','Review','Crew','Library']
$('nav').innerHTML=pages.map(n=>btn(n==='Crew'?'Assignments':n,'page:'+n,'',n)).join('')
function takeData(d){
 data=d;pr=d.project;p=d.plan;shots=p.shots
 const opts=d.items.map(o=>'<option value="'+esc(o.id)+'">'+esc(o.title)+'</option>').join('')
 if($('#projects').innerHTML!==opts)$('#projects').innerHTML=opts
 $('#projects').value=pr.id
}
let request=0
async function refresh(force=false){
 const key=++request
 try{
  let res=await fetch('state?project='+encodeURIComponent(chosen))
  if(key!==request)return
  if(res.status===404&&chosen){chosen='';return refresh(true)}
  let d=await res.json();if(key!==request)return
  $('#connected').textContent='Connected';$('#connected').className=''
  if(!d.items.length){$('nav').style.visibility='hidden';$('h1').textContent='Create your first film';$('#view').innerHTML='<section class="panel pad stack"><h2>Start with a story</h2><p>Plan scenes, review the cast and choose a recorded performance or silent timing.</p><div>'+btn('New story','new','bright')+'</div></section>';return}
  $('nav').style.visibility=''
  let signature=JSON.stringify([d.project,d.items,d.media,d.approvals,d.roles,d.notes,d.assets,d.review,d.jobs.map(j=>[j.id,j.state]),d.events[0],d.catalog.length])
  let changed=pr?.id!==d.project.id||pr?.selected!==d.project.selected
  if(changed){idx=0;rect=null;asset='';viewing=0;follow=true}
  takeData(d);chosen=pr.id
  if(force||changed||!oldSig)render()
  else if(page==='Renders'){fillJobs();meters()}
  else if(signature!==oldSig&&!$('dialog').open&&document.activeElement?.tagName!=='TEXTAREA'){
    if(page==='Studio'||page==='Timeline'){if(tab!=='Shot')side();versionsPanel()}
    else if(!['Characters','Worlds'].includes(page)&&!$('.drawer.expanded'))render()
  }
  tickJob();oldSig=signature
 }catch(e){$('#connected').textContent='Reconnecting';$('#connected').className='off';console.error(e)}
}
function choose(k){chosen=k;history.replaceState({},'',location.pathname+'?project='+encodeURIComponent(k));page='Studio';tab='Shot';refresh(true)}
$('#projects').onchange=e=>choose(e.target.value)
function navigate(t){page=t;asset='';draw=false;rect=null;viewing=0;render()}
function at(i,t){
 idx=i
 const start=t??(shots[i].first-1)/p.fps
 let v=$('#player')
 if(v&&timed()){v.pause();v.currentTime=start+.0001;$('#other')&&syncOther()}
 if($('#voice')&&timed()){$('#voice').pause();$('#voice').currentTime=start}
 if(!has('film.mp4')&&$('#cover')&&timed())$('#cover').src=media(frame(shots[i].first))
 if($('#frame'))$('#frame').textContent='Shot '+pad(i+1)
 all('.thumb').forEach((b,n)=>b.classList.toggle('selected',n===idx))
 side()
}
function render(){
 if(!pr)return
 all('nav button').forEach(b=>b.classList.toggle('selected',b.dataset.do==='page:'+page))
 $('#eyebrow').textContent=(pr.series||'Production')+'  /  '+(page==='Crew'?'Assignments':page)
 $('h1').textContent=page==='Studio'?pr.title:page==='Renders'?'Render queue':page==='Review'?'Review & approvals':page==='Crew'?'Assignments':page
 $('.tools').innerHTML=btn('Files','folder','','Library')+(has('studio.blend')?btn('Blender','blender','','Cube'):'')+(has('film.mp4')?link('MP4',media('film.mp4')):'')+btn('Branch','fork')
 const v=$('#view');v.innerHTML=''
 if(page==='Timeline')return timeline()
 if(page==='Studio')return studio()
 if(page==='Storyboard')return board()
 if(page==='Characters'||page==='Worlds')return models()
 if(page==='Renders')return farm()
 if(page==='Review')return review()
 if(page==='Crew')return crew()
 if(page==='Library')return library()
}
const firstImage=b=>timed()&&(has('film.mp4')||has('preview.png'))?'<img loading="lazy" src="'+media(frame(b.first))+'" alt="">':'<span class="blank"></span>'
function studio(){
 let ready=has('film.mp4'),canCompare=references().length>0
 $('#view').innerHTML=`<div class="grid"><div>
 <div class="row mb"><div class="line"><span class="chip" id="frame">Shot ${pad(idx+1)}</span><span class="time">${timed()?p.width+' × '+p.height+' · '+p.fps+' fps · '+time(shots.at(-1).last/p.fps):shots.length+' planned shots'}</span></div>
 <div class="line">${canCompare?btn('Compare','compare','','Compare'):''}${ready?btn('Note','draw','','Note'):''}${data.catalog.some(a=>a.id==='scene')?btn('3D','scene','','Cube'):''}</div></div>
 <div id="compareTools"></div><div class="picture" id="picture">${ready?'<video controls playsinline preload="auto" id="player" poster="'+media(frame(shots[0].first))+'" src="'+media('film.mp4')+'"></video>':has('preview.png')?'<img id="cover" alt="Storyboard" src="'+media(frame(shots[idx].first))+'">':'<div class="pad"><h2>'+esc(pr.title)+'</h2><p class="dim">'+(timed()?'Ready for storyboard rendering':'Awaiting directed narration')+'</p></div>'}
 ${canCompare?'<video muted hidden playsinline preload="auto" class="cover" id="other"></video><span id="labelA"></span><span id="labelB"></span><div id="wipe" hidden><input aria-label="Drag comparison divider" type="range" value="50" min="0" max="100"><i></i></div>':''}
 <div class="surface" id="sketch" hidden><div class="region" hidden></div></div></div>
 <div id="console"></div>
 <div id="voiceLane"></div><div class="row mb"><h2>Shot sequence</h2><small>${shots.length} shots</small></div>
 <div class="strip">${shots.map((b,i)=>'<button data-do="shot:'+i+'" class="thumb '+(idx===i?'selected':'')+'">'+firstImage(b)+'<span class="chip">'+pad(i+1)+'</span><b class="ellipsis">'+esc(cap(b.place))+'</b><small class="time">'+(timed()?((b.last-b.first+1)/p.fps).toFixed(2)+' s':'Planned')+'</small></button>').join('')}</div>
 <div id="versionPanel"></div>
 </div><aside class="stack"><div id="live"></div><div class="panel"><div class="tabs">${['Shot','Notes','Activity'].map(t=>btn(t,'tab:'+t)).join('')}</div><section id="side"></section></div></aside></div>`
 draw=false
 if(has('voice.wav')){
 $('#voiceLane').innerHTML=`<div class="line voice">${btn('','voice','','Voice','aria-label="Play narration" title="Play narration alone"')}<div><b id="voiceLabel">Narration</b><br><small>Voice only</small></div><button id="wave" aria-label="Seek audio">${data.wave.map(n=>'<i style="height:'+Math.max(6,n)+'%"></i>').join('')}</button><span class="time" id="time">00:00</span><audio id="voice" src="${media('voice.wav')}"></audio></div>`
 const a=$('#voice');a.onplay=()=>$('#voiceLabel').textContent='Pause voice';a.onpause=()=>{if($('#voiceLabel'))$('#voiceLabel').textContent='Narration'}
 a.ontimeupdate=()=>{if(!a.paused&&$('#player')&&Math.abs($('#player').currentTime-a.currentTime)>.21)$('#player').currentTime=a.currentTime;sync(a.currentTime)}
 $('#wave').onclick=e=>{let b=e.currentTarget.getBoundingClientRect(),t=(e.clientX-b.left)/b.width*shots.at(-1).last/p.fps;a.currentTime=t;if($('#player'))$('#player').currentTime=t;sync(t)}
 }
 if(ready){
 const player=$('#player')
 player.ontimeupdate=()=>{if(player.isConnected){sync(player.currentTime);syncOther()}}
 player.onplay=()=>$('#voice')?.pause()
 player.onseeked=syncOther
 if(idx)player.currentTime=(shots[idx].first-1)/p.fps+.001
 if(canCompare)$('#wipe input').oninput=e=>$('#picture').style.setProperty('--wipe',e.target.value+'%')
 drawing()
 }
 side();versionsPanel();tickJob()
}
// Keep the selected cut as B. Comparing a reference never changes the active version.
function references(){
 if(!has('film.mp4'))return []
 const list=[]
 if(data.originalFilm&&pr.selected)list.push({name:'Original',src:media(data.cleanOriginal?'clean.mp4':'film.mp4',0)})
 for(const j of versions())if(j.id!==pr.selected)list.push({name:'V'+j.id+' · '+jobMode(j),src:media('film.mp4',j.id),job:j})
 if(p.comparison?.id&&data.items.some(i=>i.id===p.comparison.id))
  list.push({name:'Earlier production',src:media('film.mp4',0,p.comparison.id)})
 const parent=selected()?.parent
 if(parent)list.sort((a,b)=>Number(b.job?.id===parent)-Number(a.job?.id===parent))
 return list
}
function frameClock(t){
 const n=Math.max(0,Math.min(shots.at(-1).last-1,Math.floor(t*p.fps+.00001)))
 return time(n/p.fps)+'.'+pad(n%p.fps)
}
function transport(){
 return '<div class="transport">'+btn('‹','step:-1','','','aria-label="Previous frame" title="Previous frame"')+
 btn('Play','playhead','bright')+btn('›','step:1','','','aria-label="Next frame" title="Next frame"')+
 '<output id="clock" title="Minutes, seconds and frames"></output><input type="range" aria-label="Scrub frames" id="scrub" min="0" max="'+(shots.at(-1).last-1)+'" value="0"><small>'+time(shots.at(-1).last/p.fps)+'</small></div>'
}
function bindTransport(){
 $('#scrub').oninput=e=>seekFrame(+e.target.value)
 const v=$('#player')
 const smooth=source=>{
  function advance(){
   if(!source.isConnected||source.paused||!$('#clock'))return
   updateClock(source.currentTime)
   requestAnimationFrame(advance)
  }
  requestAnimationFrame(advance)
 }
 if($('#solo'))$('#solo').onplay=()=>smooth($('#solo'))
 if(v){
  v.onplaying=()=>smooth(v)
  v.onplay=()=>{$('#voice')?.pause();if($('#solo'))stopSolo();syncOther();updateClock(v.currentTime)}
  v.onpause=()=>{if(v.isConnected){syncOther();updateClock(v.currentTime)}}
  v.onratechange=syncOther
  v.onseeking=syncOther
  v.onseeked=syncOther
  v.ontimeupdate=()=>{if(v.isConnected){sync(v.currentTime);syncOther()}}
 }
 updateClock(v?.currentTime||0)
}
function seekFrame(f){
 f=Math.min(shots.at(-1).last-1,Math.max(0,Math.floor(f)))
 const t=(f+.001)/p.fps
 const v=$('#player')
 $('#voice')?.pause()
 if(v){v.pause();v.currentTime=t}
 if($('#solo')){$('#solo').pause();$('#solo').currentTime=Math.min(t,$('#solo').duration||t)}
 sync(t);syncOther()
}
function updateClock(t){
 if(!$('#clock'))return
 const f=Math.min(shots.at(-1).last-1,Math.floor(t*p.fps+.00001))
 $('#clock').textContent=frameClock(t)
 $('#scrub').value=f
 const playing=[$('#player'),$('#solo')].some(a=>a&&!a.paused)
 const ctl=$('[data-do=playhead]')
 if(ctl.textContent!==(playing?'Pause':'Play'))ctl.textContent=playing?'Pause':'Play'
 ctl.disabled=!$('#player')&&!$('#solo')?.getAttribute('src')
 if($('#lanes')){
  const ratio=f/shots.at(-1).last
  $('#lanes').style.setProperty('--pos',100*ratio+'%')
  const scroll=$('#laneScroll'),x=ratio*scroll.scrollWidth
  if(!$('#lanes').matches(':active')&&(x<scroll.scrollLeft||x>scroll.scrollLeft+scroll.clientWidth-3))scroll.scrollLeft=x-scroll.clientWidth*.35
  const n=shots.findIndex(b=>f<b.last)
  if(n<0)return
  if($('#shotNumber').dataset.shot===String(n))return
  $('#shotNumber').dataset.shot=n
  $('#shotText').textContent=shots[n].text
  $('#shotNumber').textContent='Shot '+pad(n+1)+' · '+cap(shots[n].place)
  all('.clip').forEach((b,j)=>b.classList.toggle('here',n===j))
  if(!$('#player')&&$('#still')&&$('#still').dataset.index!==String(n)){
   $('#still').dataset.index=n;$('#still').src=media(frame(shots[n].first))
  }
 }
}
function compareLayout(mode){
 const pic=$('#picture')
 pic.dataset.layout=mode
 all('[data-do^="layout:"]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.do==='layout:'+mode))
 $('#wipe').hidden=mode!=='wipe'
}
function toggleCompare(){
 const pic=$('#picture'),v=$('#player'),a=$('#other'),grid=pic.closest('.grid')
 const button=$('[data-do=compare]')
 if(!a.hidden){
  a.pause();a.hidden=true;v.controls=true
  grid.classList.remove('comparing');delete pic.dataset.layout
  $('#compareTools').replaceChildren();$('#console').replaceChildren();$('#wipe').hidden=true
  button.innerHTML=icon('Compare')+'Compare';button.classList.remove('active')
  return
 }
 v.pause();$('#voice')?.pause();draw=false;rect=null;paint()
 const refs=references()
 const label=pr.selected?'V'+pr.selected:'Original'
 grid.classList.add('comparing')
 a.hidden=false;v.controls=false
 button.textContent='Done comparing';button.classList.add('active')
 $('#compareTools').innerHTML='<div class="comparebar"><div class="line"><b class="keyA">A</b><select id="reference" aria-label="Reference cut">'+refs.map((r,i)=>'<option value="'+i+'">'+esc(r.name)+'</option>').join('')+'</select><span class="dim">vs</span><b class="keyB">B</b><strong>'+label+' · Current</strong></div><div class="group">'+btn('Side by side','layout:pair')+btn('Wipe','layout:wipe')+'</div></div>'
 $('#console').innerHTML=transport()+'<div id="difference" class="row"></div>'
 const change=()=>{
  const ref=refs[+$('#reference').value],job=selected()?.options.mode==='shot'?selected():ref.job
  a.pause();v.pause()
  a.src=ref.src
  $('#labelA').textContent='A   '+ref.name
  $('#labelB').textContent='B   '+label+' · Current'
  const shot=job?.options.mode==='shot'?job.options.shot:null
  const info=shot?['Shot '+pad(shot),...Object.entries({zoom:'Zoom',exposure:'Exposure',lantern:'Lantern'}).filter(([k])=>job.options[k]!=null&&job.options[k]!== (k==='exposure'?0:1)).map(([k,l])=>l+' '+job.options[k]+(k==='exposure'?' EV':'×'))].join('   ·   '):''
  $('#difference').innerHTML='<small>'+esc(info?('V'+job.id+' revision    ·    '+info):'Both pictures follow the same timecode.')+'</small><div class="line">'+(shot?btn('Jump to shot '+pad(shot),'jump:'+shot):'')+'<small>Audio from B</small></div>'
  if(shot)jumpShot(shot)
  else syncOther()
 }
 $('#reference').onchange=change
 a.onloadedmetadata=syncOther;a.oncanplay=syncOther
 a.onerror=()=>toast('This reference movie could not be loaded.')
 compareLayout('pair');bindTransport();change()
}
function jumpShot(n){
 const b=shots[n-1]
 if(b)seekFrame(Math.floor((b.first+b.last)/2)-1)
}
function syncOther(){
 const v=$('#player'),a=$('#other')
 if(!a||!v||a.hidden||!a.readyState)return
 const end=v.currentTime>=a.duration
 if(v.paused||end||v.seeking)a.pause()
 a.playbackRate=v.playbackRate
 if(!a.seeking&&Math.abs(a.currentTime-v.currentTime)>(v.paused ? .012 : .085))a.currentTime=Math.min(v.currentTime,a.duration)
 if(!v.paused&&!v.seeking&&!end&&a.paused)a.play().catch(()=>{})
}
function sync(t){
 updateClock(t)
 if($('#time'))$('#time').textContent=time(t)
 const frac=t*p.fps/shots.at(-1).last
 all('#wave i').forEach((bar,i)=>bar.classList.toggle('on',i<data.wave.length*frac))
 const n=shots.findIndex(b=>t*p.fps<b.last)
 if(n>=0&&n!==idx){idx=n;if($('#frame'))$('#frame').textContent='Shot '+pad(n+1);all('.thumb').forEach((b,j)=>b.classList.toggle('selected',j===idx));side()}
}
function drawing(){
 const area=$('#sketch'),pos=e=>{const b=area.getBoundingClientRect();return [Math.min(1,Math.max(0,(e.clientX-b.left)/b.width)),Math.min(1,Math.max(0,(e.clientY-b.top)/b.height))]}
 area.onpointerdown=e=>{area.setPointerCapture(e.pointerId);drag=pos(e)}
 area.onpointermove=e=>{if(!drag)return;const [x,y]=pos(e);rect=[Math.min(x,drag[0]),Math.min(y,drag[1]),Math.abs(x-drag[0]),Math.abs(y-drag[1])];paint()}
 area.onpointerup=()=>{drag=null;$('#note')?.focus()}
 area.onpointercancel=()=>drag=null
}
function paint(){
 if(!$('#sketch'))return
 $('#sketch').hidden=!draw
 const box=$('.region');box.hidden=!rect
 if(rect)['left','top','width','height'].forEach((k,i)=>box.style[k]=rect[i]*100+'%')
}
function notes(list){
 return list.map(n=>`<div class="slab stack"><div class="row"><small>Shot ${pad(n.shot)} · F${n.frame} · ${n.version?'V'+n.version:'Original'}</small>${chip(n.resolved?'resolved':'open')}</div><p>${esc(n.text)}</p><div class="wrap">${btn('Locate','locate:'+n.id)}${btn(n.resolved?'Reopen':'Resolve','resolve:'+n.id)}</div></div>`).join('')||'<small>No notes yet.</small>'
}
function slider(k,label,min,max,step,value){
 return '<label><div class="row">'+label+'<output>'+value+'</output></div><input type="range" name="'+k+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+value+'"></label>'
}
function side(){
 if(page==='Timeline')return
 if(!$('#side'))return
 all('.tabs button').forEach(b=>b.classList.toggle('selected',b.textContent===tab))
 const b=shots[idx],prop=b.prop
 if(!b)return
 const info={Cast:b.cast.map(n=>p.actors[n].name).join(', '),Action:b.direction||cap(b.action),Light:b.light||(b.night?'Night':'Day'),Prop:prop?cap(prop.kind)+' · '+(p.actors[prop.owner]?.name||prop.place):'None'}
 $('#side').innerHTML=tab==='Notes'?`<div class="stack"><h2>Shot ${pad(idx+1)} feedback</h2><small>${draw?'Draw a box over the frame or type a note.':'Pause the movie where you want feedback.'}</small><textarea id="note" placeholder="Describe the change…"></textarea><div class="wrap">${btn('Save note','saveNote','bright')}${draw?btn('Clear box','clear'):btn('Draw box','draw')}</div>${notes(data.notes.filter(n=>n.shot===idx+1))}</div>`:
 tab==='Activity'?`<div class="stack"><h2>Production log</h2>${data.events.map(e=>'<div><small class="time">'+esc(e.created.slice(11,19))+'</small><p>'+esc(e.detail)+'</p></div>').join('')}</div>`:
 `<div class="row"><h2>${esc(cap(b.place))}</h2>${chip(approved('storyboard',idx+1)?'approved':'shot '+pad(idx+1))}</div>
 <p class="mt">“${esc(b.text)}”</p>${facts(info)}
 ${timed()?`<div class="topline stack" style="padding-top:15px"><div class="row"><h3>Shot revision</h3><select id="device" aria-label="Device">${opt(['CPU','GPU'],data.defaults.device)}</select></div>
 ${slider('exposure','Exposure · EV',-3,3,.1,0)}${slider('zoom','Camera zoom',.7,1.6,.01,1)}
 <div class="wrap">${btn('Preview','render:preview')}${btn('Revise shot','render:shot','bright','',has('film.mp4')?'':'disabled')}</div></div>`:btn('Attach narration','attach','bright')}`
}
function tickJob(){
 if(!$('#live'))return
 let j=data.jobs.find(j=>j.state==='running')||[...data.jobs].reverse().find(j=>['queued','waiting'].includes(j.state))
 if(!j){$('#live').innerHTML=has('film.mp4')?'<div class="panel pad"><div class="row"><h3>Production</h3>'+chip('complete')+'</div>'+progress(1)+'<div class="row"><small>'+shots.at(-1).last+' frames</small><small>'+data.notes.filter(n=>!n.resolved).length+' open notes</small></div></div>':'';return}
 $('#live').innerHTML=`<div class="panel pad"><div class="row"><h3>${esc(cap(jobMode(j)))}</h3>${chip(j.state)}</div>${progress(j.fraction)}<div class="row"><small>${esc(j.detail||'In queue')}</small><span class="time">${Math.floor(j.fraction*100)}%</span></div>${j.live?'<img class="still mt" src="'+media(frame(j.live),j.id)+'" alt="Latest rendered frame">':''}<div class="row mt">${btn('Queue','page:Renders')}<small>${j.eta?'Est. '+time(j.eta):''}</small></div></div>`
}
function versionsPanel(){
 if(!$('#versionPanel'))return
 $('#versionPanel').innerHTML=`<div class="row mt"><h2>Versions</h2><small>${pr.selected?'V'+pr.selected:'Original'} active</small></div><div class="wrap mt">${btn('Original','select:0',!pr.selected?'active':'')}${data.jobs.filter(j=>j.state==='complete').map(j=>btn('V'+j.id+' · '+jobMode(j),j.result.mode==='preview'?'show:'+j.id:'select:'+j.id,pr.selected===j.id?'active':'')).join('')}</div>`
}
function approved(stage,shot=0){return data.approvals.some(a=>a.stage===stage&&a.shot===shot&&a.approved)}
function sign(stage,shot=0){const ok=approved(stage,shot);return btn(ok?'✓ Approved':'Approve','approve:'+stage+':'+shot,ok?'active':'')}
function board(){
 $('#view').innerHTML=`<div class="row mb"><small>${shots.length} shots · ${esc(pr.title)}</small><div class="wrap">${timed()?btn('Render storyboard','render:board')+btn('Create animatic','render:animatic','bright'):btn('Silent timing','silent')+btn('Attach narration','attach')}</div></div><div class="cards">${shots.map((b,i)=>`<div class="panel"><button class="tile" data-do="shot:${i}">${firstImage(b)}<span class="chip">Shot ${pad(i+1)}</span></button><div class="pad stack"><div class="row"><h2>${esc(cap(b.place))}</h2><small>${timed()?time((b.first-1)/p.fps):'Planned'}</small></div><p>${esc(b.text)}</p><small>${esc(b.direction||b.action)} · ${esc(b.cast.map(j=>p.actors[j].name).join(', '))}</small><div class="row">${sign('storyboard',i+1)}${timed()?btn('Review','shot:'+i):btn('Edit shot','edit:'+i)}</div></div></div>`).join('')}</div>`
}

function models(){
 let items=data.catalog.filter(o=>page==='Characters'?['character','prop'].includes(o.type):['world','scene'].includes(o.type))
 let a=items.find(o=>o.id===asset)||items[0]
 if(!a){$('#view').innerHTML='<div class="panel pad stack"><h2>Build your model library</h2><p>Choose a rendered version, then import a Blender object and its children as a 3D pose.</p>'+(has('studio.blend')?btn('Import from Blender','exportModel','','Cube'):btn('View renders','page:Renders'))+'</div>';return}
 let url='viewport/index.html?asset='+encodeURIComponent(a.id)+(a.id==='scene'?'&frame='+(shots[idx].first||1):'')
 $('#view').innerHTML=`<div class="grid"><div class="stack"><iframe allowfullscreen title="Blender geometry viewer" src="${url}"></iframe><small>Interactive Blender geometry · browser lighting and materials are approximate. Use Blender for rig and material edits.</small></div><aside class="stack">
 <div class="panel pad stack"><div class="row"><h2>${esc(a.name)}</h2>${chip(a.type)}</div><p>${esc(a.description)}</p>${a.clothing?'<p class="dim">'+esc(a.clothing)+'</p>':''}<small>${esc(a.rig)}</small><small>${esc(a.voice||'Blender import')} ${a.project?'· '+esc(a.project):''}</small>
 <div class="wrap">${(a.shots||[]).map(n=>btn('Shot '+n,'origin:'+n+':'+a.project)).join('')}</div></div>
 <div class="panel pad stack"><h3>Model library</h3>${items.map(i=>'<button class="'+(i.id===a.id?'active':'')+'" data-do="model:'+i.id+'">'+(i.thumbnail?'<img width="80" style="border-radius:5px" src="viewport/'+esc(i.thumbnail)+'" alt="">':icon('Cube'))+'<span class="flex">'+esc(i.name)+'</span></button>').join('')}
 ${has('studio.blend')?btn('Import from Blender','exportModel','','Cube'):''}</div></aside></div>`
}
function farm(){
 $('#view').innerHTML='<details class="extra mb"><summary>Hardware</summary><div class="meters"></div></details><div class="row gap mb"><h2>Local worker</h2><div class="tools"><select id="device" aria-label="Device">'+opt(['CPU','GPU'],data.defaults.device)+'</select>'+btn('Queue task','job')+btn('Run episode','episode','bright')+'</div></div><div class="panel" id="jobs"></div>'
 meters();fillJobs()
}
function meters(){
 const m=data.stats
 $('.meters').innerHTML=[['CPU',m.cpu,'%'],['GPU · peak engine',m.gpu,'%'],['Memory',m.used,' GB',m.ram],['Disk free',m.free,' GB']].map(([label,v,u,r])=>'<div class="pad panel"><div class="micro">'+label+'</div><div class="meter">'+(v==null?'—':v+u)+'</div>'+(u==='%'||r?progress((r??v??0)/100):'')+'</div>').join('')
}
function fillJobs(){
 $('#jobs').innerHTML=data.queue.map(j=>{
 let active=['waiting','queued','running'].includes(j.state),failed=['interrupted','cancelled','failed'].includes(j.state)
 let title=data.items.find(o=>o.id===j.project)?.title
 return `<div class="job"><div class="row"><div><h3>V${j.id} · ${esc(cap(jobMode(j)))} · ${esc(j.options.device)}</h3><small>${esc(title)} · ${esc(j.created.slice(0,19).replace('T',' '))}</small></div>
 <div class="wrap">${chip(j.state)}${j.state==='waiting'?btn('Review','gates:'+j.project):''}${active?btn('Cancel','cancel:'+j.id):failed?btn('Resume','resume:'+j.id):btn('Open','show:'+j.id)}</div></div>
 ${j.state==='running'?progress(j.fraction):''}<p class="dim">${esc(j.detail)} ${j.eta?'· Est. '+time(j.eta):''}${j.after_job&&j.state==='queued'?' · After V'+j.after_job:''}</p></div>`
 }).join('')||'<div class="pad">No queued jobs</div>'
}
function review(){
 const report=data.review
 $('#view').innerHTML=`<div class="grid"><div class="stack">
 <div class="panel pad stack"><div class="row"><h2>Review checklist</h2>${btn('Run checks','check','bright')}</div>
 ${report?`<div>${chip(report.passed?'passed':'failed')}</div>${report.checks.map(t=>'<p>✓ '+esc(t)+'</p>').join('')}${report.review.map(t=>'<p>Review · '+esc(t)+'</p>').join('')}${report.issues.map(t=>'<p class="warning">Issue · '+esc(t)+'</p>').join('')}`:'<p class="dim">Run checks to verify cast, props, frame count, sound timing and picture changes.</p>'}
 <small>Automated checks flag technical issues. Review expression, framing and intent against the story.</small></div>
 <div class="panel pad stack"><h2>Frame notes</h2>${notes(data.notes)}</div></div>
 <aside class="panel pad stack"><h2>Review policy</h2><select id="policy" aria-label="Review policy">${opt(['autonomous','milestones','manual'],pr.mode)}</select><p class="dim">${({manual:'Wait for your signoff before advancing each stage.',milestones:'Pause for storyboard and animatic signoffs.',autonomous:'Render queued work without approval pauses.'})[pr.mode]}</p>
 ${data.stages.map((s,i)=>'<div class="row"><span>'+pad(i+1)+' · '+cap(s)+'</span>'+sign(s)+'</div>').join('')}</aside></div>`
}
function crew(){
 const count=data.roles.filter(a=>a.state==='complete').length
 $('#view').innerHTML='<div class="row mb"><p class="dim">Open a role to edit its assignment and notes.</p><small id="crewCount">'+count+' of '+data.role_names.length+' complete</small></div><div class="panel roster">'+data.role_names.map((r,i)=>{
 const a=data.roles.find(j=>j.role===r)
 return '<div class="crewEntry"><button class="role" data-do="assign:'+i+'" aria-expanded="false" aria-controls="brief'+i+'"><span class="badge">'+esc(r.split(' ').map(n=>n[0]).join('').toUpperCase())+'</span><strong>'+esc(r)+'</strong><span class="ellipsis dim">'+esc(a?.assignment||'Add a brief')+'</span>'+chip(a?.state||'unassigned')+'<svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg></button><div class="drawer" inert id="brief'+i+'"><div></div></div></div>'
 }).join('')+'</div>'
}
function closeBrief(n){
 const d=$('#brief'+n)
 d.inert=true;d.classList.remove('expanded')
 $('[aria-controls="brief'+n+'"]').setAttribute('aria-expanded','false')
}
function openBrief(n){
 const d=$('#brief'+n)
 if(d.classList.contains('expanded'))return closeBrief(n)
 const role=data.role_names[n],a=data.roles.find(x=>x.role===role)
 const body=d.firstElementChild
 if(d.dataset.reset){body.replaceChildren();delete d.dataset.reset}
 if(!body.children.length){
  body.innerHTML='<div class="brief"><div class="row"><h3>'+esc(role)+' · Work board</h3>'+select('state','Progress',['planned','active','blocked','complete'],a?.state)+'</div><div class="cols">'+input('assignment','Assignment',a?.assignment||'','textarea')+input('report','Message & findings',a?.report||'','textarea',true)+'</div><div class="row"><small>Ctrl + Enter to save · Escape to close</small><div class="line">'+btn('Cancel','discard:'+n)+btn('Save changes','saveRole:'+n,'bright')+'</div></div></div>'
  body.querySelector('[name=assignment]').placeholder='What needs to be done?'
  body.querySelector('[name=report]').placeholder='Add an update, decision or review note…'
  d.onkeydown=e=>{
   if(e.key==='Escape'){closeBrief(n);$('[aria-controls="brief'+n+'"]').focus()}
   if(e.key==='Enter'&&(e.ctrlKey||e.metaKey))d.querySelector('[data-do^="saveRole"]').click()
  }
 }
 d.inert=false;d.classList.add('expanded')
 $('[aria-controls="brief'+n+'"]').setAttribute('aria-expanded','true')
 body.querySelector('textarea').focus({preventScroll:true})
 setTimeout(()=>{if(d.isConnected&&!d.inert)d.scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'})},290)
}
async function saveRole(n){
 const d=$('#brief'+n),f=k=>d.querySelector('[name='+k+']').value.trim()
 if(!f('assignment')){d.querySelector('textarea').focus();throw Error('Add an assignment before saving.')}
 const payload={role:data.role_names[n],assignment:f('assignment'),state:f('state'),report:f('report')||undefined}
 await act('assign_role',payload)
 if(!d.isConnected)return
 const row=d.previousElementSibling
 row.querySelector('.ellipsis').textContent=payload.assignment
 row.querySelector('.chip').outerHTML=chip(payload.state)
 data.roles=[...data.roles.filter(r=>r.role!==payload.role),payload]
 $('#crewCount').textContent=data.roles.filter(r=>r.state==='complete').length+' of '+data.role_names.length+' complete'
 closeBrief(n)
 toast('Saved · '+payload.role)
 d.dataset.reset='yes'
}
function library(){
 $('#view').innerHTML=`<div class="row mb"><h2>Productions</h2><div class="tools">${btn('Archive','archive')}</div></div>
<div class="libraryGrid">${data.items.map(i=>'<button class="production '+(i.id===pr.id?'current':'')+'" data-do="project:'+esc(i.id)+'" title="'+esc(i.title)+'"><div class="poster"><img alt="" loading="lazy" src="poster/'+esc(i.id)+'/'+i.selected+'">'+(i.id===pr.id?'<span>Open</span>':'')+'</div><b>'+esc(i.title)+'</b><small class="ellipsis">'+esc(i.series||'Independent')+(i.selected?' · V'+i.selected:'')+'</small></button>').join('')}</div>
 <div class="gap row mb"><h2>Production files</h2>${btn('Register asset','asset')}</div><div class="wrap">${data.media.filter(f=>f!=='studio.blend').map(f=>link(f,media(f))).join('')}${data.archives.map(f=>link('Project ZIP','archive/'+f)).join('')}</div>
 <details class="extra gap"><summary>Series and shared references</summary><div class="stack"><div class="wrap">${btn('New series','series')}${pr.series?btn('Queue series','runSeries'):''}</div>${data.assets.map(a=>'<div class="panel pad"><div class="row"><h3>'+esc(a.name)+'</h3>'+chip(a.kind)+'</div><p>'+esc(a.notes)+'</p><small>'+esc(a.path)+'</small>'+(/\.(wav|mp3)$/i.test(a.path)?'<audio controls preload="none" src="asset/'+a.id+'"></audio>':/\.glb$/i.test(a.path)?'<iframe allowfullscreen title="Registered 3D asset" src="viewport/index.html?registered='+a.id+'&name='+encodeURIComponent(a.name)+'"></iframe>':'')+'</div>').join('')||'<small>Registered references appear here and in episodes of the same series.</small>'}</div></details>`
}
function timeline(){
 if(!timed()){
  $('#view').innerHTML='<div class="panel pad stack"><h2>Choose shot timing first</h2><p class="dim">Open the storyboard to time the shots before mixing audio.</p><div>'+btn('Open storyboard','page:Storyboard','bright')+'</div></div>'
  return
 }
 const frames=shots.at(-1).last,sec=frames/p.fps
 const stems=['voice','music','effects'].map((key,i)=>{
  const file=data.assets.find(a=>a.kind===key&&a.project===pr.id&&a.path)
  const src=file&&key!=='voice'?'asset/'+file.id:has(key+'.wav')?media(key+'.wav'):''
  return {key,src,label:['Narration','Music','Effects'][i]}
 })
 const spacing=[1,2,5,10,15,30,60,120,300].find(s=>sec/s<=14)||Math.ceil(sec/14)
 const tickCount=Math.ceil(sec/spacing)
 const labels=Array.from({length:tickCount},(_,i)=>'<span style="left:'+i*spacing*100/sec+'%">'+time(i*spacing)+'</span>').join('')
 const lanes=stems.map(({src,key,label},i)=>'<div class="lane '+key+'Track">'+(!src?'<span class="dim">No '+label.toLowerCase()+' attached</span>':!i&&data.wave.length?data.wave.map(n=>'<i style="height:'+Math.max(6,n)+'%"></i>').join(''):'<span>'+label+' · source track</span>')+'</div>').join('')
 const mixer=stems.map(({key,src,label},i)=>'<div class="mixrow">'+slider(key+'_db',label+' · dB',-60,12,.5,pr.mix[key+'_db']??0)+
 (src?btn('Solo','solo:'+i,'','','aria-label="Solo '+label+'" aria-pressed="false" data-src="'+esc(src)+'"'):key==='voice'?'<small>Silent</small>':btn('Add','asset:'+key))+'</div>').join('')
 $('#view').innerHTML='<div class="editTop"><div class="monitor"><div class="picture">'+(has('film.mp4')?'<video id="player" playsinline preload="auto" src="'+media('film.mp4')+'"></video>':has('preview.png')?'<img id="still" alt="Storyboard still">':'<div class="pad"><h2>Timing preview</h2><p class="dim">Render a storyboard or movie for picture playback.</p></div>')+'</div><div class="caption"><strong id="shotNumber"></strong><span id="shotText"></span></div></div>'+
 '<aside class="panel pad stack" id="side"><div class="row"><h2>Audio mix</h2><small id="listen">Current cut</small></div>'+mixer+
 '<audio id="solo" hidden></audio><small>Solo plays one source. Levels apply to the next rendered mix.</small><div class="row">'+btn('Add audio','asset:music')+btn('Render mix','mix','bright','',has('film.mp4')&&stems.some(a=>a.src)?'':'disabled')+'</div></aside></div>'+
 '<div class="panel editTracks"><div class="row trackHead"><h2>Sequence</h2><small>'+shots.length+' shots · '+frames+' frames · '+p.fps+' fps</small></div>'+transport()+
 '<div class="trackBody"><div class="trackNames"><small>Time</small><b>Picture</b>'+stems.map(a=>'<b>'+a.label+'</b>').join('')+'</div>'+
 '<div id="laneScroll"><div id="lanes" style="min-width:'+Math.max(320,shots.length*78,tickCount*52)+'px"><div class="scale" style="background-size:'+(100*spacing/sec)+'% 5px">'+labels+'</div><div class="movieLane">'+
 shots.map((b,i)=>'<button type="button" class="clip" style="width:'+(100*(b.last-b.first+1)/frames)+'%" title="'+esc(b.text)+'" aria-label="Shot '+(i+1)+'">'+firstImage(b)+'<strong>'+pad(i+1)+' · '+esc(cap(b.place))+'</strong></button>').join('')+'</div>'+lanes+'<div id="needle"></div></div></div></div></div>'
 const board=$('#lanes')
 let moving=false
 const move=e=>{
  const box=board.getBoundingClientRect()
  seekFrame((e.clientX-box.left)*frames/box.width)
 }
 board.onpointerdown=e=>{if(e.button!==0)return;moving=true;board.setPointerCapture(e.pointerId);move(e)}
 board.onpointermove=e=>{if(moving)move(e)}
 board.onlostpointercapture=()=>moving=false
 all('.clip').forEach((b,i)=>b.onclick=e=>{if(e.detail===0)seekFrame(shots[i].first-1)})
 const a=$('#solo')
 a.ontimeupdate=()=>{if(a.isConnected&&!a.paused){if($('#player')&&Math.abs($('#player').currentTime-a.currentTime)>.12)$('#player').currentTime=a.currentTime;sync(a.currentTime);if(a.currentTime>=sec)stopSolo()}}
 a.onpause=()=>{if(a.isConnected&&a.getAttribute('src'))updateClock(a.currentTime)}
 a.onended=()=>{stopSolo();updateClock($('#player')?.currentTime||0)}
 bindTransport()
 seekFrame(shots[idx].first-1)
}
function stopSolo(){
 const a=$('#solo')
 if(!a)return
 if(a.getAttribute('src')){a.pause();a.removeAttribute('src');a.load()}
 all('[data-do^="solo:"]').forEach(b=>{b.setAttribute('aria-pressed','false');b.textContent='Solo'})
 $('#listen').textContent='Current cut'
}
async function soloTrack(i){
 const b=$('[data-do="solo:'+i+'"]'),a=$('#solo'),v=$('#player')
 const active=b.getAttribute('aria-pressed')==='true'
 v?.pause();stopSolo()
 if(!active){
  b.setAttribute('aria-pressed','true');b.textContent='Stop'
  $('#listen').textContent=b.getAttribute('aria-label')
  a.src=b.dataset.src
  a.currentTime=+$('#scrub').value/p.fps
  try{await a.play()}catch(err){stopSolo();throw err}
 }
 updateClock(+$('#scrub').value/p.fps)
}
function modal(title,fields,label,fn){
 $('form').reset();$('#warning').textContent='';$('#dialogTitle').textContent=title;$('#formFields').innerHTML=fields;$('#submit').textContent=label;$('#submit').hidden=!fn;submitter=fn;$('dialog').showModal()
}
function input(k,label,value='',type='text',optional=false){
 let attrs='name="'+k+'" '+(optional?'':'required')
 return '<label>'+label+(type==='textarea'?'<textarea '+attrs+'>'+esc(value)+'</textarea>':'<input type="'+type+'" '+attrs+' value="'+esc(value)+'">')+'</label>'
}
function select(k,label,items,v){return '<label>'+label+'<select name="'+k+'">'+opt(items,v)+'</select></label>'}
function srcOptions(){return Object.fromEntries(all('#side input[type=range]').map(a=>[a.name,Number(a.value)]))}
async function enqueue(mode){
 const args={mode,device:$('#device')?.value||data.defaults.device}
 if(['preview','shot'].includes(mode)){
  Object.assign(args,srcOptions(),{shot:idx+1})
  if(mode==='preview')args.frame=screenFrame()
 }
 const r=await act('queue_render',{options:args})
 toast('V'+r.id+' · '+r.state)
}
function locate(n){
 if(pr.selected!==n.version)return act('select_version',{id:n.version}).then(()=>refresh(true)).then(()=>locate(n))
 tab='Notes';navigate('Studio');at(n.shot-1,(n.frame-1)/(p.fps||1));rect=n.rect;draw=!!rect;paint()
}
async function execute(command){
 const [what,arg,arg2]=command.split(':'),n=Number(arg)
 switch(what){
 case 'close':$('dialog').close();return
 case 'page':if(pr)navigate(arg);return
 case 'project':choose(arg);return
 case 'model':asset=arg;models();return
 case 'scene':asset='scene';page='Worlds';render();return
 case 'origin':if(!data.original.includes(arg2)){chosen=arg2;await refresh(true)};idx=n-1;navigate('Studio');return
 case 'shot':if(page!=='Studio'&&page!=='Timeline'){tab='Shot';navigate('Studio')}draw=false;rect=null;paint();at(n);return
 case 'tab':tab=arg;if(tab!=='Notes'){draw=false;rect=null;paint()}side();return
 case 'compare':toggleCompare();return
 case 'layout':compareLayout(arg);return
 case 'jump':jumpShot(n);return
 case 'solo':return soloTrack(n)
 case 'step':seekFrame(+$('#scrub').value+n);return
 case 'playhead':{
  const a=$('#solo')?.getAttribute('src')?$('#solo'):$('#player')
  if(a.paused)await a.play();else a.pause()
  updateClock(a.currentTime);return}
 case 'voice':{
 const a=$('#voice'),v=$('#player');if(a.paused){if(v){v.pause();a.currentTime=v.currentTime}await a.play()}else a.pause();return}
 case 'draw':if($('.comparing'))toggleCompare();$('#player')?.pause();$('#voice')?.pause();draw=!draw;tab='Notes';side();paint();return
 case 'clear':rect=null;paint();return
 case 'saveNote':{
 let text=$('#note').value.trim();if(!text)throw Error('Enter a comment first.')
 await act('annotate',{text,shot:idx+1,frame:timed()?screenFrame():1,...(rect?{rect}:{})});rect=null;draw=false;paint();await refresh();side();toast('Frame note saved');return}
 case 'locate':return locate(data.notes.find(z=>z.id===n))
 case 'resolve':await call('resolve_note',{id:n,resolved:!data.notes.find(z=>z.id===n).resolved});break
 case 'approve':await act('approve',{stage:arg,...(+arg2?{shot:+arg2}:{}),approved:!approved(arg,+arg2)});break
 case 'gates':chosen=arg;page='Review';break
 case 'check':await act('review_project');break
 case 'render':await enqueue(arg);break
 case 'select':await act('select_version',{id:n});break
 case 'cancel':case 'resume':await call('control_job',{id:n,action:what});break
 case 'show':{
 let j=data.queue.find(j=>j.id===n)
 const src=media(j.result.file,n,j.project)
 return modal('V'+n+' · '+jobMode(j),(j.result.file==='film.mp4'?'<video style="width:100%" controls src="'+src+'"></video>':'<img style="width:100%" src="'+src+'" alt="Rendered preview">')+facts({'Frames':j.result.frames,'Device':j.options.device,'Exposure':j.options.exposure,'Zoom':j.options.zoom})+link('Download',src),'Use this version',j.result.mode==='preview'?null:async()=>{await call('select_version',{project:j.project,id:n});chosen=j.project;page='Studio'})}
 case 'mix':await act('set_mix',srcOptions());await enqueue('mix');break
 case 'episode':await act('run_episode',{device:$('#device').value});break
 case 'runSeries':return modal('Queue '+pr.series,'<p>Queue timed episodes for this series under their current approval policies. Untimed episodes will be skipped.</p>','Queue series',async()=>{let r=await call('run_series',{series:pr.series});toast(r.filter(q=>q.jobs).length+' timed episodes queued');page='Renders'})
 case 'blender':case 'folder':await act(what);return
 case 'archive':return modal('Archive this version','<label><input type="checkbox" name="include"> Include all source frames</label>','Create ZIP',async a=>{let r=await act('archive_project',{include_frames:!!a.include});toast('Created '+r.name)})
 case 'fork':return modal('Create a branch',input('title','Title',pr.title+' · Revision')+input('series','Series',pr.series,'text',true),'Create branch',async a=>{let r=await act('fork_project',{...a,series:a.series||undefined,mode:pr.mode});chosen=r.project;page='Studio'})
 case 'edit':{
 const b=shots[n],cast=b.cast.map(j=>p.actors[j].name)
 const form=input('text','Narration',b.text,'textarea')+select('place','Location',[...new Set([b.place,'forest','village','meadow','snow','shore','space'])],b.place)+select('light','Lighting',['day','night'],b.night?'night':'day')+select('focus','Lead',cast,p.actors[b.focus].name)+select('action','Action',[...new Set([b.action,'walk','wave','jump','bow','dance','idle'])],b.action)+(b.prop?select('owner','Hold '+esc(b.prop.kind),['On the ground',...cast],p.actors[b.prop.owner]?.name):'')
 return modal('Shot '+pad(n+1),form+'<small>Saving changes resets approvals. The original story stays in the project.</small>','Save shot',async a=>{
 const plan=structuredClone({actors:p.actors,shots}),s=plan.shots[n]
 Object.assign(s,{text:a.text.trim(),night:a.light==='night',place:a.place,action:a.action,focus:b.cast[cast.indexOf(a.focus)]})
 if(s.prop)Object.assign(s.prop,{owner:b.cast[cast.indexOf(a.owner)]??null,place:a.place})
 await act('update_plan',{plan})})}
 case 'new':return modal('New story',input('title','Title')+input('series','Series (optional)','','text',true)+input('story','Story','','textarea')+select('mode','Review policy',['milestones','manual','autonomous'])+'<small>Start with a shot plan. Ask Codex to direct and attach a new Sound performance.</small>','Plan shots',async a=>{const r=await call('create_project',{...a,series:a.series||undefined});chosen=r.project;page='Storyboard'})
 case 'series':return modal('Plan a series',input('series','Series title')+input('episodes','Episode stories · separate with a blank line','','textarea'),'Plan episodes',async a=>{const r=await call('create_series',{series:a.series,episodes:a.episodes.trim().split(/\n\s*\n/g).map((story,i)=>({title:a.series+' · '+pad(i+1),story}))});chosen=r[0].project})
 case 'asset':return modal('Register a reference',select('kind','Kind',['character','world','prop','voice','music','effects','reference'],arg)+input('name','Name')+input('path','Workspace path (optional)','','text',true)+input('notes','Continuity notes','','textarea',true)+'<small>Use permitted source files from takes, films, assets or viewport. For music and effects use a WAV or MP3.</small>','Register',a=>act('register_asset',{...a,path:a.path||undefined,notes:a.notes||undefined}))
 case 'silent':return modal('Time a silent film',input('seconds','Seconds per shot','2')+select('quality','Quality',['Draft','Standard','HD'],data.defaults.quality)+'<p>This locks the plan. Create another project to attach narration.</p>','Time shots',a=>act('time_silent',{seconds:Number(a.seconds),quality:a.quality}))
 case 'attach':return modal('Time a performance',input('path','Reviewed WAV path')+input('cuts','Cut times in seconds, separated by commas','','text',shots.length===1)+select('quality','Quality',['Draft','Standard','HD'],data.defaults.quality),'Attach',a=>act('attach_narration',{...a,cuts:a.cuts.trim()?a.cuts.split(',').map(Number):[]}))
 case 'assign':openBrief(n);return
 case 'discard':closeBrief(n);$('#brief'+n).dataset.reset='yes';return
 case 'saveRole':return saveRole(n)
 case 'job':return modal('Queue a production task',select('mode','Task',['board','animatic','build','mix','export'])+select('device','Device',['CPU','GPU'],$('[id=device]').value),'Queue',a=>act('queue_render',{options:a}))
 case 'exportModel':{
 toast('Reading Blender objects…')
 let roots=await act('list_models')
 return modal('Import a Blender pose',select('root','Object',roots.map(r=>r.name))+input('name','Model name')+select('kind','Category',['character','world','prop'])+input('frame','Frame','1','number')+'<small>Creates a static snapshot of the selected hierarchy.</small>','Export model',async a=>{let r=await act('export_model',{...a,frame:Number(a.frame),asset_id:'model-'+Date.now()});asset=r.id;page=a.kind==='world'?'Worlds':'Characters'})}
 }
 await refresh(true)
}
document.addEventListener('click',async e=>{
 let b=e.target.closest('[data-do]');if(!b||b.disabled)return
 try{b.disabled=true;await execute(b.dataset.do)}catch(e){toast(e.message)}finally{b.disabled=false}
})
document.addEventListener('input',e=>{if(e.target.type==='range'&&e.target.closest('label'))e.target.closest('label').querySelector('output').textContent=e.target.value})
document.addEventListener('change',async e=>{if(e.target.id==='policy'){try{await act('set_mode',{mode:e.target.value});await refresh(true)}catch(err){toast(err.message)}}})
$('form').onsubmit=async e=>{
 e.preventDefault();$('#submit').disabled=true
 try{await submitter(Object.fromEntries(new FormData(e.target)));$('dialog').close();await refresh(true)}
 catch(err){$('#warning').textContent=err.message}finally{$('#submit').disabled=false}
}
$('dialog').onclose=()=>{if(!$('dialog').open)$('#formFields').replaceChildren()}
refresh(true);setInterval(()=>refresh(),2300)
