"""Synthetic state-reporting checks; do not dispatch scientific handlers."""
import json,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import scheduler4b
class SchedulerFailure(unittest.TestCase):
 def test_exception_sets_failure(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);fake=types.SimpleNamespace(build=lambda root,ctx:({},lambda s,p:None));ctx=types.SimpleNamespace(guard=lambda:True)
   with patch.dict('sys.modules',{'handlers4b':fake}):
    with self.assertRaises(RuntimeError):scheduler4b.run(root,ctx)
   out=json.loads((root/'phase4b_status.json').read_text());self.assertEqual(out['phase'],'FAILED');self.assertEqual(out['error_type'],'RuntimeError')
 def test_git_pending_is_preserved(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);status={'phase':'SCIENCE_COMPLETE_PUBLICATION_PENDING','reason':'network'};(root/'phase4b_status.json').write_text(json.dumps(status));fake=types.SimpleNamespace(build=lambda root,ctx:({},lambda s,p:None));ctx=types.SimpleNamespace(guard=lambda:True)
   with patch.dict('sys.modules',{'handlers4b':fake}):
    with self.assertRaises(RuntimeError):scheduler4b.run(root,ctx)
   self.assertEqual(json.loads((root/'phase4b_status.json').read_text()),status)
if __name__=='__main__':unittest.main()
