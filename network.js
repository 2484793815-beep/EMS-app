(() => {
  'use strict';
  const api = window.EMSDevice;
  const card = document.querySelector('.net-status-card');
  const field = name => card.querySelector(`[data-net="${name}"]`);
  const el = name => document.getElementById('pair-' + name);
  const form = el('form');
  const instructions = '在监护终端打开「手机连接」，启动服务，再用手机打开设备显示的网址。';
  const labels = {
    checking: ['正在连接', '…', '正在检查设备连接…'],
    unpaired: ['未绑定', '○', '请在设备的「手机连接」窗口查看配对码。配对码 5 分钟内一次有效。'],
    online: ['已连接', '✓', '已绑定此浏览器。请在前台开启报警声音，接收设备的跌倒提示。'],
    offline: ['离线', '×', '未连接到设备。请检查同一 Wi-Fi 和设备服务，恢复后会自动重连。'],
    preview: ['仅预览', '—', '当前为预览服务，不支持绑定。' + instructions],
    unsupported: ['未接入', '—', instructions]
  };
  let busy = false;
  let confirming = false;
  let previous;

  function message(text = '') {
    el('error').textContent = text;
    el('error').hidden = !text;
  }

  function render({mode, info, checkedAt, http, ms}) {
    const [label, icon, hint] = labels[mode];
    const paired = mode === 'online';
    if (previous !== mode) {
      confirming = false;
      form.reset();
      message();
      previous = mode;
    }
    el('title').textContent = paired ? info.deviceId : '监护终端';
    el('state').textContent = label;
    el('state').classList.toggle('warn', !paired);
    el('hint').textContent = confirming ? '确认解除此浏览器与监护终端的绑定？再次连接需要新配对码。' : hint;
    form.hidden = mode !== 'unpaired';
    el('actions').hidden = !paired && mode !== 'offline';
    el('unlink').hidden = !paired;
    el('unlink').textContent = confirming ? '确认解绑' : '解除绑定';
    el('retry').hidden = confirming;
    el('cancel').hidden = !confirming;
    document.querySelector('.demo-pill').textContent = '连接 · ' + label;
    card.dataset.state = mode;
    field('badge').textContent = label;
    field('icon').textContent = icon;
    field('status').textContent = hint;
    field('time').textContent = checkedAt?.toLocaleTimeString('zh-CN', {hour12: false}) ?? '—';
    field('latency').textContent = ms == null ? '—' : `${ms.toFixed(1)} ms`;
    field('http').textContent = http ?? '—';
    field('target').textContent = location.protocol === 'file:' ? '本地文件' : location.origin + '/api/health';
    field('retry').hidden = location.protocol === 'file:';
  }

  async function perform(task) {
    if (busy) return;
    busy = true;
    message();
    const buttons = document.querySelectorAll('.pair-card button, [data-net="retry"]');
    buttons.forEach(b => { b.disabled = true; });
    try { await task(); }
    catch (error) {
      confirming = false;
      if (!error.http) await api.check();
      render(api.state);
      message(error instanceof TypeError || error.name === 'AbortError' ? '未收到设备确认，请核对连接状态。' : error.message);
    } finally {
      busy = false;
      buttons.forEach(b => { b.disabled = false; });
    }
  }
  form.onsubmit = event => {
    event.preventDefault();
    perform(() => api.pair(el('code').value));
  };
  el('unlink').onclick = () => {
    if (confirming) perform(api.unpair);
    else { confirming = true; render(api.state); }
  };
  el('cancel').onclick = () => { confirming = false; render(api.state); };
  el('retry').onclick = field('retry').onclick = () => perform(api.check);
  api.subscribe(render);
})();
