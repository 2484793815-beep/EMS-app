from pathlib import Path

def cut(s,a,b,v):
 i=s.index(a);j=s.index(b,i+len(a));return s[:i]+v+s[j:]
def save(p,s):
 raw=p.read_bytes();p.write_bytes(s.replace('\n','\r\n' if b'\r\n' in raw else '\n').encode())
p=Path('events.html');s=p.read_text(encoding='utf8');s=cut(s,'    <section class="page-heading"','  </main>', '''    <section class="page-heading"><p class="eyebrow">家庭动态</p><div class="heading-actions"><h1>事件记录</h1><button class="ghost-btn" type="button" id="remote-refresh">刷新记录</button></div><p id="events-lead">正在连接终端…</p></section>
    <p class="sync-status" id="remote-event-status" role="status"></p>
    <div id="remote-event-controls" class="remote-event-controls" hidden>
      <div class="chip-row" id="event-filters" role="group" aria-label="事件分类">
        <button class="chip" data-filter="all">全部</button><button class="chip" data-filter="alert">报警</button>
        <button class="chip" data-filter="activity">活动</button><button class="chip" data-filter="device">设备</button>
      </div>
      <div class="form-actions"><input type="date" id="event-date" aria-label="按日期筛选"><button class="ghost-btn" id="clear-date">所有日期</button><span id="filter-count"></span></div>
    </div>
    <div id="event-timeline"></div>
    <p class="empty-state" id="empty-events" hidden>当前筛选暂无记录。</p>
    <button id="more-events" class="ghost-btn" hidden>加载更早记录</button>
    <p class="notice">停止手机响铃不会确认平安。处理记录和备注由终端保存，已绑定家属可见，不会解除现场告警。</p>
    <dialog id="event-editor" class="ems-alarm-card" aria-labelledby="editor-title">
      <form class="form-grid" id="event-form">
        <h2 id="editor-title"></h2><p id="editor-info"></p>
        <label class="field"><span>处理人</span><input name="by" required maxlength="32" placeholder="填写姓名或称呼"></label>
        <label class="field"><span>备注</span><input name="note" maxlength="200" placeholder="填写核实情况"></label>
        <p id="editor-error" role="alert"></p>
        <div class="form-actions"><button type="button" id="editor-cancel" class="ghost-btn">取消</button><button type="submit" class="primary-btn">提交记录</button></div>
      </form>
    </dialog>
''');s=s.replace('静态演示 · 示例状态','连接中');save(p,s)
p=Path('app.js');s=p.read_text(encoding='utf8');s=cut(s,"  let filter = 'all';",'  /* ---------- 照护页', '''  const actions = {received:'已收到', contacted:'已联系长者', safe:'已确认平安', note:'添加备注',
    fall_suspected:'疑似跌倒', emergency_confirmed:'险情升级', voice_safe:'现场语音报平安', reset:'设备复位'};
  let filter = 'all', editing, jumped = false;
  function editEvent(e, action) {
    const form = $('event-form');
    editing = {id:e.id, action};
    $('editor-title').textContent = actions[action];
    $('editor-info').textContent = `${S.clock(e.time)} · ${e.title}` + (action === 'safe' ? '。请仅在核实长者安全后提交。' : '');
    $('editor-error').textContent = '';
    form.elements.note.value = '';
    form.elements.note.required = action === 'note';
    $('event-editor').showModal();
  }
  function eventNode(e, opened) {
    const alert = e.category === 'alert';
    const done = e.handling === 'safe' || Boolean(e.ack);
    const d = h('details', 'event-item risk-detail'); d.id = e.id; d.dataset.category = e.category;
    d.open = opened.has(e.id) ? opened.get(e.id) : location.hash === '#' + e.id || (alert && !done);
    const sum = h('summary'), tail = h('span','disclosure-tail');
    const text = alert ? (done ? '已确认平安' : actions[e.handling] || '待处理') : S.CATEGORY_LABEL[e.category];
    tail.append(h('span', 'badge' + (alert && !done ? ' warn' : ''), text));
    sum.append(h('time','event-time',S.clock(e.time)), h('strong','',e.title),tail);
    const body = h('div','detail-body');
    body.append(h('p','',`${e.location || '未设置'} · ${e.detail || e.title}`));
    const history = h('ul','event-notes');
    for (const x of e.history || []) {
      history.append(h('li','',`${new Date(x.at).toLocaleString('zh-CN',{hour12:false})} · ${x.by || '终端'} · ${x.action === 'note' ? '备注' : actions[x.action] || x.action} ${x.note || x.detail || ''}`));
    }
    if (e.ack && !e.history?.some(x => x.action === 'safe')) history.append(h('li','',`${e.ack.by} · ${e.ack.note || '已确认平安'}`));
    body.append(history);
    if (S.remoteState() === 'online') {
      const buttons = h('div','event-handling-actions');
      const choices = alert && !done ? (e.handling === 'contacted' ? ['safe'] : ['contacted','safe']) : [];
      for (const action of [...choices, 'note']) {
        const b = h('button', action === 'safe' ? 'primary-btn' : 'ghost-btn',actions[action]);
        b.dataset.action = action; b.type = 'button'; b.onclick = () => editEvent(e,action); buttons.append(b);
      }
      body.append(buttons);
    }
    d.append(sum,body); return d;
  }
  function renderEvents() {
    const box = $('event-timeline'); if (!box) return;
    const state = S.remoteState(), online = state === 'online', demo = state === 'local';
    const all = S.events(), day = $('event-date').value;
    const shown = all.filter(e => (filter === 'all' || e.category === filter) && (!day || S.dateKey(new Date(e.time)) === day));
    const info = {checking:'正在同步…', unpaired:'请先在设备页绑定终端。', offline:'设备离线', stale:'同步失败', preview:'仅预览，未连接真实设备。', unsupported:'请更新终端服务。', local:'本地演示，非设备记录。'};
    document.querySelector('.demo-pill').textContent = online ? '设备记录' : demo ? '演示' : '未同步';
    $('remote-event-status').textContent = online ? `已同步 · ${S.clockOf(S.latestUpdate())}` : (info[state] || '未同步') + (all.length && !demo ? ' · 以下为上次读取的记录' : '');
    $('remote-event-status').classList.toggle('warn',!online);
    $('events-lead').textContent = online ? `已加载 ${all.length} 条，${S.pendingAlerts().length} 条待核实` : '请以终端最新记录为准。';
    $('remote-event-controls').hidden = !online && !all.length && !demo;
    $('more-events').hidden = !online || !S.hasMore();
    $('filter-count').textContent = `${shown.length} 条`;
    $('empty-events').hidden = shown.length > 0 || !online;
    const groups = new Map();
    for (const e of shown) {
      const k = S.dateKey(new Date(e.time)); if (!groups.has(k)) groups.set(k,[]); groups.get(k).push(e);
    }
    const opened = new Map([...box.querySelectorAll('details')].map(d => [d.id,d.open]));
    box.replaceChildren(...[...groups.entries()].map(([date,list]) => {
      const sec = h('section'); sec.dataset.dateGroup = date;
      const title = h('h2','event-date'); title.append(h('span','',date),h('span','',`${list.length} 条`));
      const card = h('div','card event-list'); card.append(...list.map(e => eventNode(e,opened)));
      sec.append(title,card); return sec;
    }));
    document.querySelectorAll('[data-filter]').forEach(b => b.setAttribute('aria-pressed',String(b.dataset.filter === filter)));
    const target = location.hash && $(location.hash.slice(1));
    if (target && !jumped) { target.scrollIntoView({block:'center'}); jumped = true; }
    if (!online && $('event-editor').open) $('event-editor').close();
  }
  function initEvents() {
    if (!$('event-timeline')) return;
    document.querySelectorAll('[data-filter]').forEach(b => b.onclick = () => { filter = b.dataset.filter; renderEvents(); });
    $('event-date').onchange = renderEvents;
    $('clear-date').onclick = () => { $('event-date').value = ''; renderEvents(); };
    $('remote-refresh').onclick = () => S.remoteState() === 'online' ? S.refreshRemoteEvents() : window.EMSDevice.check();
    $('more-events').onclick = () => S.loadMore();
    $('editor-cancel').onclick = () => $('event-editor').close();
    $('event-form').onsubmit = async ev => {
      ev.preventDefault();
      const form = ev.currentTarget, submit = form.querySelector('[type=submit]');
      if (submit.disabled) return;
      submit.disabled = true;
      try {
        await S.handleEvent(editing.id, editing.action, form.elements.by.value.trim(), form.elements.note.value.trim());
        $('event-editor').close();
      } catch (err) { $('editor-error').textContent = err.http ? err.message : '未收到设备确认，请刷新核对后重试。'; }
      finally { submit.disabled = false; }
    };
    renderEvents();
  }

''');s=s.replace("    const reminders = S.todayReminders() || [];", """    if (S.remoteState() !== 'local' && !pending.length) {
      const synced = S.remoteState() === 'online';
      $('home-title').textContent = synced ? '暂无待核实报警' : '监护状态未知';
      $('home-sub').textContent = synced ? '仅统计最近加载的设备记录。' : '请检查设备连接，当前记录可能不是最新。';
      $('home-mark').textContent = synced ? '✓' : '—';
    }
    const reminders = S.todayReminders() || [];""");save(p,s)
p=Path('styles.css');s=p.read_text(encoding='utf8');s=cut(s,'.event-item.is-test-alert {','.net-status-card[data-state="online"]' if False else '.contact-form .field[hidden]', '') if False else s
s+='''
#event-editor { margin: auto; border: 0; color: var(--ink); }
#event-editor::backdrop { background: rgba(10,43,42,.55); }
#editor-error { color: #954733; margin: 0; }
#editor-error:empty { display: none; }
#event-date { max-width: 100%; min-height: 44px; border: 1px solid var(--line); background: var(--paper); border-radius: 10px; padding: 5px; font: inherit; }
.event-notes li { margin-top: 6px; overflow-wrap: anywhere; }
''';save(p,s)
PY=0
