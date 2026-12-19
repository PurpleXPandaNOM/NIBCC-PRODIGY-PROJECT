const brand='Rooted', device=Intl.DateTimeFormat().resolvedOptions().timeZone
const $=s=>document.querySelector(s),main=$('main'),side=$('aside'),dialog=$('dialog')
document.documentElement.dataset.theme=localStorage.darkMode=='yes'?'dark':'light'
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'","&#39;")
const nav=['My Garden','AI Tutor','Learning Map','Calendar','Practice','Progress','Teacher Connect','Settings'],symbols=['garden','chat','map','calendar','book','chart','people','settings']
const staff=['Overview','Courses','Review','Calendar','Requests'],staffIcons=['chart','book','garden','calendar','chat']
const stages=['Seed','Sprout','Seedling','Young plant','Sapling','Developing tree','Mature tree','Flourishing tree']
let S,T,C=3,page=0,day,view='Day',filter='',subject='',practice='Short answer',timer,toastId,consent='',theme,selectedSubject='',feedback=null
const topic=id=>S.topics.find(x=>x.id==id),ev=id=>S.evidence.find(e=>e.concept==id),subjs=()=>[...new Set(S.topics.map(t=>t.subject))]
function localNow(){return new Date(new Date().toLocaleString('en-US',{timeZone:S.user.zone}))}
const dateKey=d=>[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')
const today=()=>dateKey(localNow()),dt=s=>new Date(s.length==10?s+'T12:00':s),dateLabel=(s,full=false)=>dt(s).toLocaleDateString('en-US',{weekday:full?'long':'short',month:full?'long':'short',day:'numeric',year:full?'numeric':undefined}),clock=s=>dt(s).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})
const due=c=>S.events.find(e=>e.concept==c&&e.kind=='Revision')
const status=e=>e.status||(e.weak?'Needs practice':due(e.concept)?.start.slice(0,10)<=today()?'Revision due':e.wins>=3?'Understanding demonstrated':e.wins?'Learning':'Not started')
const btn=(label,fn,cls='')=>`<button class="${cls}" onclick="${fn}">${label}</button>`
const options=(values,current)=>values.map(v=>{let [id,n]=Array.isArray(v)?v:[v,v];return `<option value="${esc(id)}" ${id==current?'selected':''}>${esc(n)}</option>`}).join('')
const select=(key,list,value,change='')=>`<select aria-label="${key}" name="${key}" onchange="${change}">${options(list,value)}</select>`
const field=(title,key,value='',type='text',attrs='required')=>`<label>${title}<input name="${key}" type="${type}" value="${esc(value)}" ${attrs}></label>`
const choices=()=>S.topics.map(t=>[t.id,t.subject+' · '+t.title])
const picker=()=>select('Topic',choices(),C,'choose(+this.value)')
const pill=x=>'<span class="pill">'+esc(x)+'</span>'
const empty=x=>'<p class="muted">'+x+'</p>'
function toast(msg){(dialog.open?dialog:document.body).append($('#toast'));$('#toast').textContent=msg;clearTimeout(toastId);toastId=setTimeout(()=>$('#toast').textContent='',3800)}
function modal(title,content){document.body.append($('#toast'));dialog.innerHTML=`<div class="between"><h2>${esc(title)}</h2>${btn(icon('close'),'dialog.close()','round')}</div>${content}`;dialog.showModal()}
async function api(action,data={}){
 let response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,c:C,device,...data})})
 let json=await response.json()
 if(json.error){toast(json.error);throw Error(json.error)}
 S=json;T=S.user?.role=='teacher'
 if(!day&&S.user)day=today()
 return S.result
}
async function save(action,data={},msg='Saved'){let r=await api(action,data);if(r?.selected)C=r.selected;dialog.close();render();toast(msg)}
function values(f){return Object.fromEntries(new FormData(f))}
function go(i,c=C){page=i;C=c;feedback=null;consent='';dialog.close();side.classList.remove('open');window.scrollTo(0,0);render()}
function choose(c){go(page,c)}
async function login(id){sessionStorage.removeItem("live");await api(id?'demo':'logout',{id});day=null;if(S.user)day=today();go(0,3)}
function accounts(){return '<p>Local demo · Synthetic accounts only</p>'+['Aanya Patel · Student','Mira Shah · Teacher','Leo Park · Student'].map((n,i)=>btn(pixel('avatar',32)+n+icon('right'),'login('+(i+1)+')','row')).join('')+(S.user?btn('Sign out','login(0)'):'')}
document.addEventListener('pointerdown',e=>{if(side.classList.contains('open')&&!side.contains(e.target))side.classList.remove('open')})
function render(){
 forest?.dispose(); forest=null
 clearInterval(timer)
 const logo='<div class="logo">'+pixel('logo',42)+brand+'</div>'
 if(!S.user){side.innerHTML='';main.innerHTML='<section class="signin">'+logo+'<p>Grow what you know.</p>'+accounts()+'</section>';return}
 const items=T?staff:nav
 let pending=S.packets.filter(p=>T?!p.reply:p.reply)
 side.innerHTML=logo+'<nav>'+items.map((n,i)=>btn(icon((T?staffIcons:symbols)[i],21)+n,'go('+i+')',page==i?'active':'')).join('')+'</nav><div class="spacer"></div>'+(!T?btn(icon('shield')+'Privacy center','privacy()','private'):'')+btn('<span class="avatar">'+pixel('avatar',34)+'</span><span>'+esc(S.user.name)+'<small>'+ (T?'Teacher':'Student')+' · Demo</small></span>'+icon('down'),"modal(\'Switch account\',accounts())",'profile')
 let title=T?items[page]:page?items[page]:'Welcome back, '+esc(S.user.name.split(' ')[0])+'!'
 main.innerHTML=`<header>${btn(icon('menu'),"side.classList.toggle('open')",'mobile')}<h1>${title}</h1>${!page&&!T?pixel('sun',33):''}<div class="spacer"></div>${btn(icon('calendar')+dateLabel(today(),true),'day=today();go(3)','date')}${btn(icon('bell',21),"notifications()",'round '+(pending.length?'dot':''))}</header><div id="screen"></div>`
 $('#screen').innerHTML=(T?[overview,courses,proof,calendar,packets]:[garden,chat,mapPage,calendar,quiz,progress,packets,settings])[page]()
 if(!T&&!page)draw()
 if(!T&&page==1){let box=$('.messages');box.scrollTop=box.scrollHeight}
 if(!T&&page==4&&topic(C).mode=='practice'&&!feedback){api('start');let start=Date.now();timer=setInterval(()=>{if($('#timer'))$('#timer').textContent=Math.floor((Date.now()-start)/1000)+'s'},1000)}
 document.querySelectorAll('button').forEach(b=>{if(!b.textContent.trim())b.setAttribute('aria-label',b.onclick?.toString().split('{').pop().split('(')[0].trim()||'Open')})
}
function notifications(){modal('Updates',S.packets.map(p=>btn(esc(topic(p.concept).title)+' · '+esc(p.reply||p.reason),'go('+(T?4:6)+')','row')).join('')||empty('No requests yet.'))}
function points(){
 let leaves=S.evidence.filter(e=>!selectedSubject||topic(e.concept).subject==selectedSubject)
 return leaves.reduce((n,e)=>n+Math.min(4,e.wins)+(e.status=='Teacher verified'?2:0),0)
}
const stage=()=>Math.min(7,Math.ceil(Math.sqrt(points()*2)))
function currentSky(){return localStorage.sky||sky(localNow().getHours())}
function setDarkMode(enabled){
 localStorage.darkMode=enabled?'yes':'no'
 document.documentElement.dataset.theme=enabled?'dark':'light'
}
function draw(){
 theme=currentSky()
 const still=localStorage.still=='yes'||matchMedia('(prefers-reduced-motion:reduce)').matches
 const canvas=$('#scene')
 if(window.THREE && canvas.getContext('webgl2',{antialias:true})){
   forest=createForest(canvas,theme,still)
 }else{
   landscape(canvas,stage(),theme,still)
   canvas.onclick=tree
 }
}
setInterval(()=>{if($('#scene')&&theme!=currentSky())render()},30000)
function lighting(){modal('Garden atmosphere',['Automatic','Morning','Daytime','Evening','Night'].map((m,i)=>btn(m+((localStorage.sky||'Automatic')==m?' ✓':''),"localStorage.sky='"+(i?m:'')+"';dialog.close();render()",'row')).join(''))}
function garden(){
 let tasks=S.events.filter(e=>e.start.startsWith(today())&&e.kind!='Activity')
 let next=S.topics.find(t=>ev(t.id).weak&&t.mode=='practice')||S.topics.find(t=>t.mode=='practice'&&due(t.id)?.start.slice(0,10)<=today())||S.topics.find(t=>t.mode=='practice')||topic(C)
 const st=stage(),score=points(),low=Math.floor((st-1)**2/2),high=Math.floor(st**2/2)+1
 let events=tasks.slice(0,4)
 if(!events.some(e=>e.kind=='Revision')&&tasks.find(e=>e.kind=='Revision'))events[3]=tasks.find(e=>e.kind=='Revision')
 return `<section class="hero">
 <canvas id="scene" tabindex="0" aria-label="Knowledge forest. Drag to rotate, use arrows to move, plus or minus to zoom."></canvas>
 <div id="markers"></div><div id="trail"></div><div id="controls"></div><div id="leaf"></div>
 ${btn(currentSky()=='Night'?'☾ Night '+icon('down',15):pixel('sun',20)+currentSky()+icon('down',15),'lighting()','weather')}
 ${btn(icon('expand'),"document.fullscreenElement?document.exitFullscreen():$('.hero').requestFullscreen()",'expand')}
 <div class="treeinfo"><div class="kicker">STAGE ${st+1} / 8</div><h2>${esc(selectedSubject||'Knowledge')} Forest</h2>
 <div class="flex"><progress value="${st==7?1:score-low}" max="${st==7?1:high-low}"></progress>${stages[st]}</div></div>
 ${btn(icon('leaf')+'Explore tree'+icon('arrow',17),'tree()','explore')}</section>
 <section class="between"><div><h2>Study a new subject</h2><small>Add your reading and first practice question.</small></div>${btn('Add subject','newSubject()','primary')}</section>
 <div class="columns"><section><div class="between"><h2>Today’s plan</h2>${btn('View calendar '+icon('arrow',16),'day=today();go(3)','link')}</div>
 ${events.map(eventRow).join('')||empty('No activities planned for today.')}</section>
 <div><section class="continue"><div class="between"><h2>Continue learning</h2>${icon('book',22)}</div>
 <div class="lesson"><div class="bigicon">${pixel(next.subject=='Physics'?'flask':'book',52)}</div><div><small>${esc(next.subject)} &nbsp; / &nbsp; ${esc(next.module)}</small><h3>${esc(next.title)}</h3>${icon('clock',14)} 20 min &nbsp; · &nbsp; ${status(ev(next.id))}</div></div>
 ${btn('Continue learning '+icon('arrow'),'go(4,'+next.id+')','primary wide')}</section></div></div>
 <div class="columns"><section><h2>Upcoming deadlines</h2>${S.events.filter(e=>e.start>=today()&&['Assignment','Exam'].includes(e.kind)).slice(0,3).map(eventRow).join('')||empty('You’re all caught up.')}</section><section><h2>Recent growth</h2>${S.attempts.slice(-3).reverse().map(a=>'<p>'+esc(topic(a.concept).title)+' · '+(a.correct?'Recall successful':'Review scheduled')+'</p>').join('')||empty('Your next practice result will appear here.')}${btn('See progress '+icon('arrow'),'go(5)','link')}</section></div>`
}
function tree(){
 if(forest)return forest.enter()
 modal('Knowledge Tree',select('Subject',['All subjects',...subjs()],selectedSubject,"selectedSubject=this.value=='All subjects'?'':this.value;render();tree()")+'<p>'+stages[stage()]+' · '+points()+' growth points</p>'+branches())
}
function branches(){return subjs().filter(s=>!selectedSubject||s==selectedSubject).map(s=>'<h3>'+esc(s)+'</h3>'+S.topics.filter(t=>t.subject==s).map(t=>btn(icon('leaf')+esc(t.title)+'<span class="spacer"></span>'+pill(status(ev(t.id)))+icon('right'),'detail('+t.id+')','row')).join('')).join('')}
function mapPage(){selectedSubject='';return '<section>'+branches()+'</section>'}
function detail(c){
 let t=topic(c),e=ev(c),next=due(c)
 modal(t.title,pill(t.mode)+' '+pill(status(e))+'<p>'+esc(t.module)+' · '+e.wins+' independent successes</p>'+(t.pre?btn('Prerequisite · '+esc(topic(t.pre).title),'detail('+t.pre+')','link'):'')+(S.exemplars.some(x=>x.approved&&x.concept==c)&&t.tip?'<p>Class rubric example · '+esc(t.tip)+'</p>':'')+'<p>Next review · '+(next?dateLabel(next.start)+' at '+clock(next.start):'Unscheduled')+'</p>'+S.materials.filter(m=>m.concept==c).map(m=>'<details><summary>'+esc(m.title)+'</summary>'+esc(m.body)+'</details>').join('')+'<div class="flex">'+btn('AI Tutor','go(1,'+c+')','primary')+(t.mode=='practice'?btn('Practice','go(4,'+c+')','outline')+btn('Record review',"save('review',{c:"+c+"},'Review scheduled')",'outline'):'')+'</div>')
}
function eventRow(e){
 let t=topic(e.concept)
 return btn(`<span class="tile ${e.kind=='Revision'?'gold':t.subject=='Physics'?'blue':'mint'}">${pixel(e.kind=='Revision'?'pencil':t.subject=='Physics'?'flask':'book',28)}</span><span><b>${esc(e.kind=='Revision'?t.title+' review':e.title)}</b><small>${esc(t.subject)} · ${esc(e.kind)}</small></span><span class="spacer"></span><span class="time">${e.start.startsWith(today())?clock(e.start):dateLabel(e.start)}</span>${icon('right',17)}`,'eventInfo('+e.id+')','row')
}
function eventInfo(id){
 let e=S.events.find(x=>x.id==id),c=e.concept
 modal(e.title,'<p>'+dateLabel(e.start)+' · '+clock(e.start)+' · '+e.minutes+' min</p><p>'+esc(topic(c).title)+' · '+esc(e.reason||e.kind)+'</p><div class="flex">'+(!T?btn('Open topic','detail('+c+')','primary'):'')+(e.owner==(T?0:S.user.id)&&e.kind!='Activity'?btn('Reschedule','editEvent('+id+')','outline')+btn('Delete',"save('delete',{id:"+id+",c:"+c+"})",'outline'):'')+'</div>')
}
function editEvent(id){
 let e=S.events.find(x=>x.id==id)||{}
 modal(id?'Edit event':'Add event',`<form onsubmit="event.preventDefault();save('event',{...values(this),id:${id||0}})">
 ${field('Title','title',e.title)}${select('c',choices(),e.concept||C)}${select('kind',['Study','Lecture','Assignment','Exam','Revision','Office hours','Meeting','Break'],e.kind)}
 ${field('Start','start',e.start||day+'T16:00','datetime-local')}${field('Minutes','minutes',e.minutes||30,'number','required min="1" max="1440"')}${field('Weekly occurrences','repeat',1,'number','required min="1" max="52"')}<button class="primary">Save event</button></form>`)
}
function calendar(){
 let d=dt(day),n=view=='Day'?1:view=='Week'?7:new Date(d.getFullYear(),d.getMonth()+1,0).getDate()
 if(view=='Month')d.setDate(1)
 if(view=='Week')d.setDate(d.getDate()-d.getDay())
 let cells=''
 for(let i=0;i<n;i++){
 let key=dateKey(d),list=S.events.filter(e=>e.start.startsWith(key)&&(!filter||filter==e.kind)&&(!subject||topic(e.concept).subject==subject))
 cells+='<div class="cell '+(key==today()?'current':'')+'">'+btn(dateLabel(key),"day='"+key+"';view='Day';render()",'link')+(n==1?list.map(eventRow).join('')||empty('Nothing scheduled.'):list.map(e=>btn(clock(e.start)+' '+esc(e.kind=='Revision'?topic(e.concept).title:e.title),'eventInfo('+e.id+')','mini')).join(''))+'</div>'
 d.setDate(d.getDate()+1)
 }
 return `<section><div class="flex">${select('View',['Day','Week','Month'],view,'view=this.value;render()')}${field('','date',day,'date','onchange="if(this.value){day=this.value;render()}"')}${select('Type',[['','All types'],...new Set(S.events.map(e=>e.kind))],filter,'filter=this.value;render()')}${select('Subject',[['','All subjects'],...subjs()],subject,'subject=this.value;render()')}${btn(icon('plus')+'Add','editEvent()','primary')}<label class="link">Import CSV<input hidden type="file" accept=".csv" onchange="importFile(this.files[0])"></label></div><div class="${n>1?'grid':''}">${cells}</div></section>`+(!T?'<section><h2>Revision plan · next 14 days</h2>'+S.events.filter(e=>e.kind=='Revision'&&(dt(e.start)-dt(today()))/86400000<=14.5).map(eventRow).join('')+'</section>':'')
}
async function importFile(f){
 let count=0
 try{for(let line of (await f.text()).trim().split(/\r?\n/)){
 let [title,start,minutes,kind,c]=line.split(',')
 await api('event',{title,start,minutes,kind,c,repeat:1});count++
 }}finally{render();toast('Imported '+count+' events. Format: title,start,minutes,kind,topic ID')}
}
function chat(){
 let t=topic(C),dial=t.dial<0?(ev(C).step?1:2):t.dial
 let messages=S.chats.filter(x=>x.concept==C)
 return `<section><div class="flex">${picker()}${pill(t.mode)}${pill(t.locked?'AI-free':['Explain','Coach','Guide','Partner'][dial])}</div><p class="muted">${S.gemini?.enabled?'<label><input id="live" type="checkbox" '+(sessionStorage.live==='yes'?'checked':'')+' onchange="sessionStorage.live=this.checked?\'yes\':\'no\'"> Use Gemini · '+esc(S.gemini.model)+' · Adult demo only. Send fictional questions and course context to Google.</label>':'Local demo tutor · scripted course guidance · synthetic data only'}</p>
 ${readingList()}<div class="messages">${messages.map(m=>'<div class="mine">'+esc(m.message)+'</div><div class="reply">'+(S.audit.some(a=>a.ts===m.ts&&a.reason.endsWith("· Gemini"))?"<small>Gemini</small>":"")+esc(m.reply)+(m.reply.includes('Tele-MANAS')?' <a href="tel:+9114416">14416</a>':'')+'</div>').join('')||'<div class="reply">What have you tried so far?</div>'}</div>
 <div class="flex">${['Explain this concept','Hint','Give me the answer','My feedback','Exam prep','Talk to my teacher'].map(s=>btn(s,"send('"+s+"')",'outline')).join('')}</div>
 <form class="flex" onsubmit="event.preventDefault();send(this.message.value)"><input name="message" placeholder="Share a step or ask a question…" required maxlength="1500"><button class="primary">Send ${icon('arrow')}</button></form>
 <div class="between"><small>Source · ${esc(t.module)} / ${esc(t.title)}</small>${btn('Open practice','go(4)','link')}</div></section>`
}
let sending=false
async function send(message){
 if(sending)return
 sending=true
 const form=$('.messages + .flex + form')
 const synthetic=!!$('#live')?.checked
 if(form)form.querySelector('button').textContent='Thinking…'
 try{
  const c=C
  const r=await api('chat',{message,synthetic})
  if(c!==C||![1,6].includes(page))return
  render()
  if(r?.consent)permission(r.consent)
  else if(r?.error||page==6)toast(r.reply)
 }catch{toast('Could not reach the tutor. Please retry.')}
 finally{sending=false;if(form)form.querySelector('button').innerHTML='Send '+icon('arrow')}
}
function permission(p){
 let end=p=='feedback'?S.deadlines[C]:Date.now()/1000+604800
 if(!end||end<Date.now()/1000)return modal('Permission unavailable','<p>No active returned assignment for this topic.</p>')
 modal('Your permission',`<p>${p=='feedback'?'Use this assignment and teacher feedback to review your approach.':p=='history'?'Share the last four attempt outcomes and hint levels in your teacher packets.':'Use a topic band to focus exam practice.'}</p><b>${esc(topic(C).title)} · until ${new Date(end*1000).toLocaleString()}</b><p>Declining keeps basic tutoring available.</p><div class="flex">${(p=='history'?[]:[['once','Allow once']]).concat([['allow',p=='feedback'?'Allow for this assignment':'Allow 7 days'],['decline','Decline']]).map(([k,n])=>btn(n,"save('grant',{purpose:'"+p+"',choice:'"+k+"'})",'outline')).join('')}</div>`)
}
function privacy(){
 modal('What I know about you',`<p>Optional sharing starts off. Local demo · ${esc(S.user.zone)}</p>${select('Topic',choices(),C,'C=+this.value;privacy()')}<p>${status(ev(C))} · ${ev(C).wins} independent successes</p>${btn('Contest estimate',"save('contest')",'link')}
 <h3>Permissions</h3>${['feedback','bands','history'].map(p=>{let a=S.grants.find(g=>g.concept==C&&g.purpose==p&&g.expires>Date.now()/1000);return btn(p+' · '+(a?'Revoke · '+new Date(a.expires*1000).toLocaleDateString():'Off'),a?"save('grant',{purpose:'"+p+"',choice:'decline'})":"permission('"+p+"')",'row')}).join('')}
 <h3>Learning memory</h3><p>${esc(S.user.memory||'No stored preferences')}</p>${btn('Edit or clear memory','go(7)','link')}${btn('Delete chats',"save('clear')",'link')}<h3>Access and changes</h3>${S.audit.slice().reverse().map(a=>'<small>'+new Date(a.ts*1000).toLocaleString()+' · '+esc(topic(a.concept).title)+' · '+esc(a.reason)+'</small>').join('')}`)
}
function settings(){
 return `<section><h2>Study preferences</h2><form onsubmit="event.preventDefault();save('preferences',{...values(this),hour:+this.hour.value,endhour:+this.endhour.value})">${field('Timezone','zone',S.user.zone)}${field('Start hour','hour',S.user.hour,'number','min=0 max=23 required')}${field('End hour','endhour',S.user.endhour,'number','min=1 max=24 required')}${field('Learning memory · leave blank to delete','memory',S.user.memory,'text','maxlength=500')}<button class="primary">Save preferences</button></form></section>
 <section><h2>Garden & privacy</h2>${btn(currentSky(),'lighting()','row')}<label><input type="checkbox" ${localStorage.darkMode=='yes'?'checked':''} onchange="setDarkMode(this.checked)"> Dark mode</label><label><input type="checkbox" ${localStorage.still=='yes'?'checked':''} onchange="localStorage.still=this.checked?'yes':'no'"> Reduce motion</label>${btn('What I know about you','privacy()','row')}${btn('Switch demo account',"modal('Switch account',accounts())",'row')}</section>`
}
function duelPanel(){
 let d=S.duel
 if(!d)return btn('Join a 60-second peer challenge',"save('duel',{op:'join'})",'outline')
 return '<article><b>Private challenge · '+esc(topic(d.concept).title)+'</b><p id="match">'+(d.start?d.outcome:'Waiting for a volunteer…')+'</p>'+(d.start&&!d.sent?'<p>'+esc(topic(d.concept).question)+'</p><form onsubmit="event.preventDefault();duelAnswer(this)"><input name="answer" required><button class="primary">Lock response</button></form>':'')+btn('Leave challenge',"save('duel',{op:'leave',c:"+d.concept+"})",'link')+'</article>'
}
function duelAnswer(f){save('duel',{op:'answer',c:S.duel.concept,answer:f.answer.value})}
setInterval(async()=>{
 if(!$('#match'))return
 let prev=S.duel
 await api('state')
 if(!$('#match'))return
 if(JSON.stringify(prev)!=JSON.stringify(S.duel))render()
 else if(prev?.start&&!prev.sent)$('#match').textContent=Math.max(0,60-Math.floor(Date.now()/1000-prev.start))+' seconds left'
},1500)
function quiz(){
 const t=topic(C)
 let forms=['Short answer','Multiple choice','Explain-back','Flashcard','Timed revision']
 let top='<section><div class="flex">'+picker()+pill(t.mode)+'</div>'
 if(t.mode!='practice')return top+'<p>Graded tasks aren’t scored here.</p>'+btn('Ask about the task','go(1)','outline')+'</section>'
 let explain=practice=='Explain-back'
 if(feedback)return top+'<h2>'+esc(feedback.feedback)+'</h2><p>'+ (feedback.gain?'Your tree grew. ':'')+'Next review · '+dateLabel(due(C).start)+' at '+clock(due(C).start)+'</p><div class="flex">'+btn('Practice again','choose(C)','primary')+btn('Explain back',"practice='Explain-back';choose(C)",'outline')+btn('See plan','day=due(C).start.slice(0,10);go(3)','outline')+(t.pre?btn('Try prerequisite','choose('+t.pre+')','outline'):'')+'</div></section>'
 return top+`<div class="between">${select('Exercise',forms,practice,'practice=this.value;render()')}<small id="timer">0s</small></div>
 <h2>${explain?'Explain '+esc(t.title)+' in your own words':esc(t.question)}</h2>
 ${practice=='Timed revision'?'<p>Try recalling this within 60 seconds.</p>':''}
 <form onsubmit="event.preventDefault();attempt(this)">${practice=='Multiple choice'?select('answer',[[ '', 'Choose a response'],...t.options],''): '<textarea maxlength="600" required name="answer" placeholder="Your response"></textarea>'}
 <label>How sure are you?</label><div class="flex">${['Unsure','Fairly sure','Very sure'].map((v,i)=>'<label><input required type="radio" name="confidence" value="'+(i+1)+'">'+v+'</label>').join('')}</div>
 <div class="flex"><button class="primary">Check response</button></div></form>${t.locked?'':btn('Ask for a hint','go(1)','link')}${duelPanel()}</section>`
}
async function attempt(f){if(!f.answer.value.trim())return;feedback=await api('attempt',{...values(f),form:practice});render()}
function exemplarButtons(){
 let mine=S.exemplars.some(x=>x.mine&&x.concept==C)
 return '<p>Anonymous rubric summary · '+esc(topic(C).tip)+'</p>'+btn(mine?'Withdraw summary':'Allow teacher to publish summary',"save('exemplar',{share:"+!mine+"})",'outline')
}
function progress(){
 let a=S.attempts,b=a.filter(x=>!x.hint),pct=list=>list.length?Math.round(list.filter(x=>x.correct).length*100/list.length)+'%':'—'
 return '<section><h2>Learning evidence</h2>'+picker()+(S.attempts.some(a=>a.form=='Explain-back'&&a.correct&&a.concept==C)&&topic(C).mode=='practice'&&topic(C).tip?exemplarButtons():'')+[['Independent accuracy',pct(b)],['Hint-assisted attempts',a.length-b.length],['Explain-back rubric',pct(a.filter(x=>x.form=='Explain-back'))],['High confidence accuracy',pct(b.filter(x=>x.confidence==3))],['One-week recall',pct(b.filter(x=>b.some(y=>y.concept==x.concept&&x.ts-y.ts>=604800)))],['Tree growth',points()]].map(([label,v])=>'<div class="row">'+label+'<span class="spacer"></span><b>'+v+'</b></div>').join('')+'</section>'+mapPage()
}
function packets(){
 let metrics=T&&S.escalation_metrics?`<div class="flex">${pill('Urgent open: '+S.escalation_metrics.urgent_open)}${pill('High open: '+S.escalation_metrics.high_open)}${pill('Normal open: '+S.escalation_metrics.normal_open)}${pill('Alerts 24h: '+S.escalation_metrics.alerts_today)}${pill('Precision: '+(S.escalation_metrics.precision==null?'—':S.escalation_metrics.precision+'%'))}${pill('Avg reply: '+(S.escalation_metrics.avg_reply_minutes==null?'—':S.escalation_metrics.avg_reply_minutes+'m'))}</div>`:''
 let digest=T&&S.digest?.length?`<section><h2>Daily digest (grouped by concept)</h2>${S.digest.map(g=>`<div class="row"><b>${esc(topic(g.concept).title)}</b><small>${g.students} student${g.students==1?'':'s'} · ${g.count} alert${g.count==1?'':'s'} · ${esc(g.reasons.join(', '))}</small></div>`).join('')}</section>`:''
 return digest+'<section><h2>'+ (T?'Teacher inbox':'Shared requests')+'</h2><p>Simulated inbox · urgent requests appear first. No live monitoring.</p>'+metrics+(!T?'<div class="flex">'+picker()+btn('Request help',"send('Talk to my teacher')",'primary')+btn('Lighter week',"save('plan',{kind:'Lighter week'})",'outline')+btn('Pause topic',"save('plan',{kind:'Pause topic'})",'outline')+'</div>':'')+S.packets.map(p=>`<article>${T?esc(S.students.find(s=>s.id==p.owner)?.name)+' · ':''}${pill(['','Normal','High','Urgent'][p.priority])} ${esc(topic(p.concept).title)} · ${new Date(p.ts*1000).toLocaleDateString()}<h3>${esc(p.reason)}</h3><p>${p.hints==null?'':'Hint level '+p.hints+' · '}${esc(p.next)}</p>${!p.reply&&p.eta?'<small>'+esc(p.eta)+'</small>':''}
 ${p.history?'<p>'+p.history.map(a=>esc(a.form)+' L'+a.hint+' '+(a.correct?'✓':'Retry')).join(', ')+'</p>':''}
 <p>Student note · ${esc(p.note||'—')}</p><p>Teacher reply · ${esc(p.reply||'Pending')}</p>
 <form class="flex" onsubmit="event.preventDefault();save('${T?'reply':'note'}',{...values(this),id:${p.id},c:${p.concept},...(this.elements.limit?{limit:+this.elements.limit.value}:{})})"><input required name="${T?'reply':'note'}" placeholder="${T?'Reply':'Add a note'}">${T?select('limit',[[-1,'Default'],[0,'L0'],[1,'L1'],[2,'L2'],[3,'L3']],p.constraint_level):''}<button class="outline">Save</button></form>${T?'<div class="flex"><small>Alert helpful?'+(p.useful==null?'':' ('+(p.useful?'Useful':'Not useful')+')')+'</small>'+btn('Useful',"save('rate',{id:"+p.id+",c:"+p.concept+",useful:true})",'outline')+btn('Not useful',"save('rate',{id:"+p.id+",c:"+p.concept+",useful:false})",'outline')+'</div>':''}</article>`).join('')+'</section><section><h2>Study plan approvals</h2>'+S.plans.map(p=>'<article>'+(T?esc(S.students.find(s=>s.id==p.owner)?.name)+' · ':'')+esc(topic(p.concept).title)+' · '+p.kind+' · '+p.status+((T?p.status=='Pending teacher':p.status=='Proposed')?[true,false].map(y=>btn(y?'Approve':'Decline',"save('"+(T?'approve':'accept')+"',{id:"+p.id+",c:"+p.concept+",yes:"+y+"})",'outline')).join(''):'')+'</article>').join('')+'</section>'
}
function overview(){
 return '<section><h2>Class overview</h2><p>Small cohort · manual flags only</p>'+S.students.map(s=>'<article><h3>'+esc(s.name)+'</h3>'+S.evidence.filter(e=>e.owner==s.id&& (e.wins||e.weak)).map(e=>'<div class="row">'+esc(topic(e.concept).title)+'<span class="spacer"></span>'+pill(e.weak?'Needs practice':e.status||e.wins+' independent successes')+'</div>').join('')+'</article>').join('')+btn('Review requests ('+S.packets.filter(p=>!p.reply).length+')','go(4)','primary')+'</section>'
}
function proof(){
 return '<section><h2>Explain-back evidence</h2>'+S.proof.filter(a=>a.form=='Explain-back').reverse().map(a=>'<article>'+esc(S.students.find(s=>s.id==a.owner).name)+' · '+esc(topic(a.concept).title)+' · L'+a.hint+'<p>'+esc(a.explanation)+'</p>'+ (S.evidence.find(e=>e.owner==a.owner&&e.concept==a.concept).status=='Awaiting review'?[true,false].map(y=>btn(y?'Verify mastery':'Needs practice',"save('verify',{yes:"+y+",student:"+a.owner+",c:"+a.concept+"})",'outline')).join(''):'Reviewed or pending evidence')+'</article>').join('')+(S.proof.some(a=>a.form=='Explain-back')?'':empty('No explanations yet.'))+'</section>'
}
function courses(){
 let t=topic(C)
 return `<section><div class="flex">${picker()}${btn('Add subject','newSubject()','primary')}${btn('Add course',"modal('New course',courseForm())",'outline')}${btn('Add topic',"modal('New topic',topicForm())",'outline')}${btn('Add course material','addReading()','outline')}</div>
 <h2>${esc(S.courses.find(x=>x.id==t.course).title)}</h2>
 <form onsubmit="event.preventDefault();save('settings',{...values(this),dial:+this.dial.value})">
 Task mode ${select('mode',['practice','graded-open','graded-closed','exam'],t.mode)}
 Autonomy ${select('dial',[[-1,'Dynamic'],[0,'Explain'],[1,'Coach'],[2,'Guide'],[3,'Partner']],t.dial)}
 ${[['examples','Allow graded-open examples'],['locked','AI-free activity'],['flag','Flag tricky concept']].map(([k,n])=>'<label><input type="checkbox" name="'+k+'" '+(t[k]?'checked':'')+'>'+n+'</label>').join('')}
 ${field('Replace private checker reference','ref','','text','')}<button class="primary">Save rules</button></form></section>
 <section><h2>Lesson resources</h2>${S.exemplars.some(x=>x.concept==C&&!x.approved)?btn('Publish anonymized rubric summary',"save('publish')",'outline'):''}<p>Plain text only · visible to enrolled students</p><input type="file" accept=".txt" onchange="upload(this.files[0])">${S.materials.filter(m=>m.concept==C).map(m=>'<p>'+esc(m.title)+'</p>').join('')}</section>`
}
async function upload(file){if(!file)return;const body=await file.text();if(body.length>20000)return toast('Choose a reading under 20,001 characters.');await save('material',{title:file.name,body})}
function readingList(){
 const docs=S.materials.filter(m=>m.concept===C)
 return '<div><h3>Course material</h3>'+ (docs.length?docs.map(m=>'<details><summary>'+esc(m.title)+'</summary><p style="white-space:pre-wrap">'+esc(m.body)+'</p></details>').join('')+'<small>In live practice chat, the selected reading excerpt is shared with Gemini.</small>':'<small>No reading attached to this topic. Use Add subject to study from your own notes.</small>')+'</div>'
}
function addReading(){
 modal('Add course material','<p>'+esc(topic(C).title)+'</p><form onsubmit="event.preventDefault();save(\'material\',values(this))">'+field('Reading title','title')+'<label>Paste course notes<textarea name="body" maxlength="20000" required></textarea></label><button class="primary">Save material</button></form><label>Or upload a .txt file<input type="file" accept=".txt" onchange="upload(this.files[0])"></label>')
}
function newSubject(){
 const form='<form onsubmit="event.preventDefault();createSubject(this)">'+select('course',S.courses.map(c=>[c.id,c.title]),topic(C).course)+field('Subject name','subject')+field('First topic','title')+field('Reading title','source')+'<label>Course notes<textarea required maxlength="20000" name="body"></textarea></label><label>Load notes from .txt<input type="file" accept=".txt" onchange="loadNotes(this)"></label>'+field('Practice question','question')+field('Correct response','answer')+field('Alternative response','alternative')+'<button class="primary">Create subject</button></form>'
 modal('Add subject',(T?'The class can study this subject.':'Create an independent study subject with your course mentor.')+btn('Fill demo example','fillDemo()','outline')+form)
}
async function loadNotes(input){
 const file=input.files[0];if(!file)return
 const body=await file.text();if(body.length>20000)return toast('Choose a shorter reading.')
 input.form.elements.body.value=body
 input.form.elements.source.value ||=file.name
}
function fillDemo(){
 const example={subject:'Earth science',title:'Rain shadows',source:'Field notes — Cedar Ridge',body:'Moist air rises on the windward side of Cedar Ridge. As it cools, water condenses and rain falls.\n\nOn the leeward side, air descends and warms. Relative humidity drops, leaving a dry rain shadow.',question:'Which side of Cedar Ridge has the rain shadow?',answer:'leeward',alternative:'windward'}
 for(const [key,value] of Object.entries(example))dialog.querySelector('form').elements[key].value=value
}
async function createSubject(form){
 const result=await api('subject',{...values(form),course:Number(form.elements.course.value)})
 go(1,result.selected)
 toast(T?'Subject published to the class':'Subject ready to study')
}
function courseForm(){return `<form onsubmit="event.preventDefault();save('course',values(this))">${field('Course name','title')}<button class="primary">Create for demo class</button></form>`}
function topicForm(){return `<form onsubmit="event.preventDefault();save('topic',{...values(this),course:+this.course.value,pre:+this.pre.value})">${select('course',S.courses.map(x=>[x.id,x.title]),topic(C).course)}${select('pre',[[0,'No prerequisite'],...choices()],0)}${'subject module title hook tip example question answer distractor terms'.split(' ').map(k=>field(k=='terms'?'Rubric terms, comma separated':k,k)).join('')}<button class="primary">Create topic</button></form>`}
async function init(){
 document.title=brand+' · Grow what you know'
 await api('state')
 if(!S.user&&!localStorage.visited){localStorage.visited='yes';await login(1)}else render()
}
init()
