(() => {
  'use strict';
  const api = window.EMSDevice;
  const header = document.querySelector('.topbar');
  if (!api || !header || document.getElementById('fall-alert-state')) return;
  const INTERVAL = 2000;
  const MAX_AGE = 120000;

  const panel = document.createElement('section');
  panel.id = 'fall-alert-state';
  panel.className = 'fall-alert-panel';
  panel.setAttribute('aria-label', '跌倒报警');
  panel.hidden = true;
  panel.innerHTML = '<button type="button" class="ghost-btn">开启报警声音</button><p role="status" aria-live="polite"></p>';
  header.after(panel);
  const toggle = panel.querySelector('button');
  const status = panel.querySelector('p');

  const dialog = document.createElement('dialog');
  dialog.id = 'ems-fall-alert';
  dialog.className = 'ems-alarm-card';
  dialog.setAttribute('aria-labelledby', 'ems-fall-title');
  dialog.innerHTML = '<p class="eyebrow" data-fall-meta></p><h2 id="ems-fall-title">跌倒风险提示</h2><p data-fall-detail></p><p role="status" data-fall-audio></p><div class="ems-alarm-actions"><button type="button" class="ghost-btn" data-fall-play>播放报警声音</button><button type="button" class="primary-btn" data-fall-confirm autofocus>我知道了</button><button type="button" class="ghost-btn" data-fall-stop>停止本机响铃</button></div><p class="eyebrow" data-fall-help></p>';
  document.body.append(dialog);
  const note = dialog.querySelector('[data-fall-audio]');
  const play = dialog.querySelector('[data-fall-play]');
  const audio = new Audio('assets/fall-alert.mp3');
  audio.preload = 'auto';

  let enabled = false, networkOK = false, deviceKey = '';
  let timer, running = false, scope = 0, current = null, queue = [], playAttempt = 0, sampleTimer;
  let seen = new Set();
  const isTest = event => event?.testOnly === true && event.type === 'phone_alarm_test';
  let lastTestId = null;

  function stopAudio() {
    ++playAttempt;
    clearTimeout(sampleTimer);
    audio.pause();
    audio.currentTime = 0;
    audio.loop = false;
  }

  function showStatus(message) {
    toggle.textContent = enabled ? '关闭报警声音' : '开启报警声音';
    toggle.setAttribute('aria-pressed', String(enabled));
    status.textContent = message || (!networkOK ? '正在连接报警服务…' : enabled ? '报警声音已开启。请保持页面在前台。' : '前台可以接收跌倒提示；点此开启声音。');
  }

  async function playAudio({sample = false} = {}) {
    stopAudio();
    const attempt = playAttempt;
    audio.loop = !sample;
    try {
      await audio.play();
      if (attempt !== playAttempt) return;
      enabled = true;
      showStatus();
      if (sample) sampleTimer = setTimeout(stopAudio, 900);
      else {
        note.textContent = current && isTest(current) ? '测试报警声音正在循环播放；该事件不会写入真实跌倒记录。' : '正在播放报警声音。';
        note.dataset.alertKind = current && isTest(current) ? 'test' : 'real';
        play.hidden = true;
      }
    } catch {
      if (attempt !== playAttempt) return;
      enabled = false;
      showStatus('浏览器未播放声音，请检查媒体音量并重试。');
      if (current) {
        note.textContent = isTest(current) ? '测试报警：无法自动播放，请点“播放报警声音”。' : '无法自动播放，请点“播放报警声音”。';
        note.dataset.alertKind = isTest(current) ? 'test' : 'real';
        play.hidden = false;
      }
    }
  }

  toggle.addEventListener('click', () => {
    if (enabled) { enabled = false; stopAudio(); showStatus(); }
    else playAudio({sample: true});
  });
  play.addEventListener('click', () => playAudio());

  function showNext() {
    if (current || !queue.length || document.hidden) return;
    current = queue.shift();
    const testEvent = isTest(current);
    dialog.querySelector('[data-fall-confirm]').hidden = !testEvent;
    dialog.querySelector('[data-fall-help]').textContent = testEvent
      ? '点“我知道了”结束本机测试。测试不写入跌倒记录。'
      : '请尽快联系长者核实情况。手机操作不会解除设备端告警。';
    dialog.classList.toggle('is-test-alert', testEvent);
    dialog.querySelector('[data-fall-meta]').textContent = `${testEvent ? '测试报警 · ' : ''}${new Date(current.time).toLocaleTimeString('zh-CN')} · ${current.location || '家中'}`;
    dialog.querySelector('#ems-fall-title').textContent = testEvent ? '测试报警 · 跌倒提示' : '跌倒风险提示';
    dialog.querySelector('[data-fall-detail]').textContent = current.detail || (testEvent ? '这是测试事件。' : '监护设备检测到疑似跌倒。');
    play.hidden = false;
    note.dataset.alertKind = testEvent ? 'test' : 'real';
    note.textContent = enabled ? (testEvent ? '测试报警：正在尝试播放声音…' : '正在尝试播放报警声音…') : (testEvent ? '测试报警：点“播放报警声音”开始播放。' : '报警声音未开启，请点“播放报警声音”。');
    dialog.showModal();
    if (enabled) playAudio();
  }

  function closeDialog() {
    stopAudio();
    dialog.close();
    current = null;
    showNext();
  }
  dialog.querySelector('[data-fall-confirm]').addEventListener('click', closeDialog);
  dialog.querySelector('[data-fall-stop]').addEventListener('click', closeDialog);
  dialog.addEventListener('cancel', event => { event.preventDefault(); closeDialog(); });

  function remember(events) {
    for (const event of events) seen.add(event.id);
    seen = new Set([...seen].slice(-300));
    try { localStorage.setItem(deviceKey, JSON.stringify([...seen])); } catch { /* fallback to this tab */ }
  }
  function updateFeed(data) {
    if (!Array.isArray(data.events)) throw new Error('Invalid fall event feed');
    const serverTime = Date.parse(data.serverTime);
    if (!Number.isFinite(serverTime)) throw new Error('Invalid device clock');
    const events = data.events.filter(event => event && typeof event.id === 'string' &&
      !event.testOnly && event.type === 'fall_suspected' && Number.isFinite(Date.parse(event.time)));
    const test = data.testAlert;
    if (!baseline) {
      // Do not turn stored historical falls into fresh calls on page load.
      baseline = Math.floor(serverTime / 1000) * 1000;
      remember(events);
      lastTestId = test?.id;
      return;
    }
    try {
      const saved = JSON.parse(localStorage.getItem(deviceKey) || '[]');
      if (Array.isArray(saved)) for (const id of saved) seen.add(id);
    } catch { /* fallback to this tab */ }
    const fresh = events.filter(event => !event.ack && !seen.has(event.id) &&
      Date.parse(event.time) >= baseline && serverTime - Date.parse(event.time) <= MAX_AGE);
    if (fresh.length) {
      remember(fresh);
      queue.push(...fresh.reverse());
      // Never let a test block a real emergency, even if the test modal is open.
      if (isTest(current)) closeDialog();
    }
    if (isTest(test) && test.id !== lastTestId) {
      lastTestId = test.id;
      if (!current && !queue.length) queue.push(test);
    }
    showNext();
  }

  let baseline = null;
  function canPoll() {
    return !document.hidden && api.state.mode === 'online' && api.state.info.capabilities?.includes('fall-alerts');
  }
  function schedule(delay = 0) {
    clearTimeout(timer);
    if (!running && canPoll()) timer = setTimeout(poll, delay);
  }
  async function poll() {
    if (running || !canPoll()) return;
    running = true;
    const requestScope = scope;
    try {
      const data = await api.request('events', {timeout: 3500});
      if (requestScope !== scope || !canPoll()) return;
      updateFeed(data);
      if (!networkOK) { networkOK = true; showStatus(); }
    } catch {
      if (requestScope !== scope || !canPoll()) return;
      networkOK = false;
      showStatus('未能读取跌倒报警，正在重试。');
    } finally {
      running = false;
      schedule(requestScope === scope ? INTERVAL : 0);
    }
  }

  api.subscribe(({mode, info}) => {
    if (mode === 'online' && info.capabilities?.includes('fall-alerts')) {
      const key = 'ems.fallAlert.seen.v1.' + info.deviceId;
      if (key !== deviceKey) {
        ++scope;
        deviceKey = key;
        baseline = null;
        seen = new Set();
        try {
          const saved = JSON.parse(localStorage.getItem(key) || '[]');
          if (Array.isArray(saved)) for (const id of saved) seen.add(id);
        } catch { /* fallback to this tab */ }
      }
      const wasHidden = panel.hidden;
      panel.hidden = false;
      if (wasHidden || !networkOK) { showStatus(); schedule(); }
    } else {
      networkOK = false;
      clearTimeout(timer);
      ++scope;
      if (mode === 'offline' && deviceKey) showStatus('设备离线，暂时无法接收新报警。');
      else { panel.hidden = true; deviceKey = ''; baseline = null; queue = []; closeDialog(); }
    }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      clearTimeout(timer);
      ++scope;
      stopAudio();
      if (current) {
        note.textContent = isTest(current) ? '测试报警：页面离开前台，声音已停止。' : '页面离开前台时已停止播放。';
        note.dataset.alertKind = isTest(current) ? 'test' : 'real';
        play.hidden = false;
      }
    } else { showNext(); schedule(); }
  });
})();
