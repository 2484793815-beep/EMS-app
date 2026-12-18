from io import BytesIO
from pathlib import Path
from docx import Document

root = Path(__file__).resolve().parents[1]
path = root / 'EMS双端开发清单.docx'
original = path.read_bytes()
d = Document(BytesIO(original))
heads = [p for p in d.paragraphs if p.style.name == 'Heading 2']
assert len(d.tables) == 9 and len(heads) == 8
assert heads[1].text.startswith('02') and '跌倒报警' in heads[1].text
unchanged = tuple(t._tbl.xml for t in d.tables[3:])

def replace(p, text):
    assert len(p.runs) == 1, p.text
    p.runs[0].text = text

replace(d.paragraphs[1], '更新：2026-12-16　｜　01 手机绑定实测成功；02 已实现，本机联调通过。下一步：03 设备档案与自检。接口以 /api 为前缀。')
replace(heads[1], '02   跌倒报警联动：手机网页响铃  ·  已实现')
table = d.tables[2]
rows = (
    '已绑定的手机网页在前台收到新跌倒事件时弹窗。点击“开启报警声音”可试听并允许响铃；若浏览器阻止自动播放，弹窗内可手动播放。',
    '设备检测到疑似跌倒即写入事件，无需等待现场语音确认。网页播放指定音频，已复制到 App 的 assets/fall-alert.mp3；现场问答、串口告警及邮件保持原流程。',
    '已接通 GET /events：仅已绑定浏览器可读取疑似跌倒事件。前台约每 2 秒查询，按事件 ID 去重；旧记录及确认升级不触发响铃。',
    '本机 9 项回归测试通过，含模拟跌倒、指定音频、停止、刷新不重响和手动播放。停止声音不解除设备告警。实体手机复测待完成；后台和锁屏见第 08 步。',
)
for i, text in enumerate(rows):
    replace(table.cell(i, 1).paragraphs[0], text)

def verify(doc):
    assert len(doc.tables) == 9
    assert tuple(t._tbl.xml for t in doc.tables[3:]) == unchanged
    assert '9 项回归测试通过' in doc.tables[2].cell(3, 1).text
    assert '03 设备档案' in doc.paragraphs[1].text
    assert '01' in [p.text[:2] for p in doc.paragraphs if p.style.name == 'Heading 2']

buf = BytesIO()
d.save(buf)
verify(Document(BytesIO(buf.getvalue())))
assert path.read_bytes() == original
stage = root / '.doc-work' / 'verified_fall_step.docx'
stage.write_bytes(buf.getvalue())
stage.replace(path)
verify(Document(path))

readme = root / 'README.md'
old = readme.read_bytes()
eol = '\r\n' if b'\r\n' in old else '\n'
text = old.decode('utf-8').replace('\r\n', '\n')
marker = '## 本地预览'
if '## 第二步：网页前台跌倒报警' not in text:
    addition = '''## 第二步：网页前台跌倒报警

重启新版设备程序或重新启动「手机连接」服务。手机连同一 Wi-Fi，打开或刷新已绑定页面，点「开启报警声音」试听，随后保持页面在前台。设备检测到疑似跌倒后，页面弹窗并尝试循环播放 `assets/fall-alert.mp3`。若手机拦截自动播放，可点弹窗里的「播放报警声音」。点击「停止本机响铃」只停止当前手机的声音，设备告警保持原流程；每次重新加载页面后需再次开启声音。

`GET /api/events` 目前仅向已绑定浏览器提供疑似跌倒记录，前台约每 2 秒查询。打开页面时的既有事件不会补响；后续确认升级也不重响。该版本为前台网页原型，锁屏、后台与关页不保证报警。真机验证可用设备的测试视频，避免让人故意摔倒；测试前确认设备现场报警与邮件通知的影响。

'''
    text = text.replace('已接通网页访问与设备绑定；监护数据、事件和提醒仍未接入。本步骤已在本机完成代码联调，实体手机连接待验证。','已接通网页访问与设备绑定，并已通过实体手机连接验证。', 1)
    text = text.replace('除手机连接与配对外，其他状态和记录目前仍有演示内容','除手机连接、配对和跌倒前台报警外，其他状态和记录仍有演示内容', 1)
    assert text.count(marker) == 1 and readme.read_bytes() == old
    readme.write_bytes(text.replace(marker, addition + marker, 1).replace('\n', eol).encode('utf-8'))
print('Word verified; steps 03–08 preserved. README updated.')
