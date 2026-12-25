"""Fail-closed scientific receipt boundary tests."""
import tempfile,unittest
from pathlib import Path
import science4b
class Ctx:
 def __init__(self,value):self.value=value
 def guard(self):return self.value
class ScienceBoundary(unittest.TestCase):
 def test_no_receipt_without_guard_or_from_fixture(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve()
   with self.assertRaisesRegex(ValueError,'guarded production'):science4b.run(root,Ctx(False),{},lambda s,p:None)
   (root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n')
   with self.assertRaisesRegex(ValueError,'guarded production'):science4b.run(root,Ctx(True),{},lambda s,p:None)
   self.assertFalse((root/'SCIENCE_COMPLETE.json').exists())
if __name__=='__main__':unittest.main()
