from pathlib import Path
from io import BytesIO
from copy import deepcopy
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

root = Path(__file__).resolve().parents[1]
path = root / 'EMS双端开发清单.docx'
original = path.read_bytes()
doc = Document(BytesIO(original))
heads = [p for p in doc.paragraphs if p.style.name == 'Heading 2']
assert len(doc.tables) == 8 and [h.text[:2] for h in heads] == [f'{i:02}' for i in range(1,8)]
assert '设备档案' in heads[1].text and '已完成' in heads[0].text

def replace(p, value):
    assert len(p.runs) == 1, p.text
    p.runs[0].text = value

def put(t, row, value):
    replace(t.cell(row, 1).paragraphs[0], value)

old = [[c.text for c in t._cells] for t in doc.tables]
replace(doc.paragraphs[1], '更新：2026-12-16　｜　01 手机绑定实测成功。下一步：02 跌倒报警联动。接口统一以 /api 为前缀。')
put(doc.tables[1], 3, '本机 6 项测试通过；用户已用实体手机成功连接并绑定设备。')
for n, heading in enumerate(heads[1:], 3):
    replace(heading, f'{n:02}'+heading.text[2:])

anchor = heads[1]._p
heading = deepcopy(anchor)
new_table = deepcopy(doc.tables[2]._tbl)
anchor.addprevious(heading)
anchor.addprevious(new_table)
replace(Paragraph(heading, doc._body), '02   跌倒报警联动：手机网页响铃  ·  下一步，待开发')
t = Table(new_table, doc._body)
put(t, 0, '家属先点击“开启报警声音”。已绑定的手机网页在前台收到新跌倒事件时，弹出提示并播放指定录音，支持停止响铃。播放受阻时提示手动播放。')
put(t, 1, '设备检测到疑似跌倒时立即记录并通知手机，不等语音确认结束。保留现场问答和告警流程。将以下音频加入独立 App 资源，并允许网页服务读取：\n'+r'F:\work\test\the-sound-of-a-beep-that39s-busy.mp3')
put(t, 2, '拟在配对服务接入 GET /events，复用设备事件库。前台按事件 ID 去重，同一次跌倒升级确认不重复响铃。')
put(t, 3, '模拟跌倒，确认手机前台弹窗并响起指定音频。停止后刷新不重响，新事件仍能响。手机静音操作不解除设备告警。')
put(doc.tables[4], 2, '复用第 02 步 GET /events，补齐筛选和 POST /events/{id}/ack，新增 POST /notes。')
put(doc.tables[7], 0, doc.tables[7].cell(0,1).text.replace('设备模式停用手机响铃和朗读。','仅日常提醒停用手机响铃及朗读，跌倒报警保留。'))
put(doc.tables[8], 0, '统一各页的无数据、断网、重试与保存失败提示。设备确认后才显示保存成功，重连后重读数据。打包时接入系统推送和通知声音，单独验证锁屏与后台报警。')
put(doc.tables[8], 3, '真机逐项跑完前七步；再测锁屏与后台通知、断网、断电重启、两台手机同时修改。保留安装步骤和失败记录。')
# Keep the existing four-row checklist style and the second page break.
for table in doc.tables[:5]:
    for side in ('top','bottom'):
        margin = table._tbl.tblPr.find(qn('w:tblCellMar')).find(qn('w:'+side))
        margin.set(qn('w:w'), '34')
    for c in table._cells:
        for p in c.paragraphs:
            p.paragraph_format.line_spacing = Pt(14.4)
            for r in p.runs:
                r.font.size = Pt(10)
for h in [p for p in doc.paragraphs if p.style.name == 'Heading 2'][:4]:
    h.paragraph_format.space_before = Pt(6)
    h.paragraph_format.space_after = Pt(2)

def check(d):
    hs = [p.text for p in d.paragraphs if p.style.name == 'Heading 2']
    assert len(d.tables) == 9 and [h[:2] for h in hs] == [f'{i:02}' for i in range(1,9)]
    assert '实测成功' in d.paragraphs[1].text and '待开发' in hs[1]
    assert r'F:\work\test\the-sound-of-a-beep-that39s-busy.mp3' in d.tables[2].cell(1,1).text
    assert '锁屏' in d.tables[8].cell(0,1).text and '前七步' in d.tables[8].cell(3,1).text
    for i, before in enumerate(old):
        current = d.tables[i if i<2 else i+1]
        assert len(current._cells) == len(before)
        for j, cell in enumerate(current._cells):
            if (i,j) not in {(1,7),(3,5),(6,1),(7,1),(7,7)}:
                assert before[j] == cell.text,(i,j)
    return [h[:2] for h in hs]

buf = BytesIO(); doc.save(buf); check(Document(BytesIO(buf.getvalue())))
assert path.read_bytes() == original
stage = root / '.doc-work' / 'checked_fall_plan.docx'
stage.write_bytes(buf.getvalue());stage.replace(path)
print('Verified:',check(Document(path)),path.stat().st_size)
