from pathlib import Path
workspace = Path(__file__).resolve().parents[1]
def insert(path, old, new):
    raw = path.read_bytes()
    needle = old.encode('utf-8')
    assert raw.count(needle) == 1, path
    path.write_bytes(raw.replace(needle, new.encode('utf-8'), 1))

for file in ('index.html', 'events.html', 'care.html', 'devices.html', 'reminder.html'):
    p = workspace / file
    old = '<script defer src="device-api.js"></script>' if file == 'devices.html' else '<script src="device-api.js" defer></script>'
    gap = '' if file == 'devices.html' else ('\r\n' if b'\r\n' in p.read_bytes() else '\n') + '  '
    insert(p, old, old + gap + '<script src="fall-alert.js" defer></script>')

insert(workspace / 'styles.css', '.ems-alarm-card h2', '''.fall-alert-panel { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; padding: 10px 12px; margin: 0 0 8px; border: 1px solid var(--line); border-radius: 14px; background: var(--paper); }
.fall-alert-panel p { flex: 1 1 160px; margin: 0; color: var(--muted); font-size: 13px; }
#ems-fall-alert { border: 0; margin: auto; color: var(--ink); }
#ems-fall-alert::backdrop { background: rgba(110, 43, 31, .58); }
#ems-fall-alert [data-fall-audio] { color: var(--muted); font-size: 13px; }
#ems-fall-alert .ems-alarm-actions + p { margin: 14px 0 0; }
.ems-alarm-card h2'''.replace('\n', '\r\n' if b'\r\n' in (workspace / 'styles.css').read_bytes() else '\n'))
