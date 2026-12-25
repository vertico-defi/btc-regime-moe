"""Exercise immutable-generation authentication against independent tampering."""
import importlib.util,os,shutil,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('snapshot5a',HERE/'snapshot5a.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
class SnapshotChecks(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'original';shutil.copytree(s.DEST,self.root)
  for p in [self.root,*self.root.rglob('*')]:os.chmod(p,0o700 if p.is_dir() else 0o600)
 def tearDown(self):self.tmp.cleanup()
 def test_valid(self):self.assertEqual(s.verify(self.root)['status'],'preserved')
 def test_modified_source_rejected(self):
  p=self.root/'runner/src/verify5a.py';p.write_bytes(p.read_bytes()+b'\n# tamper\n')
  with self.assertRaisesRegex(ValueError,'source changed'):s.verify(self.root)
 def test_extra_source_rejected(self):
  (self.root/'runner/src/unexpected.py').write_text('pass\n')
  with self.assertRaisesRegex(ValueError,'source inventory'):s.verify(self.root)
 def test_modified_design_rejected(self):
  p=self.root/'DESIGN_FROZEN.json';p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'design identity'):s.verify(self.root)
 def test_modified_receipt_rejected(self):
  p=self.root/'SCIENCE_COMPLETE.json';p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'evidence changed'):s.verify(self.root)
 def test_source_symlink_rejected(self):
  p=self.root/'runner/src/verify5a.py';p.unlink();p.symlink_to(self.root/'runner/src/freeze5a.py')
  with self.assertRaisesRegex(ValueError,'unsafe file'):s.verify(self.root)
if __name__=='__main__':unittest.main()
