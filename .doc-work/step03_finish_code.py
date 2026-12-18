from pathlib import Path
root=Path('F:/git/-EMS-V8.0')
app=Path('F:/TMP/EMS-app')
def update(p,*changes):
    raw=p.read_bytes(); s=raw.decode().replace('\r\n','\n')
    for before,after in changes:
        assert s.count(before)==1,(p,before);s=s.replace(before,after)
    if p.suffix=='.py':compile(s,str(p),'exec')
    assert p.read_bytes()==raw;p.write_bytes(s.replace('\n','\r\n' if b'\r\n' in raw else '\n').encode())
update(root/'main.py',('from PySide6.QtCore import Qt, QTimer','from PySide6.QtCore import Qt, QTimer, QSettings'),('    def _safe_record(self, *args, **kwargs):\n        try:', '''    def _device_location(self):
        saved = QSettings('EMS', 'FamilyLink').value('location', os.getenv('EMS_DEVICE_LOCATION', ''), type=str)
        return (saved or '').strip()[:32] or '未设置'

    def _safe_record(self, *args, **kwargs):
        try:
            kwargs.setdefault('location', self._device_location())'''),('        occurred_at = time.strftime("%Y-%m-%d %H:%M:%S")','        occurred_at = time.strftime("%Y-%m-%d %H:%M:%S")\n        location = self._device_location()'),('email, frame, location="EMS device", test=test_email','email, frame, location=location, test=test_email'))
update(root/'tests/test_mobile_device_status.py',('from types import SimpleNamespace\n',''),('    def test_monitor_modes_and_snapshot_expiry(self):', '''    def test_location_is_used_for_new_events(self):
        from main import Controller
        from PySide6.QtCore import QSettings
        cfg = QSettings(str(self.db.with_suffix('.ini')), QSettings.Format.IniFormat)
        with patch('main.QSettings', return_value=cfg), patch('main.record_event') as record:
            controller = Mock()
            controller._device_location.side_effect = lambda: Controller._device_location(controller)
            cfg.setValue('location', ' 二楼书房 ')
            Controller._safe_record(controller, 'alert', 'fall_suspected', '跌倒风险提示')
            self.assertEqual(record.call_args.kwargs['location'], '二楼书房')
            cfg.setValue('location', '')
            self.assertEqual(controller._device_location(), '未设置')

    def test_monitor_modes_and_snapshot_expiry(self):'''))
update(app/'README.md',('## 本地预览','''## 第三步：终端档案和自检

1. 重启设备端程序，在「手机连接」里填写安装位置并启动连接服务。位置留空显示“未设置”，修改时先停止服务；下次启动保留。已绑定手机刷新「设备」页查看档案和实时监护状态。
2. 设备页前台约每 4 秒刷新一次 `GET /api/device/status`。正常监护要求摄像头有近期画面且模型推理成功。服务离线、监护已停止、无视频信号、仅预览、测试视频、状态未知分别显示。服务离线无法判定现场监护状态。
3. 点「立即自检」调用 `GET /api/selfcheck`。终端检查服务、摄像头、模型、系统默认音频输入及输出、记录盘可用空间。不打开手机外设，不录音或试播。设备页与照护页共用终端保存的最近一次报告，实时状态变化不改写旧报告。自检不生成跌倒事件。环境照片仍在手机本地。

## 本地预览'''),('除手机连接、配对和跌倒前台报警外','除手机连接、配对、跌倒前台报警、设备档案及终端自检外'),('终端档案示例和手机输入设备列表不能代表实际硬件状态。','终端档案和自检需连接已绑定的监护设备才能读取。'))
update(root/'README.md',('## 📌 项目简介','''### 终端档案与自检（步骤 03）

启动「手机连接」前填写安装位置，启动后自动保存。留空显示未设置。配对后 `/api/device/status` 返回终端近期视频采集、模型推理和现场告警状态；`/api/selfcheck` 另检查默认音频设备和记录盘，保存最近一次报告。桌面采集状态超过 5 秒未更新时标为未知，视频帧超过 3 秒未更新时提示信号异常。自检不会重开摄像头、录音、播放或上传画面。

## 📌 项目简介'''))
PY=0
