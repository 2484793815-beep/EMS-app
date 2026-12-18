from pathlib import Path
from docx import Document
from io import BytesIO
p=Path('EMS双端开发清单.docx')
original=p.read_bytes()
d=Document(BytesIO(original))
def remaining(doc):
    return [(a.style.name,a.text) for a in doc.paragraphs[3:]]+[(a.style.name,a.text) for t in doc.tables[2:] for row in t.rows for c in row.cells for a in c.paragraphs]
keep=remaining(d)
def change(a,text):
    assert len(a.runs)==1
    a.runs[0].text=text
assert d.paragraphs[2].text.startswith('01')
change(d.paragraphs[2],'01   手机连接与设备绑定  ·  已完成')
for i,txt in enumerate(['已有首页、事件、设备、照护、提醒五个页面。设备连接状态已接入；事件仍含示例，联系人和提醒仍保存在浏览器。','已有视频监护、跌倒检测、语音问答、串口报警、邮件通知和局域网配对服务。设备自检、事件同步和定时任务尚未接入 App。']):
    a=d.tables[0].cell(i,1).paragraphs[0]
    change(a,a.text.split('\n')[0]+'\n'+txt)
change(d.paragraphs[1],'接口统一以 /api 为前缀。第 01 步已完成开发；下一步是 02 设备档案与真实自检。')
for i,txt in enumerate(['设备页支持六位码绑定、断线自动重连和解绑；首页与设备页显示连接状态及设备编号。网络请求统一由 device-api.js 处理。','main.py 新增“手机连接”入口，可启动局域网服务、生成一次性配对码、保存和撤销授权。只提供指定网页资源及接口。','已实现 GET /health、POST /pair、DELETE /pair/{id}。','本机 3 项测试通过，覆盖配对、重连、解绑和撤销授权。待真机验证：手机与设备连接同一 Wi-Fi，核对设备编号并测试断线重连。']):
    change(d.tables[1].cell(i,1).paragraphs[0],txt)
change(d.tables[1].cell(3,0).paragraphs[0],'验证进度')
b=BytesIO();d.save(b);data=b.getvalue()
def verify(q):
    assert remaining(q)==keep and len(q.tables)==8
    assert '已完成' in q.paragraphs[2].text and '待真机验证' in q.tables[1].cell(3,1).text
    assert 'DELETE /pair/{id}' in q.tables[1].cell(2,1).text
verify(Document(BytesIO(data)))
assert p.read_bytes()==original
p.write_bytes(data)
verify(Document(p));print('Step 01 updated, steps 02-07 preserved.')
