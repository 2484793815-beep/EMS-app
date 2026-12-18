from pathlib import Path
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION_START
from docx.enum.text import WD_LINE_SPACING
from docx.oxml.ns import qn

base=Path(__file__).resolve().parent.parent
out=base/'EMS移动端与设备端联动开发及AI交接指南.docx'
shot=Path('C:/Users/24847/.dsh/attachments/v1/objects/ff/ff81dc6c3ab839bf9483ac72c362021e78761f14a05e69603737963391d3cec8')
d=Document(); sec=d.sections[0]; sec.page_width=Mm(210); sec.page_height=Mm(297)
sec.left_margin=Mm(19);sec.right_margin=Mm(19);sec.top_margin=Mm(20);sec.bottom_margin=Mm(20);sec.header_distance=Mm(9);sec.footer_distance=Mm(9)
navy='153549'; teal='086D65'; grey='506776'; ink='213C4C'; pale='E6F5EF'; amber='94500D'; white='FFFFFF'
def rgb(c):return RGBColor.from_string(c)
def font(obj,size,col,bold=False,face='Calibri'):
    obj.font.name=face;obj.font.size=Pt(size);obj.font.color.rgb=rgb(col);obj.font.bold=bold
    f=obj._element.get_or_add_rPr().rFonts;f.set(qn('w:eastAsia'),'Microsoft YaHei');f.set(qn('w:hint'),'eastAsia')
def sty(name,size,color,lh,before=0,after=0,bold=False,face='Calibri'):
    s=d.styles[name] if name in d.styles else d.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    font(s,size,color,bold,face);p=s.paragraph_format;p.line_spacing=Pt(lh);p.space_before=Pt(before);p.space_after=Pt(after);p.widow_control=True
    return s
sty('Normal',10.5,ink,17,0,5);sty('Heading 1',21,navy,31,1,7,True);sty('Heading 2',13,teal,21,8,3,True)
sty('IndexTag',10,teal,16,0,1,True);sty('Deck',11.3,grey,18,0,8);sty('Data',9.7,ink,15);sty('SmallEMS',9.2,grey,14,3,3);sty('Headfoot',9,grey,14);sty('BoxText',10.5,navy,17);sty('CodeEMS',9.4,navy,13,0,0,False,'Consolas')
def run(p,t,size=10.5,col=ink,bold=False,face='Calibri'):
    r=p.add_run(t);font(r,size,col,bold,face);return r
def body(t,lead=None):
    p=d.add_paragraph(style='Normal')
    if lead:run(p,lead,10.5,navy,True)
    p.add_run(t);return p
def small(t):return d.add_paragraph(t,style='SmallEMS')
def sub(t):return d.add_paragraph(t,style='Heading 2')
def tag(t):return d.add_paragraph(t,style='IndexTag')
def page(n,kind,title,intro):
    a=tag('%02d    /    '%n+kind);a.paragraph_format.page_break_before=n>1
    d.add_paragraph(title,style='Heading 1');d.add_paragraph(intro,style='Deck')
def shading(c,fill):
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),fill);c._tc.get_or_add_tcPr().append(sh)
def grid(widths,pady=68,padx=105):
    t=d.add_table(rows=0,cols=len(widths));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    assert sum(widths)==172
    for c,w in zip(t.columns,widths):c.width=Mm(w)
    mar=OxmlElement('w:tblCellMar')
    for side,k in [('top',pady),('bottom',pady),('left',padx),('right',padx)]:
        v=OxmlElement('w:'+side);v.set(qn('w:w'),str(k));v.set(qn('w:type'),'dxa');mar.append(v)
    t._tbl.tblPr.append(mar);return t
def row(t,widths):
    r=t.add_row();r._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
    for c,w in zip(r.cells,widths):c.width=Mm(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    return r
def table(widths,headers,rows,sz=9.7,pad=68):
    t=grid(widths,pad)
    for i,items in enumerate([headers]+rows):
        assert len(items)==len(widths)
        r=row(t,widths)
        if not i:r._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        for j,(c,txt) in enumerate(zip(r.cells,items)):
            shading(c,navy if i==0 else ('EFF5F6' if i%2 else 'FAFCFC'))
            p=c.paragraphs[0];p.style='Data';run(p,txt,sz if i else 9.6,white if i==0 else (teal if j==0 else ink),i==0 or j==0)
    return t
def box(label,txt,warn=False):
    t=grid([172],110,155);c=row(t,[172]).cells[0];shading(c,'FFF3E2' if warn else pale);p=c.paragraphs[0];p.style='BoxText';run(p,label+'  ',10.5,amber if warn else teal,True);p.add_run(txt)
def code(txt):
    t=grid([172],92,140);c=row(t,[172]).cells[0];shading(c,'EFF4F8');p=c.paragraphs[0];p.style='CodeEMS';p.add_run(txt)
def band(p,left,right,foot=False):
    p.style='Headfoot';p.paragraph_format.tab_stops.add_tab_stop(Mm(172),WD_TAB_ALIGNMENT.RIGHT)
    run(p,left,9,teal,True);run(p,'\t'+right,9,grey)
    if foot:
        for name in ('PAGE','NUMPAGES'):
            f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),name);p._p.append(f)
            if name=='PAGE':p.add_run('  /  ')
band(sec.header.paragraphs[0],'EMS    /    居家守护','移动家属端 × 监护终端      ·      开发交接手册')
band(sec.footer.paragraphs[0],'工程基线    2026.12.15     ·     V1.0','项目组与后续 AI 共用      /      ',True)
props=d.core_properties;props.title='EMS 移动端与设备端联动开发及 AI 交接指南';props.author='EMS 项目组 · 开发交接';props.subject='现状、职责、六步开发计划与联调验收'
page(1,'项目定位与不可变更的需求','EMS 移动端与设备端联动开发指南','家属在手机上安排照护，长者身边的监护终端负责执行。项目的第一项实机验收，是关掉手机页面后，仍能在规定时间从设备扬声器听到正确的录音。')
box('已确认的需求','勾选表示启用定时播报，不立即播放，也不表示已服药。手机只提交设置和查看结果；设备保存计划、独立计时、播放对应录音。')
sub('先认准两个项目')
table([32,140],['项目','唯一工作目录与定位'],[
('移动家属端',r'F:\TMP\EMS-app'+'\nHTML、CSS、JavaScript 网页原型。家属查看状态、设置提醒、处理事件。'),
('设备端',r'F:\work\-EMS-V8.0-master\-EMS-V8.0-master'+'\nPython / PySide6 监护程序。承担视频检测、语音确认、告警和后续定时播报。')],10,85)
sub('截图中的勾选框，目标行为是什么？')
t=grid([63,109],50,50);r=row(t,[63,109]);p=r.cells[0].paragraphs[0];p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.0;p.add_run().add_picture(str(shot),width=Mm(59));p.alignment=WD_ALIGN_PARAGRAPH.CENTER
c=r.cells[1];p=c.paragraphs[0];p.style='Normal';run(p,'以 12:00 午间用药提醒为例',11,teal,True)
for a,b in [('11:50','家属勾选。设备保存成功后，手机显示“已启用 · 下次 12:00”，此时两端都不响。'),('12:00','即使手机已关页或断网，运行中的设备也要通过自己的扬声器播放午间录音。'),('播放后','手机下次连接时显示设备回报的结果。不能据此推断长者听到了或服了药。')]:
    p=c.add_paragraph(style='Normal');run(p,a+'  ',10,navy,True);p.add_run(b)
small('图为用户提供的现有界面。图中的“已完成”和“已超时”属于旧逻辑，不是新播报开关的验收标准。')
sub('如何使用这份文档')
body('第 2 页核对代码现状，第 3 页按六步推进，第 4–5 页明确提醒规则和接口，第 6 页安排其余模块，第 7 页做联调验收，第 8 页留给下一位开发者或 AI。')
small('核查范围：指定目录的源码及三段录音文件名。本文是开发计划，不代表已改代码、部署服务或完成真机测试。')

page(2,'源码现状  /  已核对','两端已有能力与缺口','手机已有页面和部分请求代码，设备已有监护程序。两者之间还缺可访问的服务、可靠保存计划的机制，以及独立运行的设备播报任务。')
sub('手机端：界面存在，不等于设备已收到设置')
table([43,65,64],['代码入口','当前实际行为','需要补齐或纠正'],[
('care.html\napp.js:105–129','renderCare() 把勾选绑定到 r.done，调用 setReminderDone()，并写入 reminder_done。','改成设备播报开关；不再因启用生成完成事件。保留独立的实际完成入口。'),
('store.js:106–182','示例提醒在浏览器生成随机 ID；todayReminders() 会过滤停用项，完成状态按日期保存。','单独读取全部可配置计划。关掉一项后仍能看见并重新启用；不能用本机随机 ID 跨端匹配。'),
('reminder.js:341–394\nreminder.html','fireIfDue() 在网页检查到点时间，跳过已完成项。showRing() 在手机响铃、朗读。','设备模式下停用本地定时、稍后重响与朗读；编辑页与照护页共用设备数据。'),
('store.js:55–104\napp.js:15–102','轮询远端事件，本地还有示例事件、联系人及通知逻辑。首页与事件页会使用合并后的数据。','区分设备数据和演示数据。断连时标注最后更新时间，不显示虚假的“一切平稳”。'),
('network.js:33–79\nselfcheck.js:29–81','健康接口缺失时会探测静态页；浏览器还会枚举手机可见的摄像头和麦克风。','网页可访问不等于监护程序运行；手机输入设备不能用来证明终端外设正常。')],9.5,65)
sub('设备端：可以复用监护流程，仍需新增提醒服务')
body('Controller 已连接 VideoWorker、串口模块和邮件通知；应在启动与退出时管理新增服务。当前目录未见面向该 App 的 HTTP 路由、提醒计划库和定时播报任务。','main.py:46–79、134–165、281–299  ｜  ')
body('speak() 使用 pyttsx3 读文字，录音识别用于紧急问答。现有语音流程不是三段 MP3 的播放器，日常提醒必须给紧急问答让路。','modules/voice_assistant.py:52–102、ai_engine.py:332–369  ｜  ')
body('send_alarm() 只向串口发送开关信号。alert_with_voice() 的名称容易误导，实际不播放录音。Logger 向界面发日志，也不能替代可查询的事件库。','modules/hardware_ctrl.py:47–60、logger.py:12–41  ｜  ')
box('版本边界','手机代码提及的 tools/serve_mobile.py 不在指定设备目录内。其他副本中的同名服务仅可参考，不能当作本项目已接通的后端。',True)

page(3,'开发路线  /  建议执行顺序','六步开发计划与完成标准','优先做出一个真机可验证的功能，再复用同一套连接和数据服务完善其他页面。每一步都要留下测试证据，不能只凭手机界面变化判定完成。')
table([32,47,48,45],['阶段与目标','移动端要做什么','设备端要做什么','达到什么才算完成'],[
('01  明确范围\n确定基线','标注首页、事件、设备、照护、提醒五页的数据来源；截图记录旧勾选行为。','确认目标系统、常驻方式、时区、扬声器接法和三份录音；保存现有监护回归样例。','交付两端目录、运行步骤、硬件清单、待决项答案和接口草案。'),
('02  连上设备\n只读先行','增加设备绑定、断线提示和重连；先让设备页显示真实设备编号与时间。','在受控局域网提供页面与 API；完成配对、权限校验、健康检查和基础自检。','真手机读到指定终端；断开服务后显示离线，未配对手机无法读写私有数据。'),
('03  独立播报\n先不接手机','用固定样例设计开关、下次时间、失败原因，不让浏览器代播。','实现计划存储、时钟调度、音频映射、播放结果及紧急语音优先。用测试计划验证。','手机不参与时，设备能按时播对录音；重启不丢配置、同次不重播。'),
('04  打通提醒\n首版里程碑','照护页和编辑页共用计划。勾选、取消、刷新均以设备返回为准，失败可重试。','实现计划读写、版本检查和结果查询；回传生效值、下次时间及执行结果。','用手机设置，收到设备确认后关页；设备到点播放，重开手机能看到结果。'),
('05  完善业务\n真实数据替换示例','首页、事件、设备页改用终端数据；处理告警确认；家属资料和通知对象分开。','保存事件与确认记录；输出监护状态、外设自检和通知结果；按权限提供数据。','同一事件在各页一致；重复确认不重复处理，模拟信息与真实信息不混用。'),
('06  发布维护\n可恢复运行','完善无网络、弱网、跨日和多手机冲突提示；保留上次同步时间与重新绑定入口。','打包音频、配置迁移、自动启动、日志、备份恢复、权限撤销和版本兼容。','通过第 7 页测试，提交部署、升级、回退说明及对应版本的真机记录。')],9.35,92)
sub('里程碑怎么排')
body('第 1 步确定接口后，第 2 步的连接工作与第 3 步的设备试听可以并行。两者都通过后再做第 4 步。若当前只排一个版本，先交付三条固定计划，不承诺任意内容都能播报。')
box('首版不做','暂不扩展公网远控、云端账户、多设备切换或任意音频上传。它们不是验证“手机设置、设备准点播报”的前置条件。')

page(4,'首版核心功能  /  交互及设备规则','定时问候：从勾选到设备发声','录音文件位于 F:\\work\\test。下面按现有文件名和用户描述建立映射；落地前应在目标设备逐段试听，核对实际内容、音量及输出位置。')
table([24,37,36,75],['时间','照护事项','建议音频标识','现有原始文件名'],[
('08:00','晨间服药','morning','提醒您早上八点晨间服.mp3'),('12:00','午间用药提醒','noon','提醒您中午十二点午间.mp3'),('18:30','晚间问候','evening','晚上六点半晚间问候今.mp3')],10,88)
small('建议将三段录音随设备端部署到 assets/audio/，通过固定标识查表。设备目录的 BGM.mp3 不是提醒素材。手机不得传入任意磁盘路径。')
sub('手机端：一个开关只表达一件事')
body('将卡片改为“设备定时播报”，进度改成“已启用 2 / 3”。三项始终可见。每行显示计划时间、标题、开关和设备返回的下次播报时间。','01  照护页  ')
body('勾选后先显示“保存中”，设备保存成功才显示“已启用”。网络超时显示“状态待核实”，重新读取设备，不把手机缓存当成功。取消也要收到确认。','02  写入与取消  ')
body('提醒页与照护页共用同一计划。设备模式下关闭这三项的手机定时器、语音合成及稍后重响；无设备时明确标注演示，不能静默回退到手机播放。','03  编辑与演示  ')
body('启用不写“已完成”；播放成功仅代表设备播放器完成。若保留服药确认，须由人另行操作，注明确认人和时间，并与启用开关分开。','04  确认与记录  ')
sub('设备端：调度和播放必须独立于手机')
body('设备按自身时区计算下次时间。建议首版按天重复、默认关闭，过点启用排到下一个有效时刻，不追播。录音含具体时间，改时前要确认语音内容是否仍适用。','计划规则（待确认）  ')
body('计划保存到可写目录；调度器按“计划 ID＋计划触发时刻”持久化去重。重启时恢复未来计划；对中断且结果未知的任务标为待核实，不自动重复用药提醒。','持久化与重启  ')
body('播放前复核启用状态。紧急问答开始时停止普通播报，问答期间不抢占扬声器或麦克风。缺音频、输出异常、被打断都要记录原因，不写成已播。','优先级与异常  ')
box('硬件待确认','若扬声器由监护主机驱动，使用本机播放器；若由独立语音板驱动，先取得型号、指令和回执定义。两种方案都不能换成手机发声。',True)

page(5,'接口与数据  /  供两端共同评审','先约定数据，再分别开发','以下是建议协议，不是已经上线的接口。首版建议一台设备服务一个家庭，手机通过同一局域网访问受保护的页面和同源 API。设备保存的计划是生效依据。')
sub('手机已有调用，指定设备端仍需实现')
table([59,49,64],['方法及路径','当前使用方','设备应提供的关键信息'],[
('GET /api/health','network.js','status、serverTime、服务版本；另报监护与调度是否运行，不能只测网页。'),
('GET /api/selfcheck','selfcheck.js','device、server、checks；兼容 server、disk 两项，并区分真实外设和未检测。'),
('GET /api/events?limit=200','store.js → 首页、事件页','status、events；事件含稳定 id、time、category、title、detail、location、ack。'),
('POST /api/events/{id}/ack','store.js → 家属确认','保存操作者、备注、时间，返回确认结果；重复提交不额外生成一次确认。')],9.4,61)
sub('设备提醒接口：建议新增')
table([62,110],['方法及路径','约定行为'],[
('GET /api/reminders','返回所有计划，含停用项；提供稳定 id、title、audioKey、time、weekdays、enabled、revision、nextRunAt 和最近结果。'),
('PATCH /api/reminders/{id}','按预期版本更新单条计划。校验权限、时间和固定音频映射，保存成功才回包；取消传 enabled: false，下次时间置空。'),
('GET /api/reminders/{id}/runs','查询计划时刻、实际起止时间、结果与原因。状态可用 played、failed、skipped、interrupted、unknown。')],9.5,65)
sub('示例：启用午间计划，不下发立即播放命令')
code('PATCH /api/reminders/lunch-01\n{"enabled": true, "revision": 4}\n\n200 OK  {"id":"lunch-01", "enabled":true, "revision":5,\n         "time":"12:00", "audioKey":"noon",\n         "nextRunAt":"2026-12-16T12:00:00+08:00"}')
small('示例时间假设设备在东八区且今日午间已过。time 用 HH:mm；weekdays 延用 0=周日到 6=周六；绝对时间带时区。计划 ID 不随改时变化，音频标识不由时刻推断。')
body('参数错误返回 400，未配对或无权限用 401/403，版本冲突用 409 并重读。超时可能已写入，先查询再决定是否重试。不要将旧缓存整批覆盖设备计划。','失败约定  ')

page(6,'功能扩展  /  第 5–6 步','把其余页面接到真实设备','每项功能先回答三个问题：数据由谁产生，谁有权修改，离线时能保证什么。只需留在手机的资料，不必为了“打通两端”全部上传。')
table([32,48,49,43],['功能与优先级','移动端改动','设备端改动','验证方式'],[
('设备绑定\n首版基础','设备页移除固定示例身份。显示设备名、绑定状态、最近连接和解绑入口。','提供稳定设备 ID、配对确认、授权与撤销；不把测试设备编号当真实身份。','两台手机只允许已授权者改计划；撤销后立即失效。'),
('首页摘要\n首版后优先','index.html、app.js 分开显示在线、监护、待确认事件、下次播报。','提供设备状态、最近心跳、未确认事件和有效计划；明确数据时间。','服务断开显示状态未知与历史时间，不报告一切平稳。'),
('事件与确认\n首版后优先','events.html、store.js 按设备和事件 ID 去重。家属点击确认后等服务回执。','在告警、通知、复位及播报结果处写结构化事件；存确认人及时间。','刷新后仍有记录。家属确认收到不自动复位设备或解除现场告警。'),
('设备与自检\n首版后优先','devices.html 分栏显示手机环境与终端自检，区分不可用、未测、异常。','报告程序、存储、视频源、音频输出与调度状态；未知要如实返回。','断开终端音箱时不能因手机有扬声器就显示终端正常。'),
('家属与通知\n后续迭代','care.html 的姓名、电话、分工先保持本地；配置通知邮箱另设授权入口。','复用 main.py 和 email_notifier.py 的邮件能力，增加收件人校验与通知结果。','改本地联系人不改告警邮箱。测试通知明确区分发送成功与失败。'),
('环境照片\n按需扩展','photos.js 已用 IndexedDB 保存手机照片；标明来源，默认不上传。','如需设备快照，单独设计授权取图、时间戳、保存期限和删除策略。','照片不会被标为实时画面；无授权看不到设备快照。')],9.25,78)
sub('部署时容易忽略的限制')
body('手机上的 127.0.0.1 只指手机自身。联调应使用手机可达的设备地址；不要用 file:// 或静态页加载成功代替 API 验证。只开放必要网页资源和接口，不把设备项目根目录作为公开站点。')
body('设备告警与家属手机通知是独立需求。当前网页轮询不能保证关页后收到消息；如要求后台通知，需另选推送渠道并验证送达，不能靠保持手机页面打开。')

page(7,'验收清单  /  计划执行，尚未实测','怎样证明声音确实来自设备','建议先用可控测试时钟和短期测试计划验证逻辑，再用真实手机和目标设备验证声源。记录两端版本、设备时区、计划 ID、同步时间、实际结果和证据。')
box('关键用例','启用一条未来计划，等设备确认保存；随后彻底关闭手机网页并让手机离线。到点在设备旁核听，重连后核对设备执行记录。只看到弹窗、请求成功或播放器日志都不算通过。')
sub('首版必须通过 A01–A08；其余随相应功能验收')
table([21,68,83],['编号','操作与条件','预期结果及证据'],[
('A01','分别启用晨间、午间、晚间计划。检查保存和到点两个时刻。','保存时都不响；三个时段由设备各播对应录音一次，手机无提示音或朗读。留录音核对表。'),
('A02','设备确认保存后关闭手机页面，手机断网，设备保持运行。','设备独立准时播放；重连后可见同一次执行记录。记录实际时间与计划时间的差值。'),
('A03','到点前取消并收到设备确认，刷新页面，再重新启用。','取消后本次不播；关闭项仍可见。重新开启不伪造服药记录，显示下次有效时间。'),
('A04','配置时断网或让回包丢失；恢复连接后再读计划。','手机不显示虚假成功；恢复后以设备记录为准。未确认取消时提示原计划可能仍生效。'),
('A05','保存后重启设备程序；在同一触发分钟内重复检查、刷新或再次启动。','配置保留，同一次任务不重播；过点、跨日及重复日按已确认规则计算。'),
('A06','模拟录音缺失、播放器失败或输出不可用。','设备记录失败原因，手机查到异常而非已播；普通提醒失败不影响视频监护。'),
('A07','用测试信号模拟紧急问答与日常播报同时发生，隔离真实通知对象。','普通播报让位且不混入录音；原有问答与告警流程不受阻。有中断或跳过记录。'),
('A08','两台授权手机同时修改一项；再用未授权手机尝试操作。','过期版本不能覆盖新值；未授权修改被拒绝。设备状态和两端重读结果一致。'),
('B01','用模拟事件测试首页、事件列表、重复确认与重新连接。','同一事件仅一条；确认有操作者和时间；设备复位与家属确认分开。'),
('B02','网页仍可打开，但停掉监护或调度服务。测试升级与回退。','手机准确显示异常模块；回退后计划和记录可读取，不启动第二个调度器。')],9.35,65)
small('记录模板：用例编号｜版本与环境｜预期｜实际｜通过 / 未通过 / 未测｜日志或录音位置｜负责人。仅模拟通过时写“逻辑已验证，真机待测”。')

page(8,'交接与决策  /  提供给后续 AI','下一轮开发从这里开始','下一位开发者先读第 1 页的职责边界和第 2 页的代码现状，再核对当前源码。下面的模块名、接口名与默认规则是建议，不能当成已经存在的实现。')
sub('开始编码前，先确认四个问题')
table([44,73,55],['待确认','为什么需要确认','建议首版处理'],[
('01  谁驱动扬声器？','目标系统是什么？音箱接在监护主机、独立板卡，还是其他终端上？有无播放回执？','先在实际设备试听三段录音。板卡协议未知时不猜指令。'),
('02  开关生效多久？','原卡片叫“今日安排”，尚未明确只启用当天，还是按周持续有效。','建议默认关闭，启用后按天重复；若只限当天，要保存生效日期。'),
('03  能否改时间？','录音提到具体时间。改时、错过时间、紧急问答打断后是否补播需要统一。','首版固定三时段；过点不追播。改时前核对新录音与文案。'),
('04  如何连接和常驻？','手机是否与终端同网？关闭桌面窗口后是否仍需调度？谁能修改提醒？','先做受控局域网、配对授权。若退出界面仍要播，单独部署常驻服务。')],9.6,75)
sub('建议的文件分工（新增文件名可调整）')
body('新增 device-api.js 统一连接、权限、超时与错误提示。store.js 管理同步结果；app.js、care.html、reminder.js、reminder.html 负责展示及交互。主页不能把“已启用”算成“已完成”。','移动端  ')
body('建议在 modules/ 下分为 mobile_api.py、reminder_store.py、reminder_scheduler.py、audio_player.py。由 main.py 管理启停，或独立服务单独运行，二选一，避免双重调度。','设备端  ')
body('用 _resource.py 定位随包音频；计划和执行记录另存可写目录，可选 SQLite。播放、网络与磁盘操作不阻塞 Qt 界面或视频线程；跨线程更新界面沿用 Qt 信号。','实现约束  ')
sub('可直接交给下一轮 AI 的任务说明')
box('任务说明','只使用第 1 页指定的两个项目。先说明本轮做第几步、改哪些文件、谁保存数据、谁执行动作、怎样验收。优先打通三条定时播报：手机勾选只改启用状态，设备保存后独立计时，到点在设备扬声器播放。不要用手机播放代替设备，不要把启用、已播和服药确认混为一谈。硬件或协议不明时先列出缺失信息。交付时分别列明已改、未改、实际测试和真机待验项。')
small('维护约定：每次迭代更新文档日期、目录或版本、已完成步骤、接口差异、测试证据和下一步。若源码与本文冲突，先报告差异，再决定调整范围。')

d.save(out)
q=Document(out);parts=[p.text for p in q.paragraphs]+[c.text for t in q.tables for r in t.rows for c in r.cells];s='\n'.join(parts)
assert len(q.inline_shapes)==1 and len([p for p in q.paragraphs if p.style.name=='Heading 1'])==8
for k in (r'F:\TMP\EMS-app',r'F:\work\-EMS-V8.0-master\-EMS-V8.0-master','设备扬声器','setReminderDone','fireIfDue','PATCH /api/reminders/{id}','A08','B02','不立即播放','不是已经上线的接口','手机勾选只改启用状态','提醒您早上八点晨间服.mp3','提醒您中午十二点午间.mp3','晚上六点半晚间问候今.mp3'):
    assert k in s,k
assert len([p for p in q.paragraphs if p.paragraph_format.page_break_before])==7
print('OK',out,out.stat().st_size,'bytes;',len(q.tables),'tables;',len(s),'chars;',len(q.inline_shapes),'reference image')
