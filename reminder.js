(() => {
  'use strict';

  const STORAGE_KEY = 'ems.reminders.v1';
  const WEEK_LABEL = ['日', '一', '二', '三', '四', '五', '六'];
  const TYPE_LABEL = { med: '用药', water: '喝水', greet: '问候', other: '其他' };
  const SNOOZE_MS = 10 * 60 * 1000;
  const TICK_MS = 15000;

  const pad = n => String(n).padStart(2, '0');
  const dateKey = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const clockOf = d => `${pad(d.getHours())}:${pad(d.getMinutes())}`;

  function uid() {
    return 'r' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  }

  function makeReminder(data) {
    return Object.assign({
      id: uid(),
      time: '09:00',
      title: '',
      type: 'med',
      weekdays: [0, 1, 2, 3, 4, 5, 6],
      script: '',
      enabled: true
    }, data);
  }

  function seed() {
    return {
      version: 1,
      ttsEnabled: true,
      reminders: [
        makeReminder({ time: '08:00', title: '晨间服药', type: 'med', script: '该吃早上的药了，记得温水送服。' }),
        makeReminder({ time: '12:00', title: '午间用药提醒', type: 'med', script: '午间用药时间到了，请按医嘱服药。' }),
        makeReminder({ time: '18:30', title: '晚间问候', type: 'greet', script: '该给家里打个电话问候一下了。' })
      ],
      completed: {},
      snooze: {},
      lastFired: {}
    };
  }

  function load() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return seed();
      const parsed = JSON.parse(raw);
      const base = seed();
      return {
        version: 1,
        ttsEnabled: parsed.ttsEnabled !== false,
        reminders: Array.isArray(parsed.reminders)
          ? parsed.reminders.filter(r => r && r.time && TYPE_LABEL[r.type]).map(makeReminder)
          : base.reminders,
        completed: parsed.completed && typeof parsed.completed === 'object' ? parsed.completed : {},
        snooze: parsed.snooze && typeof parsed.snooze === 'object' ? parsed.snooze : {},
        lastFired: parsed.lastFired && typeof parsed.lastFired === 'object' ? parsed.lastFired : {}
      };
    } catch (err) {
      return seed();
    }
  }

  let state = load();

  function save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (err) {
      /* 存储不可用时保持内存态 */
    }
  }

  function todayDone(id) {
    const map = state.completed[dateKey(new Date())];
    return Boolean(map && map[id]);
  }

  function setDone(id, done) {
    const key = dateKey(new Date());
    const map = state.completed[key] || (state.completed[key] = {});
    if (done) map[id] = true;
    else delete map[id];
    save();
  }

  function matchesDay(reminder, date) {
    return reminder.weekdays.includes(date.getDay());
  }

  function weekText(weekdays) {
    if (weekdays.length === 7) return '每天';
    if (!weekdays.length) return '未选择';
    const sorted = [...weekdays].sort((a, b) => a - b);
    if (sorted.length === 5 && sorted.join() === '1,2,3,4,5') return '工作日';
    return '周' + sorted.map(d => WEEK_LABEL[d]).join('、');
  }

  function nextReminder(date) {
    const nowClock = clockOf(date);
    const list = state.reminders
      .filter(r => r.enabled && matchesDay(r, date) && !todayDone(r.id))
      .sort((a, b) => a.time.localeCompare(b.time));
    return list.find(r => r.time > nowClock) || null;
  }

  function renderSummary() {
    const summary = document.getElementById('reminder-summary');
    if (!summary) return;
    const now = new Date();
    const today = state.reminders.filter(r => r.enabled && matchesDay(r, now));
    const done = today.filter(r => todayDone(r.id)).length;
    const pending = today.length - done;
    const next = nextReminder(now);
    const meta = summary.querySelector('[data-summary-meta]');
    if (meta) {
      meta.innerHTML = '';
      [
        `今日提醒　${today.length} 项`,
        `已完成　${done} 项`,
        `待完成　${pending} 项`,
        next ? `下一个　${next.time} ${next.title}` : '下一个　今天已无待办'
      ].forEach(text => {
        const span = document.createElement('span');
        span.textContent = text;
        meta.appendChild(span);
      });
    }
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function renderList() {
    const list = document.getElementById('reminder-list');
    const count = document.getElementById('reminder-count');
    if (!list) return;
    list.innerHTML = '';
    const items = [...state.reminders].sort((a, b) => a.time.localeCompare(b.time));
    if (count) count.textContent = `${items.length} 条`;
    if (!items.length) {
      list.appendChild(el('p', 'empty-state', '还没有提醒，点上方「＋ 新增提醒」添加一条。'));
      renderSummary();
      return;
    }
    items.forEach(reminder => {
      const row = el('div', 'row reminder-row');
      row.dataset.id = reminder.id;

      const time = el('time', 'plan-time', reminder.time);
      row.appendChild(time);

      const copy = el('div', 'row-copy');
      const title = el('strong', '', reminder.title || '未命名提醒');
      if (todayDone(reminder.id)) title.classList.add('is-done');
      copy.appendChild(title);
      const sub = el('span', '', `${TYPE_LABEL[reminder.type]} · ${weekText(reminder.weekdays)}`);
      copy.appendChild(sub);
      row.appendChild(copy);

      const badge = el('span', `badge${reminder.enabled ? '' : ' warn'}`, reminder.enabled ? '已开启' : '已关闭');
      row.appendChild(badge);

      const toggle = el('label', 'switch-wrap');
      const input = document.createElement('input');
      input.type = 'checkbox';
      input.className = 'switch';
      input.checked = reminder.enabled;
      input.setAttribute('aria-label', `${reminder.title || '提醒'} 开关`);
      input.addEventListener('change', () => {
        reminder.enabled = input.checked;
        save();
        renderList();
      });
      toggle.appendChild(input);
      toggle.appendChild(el('span', 'switch-track'));
      row.appendChild(toggle);

      const remove = el('button', 'icon-btn', '删除');
      remove.type = 'button';
      remove.setAttribute('aria-label', `删除提醒 ${reminder.title || ''}`);
      remove.addEventListener('click', () => {
        state.reminders = state.reminders.filter(r => r.id !== reminder.id);
        save();
        renderList();
        renderSummary();
      });
      row.appendChild(remove);

      list.appendChild(row);
    });
    renderSummary();
  }

  function renderWeekPicker() {
    const box = document.getElementById('field-week');
    if (!box) return;
    box.innerHTML = '';
    WEEK_LABEL.forEach((label, index) => {
      const wrap = el('label', 'week-chip');
      const input = document.createElement('input');
      input.type = 'checkbox';
      input.value = String(index);
      input.checked = true;
      input.className = 'week-input';
      wrap.appendChild(input);
      wrap.appendChild(el('span', '', label));
      box.appendChild(wrap);
    });
  }

  function resetWeekPicker() {
    document.querySelectorAll('#field-week .week-input').forEach(input => { input.checked = true; });
  }

  function selectedWeekdays() {
    const inputs = document.querySelectorAll('#field-week .week-input');
    return [...inputs].filter(i => i.checked).map(i => Number(i.value));
  }

  /* ---------- 到点发声：先响 3 秒提示音，再语音播报 3 遍 ---------- */

  const CHIME_MS = 3000;
  const SPEAK_ROUNDS = 3;
  const SPEAK_GAP_MS = 600;

  let audioCtx = null;
  let chimeNodes = [];
  let speakTimers = [];
  let speakSession = 0;

  function clearSpeakTimers() {
    speakTimers.forEach(id => window.clearTimeout(id));
    speakTimers = [];
  }

  function stopSpeaking() {
    speakSession += 1;
    clearSpeakTimers();
    if ('speechSynthesis' in window) {
      try { window.speechSynthesis.cancel(); } catch (err) { /* 静默 */ }
    }
  }

  function stopSound() {
    stopSpeaking();
    chimeNodes.forEach(osc => {
      try { osc.stop(); } catch (err) { /* 已停止 */ }
    });
    chimeNodes = [];
  }

  function getAudioCtx() {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return null;
    if (!audioCtx) {
      try { audioCtx = new Ctx(); } catch (err) { return null; }
    }
    if (audioCtx.state === 'suspended') {
      try { audioCtx.resume(); } catch (err) { /* 静默 */ }
    }
    return audioCtx;
  }

  function chimeNote(ctx, startAt, freq, duration) {
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(freq, startAt);
    gain.gain.setValueAtTime(0.0001, startAt);
    gain.gain.exponentialRampToValueAtTime(0.3, startAt + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, startAt + duration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(startAt);
    osc.stop(startAt + duration + 0.03);
    chimeNodes.push(osc);
  }

  function playChime() {
    const ctx = getAudioCtx();
    if (!ctx) return;
    const base = ctx.currentTime + 0.05;
    /* 每 0.8 秒一组「叮—咚」双音，共 4 组，合计约 3 秒 */
    for (let i = 0; i < 4; i += 1) {
      const at = base + i * 0.8;
      chimeNote(ctx, at, 880, 0.5);
      chimeNote(ctx, at + 0.16, 1318.5, 0.42);
    }
  }

  function speakRounds(text) {
    if (!state.ttsEnabled || !text) return;
    if (!('speechSynthesis' in window)) return;
    const synth = window.speechSynthesis;
    const session = ++speakSession;
    let round = 0;
    let advanced = false;

    const nextRound = () => {
      if (session !== speakSession) return;
      round += 1;
      if (round < SPEAK_ROUNDS) {
        speakTimers.push(window.setTimeout(sayOnce, SPEAK_GAP_MS));
      }
    };

    const sayOnce = () => {
      if (session !== speakSession) return;
      let utter;
      try {
        utter = new SpeechSynthesisUtterance(text);
      } catch (err) {
        return;
      }
      utter.lang = 'zh-CN';
      utter.rate = 0.95;
      advanced = false;
      const advance = () => {
        if (advanced) return;
        advanced = true;
        nextRound();
      };
      utter.onend = advance;
      /* 有些环境（无中文语音包）不会触发 onend，按字数估时长兜底推进 */
      utter.onerror = advance;
      try { synth.speak(utter); } catch (err) { advance(); return; }
      const estimate = Math.min(12000, Math.max(2500, text.length * 320));
      speakTimers.push(window.setTimeout(advance, estimate));
    };

    speakTimers.push(window.setTimeout(sayOnce, CHIME_MS));
  }

  function announce(text) {
    stopSound();
    playChime();
    speakRounds(text);
  }

  let activeReminder = null;

  function showRing(reminder, snoozed) {
    const overlay = document.getElementById('ring-overlay');
    if (!overlay) return;
    activeReminder = reminder;
    const time = overlay.querySelector('#ring-time');
    const title = overlay.querySelector('#ring-title');
    const script = overlay.querySelector('#ring-script');
    if (time) time.textContent = `${reminder.time} · ${TYPE_LABEL[reminder.type]}`;
    if (title) title.textContent = reminder.title || '未命名提醒';
    if (script) script.textContent = snoozed ? '这是稍后提醒，确认后可以继续。' : (reminder.script || '提醒时间到了。');
    overlay.hidden = false;
    const done = overlay.querySelector('#ring-done');
    if (done) done.focus();
    announce(reminder.script || reminder.title);
  }

  function hideRing() {
    const overlay = document.getElementById('ring-overlay');
    if (overlay) overlay.hidden = true;
    activeReminder = null;
    stopSound();
  }

  function fireIfDue() {
    const now = new Date();
    const key = `${dateKey(now)} ${clockOf(now)}`;

    state.reminders.forEach(reminder => {
      if (!reminder.enabled) return;
      if (!matchesDay(reminder, now)) return;
      if (todayDone(reminder.id)) return;
      if (reminder.time !== clockOf(now)) return;
      const stamp = `${reminder.id}@${key}`;
      if (state.lastFired[reminder.id] === stamp) return;
      state.lastFired[reminder.id] = stamp;
      save();
      showRing(reminder, false);
    });

    Object.keys(state.snooze).forEach(id => {
      if (state.snooze[id] > now.getTime()) return;
      const reminder = state.reminders.find(r => r.id === id);
      delete state.snooze[id];
      save();
      if (reminder && !todayDone(id)) showRing(reminder, true);
    });
  }

  function initForm() {
    const form = document.getElementById('reminder-form');
    if (!form) return;
    const hint = document.getElementById('form-hint');
    form.addEventListener('submit', event => {
      event.preventDefault();
      const time = document.getElementById('field-time').value || '09:00';
      const titleInput = document.getElementById('field-title');
      const title = titleInput.value.trim();
      const type = document.getElementById('field-type').value;
      const weekdays = selectedWeekdays();
      if (!title) {
        if (hint) hint.textContent = '请填写提醒内容。';
        titleInput.focus();
        return;
      }
      if (!weekdays.length) {
        if (hint) hint.textContent = '至少选择一天重复。';
        return;
      }
      state.reminders.push(makeReminder({ time, title, type, weekdays, script: title }));
      save();
      renderList();
      closeSheet();
      toast(`已添加 ${time} ${title}`);
    });
  }

  /* ---------- 页内小窗：新增提醒 ---------- */

  let sheetOpener = null;

  function toast(text) {
    let node = document.getElementById('reminder-toast');
    if (!node) {
      node = el('p', 'reminder-toast');
      node.id = 'reminder-toast';
      node.setAttribute('role', 'status');
      document.body.appendChild(node);
    }
    node.textContent = text;
    node.classList.add('is-visible');
    window.clearTimeout(toast.timer);
    toast.timer = window.setTimeout(() => node.classList.remove('is-visible'), 2200);
  }

  function openSheet() {
    const overlay = document.getElementById('new-overlay');
    if (!overlay) return;
    const form = document.getElementById('reminder-form');
    if (form) form.reset();
    const hint = document.getElementById('form-hint');
    if (hint) hint.textContent = '';
    const time = document.getElementById('field-time');
    if (time) time.value = '09:00';
    resetWeekPicker();
    sheetOpener = document.getElementById('new-open');
    overlay.hidden = false;
    const title = document.getElementById('field-title');
    if (title) window.setTimeout(() => title.focus(), 30);
  }

  function closeSheet() {
    const overlay = document.getElementById('new-overlay');
    if (!overlay || overlay.hidden) return;
    overlay.hidden = true;
    if (sheetOpener && typeof sheetOpener.focus === 'function') sheetOpener.focus();
    sheetOpener = null;
  }

  function initSheet() {
    const overlay = document.getElementById('new-overlay');
    if (!overlay) return;
    const open = document.getElementById('new-open');
    const close = document.getElementById('new-close');
    if (open) open.addEventListener('click', openSheet);
    if (close) close.addEventListener('click', closeSheet);
    overlay.addEventListener('click', event => {
      if (event.target === overlay) closeSheet();
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !overlay.hidden) closeSheet();
    });
  }

  function initTtsToggle() {
    const toggle = document.getElementById('tts-toggle');
    if (!toggle) return;
    toggle.checked = state.ttsEnabled;
    toggle.addEventListener('change', () => {
      state.ttsEnabled = toggle.checked;
      save();
      if (!toggle.checked) stopSpeaking();
    });
  }

  function initRingActions() {
    const overlay = document.getElementById('ring-overlay');
    if (!overlay) return;
    const done = overlay.querySelector('#ring-done');
    const snooze = overlay.querySelector('#ring-snooze');
    const close = overlay.querySelector('#ring-close');
    if (done) done.addEventListener('click', () => {
      if (activeReminder) {
        setDone(activeReminder.id, true);
        window.EMS?.addEvent({ category: 'activity', type: 'reminder_done', title: `已完成：${activeReminder.title}`, detail: `${activeReminder.time} 提醒 · 到点确认`, location: '家属端' });
      }
      hideRing();
      renderList();
    });
    if (snooze) snooze.addEventListener('click', () => {
      if (activeReminder) {
        state.snooze[activeReminder.id] = Date.now() + SNOOZE_MS;
        save();
      }
      hideRing();
    });
    if (close) close.addEventListener('click', hideRing);
    overlay.addEventListener('click', event => {
      if (event.target === overlay) hideRing();
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !overlay.hidden) hideRing();
    });
  }

  function initDemo() {
    const button = document.getElementById('demo-ring');
    if (!button) return;
    button.addEventListener('click', () => {
      const reminder = state.reminders[0] || makeReminder({ time: clockOf(new Date()), title: '演示提醒' });
      showRing(reminder, false);
    });
  }

  function initAudioUnlock() {
    const unlock = () => {
      const ctx = getAudioCtx();
      if (ctx && ctx.state === 'suspended') {
        try { ctx.resume(); } catch (err) { /* 静默 */ }
      }
      if (ctx && ctx.state === 'running') {
        document.removeEventListener('pointerdown', unlock);
        document.removeEventListener('keydown', unlock);
      }
    };
    document.addEventListener('pointerdown', unlock);
    document.addEventListener('keydown', unlock);
  }

  function init() {
    const isList = Boolean(document.getElementById('reminder-list'));
    initAudioUnlock();
    renderWeekPicker();
    if (isList) renderList();
    initForm();
    initSheet();
    initTtsToggle();
    initRingActions();
    initDemo();
    if (isList) {
      fireIfDue();
      window.setInterval(fireIfDue, TICK_MS);
    }
  }

  init();
})();
