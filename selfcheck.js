(() => {
  'use strict';
  const api = window.EMSDevice;
  const $ = id => document.getElementById(id);
  const panel = $('selfcheck');
  const care = $('care-selfcheck');
  if (!panel && !care) return;
  const button = panel?.querySelector('.selfcheck-run');
  const labels = {server: '连接服务', camera: '摄像头', model: '跌倒检测模型', mic: '麦克风', speaker: '扬声器', disk: '磁盘'};
  const results = {pass: '正常', fail: '异常', detected: '已识别', unknown: '未知'};
  const modes = {monitoring: '监护中', stopped: '监护已停止', starting: '初始化中', no_signal: '视频信号异常',
    preview: '仅预览', test: '测试视频', unknown: '监护状态未知'};
  const offline = {checking: '正在连接', offline: '服务离线', unpaired: '未绑定', preview: '仅预览', unsupported: '未接入'};
  let identity = '', generation = 0, timer, checking = false, last = null;

  function stamp(value) {
    return new Date(value).toLocaleString('zh-CN', {hour12: false});
  }
  function summary(checks) {
    const failed = checks.filter(c => c.state === 'fail').map(c => labels[c.id]);
    const unknown = checks.filter(c => c.state === 'unknown').map(c => labels[c.id]);
    return [failed.length && `异常：${failed.join('、')}`, unknown.length && `未知：${unknown.join('、')}`]
      .filter(Boolean).join('；') || '未发现异常，音频设备仅核对识别状态。';
  }
  function showReport(record, error = '') {
    const text = record ? summary(record.checks) : '尚未运行终端自检';
    if (care) {
      care.textContent = error || (record ? `${stamp(record.checkedAt)} · ${record.location} · ${text}` : text);
      return;
    }
    $('selfcheck-time').textContent = record ? `上次自检 ${stamp(record.checkedAt)}` : '暂无自检记录';
    $('selfcheck-report').dataset.error = String(Boolean(error));
    $('selfcheck-report').textContent = error || text;
    $('check-result').hidden = !record;
    $('check-context').textContent = record ? `检查时：${record.location} · ${record.source}` : '';
    const list = panel.querySelector('ul');
    list.replaceChildren();
    for (const check of record?.checks || []) {
      const row = document.createElement('li');
      row.dataset.check = check.id;
      row.dataset.state = check.state;
      const title = document.createElement('strong');
      title.textContent = `${labels[check.id]} · ${results[check.state]}`;
      const detail = document.createElement('span');
      detail.textContent = check.detail;
      row.append(title, detail);
      list.append(row);
    }
  }

  function profile(data, state, detail) {
    if (!panel) return;
    const monitor = data?.monitor;
    const badge = $('device-status');
    badge.textContent = state || modes[monitor.state];
    const failed = ['no_signal', 'stopped'].includes(monitor?.state) || state === '服务离线';
    badge.className = 'badge' + (failed ? ' alert' : monitor?.state === 'monitoring' ? '' : ' warn');
    $('monitor-note').textContent = detail || monitor.detail;
    panel.ownerDocument.querySelectorAll('[data-device]').forEach(node => {
      node.textContent = data?.device[node.dataset.device] || '—';
    });
    $('model-status').textContent = monitor?.model.detail || '—';
    $('alarm-status').textContent = !monitor || monitor.alert === 'unknown' ? '未知' :
      monitor.alert === 'alarm' ? '已确认险情' : monitor.alert === 'confirming' || monitor.talking ? '正在语音确认' : '当前无现场告警';
    $('device-updated').textContent = data ? stamp(data.serverTime) : '—';
  }

  function validReport(report) {
    return report && Number.isFinite(Date.parse(report.checkedAt)) && Array.isArray(report.checks) &&
      Object.keys(labels).every(id => report.checks.some(x => x?.id === id && Object.hasOwn(results, x.state))) &&
      report.checks.length === Object.keys(labels).length;
  }

  // A late response must not overwrite a manual check, a new pairing or an offline state.
  async function refresh(manual = false) {
    if (!identity || checking || (!manual && document.hidden)) return;
    clearTimeout(timer);
    const ticket = ++generation;
    if (manual) {
      checking = true;
      button.disabled = true;
      button.textContent = '自检中…';
      $('selfcheck-report').textContent = '正在读取监护终端的检查结果…';
    }
    try {
      const data = await api.request(manual ? 'selfcheck' : 'device/status', {timeout: manual ? 8000 : 4000});
      if (ticket !== generation) return;
      if (data.device?.id !== api.state.info?.deviceId || !Object.hasOwn(modes, data.monitor?.state) ||
          !data.monitor.model || !Number.isFinite(Date.parse(data.serverTime))) throw new Error('终端状态无效');
      const record = manual ? data : data.lastCheck;
      if (record !== null && !validReport(record)) throw new Error('自检结果无效');
      profile(data);
      last = record;
      showReport(last);
    } catch (err) {
      if (ticket !== generation) return;
      const unreachable = err instanceof TypeError || err.name === 'AbortError';
      const reason = err.http === 401 ? '绑定已失效，请重新配对。' : unreachable ? '无法联系设备，请检查网络和连接服务。' : '未取得有效的终端数据，请重试。';
      profile(null, unreachable ? '服务离线' : '状态未知', reason);
      if (err.http === 401) last = null;
      showReport(last, reason + (last ? ' 下方为上次自检记录。' : ''));
      if (err.http === 401 || unreachable) api.check();
    } finally {
      if (ticket === generation) {
        checking = false;
        if (button) { button.disabled = false; button.textContent = '立即自检'; }
        timer = setTimeout(refresh, panel ? 4000 : 15000);
      }
    }
  }

  api.subscribe(({mode, info}) => {
    const ready = mode === 'online' && api.supports('device-status') && api.supports('selfcheck');
    const key = ready ? `${info.deviceId}/${info.pairId}` : '';
    if (ready && key === identity) return;
    ++generation;
    clearTimeout(timer);
    identity = key;
    checking = false;
    last = null;
    if (button) { button.disabled = !ready; button.textContent = '立即自检'; }
    if (ready) {
      profile(null, '读取中', '正在读取终端档案…');
      showReport(null, '');
      refresh();
    } else {
      const reason = mode === 'offline' ? '设备服务离线，无法判断现场监护状态。' : mode === 'online' ?
        '请更新设备端程序并重启手机连接服务。' : mode === 'checking' ? '正在连接监护终端…' : '请先在设备页绑定监护终端。';
      profile(null, offline[mode] || '版本不支持', reason);
      showReport(null, reason);
    }
  });
  button?.addEventListener('click', () => refresh(true));
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
  window.addEventListener('pageshow', e => { if (e.persisted) api.check().then(() => refresh()); });
})();
