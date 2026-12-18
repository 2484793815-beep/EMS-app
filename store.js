/* Shared App state. Device events are authoritative only after pairing. */
(() => {
  'use strict';
  const EVENTS_KEY='ems.reminders.events.v1', CONTACTS_KEY='ems.contacts.v1', REMINDER_KEY='ems.reminders.v1';
  const CATEGORY_LABEL={activity:'活动',device:'设备',alert:'关注'}, WEEK=['日','一','二','三','四','五','六'];
  const pad=n=>String(n).padStart(2,'0');
  const dateKey=d=>`${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
  const clockOf=d=>`${pad(d.getHours())}:${pad(d.getMinutes())}`;
  const uid=()=>`r${Date.now().toString(36)}${Math.random().toString(36).slice(2,7)}`;
  function read(k,f){try{const v=localStorage.getItem(k);return v?JSON.parse(v):f();}catch{return f();}}
  function write(k,v){try{localStorage.setItem(k,JSON.stringify(v));}catch{}}
  function at(day,time){const d=new Date();d.setDate(d.getDate()+day);const[h,m]=time.split(':').map(Number);d.setHours(h,m,0,0);return d.toISOString();}
  function seedEvents(){return[
    {id:'activity-0718',time:at(0,'07:18'),category:'activity',type:'wake',title:'起床活动',detail:'卧室至客厅 · 示例活动记录',location:'卧室'},
    {id:'activity-0836',time:at(0,'08:36'),category:'activity',type:'activity',title:'检测到日常活动',detail:'活动状态平稳，持续约 12 分钟',location:'客厅'},
    {id:'device-0800',time:at(0,'08:00'),category:'device',type:'selfcheck',title:'设备定时自检完成',detail:'客厅监护终端 · 示例结果正常',location:'客厅'},
    {id:'device-yesterday-0805',time:at(-1,'08:05'),category:'device',type:'selfcheck',title:'设备定时自检完成',detail:'客厅监护终端 · 示例结果正常',location:'客厅'},
    {id:'fall-yesterday-2046',time:at(-1,'20:46'),category:'alert',type:'fall_suspected',title:'跌倒风险提示',detail:'姿态检测 · 示例',location:'客厅',ack:{by:'林女士',at:at(-1,'20:49'),note:'已电话确认，长者状态平稳.'},handling:'safe'}
  ];}
  function seedContacts(){return[{id:'c1',name:'林女士',role:'主要联系人',duty:'日常关注与晚间问候',phone:''}];}
  function seedReminders(){const r=(time,title,type,script)=>({id:uid(),time,title,type,weekdays:[0,1,2,3,4,5,6],script,enabled:true});return{version:1,ttsEnabled:true,completed:{},snooze:{},lastFired:{},reminders:[r('08:00','晨间服药','med','该吃早上的药了，记得温水送服。'),r('12:00','午间用药提醒','med','午间用药时间到了，请按医嘱服药。'),r('18:30','晚间问候','greet','该给家里打个电话问候一下了。')]};}
  let localEvents=read(EVENTS_KEY,seedEvents), contacts=read(CONTACTS_KEY,seedContacts);
  if(!Array.isArray(localEvents))localEvents=seedEvents();if(!Array.isArray(contacts)||!contacts.length)contacts=seedContacts();
  write(EVENTS_KEY,localEvents);write(CONTACTS_KEY,contacts);if(!read(REMINDER_KEY,()=>null))write(REMINDER_KEY,seedReminders());
  const demo=location.protocol==='file:', listeners=new Set();const emit=()=>listeners.forEach(fn=>{try{fn();}catch{}});
  let deviceMode=false, remoteStatus=demo?'demo':'checking', remoteError='',remote=[],remoteContacts=[],contactStatus='local',lastUpdate=null,hasMore=false,loading=false,offset=0,timer,epoch=0,alertBaseline=null;
  const seenKey='ems.alarm.seen.v2',seen=new Set(read(seenKey,()=>[]));
  function alarm(e){let box=document.getElementById('ems-alarm');if(!box){box=document.createElement('div');box.id='ems-alarm';box.className='ems-alarm';box.setAttribute('role','alertdialog');box.innerHTML='<div class="ems-alarm-card"><p class="eyebrow"></p><h2></h2><p class="ems-alarm-detail"></p><div class="ems-alarm-actions"><a class="primary-btn">查看事件</a><button type="button" class="ghost-btn">我知道了</button></div></div>';document.body.append(box);box.querySelector('button').onclick=()=>{box.hidden=true;};}box.querySelector('.eyebrow').textContent=`${clockOf(new Date(e.time))} · ${e.location||'家中'}`;box.querySelector('h2').textContent=e.title;box.querySelector('.ems-alarm-detail').textContent=e.detail||'监护设备发出报警。';box.querySelector('a').href=`events.html#${e.id}`;box.hidden=false;try{navigator.vibrate?.([400,200,400]);}catch{} }
  async function sync({category='all',reset=true,silent=false}={}){
    if(demo||!deviceMode||loading)return;clearTimeout(timer);loading=true;const ticket=epoch;if(reset)offset=0;
    try{
      const q=new URLSearchParams({limit:'100',offset:String(offset)});if(category!=='all')q.set('category',category);
      const data=await window.EMSDevice.request('events?'+q);if(ticket!==epoch||!window.EMSDevice.supports('events'))return;if(!Array.isArray(data.events))throw new Error('设备没有返回事件列表');
      const map=new Map(reset?[]:remote.map(e=>[e.id,e]));for(const e of data.events)if(e?.id&&Number.isFinite(Date.parse(e.time)))map.set(e.id,e);
      remote=[...map.values()].sort((a,b)=>Date.parse(b.time)-Date.parse(a.time));offset=remote.length;hasMore=Boolean(data.hasMore);remoteStatus='online';remoteError='';lastUpdate=new Date(data.serverTime||Date.now());
      if(reset&&category==='all'){
        const currentSecond=Math.floor(Date.parse(data.serverTime||Date.now())/1000)*1000;
        if(alertBaseline===null){alertBaseline=currentSecond;for(const e of remote)if(e.category==='alert')seen.add(e.id);write(seenKey,[...seen].slice(-500));}
        else{const fresh=remote.filter(e=>e.category==='alert'&&!e.testOnly&&!e.ack?.receivedAt&&e.handling!=='safe'&&!seen.has(e.id)&&Date.parse(e.time)>=alertBaseline);for(const e of fresh)seen.add(e.id);if(fresh.length)write(seenKey,[...seen].slice(-500));const urgent=fresh.find(e=>e.type==='emergency_confirmed'||e.type==='emergency_call')||fresh.find(e=>e.type==='fall_suspected');if(urgent)alarm(urgent);}
      }
    }catch(e){if(ticket!==epoch)return;remoteStatus=e.http===401?'unbound':'stale';remoteError=e.message||'设备事件同步失败';if(e.http===401){remote=[];deviceMode=false;}}
    finally{loading=false;if(ticket===epoch){if(!silent)emit();if(deviceMode&&!document.hidden)timer=setTimeout(()=>sync({reset:true}),5000);}}
  }
  function switchDevice(mode,info){const next=mode==='online'&&window.EMSDevice.supports('events')?`${info.deviceId}/${info.pairId}`:'';if(next===deviceMode)return;clearTimeout(timer);epoch++;remote=[];offset=0;hasMore=false;deviceMode=next;remoteStatus=next?'checking':mode;remoteError='';lastUpdate=null;alertBaseline=null;remoteContacts=[];contactStatus='local';document.getElementById('ems-alarm')?.remove();emit();if(next)sync({reset:true});}
  if(!demo&&window.EMSDevice){window.EMSDevice.subscribe(({mode,info})=>switchDevice(mode,info));window.addEventListener('online',()=>deviceMode&&sync({reset:true}));window.addEventListener('offline',()=>{if(deviceMode){epoch++;remoteStatus='offline';remoteError='手机网络已断开';clearTimeout(timer);emit();}});document.addEventListener('visibilitychange',()=>{if(!document.hidden&&deviceMode)sync({reset:true});});}
  async function deviceContacts(){if(!deviceMode||remoteStatus!=='online')throw new Error('设备联系人暂不可用');if(contactStatus==='online')return remoteContacts;contactStatus='loading';try{const r=await window.EMSDevice.request('contacts');remoteContacts=r.contacts||[];contactStatus='online';return remoteContacts;}catch(e){contactStatus='error';throw e;}}
  window.addEventListener('storage',e=>{if(e.key===EVENTS_KEY)localEvents=read(EVENTS_KEY,seedEvents);if(e.key===CONTACTS_KEY)contacts=read(CONTACTS_KEY,seedContacts);if([EVENTS_KEY,CONTACTS_KEY,REMINDER_KEY].includes(e.key))emit();});
  window.EMS={
    CATEGORY_LABEL,dateKey,clockOf,pad,onChange(fn){listeners.add(fn);return()=>listeners.delete(fn);},
    events(){return (deviceMode?remote:localEvents).slice().sort((a,b)=>Date.parse(b.time)-Date.parse(a.time));},
    eventDisplayEvents(list){if(!deviceMode)return list;const map=new Map(list.map(e=>[e.id,e])),up=new Map();for(const e of list)if((e.type==='emergency_confirmed'||e.type==='emergency_call')&&e.relatedId&&map.has(e.relatedId))up.set(e.relatedId,e);return list.filter(e=>!(e.type==='emergency_confirmed'||e.type==='emergency_call')||!e.relatedId||!map.has(e.relatedId)).map(e=>{const u=up.get(e.id);return u?{...e,handling:u.handling||e.handling,delivery:u.delivery||e.delivery,ack:u.ack||e.ack,detail:`${e.detail||''}；${u.detail||''}`,relatedEvents:[e,u]}:e;});},
    eventMetrics(){const all=this.eventDisplayEvents(this.events()),today=all.filter(e=>dateKey(new Date(e.time))===dateKey(new Date()));return{today:today.length,activity:today.filter(e=>e.category==='activity').length,device:today.filter(e=>e.category==='device').length,pending:all.filter(e=>e.category==='alert'&&e.handling!=='safe'&&e.ack?.handling!=='safe').length};},
    usingDevice(){return Boolean(deviceMode);},remoteState(){return remoteStatus;},remoteError(){return remoteError;},latestUpdate(){return lastUpdate;},hasMore(){return hasMore;},refreshRemoteEvents(category='all'){if(!deviceMode)return Promise.reject(new Error('尚未绑定设备'));return sync({category,reset:true});},loadMore(){if(!hasMore||loading)return Promise.resolve();offset=remote.length;return sync({reset:false});},
    addEvent(data){const e=Object.assign({id:uid(),time:new Date().toISOString(),category:'activity',type:'note',title:'',detail:'',location:'家中'},data);localEvents.push(e);localEvents=localEvents.slice(-300);write(EVENTS_KEY,localEvents);emit();return e;},
    async handleEvent(id,handling,by,note){if(!deviceMode||remoteStatus!=='online'||!remote.some(e=>e.id===id))throw new Error('请重新连接设备并刷新事件');const target=remote.find(e=>e.id===id),eventId=target.relatedId&&(target.type==='emergency_confirmed'||target.type==='emergency_call')?target.relatedId:id;const r=await window.EMSDevice.request(`events/${encodeURIComponent(eventId)}/ack`,{method:'POST',body:{by,note,handling}});await sync({reset:true});return r.event;},
    addNoteForEvent(id,by,note){return this.handleEvent(id,'note',by,note);},
    async emailFallback(){return window.EMSDevice.request('family-settings');},getContacts:deviceContacts,
    ack(id,by,note){if(deviceMode)return this.handleEvent(id,'safe',by,note);const e=localEvents.find(x=>x.id===id);if(e){e.ack={by,at:new Date().toISOString(),note};write(EVENTS_KEY,localEvents);emit();}return e;},pendingAlerts(){return this.events().filter(e=>e.category==='alert'&&e.handling!=='safe'&&e.ack?.handling!=='safe');},
    resetDemo(){localEvents=seedEvents();contacts=seedContacts();write(EVENTS_KEY,localEvents);write(CONTACTS_KEY,contacts);emit();},contacts(){return contacts.map(x=>({...x}));},saveContacts(list){contacts=list;write(CONTACTS_KEY,contacts);emit();},primaryName(){return contacts[0]?.name||'家属';},
    todayReminders(){const d=read(REMINDER_KEY,()=>null);if(!d||!Array.isArray(d.reminders))return null;const n=new Date(),done=(d.completed||{})[dateKey(n)]||{};return d.reminders.filter(r=>r.enabled&&Array.isArray(r.weekdays)&&r.weekdays.includes(n.getDay())).sort((a,b)=>a.time.localeCompare(b.time)).map(r=>({...r,done:Boolean(done[r.id])}));},
    setReminderDone(id,on){const d=read(REMINDER_KEY,()=>null);if(!d)return;const k=dateKey(new Date()),all=d.completed||(d.completed={}),m=all[k]||(all[k]={});if(on)m[id]=true;else delete m[id];write(REMINDER_KEY,d);emit();},
    dayLabel(iso){const d=new Date(iso),n=new Date(),y=new Date();y.setDate(y.getDate()-1);const md=`${d.getMonth()+1} 月 ${d.getDate()} 日`;return dateKey(d)===dateKey(n)?`今天 · ${md}`:dateKey(d)===dateKey(y)?`昨天 · ${md}`:md;},clock(iso){return clockOf(new Date(iso));}
  };
})();
