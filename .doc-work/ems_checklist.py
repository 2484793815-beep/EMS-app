from pathlib import Path
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT

out=Path(__file__).resolve().parent.parent/'EMS双端开发清单.docx'
d=Document();s=d.sections[0];s.page_width=Mm(210);s.page_height=Mm(297);s.left_margin=s.right_margin=Mm(18);s.top_margin=Mm(17);s.bottom_margin=Mm(17);s.footer_distance=Mm(8)
ink='1B3546';teal='006C62';muted='4C6372'
def style(n,pt,col,line,pre=0,post=0,b=False):
    a=d.styles[n] if n in d.styles else d.styles.add_style(n,WD_STYLE_TYPE.PARAGRAPH)
    a.font.name='Calibri';a.font.size=Pt(pt);a.font.bold=b;a.font.color.rgb=RGBColor.from_string(col);a._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Microsoft YaHei')
    f=a.paragraph_format;f.line_spacing=Pt(line);f.space_before=Pt(pre);f.space_after=Pt(post)
style('Normal',10.5,ink,16.5,0,4);style('Heading 1',19,ink,27,0,6,True);style('Heading 2',12.5,teal,20,8,3,True);style('LabelEMS',10,teal,16,0,0,True);style('CellEMS',10.4,ink,16);style('NoteEMS',9.6,muted,15,3,1);style('FooterEMS',9,muted,13)
f=s.footer.paragraphs[0];f.style='FooterEMS';f.paragraph_format.tab_stops.add_tab_stop(Mm(174),WD_TAB_ALIGNMENT.RIGHT);f.add_run('EMS  /  双端开发清单     ·     2026-12-15\t');el=OxmlElement('w:fldSimple');el.set(qn('w:instr'),'PAGE');f._p.append(el);f.add_run('  /  2')
def tab(rows,w=23):
    t=d.add_table(rows=0,cols=2);t.autofit=False
    for c,width in zip(t.columns,[w,174-w]):c.width=Mm(width)
    m=OxmlElement('w:tblCellMar');t._tbl.tblPr.append(m)
    for where,amt in [('top',55),('bottom',55),('left',100),('right',90)]:
        x=OxmlElement('w:'+where);x.set(qn('w:w'),str(amt));x.set(qn('w:type'),'dxa');m.append(x)
    for i,pair in enumerate(rows):
        r=t.add_row();r._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for j,c in enumerate(r.cells):
            c.width=Mm([w,174-w][j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            a=OxmlElement('w:shd');a.set(qn('w:fill'),(['E0F1ED','EAF5F2'][i%2] if not j else ['F0F5F7','FAFBFC'][i%2]));c._tc.get_or_add_tcPr().append(a)
            p=c.paragraphs[0];p.style='CellEMS' if j else 'LabelEMS';p.add_run(pair[j])
def step(i,title,app,dev,api,done):
    d.add_paragraph(f'{i:02d}   {title}',style='Heading 2');tab([('App 端',app),('设备端',dev),('接口',api),('验收',done)])

d.add_paragraph('EMS 双端开发清单',style='Heading 1')
tab([('App 现状',r'F:\TMP\EMS-app'+'\n已有首页、事件、设备、照护、提醒五个网页。事件混有示例数据，联系人和提醒存在浏览器，部分接口只有请求代码。'),('设备现状',r'F:\work\-EMS-V8.0-master\-EMS-V8.0-master'+'\n已有视频监护、跌倒检测、语音问答、串口报警和邮件通知。缺少供 App 调用的服务、可查询的事件库及定时任务。')])
d.add_paragraph('以下按开发顺序排列。接口统一以 /api 为前缀；“补齐”表示 App 已有请求，“新增”表示两端都要做。',style='NoteEMS')
step(1,'让手机连接并绑定设备','设备页增加配对、解绑和重连。将 store.js、network.js 的请求统一到一个模块，区分未绑定、离线和已连接。','在 main.py 管理局域网服务，提供设备编号、配对确认和授权撤销。只开放 App 页面与接口，不公开设备项目目录。','补齐 GET /health；新增 POST /pair、DELETE /pair/{id}。','真手机连接后能读到正确设备编号；断网显示离线，解绑后不能再修改配置。')
step(2,'把设备档案和自检换成实测结果','修改 devices.html、selfcheck.js，显示真实安装位置、视频源、监护状态和最近自检时间。手机环境照片继续本地保存。','从监护程序读取摄像头、模型、麦克风、扬声器、磁盘状态。无法检测的项目返回“未知”，不拿手机外设代替。','补齐 GET /selfcheck；新增 GET /device/status。','关闭监护程序或断开摄像头后，App 能区分服务离线、监护停止和外设异常。')
step(3,'同步事件、告警和家属确认','修改 events.html、app.js、store.js。真实模式移除示例事件；按事件 ID 去重，保留分类筛选、备注和确认入口。','在 main.py 的告警、语音确认、通知和复位流程写入事件库。保存事件 ID、时间、地点、处理人及结果。家属确认不自动解除现场告警。','补齐 GET /events、POST /events/{id}/ack；新增 POST /notes。','用测试事件联调：手机收到一条告警，确认后刷新仍保留结果，重复提交不产生新记录。')

a=d.add_paragraph('首页、家属协同、照护与发布',style='Heading 1');a.paragraph_format.page_break_before=True
step(4,'首页汇总真实监护数据','修改 index.html 和 app.js 的 renderHome()。显示在线状态、最后更新时间、今日事件数和待确认告警；点击跳到对应事件。','按设备时区统计今日事件、未确认告警和最近动态。返回监护程序是否运行、数据采集时间，避免只统计手机已加载的记录。','新增 GET /summary；复用 GET /device/status 和 GET /events。','首页数量与事件页一致；失联或数据过期时显示“状态未知”，不显示“一切平稳”。')
step(5,'打通家属资料与告警通知','照护页支持编辑家属、分工和联系方式。将“接收告警”单独设置，增加邮箱校验、测试通知和发送结果。','持久化家属资料及收件人权限。让 main.py 和 email_notifier.py 读取同一份收件人配置，记录每次邮件发送结果。','新增 GET/POST /contacts、PATCH/DELETE /contacts/{id}、POST /notifications/test。','更改收件人后重启设备，测试邮件只发给已启用的地址。手机关页不影响设备发信。')
step(6,'统一照护计划与日常提醒','修改 care.html、app.js、store.js 和 reminder.js。勾选改为“启用”，不写“已完成”。两页共用计划，显示同步结果；设备模式停用手机响铃和朗读。','先确认扬声器接法。将三段录音部署到设备，保存开关、时间及重复日；设备独立调度，按时播报并记录结果。紧急问答优先。','新增 GET /reminders、PATCH /reminders/{id}、GET /reminders/{id}/runs。','手机保存后关页，设备在 08:00、12:00、18:30 分别播放已启用的录音；取消后不播，重启不重复播。')
step(7,'联调、打包和恢复测试','统一各页的无数据、断网、重试、保存失败提示。设备未确认时不显示保存成功；重连后重新读取设备数据。','打包网页与音频，配置服务自启动、数据备份及升级回退。写配置时检查版本，避免两名家属互相覆盖。','复用以上接口；/health 返回服务版本，写入冲突返回 409，App 重读后再提交。','真机逐项跑完前六步；再测断网、断电重启、两台手机同时修改。保留安装步骤和失败记录。')
d.save(out)
q=Document(out);assert len(q.tables)==8 and all(len(t.rows)==4 for t in q.tables[1:]);assert len([p for p in q.paragraphs if p.style.name=='Heading 2'])==7
text=' '.join(c.text for t in q.tables for c in t._cells);assert all(x in text for x in ['F:\\TMP\\EMS-app','F:\\work\\-EMS-V8.0-master\\-EMS-V8.0-master','GET /health','/events/{id}/ack','/summary','/notifications/test','设备独立调度','409']);print('Validated:',len(text),'characters, 7 steps,',out.stat().st_size,'bytes')
