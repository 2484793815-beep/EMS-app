(() => {
  'use strict';
  const supported = /^https?:$/.test(location.protocol);
  let state = { mode: 'checking' };
  let timer, generation = 0;
  const listeners = new Set();

  async function request(path, { method = 'GET', body, timeout = 6000 } = {}) {
    const controller = new AbortController();
    const deadline = setTimeout(() => controller.abort(), timeout);
    try {
      const headers = { 'X-EMS-Client': 'mobile' };
      if (body !== undefined) headers['Content-Type'] = 'application/json';
      const response = await fetch('/api/' + path, {
        method, headers, body: JSON.stringify(body), signal: controller.signal,
        mode: 'same-origin', credentials: 'same-origin', cache: 'no-store', redirect: 'error'
      });
      const data = await response.json().catch(() => null);
      if (!response.ok || data?.status !== 'ok') {
        const error = new Error(data?.error || '当前地址未提供对应的 EMS 接口。');
        error.http = response.status;
        throw error;
      }
      return data;
    } finally { clearTimeout(deadline); }
  }

  function publish(next) {
    state = { ...next, checkedAt: new Date() };
    listeners.forEach(fn => fn(state));
  }

  async function check() {
    clearTimeout(timer);
    const id = ++generation;
    if (!supported) return publish({ mode: 'unsupported' });
    const start = performance.now();
    try {
      if (!navigator.onLine) throw new Error('offline');
      const info = await request('health', { timeout: 5000 });
      if (id !== generation) return;
      const pairing = info.service === 'ems-pairing' && typeof info.paired === 'boolean';
      const mode = !pairing ? 'preview' : info.paired && info.deviceId && info.pairId ? 'online' : 'unpaired';
      publish({ mode, info, http: 200, ms: performance.now() - start });
    } catch (error) {
      if (id !== generation) return;
      publish({ mode: [200, 404, 405].includes(error.http) ? 'unsupported' : 'offline', http: error.http });
    } finally {
      if (id === generation) timer = setTimeout(check, state.mode === 'offline' ? 5000 : 15000);
    }
  }

  window.EMSDevice = {
    request, check,
    get state() { return state; },
    supports(feature) {
      return state.mode === 'preview' || (state.mode === 'online' && state.info.capabilities?.includes(feature));
    },
    subscribe(fn) { listeners.add(fn); fn(state); return () => listeners.delete(fn); },
    async pair(code) {
      const result = await request('pair', { method: 'POST', body: { code } });
      await check();
      if (state.mode === 'unpaired') throw new Error('未保存授权，请允许本站使用 Cookie 后生成新码。');
      if (state.info?.pairId !== result.pairId) throw new Error('绑定状态待核实，请重新连接。');
    },
    async unpair() {
      if (state.mode !== 'online') throw new Error('请恢复连接后再解绑。');
      await request('pair/' + encodeURIComponent(state.info.pairId), { method: 'DELETE' });
      await check();
    }
  };
  const homeInfo = document.querySelector('.home-device .device-info');
  if (homeInfo) window.EMSDevice.subscribe(({mode, info}) => {
    const connected = mode === 'online';
    const label = {checking: '连接中', online: '已连接', offline: '离线', unpaired: '未绑定'};
    const badge = homeInfo.querySelector('.badge');
    badge.textContent = label[mode] || '未接入';
    badge.classList.toggle('warn', !connected);
    homeInfo.querySelector('strong').textContent = connected ? '已绑定监护终端' : '监护终端';
    homeInfo.querySelector('small').textContent = connected ? `设备编号 ${info.deviceId}` : '前往设备页查看连接';
  });
  window.addEventListener('online', check);
  window.addEventListener('offline', check);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) check(); });
  check();
})();
