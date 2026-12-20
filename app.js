'use strict';
const $=id=>document.getElementById(id);let state,ar=true;
const pairs={operations:'daily_operations',waiting:'port_performance',sanitation:'maritime',legislation:'legal',imsas:'imsas',opportunity:'opportunities',growth:'qa',technology:'radar'};
const ma={accuracy:'الدقة',impact:'الأثر الاستراتيجي',evidence:'الأدلة',time:'توفير الوقت',reuse:'إعادة الاستخدام',learning:'التعلم',security:'الأمان'};
const tr=(a,e)=>ar?a:e;const el=(tag,text)=>{let n=document.createElement(tag);n.textContent=text;return n};
document.querySelectorAll('[data-en]').forEach(n=>n.dataset.ar=n.textContent);
async function api(path,body){let options=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Nexus-Token':state.token},body:JSON.stringify(body)};let r=await fetch(path,options);if(!r.ok)throw Error('HTTP '+r.status);return r.json()}
async function refresh(){state=await api('/api/state');render()}
async function act(path,body){try{let result=await api(path,body);$('result').textContent=JSON.stringify(result,null,2);await refresh();$('status').textContent=tr('تم الحفظ محلياً','Saved locally');if(path.endsWith('kapi'))$('score').textContent=tr('النتيجة: ','Score: ')+(result.score??tr('غير مكتملة','Incomplete'))+' | '+tr('التغطية: ','Coverage: ')+result.coverage+'%';}catch(e){$('status').textContent=tr('تعذر التنفيذ: ','Request failed: ')+e.message}}
function render(){
document.documentElement.lang=ar?'ar':'en';document.documentElement.dir=ar?'rtl':'ltr';$('lang').textContent=ar?'English':'العربية';document.querySelectorAll('[data-en]').forEach(n=>n.textContent=ar?n.dataset.ar:n.dataset.en);
$('count').textContent=state.events.filter(e=>e.category==='task').length;$('sdk').textContent=state.sdk_installed?tr('متاح','Present'):tr('غير مثبت','Absent');
$('roles').replaceChildren();for(let [kind,role] of Object.entries(pairs)){let box=el('div','');box.className='role';box.append(el('h3',state.roles[role][ar?1:0]),el('small',kind));let b=el('button',tr('تشغيل حالة','Run scenario'));b.onclick=()=>act('/api/run',{kind});box.append(b);$('roles').append(box)}
let old={};$('metrics').querySelectorAll('input').forEach(n=>old[n.name]=n.value);$('metrics').replaceChildren();for(let [key,w] of Object.entries(state.weights)){let label=el('label',tr(ma[key],key)+' · '+w+'%');label.className='metric';let inp=document.createElement('input');inp.type='number';inp.min='0';inp.max='100';inp.step='any';inp.name=key;inp.value=old[key]??'';label.append(inp);$('metrics').append(label)}
$('events').replaceChildren();for(let e of state.events){let d=el('details','');let names={task:'مهمة',correction:'تصحيح',kapi:'تقييم'};d.append(el('summary',tr(names[e.category]||e.category,e.category)+' • '+e.time+' • '+e.id.slice(0,8)),el('pre',JSON.stringify(e.payload,null,2)));$('events').append(d)}
}
$('lang').onclick=()=>{ar=!ar;if(state)render()};$('lesson').onclick=()=>act('/api/lesson',{});$('save').onclick=()=>{let scores={};for(let n of $('metrics').querySelectorAll('input')){if(!n.checkValidity()){n.reportValidity();return}if(n.value!=='')scores[n.name]=Number(n.value)}act('/api/kapi',{scores,critical:$('critical').checked})};refresh().catch(e=>$('status').textContent=e.message);
