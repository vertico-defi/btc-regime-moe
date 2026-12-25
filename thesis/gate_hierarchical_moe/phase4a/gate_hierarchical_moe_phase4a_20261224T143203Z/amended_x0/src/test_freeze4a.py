import os,shutil,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from inputs4a import ROOT
import freeze4a
class FreezeGuard(unittest.TestCase):
 def test_no_freeze_without_complete_evidence(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-freeze-') as name:
   fixture=Path(name);shutil.copy(ROOT/'PROTOCOL.md',fixture/'PROTOCOL.md');(fixture/'phase4a_runner/src').mkdir(parents=True);(fixture/'phase4a_runner/launch.sh').write_text('synthetic fixture\n')
   with patch.object(freeze4a,'ROOT',fixture),patch.dict(os.environ,{'PHASE4A_GUARD_PID':'synthetic'}):
    with self.assertRaises((RuntimeError,ValueError)):freeze4a.freeze()
   self.assertFalse((fixture/'DESIGN_FROZEN.json').exists());self.assertFalse((fixture/'CODE_MANIFEST.json').exists())
