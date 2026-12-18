set -eu
PYTHONUTF8=1 /c/Users/24847/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe - <<'PY'
from pathlib import Path
from io import BytesIO
from docx import Document
p = Path('EMS双端开发清单.docx')
original = p.read_bytes()
d = Document(BytesIO(original))
assert len(d.tables)==9
head = next(a for a in d.paragraphs if a.text.startswith('04 '))
intro = next(a for a in d.paragraphs if '下一步：04' in a.text)
table = d.tables[4]
assert [c.text for c in table.columns[0].cells] == ['App 端','设备端','接口','验收']
def paragraphs(doc):
    return list(doc.paragraphs)+[a for t in doc.tables for row in t.rows for c in row.cells for a in c.paragraphs]
def snapshot(doc):
    return [(a.text,a.style.name,tuple(r.style.name for r in a.runs)) for a in paragraphs(doc)]
old = snapshot(d)
def settext(a,t):
    assert len(a.runs)==1
    a.runs[0].text=t
settext(intro,'更新：2026-12-17　｜　01–03 已实现；下一步：04 App 替代邮件报警与家属处理。接口以 /api 为前缀。')
settext(head,'04   App 替代邮件报警与家属处理记录  ·  待开发')
for row, text in zip(table.rows,[
'复用第 02 步响铃，事件页按时间和分类展示真实记录。“我知道了”只停本机声音；家属可分别标记“已联系长者”“已确认平安”并填写备注。',
'同一事件 ID 串联疑似跌倒、语音核实、险情升级和复位。保存处理人、时间与结果，保留现场问答和声光报警。App 为主渠道，自动邮件改为默认关闭、按需备用；正式切换前须验证第 08 步的后台送达。',
'扩展 GET /events 查询历史与处理状态；POST /events/{id}/ack 记录处理进度；POST /notes 添加关联备注。',
'错过报警后重开可查，多名家属同步处理结果。重复提交不重复记账，险情升级不重复响铃。手机停响或确认均不解除现场告警。'.replace('重复提交不重复记账','重复提交只记一次')]):
    settext(row.cells[1].paragraphs[0],text)
expected=snapshot(d)
assert len([i for i,(a,b) in enumerate(zip(old,expected)) if a!=b])==6
buf=BytesIO();d.save(buf);blob=buf.getvalue()
assert snapshot(Document(BytesIO(blob)))==expected
assert p.read_bytes()==original
stage=p.parent/'.doc-work'/'step04-verified.docx';stage.write_bytes(blob);stage.replace(p)
assert snapshot(Document(p))==expected
print('Verified 04, header reference and unchanged sections.')
PY
