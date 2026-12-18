from pathlib import Path
import difflib
D=Path('F:/git/-EMS-V8.0'); A=Path.cwd(); assert A==Path('F:/TMP/EMS-app')
changes={}
def load(p):
 b=p.read_bytes();changes[p]=[b,None];return b.decode().replace('\r\n','\n')
def save(p,s):
 if p.suffix=='.py':compile(s,str(p),'exec')
 changes[p][1]=s.replace('\n','\r\n' if b'\r\n' in changes[p][0] else '\n').encode()
def cut(s,a,b,v=''):
 i=s.index(a);j=s.index(b,i+len(a));return s[:i]+v+s[j:]
def rep(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
p=D/'modules/event_store.py';s=load(p);s=s.replace('Append-only event log','Device event log');s=cut(s,'    for key in (\'delivery\'', '    target = path', '''    if category == 'alert':
        event['handling'] = 'open'
        event['history'] = [{'action': type_, 'at': event['time'], 'detail': detail}]
    if extra.get('relatedId'):
        event['relatedId'] = extra['relatedId']
''');s=cut(s,'def _mutate_events(', 'def _read_items(', '''def _change(event_id, apply, path=None):
    target = os.fspath(path or events_path())
    with _LOCK:
        if not os.path.exists(target):
            return None
        with open(target, encoding='utf-8') as stream:
            lines = stream.readlines()
        for index, line in enumerate(lines):
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict) or event.get('id') != event_id:
                continue
            if not apply(event):
                return event
            lines[index] = json.dumps(event, ensure_ascii=False) + '\\n'
            tmp = target + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as stream:
                stream.writelines(lines)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, target)
            return event
    return None


def advance_incident(event_id, stage, detail, path=None):
    # Keep the original id, time and fall_suspected type used by the ringtone feed.
    def apply(event):
        if event.get('stage') == stage:
            return False
        event.update(stage=stage, detail=detail)
        event.setdefault('history', []).append({'action': stage, 'detail': detail,
            'at': datetime.now().astimezone().isoformat(timespec='seconds')})
        return True
    return _change(event_id, apply, path)


def family_action(event_id, action, by, note='', *, path=None):
    if action not in ('contacted', 'safe', 'note', 'received'):
        raise ValueError('处理状态无效')
    if not isinstance(by, str) or not isinstance(note, str):
        raise ValueError('请填写有效的处理人和备注')
    by, note = by.strip(), note.strip()
    if not by or len(by) > 32 or len(note) > 200 or (action == 'note' and not note):
        raise ValueError('处理人限 1–32 字，备注限 200 字')

    def apply(event):
        if event.get('testOnly') or (action != 'note' and event.get('category') != 'alert'):
            raise ValueError('该记录不支持此操作')
        history = event.setdefault('history', [])
        if any((x.get('action'), x.get('by'), x.get('note')) == (action, by, note) for x in history):
            return False
        if action != 'note':
            ranks = {'open': 0, 'received': 1, 'contacted': 2, 'safe': 3}
            previous = event.get('handling') or ('safe' if event.get('ack') else 'open')
            if ranks.get(previous, 0) >= ranks[action]:
                raise ValueError('处理状态已更新，请刷新；补充内容请使用备注')
        at = datetime.now().astimezone().isoformat(timespec='seconds')
        history.append(dict(action=action, by=by, note=note, at=at))
        if action == 'received':
            event['handling'] = 'received'
        elif action in ('contacted', 'safe'):
            event['handling'] = action
            if action == 'safe':
                event['ack'] = dict(handling=action, by=by, note=note, at=at)
        return True
    return _change(event_id, apply, path)


def ack_event(event_id, by='家属', note='家属已确认平安。', path=None):
    return family_action(event_id, 'safe', by, note, path=path)


''');save(p,s)
p=D/'main.py';s=load(p).replace('from datetime import datetime, timezone\n','').replace('from modules.event_store import record_event','from modules.event_store import record_event, advance_incident');s=rep(s,'        self.alert_state = None\n        self.email_results','        self.alert_state = None\n        self.incident_id = None\n        self.email_results');s=cut(s,'        if not any(event.get(\'type\')', '    def _device_location', '''        self._safe_record('device', 'startup', '监护终端已启动', '桌面端 EMS 程序启动')

''');s=cut(s,'    @staticmethod\n    def _email_fallback_enabled', '    def _safe_record');s=cut(s,'    def process_family_alert_fallbacks', '    def _apply_window_icon', '''    def _advance_incident(self, stage, detail):
        if not self.incident_id:
            return False
        try:
            return bool(advance_incident(self.incident_id, stage, detail))
        except Exception as exc:
            self.log.warn(f'Event update failed: {exc}')
            return False

''');s=s.replace('        self.process_family_alert_fallbacks()\n','');s=cut(s,'        suspected = self._safe_record(', '    def trigger_local_alarm', '''        detail = '语音未确认平安，设备已升级告警'
        if not self._advance_incident('emergency_confirmed', detail):
            event = self._safe_record('alert', 'fall_suspected', '已确认险情', detail)
            self.incident_id = event['id'] if event else None
        self.send_alert_email(frame)

''');s=rep(s,'        self._safe_record("alert", "fall_suspected", "跌倒风险提示", "姿态检测疑似跌倒，正在语音确认")','''        event = self._safe_record('alert', 'fall_suspected', '跌倒风险提示', '疑似跌倒，正在语音核实')
        self.incident_id = event['id'] if event else None''');s=rep(s,'self.worker.cancel_alarm_signal.connect(self.reset_system, Qt.QueuedConnection)','self.worker.cancel_alarm_signal.connect(self.voice_cleared, Qt.QueuedConnection)');s=rep(s,'    def reset_system(self):','''    def voice_cleared(self):
        self._advance_incident('voice_safe', '现场语音回应平安')
        self.reset_system()

    def reset_system(self):''');s=rep(s,'        self._safe_record("activity", "reset", "提示已解除", "系统复位，恢复监护")', '''        if not self._advance_incident('reset', '现场告警已复位，非家属平安确认'):
            self._safe_record('activity', 'reset', '提示已解除', '系统复位，恢复监护')
        self.incident_id = None''');s=cut(s,'        if fall_frame is None:', '        self.start_email_batch("alert", fall_frame, recipients)');save(p,s)
p=D/'ui/mobile_dialog.py';s=load(p).replace('QCheckBox, ','');s=cut(s,'        from modules.family_preferences import','        layout = QVBoxLayout');s=cut(s,'        self.email_fallback = QCheckBox','        folder = QHBoxLayout');s=cut(s,'    def set_email_contingency(', '    def revoke_all');s=s.replace('        self.email_fallback.setEnabled(True)\n','');s=rep(s,"location=self.location.text(),\n                contacts_provider=lambda: self.window().mobile_contacts())",'location=self.location.text())');save(p,s)
p=D/'tools/mobile_app_server.py';s=load(p);s=cut(s,'from modules.event_store import','from modules.mobile_alert_test', 'from modules.event_store import family_action, read_events\n');s=cut(s,'    def send_content(', '    def read_body(');s=rep(s,"'fall-alerts', 'device-status', 'selfcheck'", "'fall-alerts', 'device-status', 'selfcheck', 'events'");s=cut(s,"        if self.command == 'GET' and path == '/api/family-settings':", "        if self.command == 'GET' and path in {'/api/device/status'");s=cut(s,"        if self.command == 'POST' and path.startswith('/api/events/')", "        return self.fail(404, '设备未提供此接口。')", '''        ack = re.fullmatch(r'/api/events/([a-zA-Z0-9_-]{1,64})/ack', path)
        if self.command == 'POST' and (ack or path == '/api/notes'):
            body = self.read_body(4096)
            event_id = ack.group(1) if ack else body.get('eventId')
            action = body.get('handling') if ack else 'note'
            if not isinstance(event_id, str) or not event_id or (ack and action not in ('received', 'contacted', 'safe')):
                return self.fail(400, '无效的事件或处理操作')
            try:
                event = family_action(event_id, action, body.get('by', '家属'), body.get('note', ''))
            except ValueError as error:
                return self.fail(400, str(error))
            if event is None:
                return self.fail(404, '未找到事件')
            return self.send_json(200, {'status': 'ok', 'event': event})
        if self.command == 'GET' and path == '/api/events':
            query = parse_qs(urlsplit(self.path).query)
            # Preserve the original lightweight alarm feed for already open pages.
            timeline = 'limit' in query or 'category' in query or 'type' in query or 'offset' in query
            category = query.get('category', [None])[0] if timeline else 'alert'
            kind = query.get('type', [None])[0] if timeline else 'fall_suspected'
            if category not in (None, 'alert', 'activity', 'device'):
                return self.fail(400, '事件分类无效')
            limit = min(200, max(1, int(query.get('limit', ['50'])[0])))
            offset = max(0, int(query.get('offset', ['0'])[0]))
            events = read_events(limit=offset+limit+1, category=category, type_=kind)
            return self.send_json(200, {'status': 'ok', 'events': events[offset:offset+limit],
                                        'hasMore': len(events) > offset+limit,
                                        'testAlert': None if timeline else self.server.phone_test.snapshot(),
                                        'serverTime': datetime.now(timezone.utc).isoformat()})
''');s=s.replace("location='', contacts_provider=None", "location=''");s=''.join(l for l in s.splitlines(True) if not l.startswith(('    server.contacts_provider','    server.test_alert_lock','    server.test_alerts')));save(p,s)
p=D/'tests/test_mobile_pairing.py';s=load(p);s=cut(s,'        self.server.test_alerts = []','        self.addCleanup(lambda:');save(p,s)
p=A/'store.js';s=load(p);s=s[s.index('(() =>'):];s=cut(s,'  let seededEvents', '  function seedContacts');s=cut(s,'  /* 远端：',"  window.addEventListener('storage'",'''  const listeners = new Set();
  const emit = () => listeners.forEach(fn => fn());
  const api = window.EMSDevice;
  const demo = location.protocol === 'file:';
  let remote = [], state = demo ? 'local' : 'checking', identity = '', version = 0;
  let lastSync, timer, more = false, pages = 1;
  const showing = document.getElementById('event-timeline') || document.getElementById('home-date');
  async function pull() {
    if (!identity || !showing) return;
    clearTimeout(timer);
    const ticket = ++version;
    try {
      const records = new Map();
      let hasMore = false;
      for (let i = 0; i < pages; i++) {
        const data = await api.request(`events?limit=100&offset=${i*100}`);
        if (ticket !== version) return;
        for (const e of data.events) if (!e.testOnly && e.id && Number.isFinite(Date.parse(e.time))) records.set(e.id, e);
        hasMore = data.hasMore;
        if (!hasMore) break;
      }
      remote = [...records.values()]; more = hasMore;
      state = 'online'; lastSync = new Date();
    } catch (error) {
      if (ticket !== version) return;
      state = 'stale';
      if (error.http === 401) { remote = []; identity = ''; api.check(); }
    }
    if (ticket !== version) return;
    if (identity && !document.hidden) timer = setTimeout(pull, 4000);
    emit();
  }
  if (!demo && showing) {
    api.subscribe(({mode, info}) => {
      const next = mode === 'online' && api.supports('events') ? `${info.deviceId}/${info.pairId}` : '';
      if (next && next === identity) return;
      clearTimeout(timer); version++;
      if (mode !== 'offline') { remote = []; lastSync = null; more = false; pages = 1; }
      identity = next;
      state = next ? 'checking' : mode === 'online' ? 'unsupported' : mode;
      emit();
      if (next) pull();
    });
    document.addEventListener('visibilitychange', () => { if (!document.hidden) pull(); });
  }

''');s=cut(s,'    events() {','    addEvent(data)', '''    events() { return demo ? [...events].sort((a,b) => Date.parse(b.time)-Date.parse(a.time)) : [...remote]; },
    remoteState() { return state; },
    latestUpdate() { return lastSync; },
    refreshRemoteEvents: pull,
    hasMore() { return more; },
    loadMore() { pages++; return pull(); },
''');s=s.replace('events = this.events().slice(0, 300)','events = events.slice(-300)');s=cut(s,'    async handleEvent(', '    resetDemo()', '''    async handleEvent(id, handling, by, note) {
      if (!identity || state !== 'online' || !remote.some(e => e.id === id)) throw new Error('请重新连接设备并刷新记录。');
      const path = handling === 'note' ? 'notes' : `events/${encodeURIComponent(id)}/ack`;
      const owner = identity;
      const result = await api.request(path, {method: 'POST', body: {eventId:id, by, note, handling}});
      if (owner !== identity) throw new Error('连接已变更，请重新查看。');
      remote = remote.map(e => e.id === id ? result.event : e);
      emit(); await pull();
    },
    pendingAlerts() { return this.events().filter(e => e.category === 'alert' && e.handling !== 'safe' && !e.ack && !e.history?.some(x => x.action === 'voice_safe')); },
''');save(p,s)
for path,(raw,new) in changes.items():
 assert raw==path.read_bytes();path.write_bytes(new);print(path.name,len(new))
PY=0
