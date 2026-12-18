from pathlib import Path
from io import BytesIO
from textwrap import dedent
import os, sys, subprocess, re, difflib
from docx import Document
APP=Path('F:/TMP/EMS-app')
D=Path('F:/git/-EMS-V8.0')
assert APP.resolve()==Path.cwd().resolve()
os.environ['PYTHONUTF8']='1'
os.environ['QT_QPA_PLATFORM']='offscreen'
os.environ['EMS_APP_DIR']=str(APP)
changes={}
def patch(path,fn):
    raw=path.read_bytes() if path.exists() else b''
    before=raw.decode('utf-8').replace('\r\n','\n')
    after=fn(before)
    assert before!=after,path
    changes[path]=(raw,after.replace('\n','\r\n' if b'\r\n' in raw else '\n').encode('utf-8'))
def block(s,start,end,repl):
    i=s.index(start); j=s.index(end,i+len(start));return s[:i]+repl+s[j:]
def one(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new,1)
def newfile(path,content):
    assert not path.exists(),path
    patch(path,lambda _:content)

def implement():
    newfile(D/'modules/mobile_alert_test.py','''"""TEST ONLY: short-lived phone alert preview. No device actions or event-log writes."""
from datetime import datetime, timezone
from secrets import token_hex
from threading import Lock
from time import monotonic


class PhoneAlertTest:
    """Only the local desktop can publish. Each browser handles its own dismissal."""
    def __init__(self):
        self._lock = Lock()
        self._event = None
        self._until = 0

    def publish(self):
        with self._lock:
            self._event = {
                'id': 'test-' + token_hex(8), 'type': 'phone_alarm_test', 'testOnly': True,
                'time': datetime.now(timezone.utc).isoformat(), 'location': '监护终端',
                'detail': '这是手机报警测试，不代表实际跌倒。不会触发设备声光报警或邮件。',
            }
            self._until = monotonic() + 15

    def snapshot(self):
        with self._lock:
            if monotonic() >= self._until:
                self._event = None
            return self._event
''')
    def server(s):
        s=one(s,'from modules.event_store import read_events','from modules.event_store import read_events\nfrom modules.mobile_alert_test import PhoneAlertTest')
        s=block(s,"            # The family app only receives fall signals", "        return self.fail(404, '设备未提供此接口。')", """            # Keep test previews outside the real event history and its 50-row limit.
            events = read_events(limit=50, category='alert', type_='fall_suspected')
            return self.send_json(200, {'status': 'ok', 'events': events,
                                        'testAlert': self.server.phone_test.snapshot(),
                                        'serverTime': datetime.now(timezone.utc).isoformat()})
""")
        s=block(s,'        except Exception as exc:\n            self.log_error(', '    do_GET =', '\n')
        return one(s,'    server.test_alerts = []\n    server.test_alert_lock = threading.Lock()', '    server.phone_test = PhoneAlertTest()')
    patch(D/'tools/mobile_app_server.py',server)
    def ui(s):
        s=one(s,'import json\n','');s=one(s,'from urllib.request import Request, urlopen\n','')
        s=one(s,'        layout.addWidget(self.test_alert_button)', '''        self.test_alert_button.setAutoDefault(False)
        layout.addWidget(self.test_alert_button)
        self.test_feedback = QLabel()
        self.test_feedback.setWordWrap(True)
        layout.addWidget(self.test_feedback)''')
        s=one(s,'        self.test_alert_button.setEnabled(running)', '''        self.test_alert_button.setEnabled(running)
        self.test_feedback.setText('仅测试已绑定手机的前台网页，不触发现场告警或邮件。' if running else '')''')
        return block(s,'        request = Request(', '    def revoke_all(self):', '''        self.server.phone_test.publish()
        self.test_feedback.setText('已生成测试报警。请查看已绑定手机的前台网页，通常约 2 秒内弹窗。')

''')
    patch(D/'ui/mobile_dialog.py',ui)
    def page(s):
        tag='<script src="fall-alert.js" defer></script>'
        assert s.count(tag)==1
        if 'src="network.js"' in s:
            return one(s,tag+'</head>', '\n  '+tag+'\n</head>')
        s=re.sub(r'(<script src="device-api.js" defer></script>\n)(?:[ \t]*\n)+',r'\1',s)
        return one(s,tag+'</head>','  '+tag+'\n</head>')
    for name in ('index','events','care','devices','reminder'):patch(APP/(name+'.html'),page)
    def css(s):
        i=s.index('.fall-alert-panel {');j=s.index('.fall-alert-panel {',i+1);k=s.index('.ems-alarm-card h2',j)
        assert s[i:].startswith(s[j:k]);return s[:j]+'''#ems-fall-alert.is-test-alert::backdrop { background: rgba(23, 65, 97, .52); }
#ems-fall-alert.is-test-alert h2 { color: #195d8b; }
'''+s[k:]
    patch(APP/'styles.css',css)
    def network(s):
        s=one(s,"  if (document.getElementById('fall-alert-state')) return;\n",'')
        return one(s,'已绑定此浏览器。当前仅连接服务可用，监护数据尚未接入。','已绑定此浏览器。请在前台开启报警声音，接收设备的跌倒提示。')
    patch(APP/'network.js',network)
    def frontend(s):
        s=one(s,'if (!api || !header) return;',"if (!api || !header || document.getElementById('fall-alert-state')) return;")
        s=one(s,'<p class="eyebrow">请尽快联系长者核实情况。手机操作不会解除设备端告警。</p>', '<p class="eyebrow" data-fall-help></p>')
        s=one(s,"  const isTest = event => event?.testOnly === true || event?.id?.startsWith('test-');", "  const isTest = event => event?.testOnly === true && event.type === 'phone_alarm_test';\n  let lastTestId = null;")
        s=one(s,'async function playAudio({sample = false, testBeep = false} = {})','async function playAudio({sample = false} = {})')
        s=one(s,'audio.loop = !sample && !testBeep;', 'audio.loop = !sample;')
        s=one(s,'      else if (testBeep) sampleTimer = setTimeout(stopAudio, 1300);\n','')
        s=one(s,'    const testEvent = isTest(current);', '''    const testEvent = isTest(current);
    dialog.querySelector('[data-fall-confirm]').hidden = !testEvent;
    dialog.querySelector('[data-fall-help]').textContent = testEvent
      ? '点“我知道了”结束本机测试。测试不写入跌倒记录。'
      : '请尽快联系长者核实情况。手机操作不会解除设备端告警。';''')
        s=block(s,'  async function confirmTest()',"  dialog.querySelector('[data-fall-stop]')", "  dialog.querySelector('[data-fall-confirm]').addEventListener('click', closeDialog);\n")
        s=one(s,"      (isTest(event) || event.type === 'fall_suspected') && Number.isFinite(Date.parse(event.time)));", "      !event.testOnly && event.type === 'fall_suspected' && Number.isFinite(Date.parse(event.time)));\n    const test = data.testAlert;")
        s=one(s,'      remember(events);\n      return;', '      remember(events);\n      lastTestId = test?.id;\n      return;')
        s=block(s,'    const fresh = events.filter(', '    showNext();\n  }\n\n  let baseline', '''    const fresh = events.filter(event => !event.ack && !seen.has(event.id) &&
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
''')
        return s
    patch(APP/'fall-alert.js',frontend)
    patch(D/'tests/test_mobile_fall_alert.py',lambda s:block(s,'    def test_test_alert_is_marked_ephemeral', '    def test_detection_records_before_local_alarm', ''))
    def tests(s):
        s=one(s,'import json\n','');s=one(s,'from urllib.request import Request, urlopen\n','');s=one(s,'from playwright.sync_api import sync_playwright, expect\n','')
        s=one(s,'    def test_device_button_creates_marked_temporary_alert(self):', '''    def test_preview_expires_and_is_per_service(self):
        from modules.mobile_alert_test import PhoneAlertTest
        preview = PhoneAlertTest()
        with patch('modules.mobile_alert_test.monotonic', return_value=1):
            preview.publish()
            self.assertTrue(preview.snapshot()['testOnly'])
            self.assertIsNone(PhoneAlertTest().snapshot())
        with patch('modules.mobile_alert_test.monotonic', return_value=17):
            self.assertIsNone(preview.snapshot())

    def test_device_button_creates_marked_temporary_alert(self):
        try:
            from playwright.sync_api import sync_playwright, expect
        except ImportError:
            self.skipTest('Playwright unavailable')''')
        s=one(s,'                dialog.port.setValue(0)\n                dialog.toggle_button.click()', '''                self.assertFalse(dialog.test_alert_button.isEnabled())
                dialog.folder.setText(str(APP))
                dialog.port.setMinimum(0)
                dialog.port.setValue(0)
                with patch.object(Path, 'home', return_value=Path(temp)):
                    dialog.toggle_button.click()''')
        s=one(s,"                    page = browser.new_page()\n                    page.add_init_script('HTMLMediaElement.prototype.play=function(){return Promise.resolve()};')", """                    page = browser.new_page(viewport={'width': 390, 'height': 844})
                    page.set_default_timeout(7000)
                    page.add_init_script('window.addEventListener(\"playing\", e=>window.audio=e.target,true);')""")
        # Audio() is not in the DOM, so observe its real play promise instead of stubbing it.
        s=block(s,'                    page.add_init_script(', '                    errors = []', '''                    page.add_init_script("""const originalPlay = HTMLMediaElement.prototype.play;
                        HTMLMediaElement.prototype.play = function() {
                          window.audio = this; return originalPlay.call(this);
                        };""")
''')
        s=one(s,"                    page.locator('.fall-alert-panel button').click()", """                    expect(page.locator('.fall-alert-panel p')).to_contain_text('点此开启声音')
                    page.locator('.fall-alert-panel button').click()
                    expect(page.locator('.fall-alert-panel button')).to_have_text('关闭报警声音')""")
        s=one(s,"                    page.locator('[data-fall-confirm]').click()", """                    page.wait_for_function('audio.loop && !audio.paused && audio.currentTime > 0')
                    self.assertTrue(page.evaluate(\"audio.currentSrc.endsWith('/assets/fall-alert.mp3')\"))
                    self.assertFalse(Path(log).exists())
                    page.locator('[data-fall-confirm]').click()
                    self.assertTrue(page.evaluate('audio.paused'))""")
        s=one(s,'                    page.wait_for_timeout(2300)', """                    with page.expect_response(lambda r: r.url.endswith('/api/events')) as response:
                        pass
                    self.assertEqual(response.value.json()['events'], [])""")
        s=one(s,'                    self.assertEqual(errors, [])', """                    dialog.test_alert_button.click()
                    expect(page.locator('#ems-fall-title')).to_be_visible(timeout=6000)
                    event_store.record_event('alert', 'fall_suspected', '跌倒风险提示', '独立的真实事件通道')
                    expect(page.locator('#ems-fall-title')).to_have_text('跌倒风险提示', timeout=6000)
                    expect(page.locator('[data-fall-confirm]')).not_to_be_visible()
                    page.locator('[data-fall-stop]').click()
                    self.assertEqual(len(event_store.read_events(path=log)), 1)
                    self.assertEqual(errors, [])""")
        return s
    patch(D/'tests/test_mobile_test_button.py',tests)
    patch(APP/'README.md',lambda s:one(s,'## 第二步：网页前台跌倒报警','''## 第二步：网页前台跌倒报警

**仅测试手机响铃**：首次更新后重启设备程序，启动「手机连接」。手机刷新已绑定网页，点「开启报警声音」，保持在前台。设备端点「发送测试报警到手机」，在线的已绑定手机通常约 2 秒内显示蓝色「测试报警」。点「我知道了」或「停止本机响铃」结束本机测试。测试由设备本地按钮生成，临时信号可读取 15 秒，不触发设备声光报警、邮件或真实记录。真实报警会优先显示。'''))
    for path,(original,result) in changes.items():
        assert not path.exists() or path.read_bytes()==original
        if path.suffix=='.py':compile(result,str(path),'exec')
    for path,(original,result) in changes.items():
        path.write_bytes(result)
        delta=list(difflib.unified_diff(original.decode().splitlines(),result.decode().splitlines(),n=0))
        print(path.name, len(delta),'diff lines')
        if path.name in ('mobile_app_server.py','mobile_dialog.py','fall-alert.js'):
            print('\n'.join(x for x in delta if x.startswith('+') and not x.startswith('+++')))

def run_tests():
    for name in ['index','devices','care','events','reminder']:
        assert (APP/(name+'.html')).read_text(encoding='utf-8').count('fall-alert.js')==1
    assert (APP/'styles.css').read_text(encoding='utf-8').count('.fall-alert-panel {')==1
    for root in [D,APP]:
        subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--check'],cwd=root,check=True)
    subprocess.run(['git','diff','--quiet','--','mobile/'],cwd=D,check=True)
    res=subprocess.run(['E:/python.13/python.exe','-m','unittest','discover','-s','tests','-p','test_mobile*.py','-v'],cwd=D,env=dict(os.environ),capture_output=True,encoding='utf-8',errors='replace',timeout=52)
    log=res.stdout+res.stderr
    print(log[-4200:]); assert not res.returncode and 'skipped=' not in log and 'Ran 11 tests' in log

def update_doc():
    path=APP/'EMS双端开发清单.docx'; raw=path.read_bytes(); doc=Document(BytesIO(raw))
    assert len(doc.tables)==9 and '跌倒报警' in doc.tables[2].cell(0,1).text.replace('新跌倒事件','跌倒报警')
    def contents(q):return [[c.text for c in t._cells] for t in q.tables]
    orig=contents(doc); p=doc.tables[2].cell(3,1).paragraphs[0]; assert len(p.runs)==1 and '9 项' in p.text
    p.runs[0].text='11 项本机测试通过。设备端「手机连接」→「发送测试报警到手机」可验证蓝色测试弹窗和响铃，不发邮件、不写跌倒记录。真实报警优先。待手机实测。'
    buf=BytesIO();doc.save(buf); orig[2][7]=p.text
    assert contents(Document(BytesIO(buf.getvalue())))==orig and path.read_bytes()==raw
    tmp=APP/'.doc-work'/'step02-test-verified.docx';tmp.write_bytes(buf.getvalue());tmp.replace(path)
    assert contents(Document(path))==orig
    print('Word checklist updated and verified.')

if __name__=='__main__':
    if 'doc' not in sys.argv:
        if 'retest' not in sys.argv: implement()
        run_tests()
    update_doc()
