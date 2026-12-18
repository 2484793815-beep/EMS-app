from pathlib import Path
import os, subprocess, sys, io
from docx import Document
base = Path(__file__).resolve().parent.parent
root = Path('F:/git/-EMS-V8.0')
assert base.resolve() == Path('F:/TMP/EMS-app').resolve()
assert (root/'ui/mobile_dialog.py').is_file()

def modify(path, changes):
    old = path.read_bytes()
    eol = '\r\n' if b'\r\n' in old else '\n'
    text = old.decode('utf-8').replace('\r\n','\n')
    for src, dst in changes:
        if src not in text and dst and dst in text: continue
        if not dst and src not in text: continue
        assert text.count(src)==1, (path,src)
        text=text.replace(src,dst,1)
    if path.read_bytes()!=old: raise RuntimeError('file changed')
    path.write_bytes(text.replace('\n',eol).encode('utf-8'))

modify(root/'tests/test_mobile_dialog.py',[("            dialog.port.setValue(0) if False else None\n",''),(r"self.assertRegex(code, r'^\\d{6}$')", "self.assertRegex(code, r'^[0-9]{6}$')"),('            dialog.toggle_button.click()', '''            with patch.object(Path, 'home', return_value=Path(temporary)):
                dialog.toggle_button.click()
            self.addCleanup(dialog.stop)'''),('            dialog.port.setValue(18963)', '''            dialog.port.setMinimum(0)
            dialog.port.setValue(0)'''),('            dialog.stop()\n            self.assertIsNone(dialog.server)', '''            worker = dialog.thread
            dialog.stop()
            self.assertFalse(worker.is_alive())
            self.assertIsNone(dialog.server)''')])
modify(root/'tests/test_mobile_pairing.py', [('from playwright.sync_api import sync_playwright, expect\n',''),('        import os\n        import shutil', '''        import shutil
        try:
            from playwright.sync_api import sync_playwright, expect
        except ImportError:
            self.skipTest('Playwright is optional')'''),("        self.assertEqual(self.call('api/pair', 'POST', {'code': '123456'})[0], 400)", "        wrong = '000000' if code != '000000' else '000001'\n        self.assertEqual(self.call('api/pair', 'POST', {'code': wrong})[0], 400)"),('            page.locator(\'#pair-unlink\').click()\n            page.locator(\'#pair-unlink\').click()', '''            port = self.server.server_port
            device_id = self.pairings.device_id
            stop_app_server(self.server, self.thread)
            page.locator('#pair-retry').click()
            expect(status).to_have_text('离线', timeout=9000)
            self.server, self.thread = start_app_server('127.0.0.1', port, APP_DIR, self.pairings.path)
            self.pairings = self.server.pairings
            expect(status).to_have_text('已连接', timeout=12000)
            expect(page.locator('#pair-title')).to_have_text(device_id)
            page.locator('#pair-unlink').click()
            page.locator('#pair-unlink').click()'''),("            self.assertEqual(errors, [])", """            page.locator('#pair-code').fill(self.pairings.issue())
            page.locator('#pair-form button').click()
            expect(status).to_have_text('已连接')
            self.pairings.revoke_all()
            page.reload()
            expect(status).to_have_text('未绑定')
            self.assertEqual(errors, [])""")])
modify(root/'ui/mobile_dialog.py', [('from modules._resource import resource_path\n','')])
modify(root/'tools/mobile_app_server.py',[("    server = AppServer((host, port), AppHandler)\n    server.app_dir = root\n    server.pairings = PairingStore(pairing_db)","    pairings = PairingStore(pairing_db)\n    server = AppServer((host, port), AppHandler)\n    server.app_dir = root\n    server.pairings = pairings"), ("            referer = self.headers.get('Referer', '')\n            if not referer.startswith('http://' + self.server.authority + '/'):","            origin = self.headers.get('Origin')\n            expected = 'http://' + self.server.authority\n            if (origin != expected if origin else not self.headers.get('Referer', '').startswith(expected + '/')):")])
modify(root/'README.md', [('## 📌 项目简介', r'''## 家属端连接（步骤 01）

设备端：`F:\git\-EMS-V8.0`；独立家属端：`F:\TMP\EMS-app`。仓库里的 `mobile/` 和 `tools/serve_mobile.py` 仅作旧版参考，不用于当前配对流程。

运行 `python main.py`，点击顶部「手机连接」，选择与手机同网段的网卡以及独立 App 目录，点击「启动连接服务」。手机在同一可信局域网打开显示的网址，输入六位配对码。服务使用 HTTP，仅限可信局域网。关闭连接窗口不停止服务，退出程序会停服。当前连接服务是 `tools/mobile_app_server.py`；绑定状态与设备自检、事件同步是不同功能。

## 📌 项目简介''')])
# Preserve the existing prototype walkthrough after the quick start.
readme=base/'README.md'
text=readme.read_text(encoding='utf-8')
if '## 两分钟走查' not in text:
    text += '''
## 两分钟走查（本地演示）

1. 首页显示当日记录、待关注事项和设备连接卡。点最近动态可进入事件页。仅连接卡读取配对状态，监护数据仍为示例。
2. 事件页可按活动、设备、关注筛选，展开风险详情并记录家属确认或备注。
3. 设备页可管理浏览器内的环境照片。终端档案示例和手机输入设备列表不能代表实际硬件状态。
4. 照护页可维护家属和今天的安排。现阶段勾选只记录本机完成状态，不向终端发送播放任务。

## 日常提醒（本地演示）

从照护页进入「编辑提醒」，在 `reminder.html` 点「＋ 新增提醒」，填写时间、内容、类型及重复星期。提交后按时间排序；点击 ×、遮罩或 Esc 可取消。列表可开关或删除单条提醒。样式和逻辑位于 `reminder.css`、`reminder.js`。

现有演示页面每 15 秒检查一次，到点弹窗、播放约 3 秒提示音；开启朗读时系统语音播报 3 遍。小窗可试听，关闭、已完成或稍后会停止声音；稍后延迟 10 分钟。数据只保存在本机浏览器的 `ems.reminders.v1`，关页后不再响铃。第 06 步要由设备端独立保存和播放，启用与服药确认分开。

## 离线行为

独立 App 使用本目录的 `styles.css` 和 `assets/`。本地打开可预览静态界面，无法绑定监护终端；连接服务可用时再通过设备显示的网址访问。
'''
    readme.write_text(text,encoding='utf-8')

def git(*args): return subprocess.check_output(['git','-C',str(root),*args])
assert not git('status','--porcelain','--','mobile')
print(git('diff','--','main.py','ui/dashboard.py').decode('utf-8'))
git('diff','--check')
print(git('status','--short').decode('utf-8'))
res=subprocess.run(['E:/python.13/python.exe','-m','unittest','discover','-s','tests','-p','test_mobile*.py','-v'],cwd=root,env=dict(os.environ,QT_QPA_PLATFORM='offscreen',EMS_APP_DIR=str(base)),timeout=52)
path=base/'EMS双端开发清单.docx'
raw=path.read_bytes(); doc=Document(io.BytesIO(raw))
assert len(doc.tables)==8 and doc.paragraphs[2].text.startswith('01')
def tail(x):return [(p.style.name,p.text) for t in x.tables[2:] for c in t._cells for p in c.paragraphs]+[p.text for p in x.paragraphs[3:]]
rest=tail(doc)
def change(p,v):
    assert len(p.runs)==1
    p.runs[0].text=v
change(doc.tables[0].cell(0,1).paragraphs[0],r'F:\TMP\EMS-app'+'\n独立维护的家属端。设备仓库里的 mobile/ 仅为历史页面，不再修改、同步或用于配对。')
change(doc.tables[0].cell(1,1).paragraphs[0],r'F:\git\-EMS-V8.0'+'\n当前设备端。已有视频监护、语音问答、告警、邮件和事件存储。配对服务尚未接入真实自检、事件与定时播报。')
change(doc.tables[1].cell(1,1).paragraphs[0],'主窗口右上角“手机连接”启动 tools/mobile_app_server.py，直接读取独立 App 目录。支持一次性配对码、保存与撤销授权。')
change(doc.tables[1].cell(3,1).paragraphs[0],('新版设备端已通过本机接口、桌面窗口和浏览器测试，覆盖绑定、断线重连、解绑及撤销。' if not res.returncode else '新版设备端已通过浏览器配对与解绑测试，桌面窗口和重连待复核。')+'待实体手机在同一 Wi-Fi 下核对设备编号及重连。')
change(doc.paragraphs[1],'更新：2026-12-16。接口以 /api 为前缀。01 已移植到当前设备端；下一步为 02 设备档案与自检。')
b=io.BytesIO();doc.save(b)
def verify(q):
    t='\n'.join(c.text for a in q.tables for c in a._cells)
    assert str(root) in t and str(base) in t and '-EMS-V8.0-master' not in t and 'mobile/' in t and tail(q)==rest
verify(Document(io.BytesIO(b.getvalue())))
assert path.read_bytes()==raw
path.write_bytes(b.getvalue());verify(Document(path));print('Word updated, paths verified; 02-07 unchanged.')
sys.exit(res.returncode)
