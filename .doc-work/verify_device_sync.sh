set -eu
export PYTHONUTF8=1
/c/Users/24847/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe - <<'PY'
from pathlib import Path
import io, os, subprocess, sys
from docx import Document
root=Path('F:/git/-EMS-V8.0')
base=Path('F:/TMP/EMS-app')
assert base.resolve()==Path.cwd().resolve()
def git(*args):
    return subprocess.check_output(['git','-C',str(root),'-c','core.whitespace=cr-at-eol',*args],text=True,encoding='utf-8')
assert not git('status','--porcelain','--','mobile')
check=subprocess.run(['git','-C',str(root),'-c','core.whitespace=cr-at-eol','diff','--check'],capture_output=True,text=True,encoding='utf-8')
print('format check:',check.returncode,check.stdout[:500])
print(git('diff','--stat'));print(git('status','--short'))
print(git('diff','--ignore-space-at-eol','--','README.md')[:1200])
print('App:',subprocess.check_output(['git','-C',str(base),'status','--short','--','devices.html','README.md','device-api.js'],text=True))
result=subprocess.run(['E:/python.13/python.exe','-m','unittest','discover','-s','tests','-p','test_mobile*.py','-v'],cwd=root,env=dict(os.environ,QT_QPA_PLATFORM='offscreen',EMS_APP_DIR=str(base)),timeout=52,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
print(result.stdout[-2300:]);passed=result.returncode==0 and 'Ran 6 tests' in result.stdout and 'skipped=' not in result.stdout
p=base/'EMS双端开发清单.docx'; raw=p.read_bytes();d=Document(io.BytesIO(raw))
assert len(d.tables)==8 and d.paragraphs[2].text.startswith('01')
def rest(q):return [(a.style.name,a.text) for t in q.tables[2:] for c in t._cells for a in c.paragraphs]+[a.text for a in q.paragraphs[3:]]
keep=rest(d)
def change(a,t):
    assert len(a.runs)==1
    a.runs[0].text=t
change(d.tables[0].cell(0,1).paragraphs[0],str(base)+'\n独立维护的家属端，含首页、事件、设备、照护和提醒。设备仓库中的 mobile/ 仅供历史参考，当前配对服务不使用该目录。')
change(d.tables[0].cell(1,1).paragraphs[0],str(root)+'\n当前设备端。已有视频监护、语音问答、告警、邮件及事件存储。真实自检、事件同步和定时播报待接入家属端。')
change(d.paragraphs[1],'更新：2026-12-16。接口统一以 /api 为前缀。01 已迁移至当前设备端；下一步为 02 设备档案与自检。')
change(d.tables[1].cell(1,1).paragraphs[0],'主窗口右上角“手机连接”启动 tools/mobile_app_server.py，直接读取独立 App 目录。支持一次性配对码、保存和撤销授权。')
change(d.tables[1].cell(3,1).paragraphs[0],('新版设备端 6 项本机测试通过，覆盖窗口启停、配对、跨页、断线重连、解绑和撤销。' if passed else '新版已通过浏览器配对、跨页和解绑测试；完整回归仍待复核。')+'待实体手机在同一 Wi-Fi 下核对设备编号和重连。')
if '2026.12.15' in ''.join(x.text for x in d.sections[0].footer.paragraphs):
    for a in d.sections[0].footer.paragraphs:
        for r in a.runs:
            if '2026.12.15' in r.text:r.text=r.text.replace('2026.12.15','2026.12.16')
def verify(doc):
    t='\n'.join(c.text for a in doc.tables for c in a._cells)
    assert str(root) in t and str(base) in t and '-EMS-V8.0-master' not in t and 'mobile/' in t and rest(doc)==keep
b=io.BytesIO(); d.save(b); verify(Document(io.BytesIO(b.getvalue())))
assert p.read_bytes()==raw
if raw!=b.getvalue():
    staged=base/'.doc-work'/'checked-ems-paths.docx';staged.write_bytes(b.getvalue());staged.replace(p)
verify(Document(p));print('Verified',p, '02-07 preserved, legacy mobile/ clean:',not git('status','--porcelain','--','mobile'))
sys.exit(result.returncode or check.returncode)
PY
