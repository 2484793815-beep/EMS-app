from pathlib import Path
from unittest.mock import patch
from tempfile import TemporaryDirectory
import unittest,sys,os
root=Path('F:/git/-EMS-V8.0')
os.chdir(root);sys.path.insert(0,str(root));os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['EMS_APP_DIR']='F:/TMP/EMS-app'
from modules import event_store
with TemporaryDirectory() as tmp,patch.object(event_store,'events_path',return_value=str(Path(tmp)/'test-only.jsonl')):
    suite=unittest.defaultTestLoader.discover('tests')
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped:sys.exit(1)
