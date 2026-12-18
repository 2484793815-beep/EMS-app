from pathlib import Path
from io import BytesIO
from docx import Document
import os, subprocess, sys
D=Path('F:/git/-EMS-V8.0');A=Path.cwd()
if 'retest' not in sys.argv:
 p=D/'tests/test_mobile_events.py';s=p.read_text(encoding='utf8');s=s.replace(", self.db,\n            contacts_provider=lambda:[{'name':'家属 A','email':'a@example.test','enabled':True}])",', self.db)');s=s[:s.index('    def test_device_and_phone_preferences')]+'''    def test_note_is_independent_and_retry_is_idempotent(self):
        self.bind()
        event=event_store.record_event('alert','fall_suspected','跌倒风险提示')
        for _ in range(2):
            with self.request('api/notes','POST',{'eventId':event['id'],'by':'小李','note':'正在赶往现场'}) as res:
                updated=json.load(res)['event']
        self.assertEqual(updated['handling'],'open')
        self.assertEqual(len(updated['history']),2)
        self.assertNotIn('ack',updated)
''';p.write_bytes(s.encode())
 p=D/'tests/test_mobile_pairing.py';s=p.read_text(encoding='utf8').replace("                page.wait_for_function(\"window.EMSDevice?.state.mode === 'online'\", timeout=5000)","                self.assertEqual(page.evaluate('window.EMSDevice.state.mode'), 'online')");p.write_bytes(s.encode())
 p=D/'tests/test_mobile_events_browser.py';s=p.read_text(encoding='utf8');s=s[:s.index('                            page.goto(server.url+\'events.html\')')]+'''                            page.goto(server.url+'events.html')
                            expect(page.locator('#remote-event-status')).to_contain_text('已同步')
                            return page
                        errors=[]
                        first=attach()
                        code=dialog.pairings.issue()
                        second=attach()
                        for page in (first,second):
                            expect(page.locator('details')).to_have_count(1)
                            expect(page.locator('summary')).to_contain_text('待处理')
                        for page,other,action,by,note in [(first,second,'contacted','家属甲','已电话联系'),(second,first,'safe','家属乙','现场平安')]:
                            page.locator('[data-action='+action+']').click(timeout=4000)
                            page.locator('[name=by]').fill(by)
                            page.locator('[name=note]').fill(note)
                            page.locator('#event-form [type=submit]').click()
                            expect(other.locator('#event-timeline')).to_contain_text(note,timeout=8500)
                            expect(other.locator('#event-timeline')).to_contain_text(by)
                        first.reload()
                        expect(first.locator('summary')).to_contain_text('已确认平安')
                        first.locator('[data-filter=device]').click()
                        expect(first.locator('#filter-count')).to_have_text('0 条')
                        self.assertEqual(errors,[])
                        browser.close()
                finally:
                    dialog.stop();dialog.close()
''';p.write_bytes(s.encode())
 for name in ('test_mobile_fall_alert.py','test_mobile_test_button.py'):
  p=D/'tests'/name;s=p.read_text(encoding='utf8');import re
  s=re.sub(r'page.wait_for_function\((["\x27])([^\n]*?)\1\)',r'page.wait_for_function(\1() => \2\1)',s);p.write_bytes(s.encode())
 for p in [D/'modules/family_preferences.py',A/'repair_step04_events.py',A/'.doc-work/step04_app.js']:
  if p.exists():
   target=A/'.doc-work'/(p.name+'.unused');assert not target.exists();p.rename(target)
for name in ('app.js','store.js','device-api.js'):
 subprocess.run(['C:/Users/24847/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/node/bin/node.exe','--check',name],check=True)
r=subprocess.run(['E:/python.13/python.exe','.doc-work/check_step03.py'],capture_output=True,encoding='utf8',errors='replace',env=dict(os.environ,PYTHONUTF8='1'),timeout=95);print(r.stderr[-1800:]);
if r.returncode:sys.exit(r.returncode)
p=A/'EMS双端开发清单.docx';raw=p.read_bytes();d=Document(BytesIO(raw));heads=[a for a in d.paragraphs if a.style.name=='Heading 2'];assert heads[3].text.startswith('04')
def put(a,v):
 assert len(a.runs)==1;a.runs[0].text=v
put(heads[3],'04   事件同步与家属处理记录  ·  基础版已实现')
put(d.paragraphs[1],'01–04 基础功能已实现。下一步为 05 首页汇总真实监护数据。接口以 /api 为前缀。')
put(d.tables[0].cell(1,1).paragraphs[0],str(D)+'\n已接入设备绑定、手机前台报警、终端自检、事件历史和家属处理记录。')
for i,v in enumerate(['事件页按日期和分类查看记录。已联系长者、已确认平安和添加备注分别提交，手机停响不写入处理结果。','同一事件记录疑似跌倒、语音核实、升级和复位。保留现场告警与原邮件通知。邮件替代待第 08 步验证后台送达后再切换。','GET /events 查询历史，POST /events/{id}/ack 记录处理，POST /notes 追加备注。','双浏览器联调通过，验证处理人、备注同步和刷新保留。待两部实体手机复测。']):put(d.tables[4].cell(i,1).paragraphs[0],v)
b=BytesIO();d.save(b);assert p.read_bytes()==raw;p.write_bytes(b.getvalue());q=Document(p);assert len(q.tables)==9 and q.tables[4].cell(3,1).text.startswith('双浏览器');print('Word verified')
