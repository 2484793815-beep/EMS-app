(() => {
  'use strict';
  const S=window.EMS;if(!S)return;
  const $=id=>document.getElementById(id);
  const h=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e;};
  const WEEK=['日','一','二','三','四','五','六'],ICON={activity:'✓',device:'▣',alert:'△'};
  function renderHome(){
    if(!$('home-date'))return;
    const now=new Date(),hour=now.getHours(),greeting=hour<11?'早上好':hour<14?'中午好':hour<18?'下午好':'晚上好';
    $('home-date').textContent=`周${WEEK[now.getDay()]} · ${now.getMonth()+1} 月 ${now.getDate()} 日 ${S.clockOf(now)} 更新`;
    $('home-greet').textContent=`${greeting}，${S.primaryName()}`;
    const metrics=S.eventMetrics(),pending=S.pendingAlerts();
    $('home-state').classList.toggle('is-alert',pending.length>0);$('home-mark').textContent=pending.length?'!':'✓';
    $('home-title').textContent=pending.length?'需要关注':S.usingDevice()?'暂无待处理报警':'一切平稳';
    $('home-sub').textContent=pending.length?`${S.clock(pending[0].time)} ${pending[0].title}，等待家属处理`:S.usingDevice()?'已同步设备记录；确认平安不解除设备现场告警':'暂未发现需要关注的异常';
    const left=(S.todayReminders()||[]).filter(r=>!r.done).length;
    $('home-meta').replaceChildren(h('span','',`今日记录 ${metrics.today} 条`),h('span','',`待关注 ${pending.length} 条`),h('span','',`待完成提醒 ${left} 项`));
    const action=$('home-action');action.hidden=!pending.length;if(pending.length)action.href=`events.html#${pending[0].id}`;
    const list=$('home-recent');list.replaceChildren(...S.events().slice(0,4).map(e=>{const row=h('a','row');row.href=`events.html#${e.id}`;const copy=h('span','row-copy');copy.append(h('strong','',e.title),h('span','',`${e.location||'未设置'} · ${e.detail||''}`));row.append(h('span','icon-box',ICON[e.category]||'•'),copy,h('time','row-trail',S.clock(e.time)));return row;}));
    if(!list.children.length)list.append(h('p','empty-state','暂无设备记录。'));
  }
  function eventNode(e,opened){
    if(e.category==='alert'){
      const view=S.eventDisplayEvents([e])[0]||e, test=view.testOnly===true;
      const state=test?'test':view.handling||view.ack?.handling||(view.ack?'safe':'open');
      const names={test:'测试',open:'待处理',received:'App 已收到',contacted:'已联系 · 待确认',safe:'已确认平安'};
      const card=h('details',`event-item risk-detail${test?' is-test-alert':''}`);card.id=view.id;card.dataset.category='alert';card.open=opened.has(view.id)?opened.get(view.id):state==='open';
      const badge=h('span',`badge ${state==='open'?'warn':test?'test':state==='received'?'pending':''}`,names[state]||'待处理');
      const tail=h('span','disclosure-tail');tail.append(badge);const sum=h('summary');sum.append(h('time','event-time',S.clock(view.time)),h('strong','',view.title),tail);
      const body=h('div','detail-body');const dl=h('dl');
      [['设备编号',view.id],['发生地点',view.location||'未设置'],['事件说明',view.detail||'监护终端告警'],['设备送达',view.delivery==='email_fallback_attempted'?'未收到 App 处理，已尝试备用邮件':state==='received'?'家属手机已收到':state==='test'?'测试事件，不进入真实记录':'App 实时告警'],['家属处理',state==='safe'?`${view.ack?.by||'家属'}：${view.ack?.note||'已确认平安'}`:state==='contacted'?`${view.ack?.by||'家属'}：${view.ack?.note||'已联系，待确认'}`:state==='received'?`${view.ack?.receivedBy||view.ack?.by||'家属'} 已收到，尚未记录联系结果`:'尚无家属处理']].forEach(([k,v])=>dl.append(h('dt','',k),h('dd','',v)));
      body.append(dl);
      if(view.relatedEvents){const history=h('ul','event-notes');view.relatedEvents.forEach(x=>history.append(h('li','',`${S.clock(x.time)} · ${x.title}：${x.detail||''}`)));body.append(history);}
      if(view.ack?.note){const notes=h('ul','event-notes');notes.append(h('li','',`处理备注 · ${view.ack.by||'家属'} · ${S.clock(view.ack.at)}：${view.ack.note}`));body.append(notes);}
      if(state!=='safe'&&!test){const controls=h('div','event-handling-actions');
        if(state!=='contacted'){const contacted=h('button','ghost-btn','已联系长者');contacted.type='button';contacted.onclick=()=>{const note=prompt('请填写联系核实情况（必填）','已联系长者，正在核实。');if(note?.trim())S.handleEvent(view.id,'contacted',S.primaryName(),note.trim()).catch(showError);};controls.append(contacted);}
        const safe=h('button','primary-btn','已确认平安');safe.type='button';safe.onclick=()=>{const note=prompt('确认说明（可留空）','已电话确认，长者状态平稳。');if(note!==null)S.handleEvent(view.id,'safe',S.primaryName(),note.trim()||'已联系并确认平安。').catch(showError);};controls.append(safe);
        const add=h('button','ghost-btn','添加备注');add.type='button';add.onclick=()=>{const note=prompt('处理备注（必填，不超过 200 字）');if(note?.trim())S.addRemoteNote(view.id,S.primaryName(),note.trim()).catch(showError);};controls.append(add);body.append(controls);}
      if(test)body.append(h('p','notice','这是设备端发起的测试事件，不代表真实跌倒。'));
      card.append(sum,body);return card;
    }
    const row=h('div','event-item');row.dataset.category=e.category;row.id=e.id;const copy=h('div');copy.append(h('h3','',e.title),h('p','',`${e.location||'未设置'} · ${e.detail||''}`));row.append(h('time','event-time',S.clock(e.time)),copy,h('span','badge',e.category==='device'?'设备':'已记录'));return row;
  }
  function showError(error){alert(error?.http===409?'事件已被其他家属更新，请刷新查看最新状态。':error?.message||'设备未保存处理结果，请检查连接后重试。');}
  let filter='all',remoteCategory='all';
  function renderEvents(){
    const box=$('event-timeline');if(!box)return;const device=S.usingDevice(),remoteControls=$('remote-event-controls'),banner=$('remote-event-status');
    if(remoteControls)remoteControls.hidden=!device;if(banner){banner.hidden=!device;banner.className=`sync-status${S.remoteState()==='online'?'':' warn'}`;banner.textContent=!device?(S.remoteState()==='demo'?'本地演示记录；不是设备实时事件':'请连接并绑定设备查看真实事件'):S.remoteState()==='online'?`设备事件已同步 · ${S.latestUpdate()?.toLocaleTimeString('zh-CN',{hour12:false})||''}`:`设备连接${S.remoteState()==='stale'?'中断':'检查中'}；${S.remoteError()||'显示上次记录'}`;}
    const all=S.events(),display=device?S.eventDisplayEvents(all):all,selected=device?remoteCategory:filter,shown=display.filter(e=>selected==='all'||e.category===selected),metrics=S.eventMetrics();
    $('events-lead').textContent=device?`${metrics.pending} 条报警待家属处理；收到不等于确认平安。`:S.remoteState()==='demo'?'本地演示数据；连接设备后显示真实记录。':'请绑定监护设备查看事件。';
    $('metric-today').textContent=`${metrics.today} 条`;$('metric-today-sub').textContent=`活动 ${metrics.activity} 条，设备 ${metrics.device} 条，待处理报警 ${metrics.pending} 条`;$('filter-count').textContent=`${shown.length} 条`;
    $('empty-events').hidden=shown.length>0;$('empty-events').textContent=device?'设备暂无符合筛选的记录。':'本地暂无演示记录。';
    const opened=new Map([...box.querySelectorAll('details')].map(d=>[d.id,d.open]));const groups=new Map();shown.forEach(e=>{const key=S.dateKey(new Date(e.time));if(!groups.has(key))groups.set(key,[]);groups.get(key).push(e);});
    box.replaceChildren(...[...groups.entries()].map(([day,list])=>{const section=h('section');section.dataset.dateGroup=day;const heading=h('h2','event-date');heading.id='date-'+day;heading.append(h('span','',S.dayLabel(list[0].time)),h('span','',`${list.length} 条`));const card=h('div','card event-list');card.append(...list.map(e=>eventNode(e,opened)));section.append(heading,card);return section;}));
    document.querySelectorAll('#event-filters [data-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===filter)));document.querySelectorAll('[data-remote-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.remoteFilter===remoteCategory)));
  }
  function initEvents(){
    const filters=$('event-filters'),remoteFilters=document.getElementById('remote-event-controls');if(!filters&&!remoteFilters)return;
    if(filters){filters.hidden=false;filters.querySelectorAll('[data-filter]').forEach(b=>b.addEventListener('click',()=>{filter=b.dataset.filter;renderEvents();}));}
    document.querySelectorAll('[data-remote-filter]').forEach(b=>b.addEventListener('click',async()=>{remoteCategory=b.dataset.remoteFilter;try{await S.refreshRemoteEvents(remoteCategory);}catch(e){showError(e);}renderEvents();}));
    $('remote-refresh')?.addEventListener('click',()=>S.refreshRemoteEvents(remoteCategory).catch(showError));$('more-events')?.addEventListener('click',()=>S.loadMore().then(renderEvents).catch(showError));
    $('add-note')?.addEventListener('click',()=>{const note=prompt('家属备注（独立备注功能将在后续步骤接入）');if(note?.trim())S.addEvent({category:'activity',type:'note',title:'家属备注',detail:`${S.primaryName()}：${note.trim()}`,location:'家属端'});});
    renderEvents();if(location.hash)document.querySelector(location.hash)?.scrollIntoView({block:'center'});
  }
  function renderCare(){
    const plan=$('care-plan');if(!plan)return;const now=new Date();$('care-date').textContent=`${now.getMonth()+1} 月 ${now.getDate()} 日 · 周${WEEK[now.getDay()]}`;
    const list=S.todayReminders(),items=$('care-items'),total=list?.length||0,completed=list?.filter(r=>r.done).length||0;$('care-total').textContent=`计划事项 ${total} 项`;$('care-progress').textContent=`${completed} / ${total}`;$('care-progress').parentElement.style.setProperty('--progress',`${total?completed/total*100:0}%`);
    if(!total)items.replaceChildren(h('p','empty-state',list?'今天没有安排。':'还没有提醒数据，打开「日常提醒」页后会自动生成示例安排。'));
    else items.replaceChildren(...list.map(r=>{const label=h('label','row plan-row'),box=h('input','mini-check');box.type='checkbox';box.checked=r.done;box.onchange=()=>{S.setReminderDone(r.id,box.checked);if(box.checked)S.addEvent({category:'activity',type:'reminder_done',title:`已完成：${r.title}`,detail:`照护页勾选 · ${S.primaryName()}`,location:'家属端'});};const overdue=!r.done&&r.time<S.clockOf(now);label.append(box,h('time','plan-time',r.time),h('strong','plan-title',r.title),h('span',r.done?'badge':overdue?'badge warn':'row-trail',r.done?'已完成':overdue?'已超时':'待完成'));return label;}));
    const contacts=S.contacts();$('contact-count').textContent=`${contacts.length} 位家属`;$('care-contacts').replaceChildren(...contacts.map((c,i)=>{const row=h('div','row contact-row'),avatar=h('span','contact-avatar',Array.from(c.name)[0]);avatar.setAttribute('aria-hidden','true');const copy=h('div','row-copy'),heading=h('div','contact-name');heading.append(h('strong','',c.name),h('span','badge',i?c.role:'主要联系人'));copy.append(heading);if(c.duty)copy.append(h('span','',c.duty));if(c.phone){const phone=h('a','contact-phone',c.phone);phone.href=`tel:${c.phone}`;phone.setAttribute('aria-label',`拨打${c.name}的电话 ${c.phone}`);copy.append(phone);}row.append(avatar,copy);if(i>0){const del=h('button','icon-btn','移除');del.type='button';del.setAttribute('aria-label',`移除${c.name}`);del.onclick=()=>S.saveContacts(S.contacts().filter(x=>x.id!==c.id));row.append(del);}return row;}));
    const sc=(()=>{try{return JSON.parse(localStorage.getItem('ems.selfcheck.last')||'null');}catch{return null;}})();$('care-selfcheck').replaceChildren((()=>{const row=h('div','row'),copy=h('div','row-copy');copy.append(h('strong','',sc?'最近一次自检':'尚未运行自检'),h('span','',sc?sc.summary:'请到「设备」页运行终端自检'));row.append(h('time','plan-time',sc?S.clock(sc.at):'—'),copy);return row;})());
  }
  function initCare(){if(!$('care-plan'))return;const form=$('contact-form');form?.addEventListener('submit',ev=>{ev.preventDefault();const name=form.elements.name.value.trim();if(!name)return;S.saveContacts([...S.contacts(),{id:'c'+Date.now(),name,role:form.elements.role.value.trim()||'家属',duty:form.elements.duty.value.trim(),phone:form.elements.phone.value.trim()}]);form.reset();});$('reset-plan')?.addEventListener('click',()=>{if(confirm('恢复示例事件和联系人？提醒数据不受影响。'))S.resetDemo();});renderCare();}
  S.onChange(()=>{renderHome();renderEvents();renderCare();});renderHome();initEvents();initCare();setInterval(renderHome,60000);
})();
