from pathlib import Path
from io import BytesIO
from docx import Document
p=Path('EMS双端开发清单.docx');raw=p.read_bytes();d=Document(BytesIO(raw))
heads=[x for x in d.paragraphs if x.style.name=='Heading 2'];assert len(d.tables)==9 and heads[3].text.startswith('04')
def setp(par,text):
 assert len(par.runs)==1;par.runs[0].text=text
setp(d.paragraphs[1],'01–04 基础功能已实现。04 已通过单设备联调；多手机同步验证本轮未做。下一步：05 首页汇总真实监护数据。')
setp(heads[3],'04   App 报警处理与事件同步  ·  基础版已实现')
setp(d.tables[4].cell(0,1).paragraphs[0],'事件页按时间和分类读取设备真实日志。家属可标记“已收到”“已联系”“已确认平安”并添加备注；处理人、时间和记录保存在设备端。手机停铃只停本机声音。')
setp(d.tables[4].cell(1,1).paragraphs[0],'保持设备现有跌倒检测、语音确认、现场告警和邮件流程；复用同一事件 ID 保存阶段变化。App 为主要查看和处理入口；邮件回退保持现有默认设置，后台送达验证前不关闭。')
setp(d.tables[4].cell(2,1).paragraphs[0],'已实现 GET /events（分类、分页）、POST /events/{id}/ack、POST /notes；GET /contacts 只读设备现有收件人。')
setp(d.tables[4].cell(3,1).paragraphs[0],'3 项单设备 API 测试通过：事件筛选、已收到/已联系/平安状态流转、备注幂等及处理结果保留。双手机同步测试因浏览器页面联调问题未完成，列为后续验证。')
b=BytesIO();d.save(b);q=Document(BytesIO(b.getvalue()));assert len(q.tables)==9 and '未完成' in q.tables[4].cell(3,1).text and '邮件回退保持现有默认设置' in q.tables[4].cell(1,1).text
assert p.read_bytes()==raw;tmp=Path('.doc-work/step04-complete.docx');tmp.write_bytes(b.getvalue());tmp.replace(p);print('step 04 marked basic implementation complete')
