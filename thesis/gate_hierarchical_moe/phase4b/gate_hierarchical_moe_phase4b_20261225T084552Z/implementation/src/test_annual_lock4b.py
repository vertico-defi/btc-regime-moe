"""Synthetic negative tests for the E-outcome access lock."""
import tempfile,unittest
from pathlib import Path
import annual_lock4b
class AnnualLock(unittest.TestCase):
 def test_no_lock_rejects_scoring(self):
  with tempfile.TemporaryDirectory() as t:
   with self.assertRaises(ValueError):annual_lock4b.verify(Path(t),'a'*64)
 def test_guard_and_independent_audit_required(self):
  with tempfile.TemporaryDirectory() as t:
   with self.assertRaises(RuntimeError):annual_lock4b.write(Path(t),'a'*64,guard=lambda:False,audit_account=lambda k:True)
   with self.assertRaises(RuntimeError):annual_lock4b.write(Path(t),'a'*64,guard=lambda:True,audit_account=None)
 def test_missing_source_and_symlink_refused(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);(root/'source').write_bytes(b'a');(root/'link').symlink_to(root/'source')
   with self.assertRaises(ValueError):annual_lock4b.sha(root/'link')
   with self.assertRaises(ValueError):annual_lock4b.sha(root/'absent')
if __name__=='__main__':unittest.main()
