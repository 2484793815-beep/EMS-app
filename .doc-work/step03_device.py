from pathlib import Path
from difflib import unified_diff
root=Path('F:/git/-EMS-V8.0')
changes={}
def change(name,*replacements):
    path=root/name; raw=path.read_bytes(); original=raw.decode('utf8').replace('\r\n','\n'); text=original
    for a,b in replacements:
        assert text.count(a)==1,(name,a);text=text.replace(a,b)
    compile(text,str(path),'exec');changes[path]=(raw,text.replace('\n','\r\n' if b'\r\n' in raw else '\n').encode('utf8'))
change('modules/ai_engine.py',
('        self.last_preview_time = 0.0','''        self.last_preview_time = 0.0
        self.active_source = None
        self.last_capture_at = None
        self.inference_ok = None'''),
('        self.scan_requested = False\n        if self.cap', '''        self.scan_requested = False
        if not self.is_video_file:
            self.active_source = self.last_capture_at = self.inference_ok = None
        if self.cap'''),
('                    self.camera_id = selected = index','                    self.camera_id = selected = index\n                    self.active_source = index'),
('    def _perform_camera_switch(self, request):','    def _perform_camera_switch(self, request):\n        self.active_source = self.last_capture_at = self.inference_ok = None'),
('            self.cap = self._open_camera(request)','''            self.cap = self._open_camera(request)
        if self.cap and self.cap.isOpened():
            self.active_source = 'video' if self.is_video_file else self.camera_id'''),
('            return self.model.track(', '            results = self.model.track('),
('        except Exception as exc:\n            self._log(lambda log: log.error(f"Model inference failed: {exc}"))', '''            self.inference_ok = True
            return results
        except Exception as exc:
            self.inference_ok = False
            self._log(lambda log: log.error(f"Model inference failed: {exc}"))'''),
('            results = self._predict(frame)','            self.last_capture_at = time.monotonic()\n            results = self._predict(frame)'))
change('main.py',('import time\nimport shutil','import time'),("        self.device_location = os.environ.get('EMS_DEVICE_LOCATION', '客厅')\n",''),('''        self.inspect_timer = QTimer(self)
        self.inspect_timer.setInterval(1500)
        self.inspect_timer.timeout.connect(self.update_mobile_status)
''',''),('            self.mobile_dialog = MobileDialog(self)', '''            from modules.device_status import monitor_snapshot
            self.mobile_dialog = MobileDialog(
                self, snapshot=lambda: monitor_snapshot(self.worker, self.camera_scan_complete, self.alert_state)
            )'''))
change('ui/mobile_dialog.py',
('from tools.mobile_app_server import', 'from modules.device_status import audio_devices\nfrom tools.mobile_app_server import'),
('    def __init__(self, parent=None):\n        super().__init__(parent)', '''    def __init__(self, parent=None, *, snapshot=None):
        super().__init__(parent)
        self.snapshot = snapshot'''),
("        form.addRow('端口', self.port)","""        form.addRow('端口', self.port)
        self.location = QLineEdit()
        self.location.setMaxLength(32)
        self.location.setPlaceholderText('例如：一楼客厅（可留空）')
        self.location.setText(self.settings.value('location', os.getenv('EMS_DEVICE_LOCATION', ''), type=str))
        form.addRow('安装位置', self.location)"""),
('        self.timer.timeout.connect(self.show_code)', '        self.timer.timeout.connect(self.show_code)\n        self.timer.timeout.connect(self.publish_status)'),
("                Path.home() / '.ems' / 'phones.sqlite3')", "                Path.home() / '.ems' / 'phones.sqlite3', location=self.location.text())"),
('        self.pairings = self.server.pairings', '''        self.pairings = self.server.pairings
        self.settings.setValue('location', self.location.text().strip())
        self.publish_status()'''),
('    def update_controls(self):', '''    def publish_status(self):
        # The timer continues when the dialog is hidden. Only this Qt thread
        # touches the controller and queries system audio endpoints.
        if self.server:
            self.server.diagnostics.publish(self.snapshot() if self.snapshot else None, audio_devices())

    def update_controls(self):'''),
('for widget in (self.folder, self.choose, self.address, self.port):','for widget in (self.folder, self.choose, self.address, self.port, self.location):'))
change('tools/mobile_app_server.py',('from modules.event_store import read_events','from modules.device_status import DeviceStatus\nfrom modules.event_store import read_events'),("'capabilities': ['fall-alerts']", "'capabilities': ['fall-alerts', 'device-status', 'selfcheck']"),
("        if self.command == 'GET' and path == '/api/events':", """        if self.command == 'GET' and path in {'/api/device/status', '/api/selfcheck'}:
            report = self.server.diagnostics.status(check=path == '/api/selfcheck')
            return self.send_json(200, report)
        if self.command == 'GET' and path == '/api/events':"""),
('def start_app_server(host, port, app_dir, pairing_db):',"def start_app_server(host, port, app_dir, pairing_db, *, location=''):"),
('    server = AppServer((host, port), AppHandler)', '''    diagnostics = DeviceStatus(pairings.device_id, pairing_db, location)
    server = AppServer((host, port), AppHandler)
    server.diagnostics = diagnostics'''))
change('modules/device_status.py',('        self._lock = threading.Lock()', '        self._lock = threading.Lock()\n        self._check_lock = threading.Lock()'),('        if check:\n            with self._lock:', '        if check:\n            # Never hold the GUI snapshot lock during disk or SQLite I/O.\n            with self._check_lock:'),('                self._last = last = report','                with self._lock:\n                    self._last = report'))
for path,(raw,new) in changes.items():
    assert raw==path.read_bytes();path.write_bytes(new)
    print(path.name);print('\n'.join(x for x in unified_diff(raw.decode().splitlines(),new.decode().splitlines(),n=0) if x.startswith(('+','-'))))
