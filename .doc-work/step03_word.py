from pathlib import Path
from io import BytesIO
from docx import Document
root=Path('F:/TMP/EMS-app')
p=root/'EMS双端开发清单.docx'
raw=p.read_bytes();doc=Document(BytesIO(raw));heads=[x for x in doc.paragraphs if x.style.name=='Heading 2']
assert len(heads)==8 and heads[2].text.startswith('03') and '档案' in heads[2].text and '04' in heads[3].text

def contents(d):return [[c.text for c in t._cells] for t in d.tables]
old=contents(doc)
def settext(par,text):
    assert len(par.runs)==1
    par.runs[0].text=text
settext(doc.tables[0].cell(1,1).paragraphs[0],r'F:\git\-EMS-V8.0'+'\n已接入绑定、手机前台跌倒报警、终端档案和自检。下一步复用设备事件库，接入完整时间线及家属确认。')
settext(doc.paragraphs[1],'更新：2026-12-17　｜　01–03 已实现；下一步：04 事件、告警与家属确认。接口以 /api 为前缀。')
settext(heads[2],'03   终端档案与设备自检  ·  已实现')
for i,line in enumerate([
'设备页显示安装位置、视频源、监护和告警状态；点“立即自检”看六项结果。照护页同步最近报告，环境照片仅存手机。',
'在“手机连接”填写位置。终端检查服务、摄像头、模型、麦克风、扬声器和磁盘；音频只核对设备识别，无法检测时标为未知。',
'已接通 GET /device/status 和 GET /selfcheck，仅限已绑定手机。',
'本机已验证监护停止、画面中断、模型异常、离线重连及报告恢复。待真机复核：拔插摄像头，检查状态变化。']):settext(doc.tables[3].cell(i,1).paragraphs[0],line)
for par in doc.sections[0].footer.paragraphs:
    for r in par.runs:
        if '2026.12.1' in r.text or '2026-12-1' in r.text:
            import re
            r.text=re.sub(r'2026[.-]12[.-]1[56]', '2026-12-17',r.text)

def verify(d):
    content=contents(d);assert len(content)==9 and content[1:3]==old[1:3] and content[4:]==old[4:]
    assert '已实现' in [p for p in d.paragraphs if p.style.name=='Heading 2'][2].text
    assert 'GET /device/status' in content[3][5] and '04' in d.paragraphs[1].text
buf=BytesIO();doc.save(buf);verify(Document(BytesIO(buf.getvalue())))
assert p.read_bytes()==raw
stage=root/'.doc-work'/'step03_checked.docx';stage.write_bytes(buf.getvalue());stage.replace(p);verify(Document(p));print('Verified Word: step 03 updated. Steps 01, 02, 04-08 preserved.')
