"""Verify operational succession fails closed on tampering or changed science."""
import importlib.util,json,os,shutil,tempfile,unittest,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('lineage5a',HERE/'lineage5a.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class LineageTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'run';self.root.mkdir();self.saved=self.root/'inspection/successor/original_generation';self.saved.parent.mkdir(parents=True);shutil.copytree(HERE/'original_generation',self.saved)
  for p in [self.saved,*self.saved.rglob('*')]:os.chmod(p,0o700 if p.is_dir() else 0o600)
  rec=json.loads((self.saved/'SNAPSHOT.json').read_text())
  for name in rec['evidence_sha256']:shutil.copyfile(self.saved/name,self.root/name)
  shutil.copytree(self.saved/'runner',self.root/'phase5a_runner');self.launch=self.root/'phase5a_runner/launch.sh';self.launch.write_text('#!/bin/sh\necho successor\n');self.digest=hashlib.sha256(self.launch.read_bytes()).hexdigest()
 def tearDown(self):self.tmp.cleanup()
 def check(self):return mod.validate(self.root,self.saved,self.digest)
 def test_valid(self):self.assertEqual(self.check()['status'],'pass_generation_lineage')
 def test_original_live_science_change(self):
  p=self.root/'phase5a_runner/src/core5a.py';p.write_bytes(p.read_bytes()+b'\n')
  with self.assertRaisesRegex(ValueError,'live source changed'):self.check()
 def test_successor_launcher_change(self):
  self.launch.write_text('tamper\n')
  with self.assertRaisesRegex(ValueError,'live source changed'):self.check()
 def test_snapshot_source_change(self):
  p=self.saved/'runner/src/core5a.py';p.write_bytes(p.read_bytes()+b'\n')
  with self.assertRaisesRegex(ValueError,'original source changed'):self.check()
 def test_original_receipt_change(self):
  p=self.root/'SCIENCE_COMPLETE.json';p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'original evidence changed'):self.check()
 def test_unexpected_source(self):
  (self.root/'phase5a_runner/src/new.py').write_text('pass')
  with self.assertRaisesRegex(ValueError,'source inventory'):self.check()
if __name__=='__main__':unittest.main()
