"""Final verifier must fail closed; never produces a production receipt in tests."""
import tempfile,unittest
from pathlib import Path
import verify4b
class FakeContext:
 def __init__(self,result):self.result=result
 def guard(self):return self.result
class VerificationBoundary(unittest.TestCase):
 def test_guard_and_synthetic_root_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve()
   with self.assertRaisesRegex(ValueError,'physical guard'):verify4b.verify(root,FakeContext(False))
   (root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n')
   with self.assertRaisesRegex(ValueError,'synthetic'):verify4b.verify(root,FakeContext(True))
   self.assertFalse((root/'PHASE4B_COMPLETE.json').exists())
 def test_unsafe_manifest_path_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve()
   with self.assertRaises(ValueError):verify4b.file(root,'../outside','0'*64)
if __name__=='__main__':unittest.main()
