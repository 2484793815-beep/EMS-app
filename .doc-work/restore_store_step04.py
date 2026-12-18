from pathlib import Path
import subprocess
p=Path('store.js')
# Restore exactly the tracked workspace version, retaining the new incident UI work in app.js only.
blob=subprocess.check_output(['git','show','HEAD:store.js'],text=False)
p.write_bytes(blob)
print('Restored shared data layer to its original revision before applying scoped changes.')
