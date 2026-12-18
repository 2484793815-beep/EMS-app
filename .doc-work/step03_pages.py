from pathlib import Path
from difflib import unified_diff
root=Path('F:/TMP/EMS-app')
def update(name,fn):
    p=root/name;raw=p.read_bytes();s=raw.decode().replace('\r\n','\n');out=fn(s);assert s!=out and p.read_bytes()==raw
    p.write_bytes(out.replace('\n','\r\n' if b'\r\n' in raw else '\n').encode())
    print(name, len(list(unified_diff(s.splitlines(),out.splitlines()))),'diff lines')

def devices(s):
    start=s.index('    <section class="card" id="photos">');end=s.index('    <section class="card">\n      <h2>终端档案',start)
    photos=s[start:end]
    network=s[s.index('      <details class="device-detail net-status-card">'):s.index('    <div class="notice">自检')]
    return s[:start]+'''    <section class="card device-live" aria-labelledby="profile-title">
      <div class="card-head"><h2 id="profile-title">终端档案</h2><span class="badge warn" id="device-status" role="status">正在连接</span></div>
      <p id="monitor-note">等待监护终端返回状态。</p>
      <dl class="device-fields">
        <dt>设备编号</dt><dd data-device="id">—</dd>
        <dt>设备类型</dt><dd data-device="type">—</dd>
        <dt>安装位置</dt><dd data-device="location">—</dd>
        <dt>视频源</dt><dd data-device="source">—</dd>
        <dt>跌倒检测</dt><dd id="model-status">—</dd>
        <dt>现场告警</dt><dd id="alarm-status">—</dd>
        <dt>状态更新</dt><dd id="device-updated">—</dd>
      </dl>
    </section>
    <section class="card" id="selfcheck" aria-labelledby="selfcheck-title">
      <div class="card-head"><div><h2 id="selfcheck-title">终端自检</h2><p id="selfcheck-time">尚未取得自检记录</p></div><button type="button" class="selfcheck-run primary-btn" disabled>立即自检</button></div>
      <p id="selfcheck-report" role="status" aria-live="polite">请先连接设备。</p>
      <div id="check-result" hidden>
        <p id="check-context"></p>
        <ul class="selfcheck-list"></ul>
        <small>音频项只检查终端是否识别到系统默认设备。不会录音、播放声音，也不检查手机外设。</small>
      </div>
    </section>
    <section class="card">
      <h2>连接详情</h2>
'''+network+photos+s[s.index('  </main>'):]
update('devices.html',devices)
update('care.html',lambda s:s.replace('  <script src="fall-alert.js"','  <script src="selfcheck.js" defer></script>\n  <script src="fall-alert.js"').replace('最近一次自检 · 客厅监护终端','监护终端最近一次结果').replace('href="devices.html">去自检','href="devices.html#selfcheck">去自检'))
def app(s):
    s=s[:s.index('  function lastSelfcheck()')]+s[s.index('  /* ---------- 首页'):]
    return s[:s.index('\n    const sc = lastSelfcheck();')]+s[s.index('  }\n  function initCare()'):]
update('app.js',app)
update('styles.css',lambda s:s.replace('.selfcheck-list { list-style:', '''.device-live #monitor-note, #selfcheck-report { margin: 0; color: var(--ink); font-size: 14px; }
.device-fields { display: grid; grid-template-columns: auto minmax(0,1fr); gap: 10px 20px; margin: 14px 0 0; padding-top: 14px; border-top: 1px solid var(--line); font-size: 14px; }
.device-fields dt, #check-context, #check-result small { color: var(--muted); }
.device-fields dd { text-align: right; margin: 0; overflow-wrap: anywhere; }
#check-context { margin: 7px 0 0; font-size: 12px; }
#selfcheck .primary-btn { flex: none; padding-inline: 12px; }
#selfcheck-report[data-error="true"] { color: #954733; }
#care-selfcheck { font-size: 14px; color: var(--muted); }
.selfcheck-list { list-style:''').replace('.selfcheck-list [data-state="unavailable"] strong', '.selfcheck-list [data-state="detected"] strong { color: #245d8d; }\n.selfcheck-list [data-state="unknown"] strong'))
PY_PLACEHOLDER = None
