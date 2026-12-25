"""Synthetic filesystem tests for successor identity and tamper rejection."""
import hashlib,importlib.util,json,os,shutil,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('bootstrap5a',HERE/'bootstrap5a.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class SealTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'run';self.root.mkdir();snap=self.root/'inspection/successor/original_generation';snap.parent.mkdir(parents=True);shutil.copytree(HERE/'original_generation',snap)
  for p in [snap,*snap.rglob('*')]:os.chmod(p,0o700 if p.is_dir() else 0o600)
  rec=json.loads((snap/'SNAPSHOT.json').read_text())
  for name in rec['evidence_sha256']:shutil.copyfile(snap/name,self.root/name)
  shutil.copytree(snap/'runner',self.root/'phase5a_runner');shutil.copyfile(HERE/'launcher_candidate.sh',self.root/'phase5a_runner/launch.sh')
  for name in mod.ASSETS:
   p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,p)
  self.seal={'schema':'phase5a-operational-successor-v1','status':'sealed','original_design_sha256':mod.ORIGINAL_DESIGN,'original_snapshot_receipt_sha256':mod.sha(snap/'SNAPSHOT.json'),'launcher_sha256':mod.sha(self.root/'phase5a_runner/launch.sh'),'assets':{n:mod.sha(self.root/n) for n in mod.ASSETS},'reason':'synthetic fixture','scientific_design_changed':False};self.write()
 def write(self):(self.root/'inspection/successor/SUCCESSOR_FROZEN.json').write_text(json.dumps(self.seal))
 def tearDown(self):self.tmp.cleanup()
 def test_valid(self):self.assertEqual(mod.check(self.root)['status'],'pass_generation_lineage')
 def test_launcher_tamper(self):
  p=self.root/'phase5a_runner/launch.sh';p.write_text('tamper')
  with self.assertRaisesRegex(ValueError,'live source changed'):mod.check(self.root)
 def test_guard_tamper(self):
  p=self.root/'inspection/inspect_guard5a.py';p.write_text('tamper')
  with self.assertRaisesRegex(ValueError,'successor asset changed'):mod.check(self.root)
 def test_unsealed(self):
  (self.root/'inspection/successor/SUCCESSOR_FROZEN.json').unlink()
  with self.assertRaisesRegex(ValueError,'seal missing'):mod.check(self.root)
 def test_incomplete_asset_list(self):
  self.seal['assets'].pop('inspection/inspect_worker5a.py');self.write()
  with self.assertRaisesRegex(ValueError,'asset inventory'):mod.check(self.root)
 def test_snapshot_manifest_tamper(self):
  p=self.root/'inspection/successor/original_generation/SNAPSHOT.json';p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'snapshot receipt changed'):mod.check(self.root)
 def test_scientific_code_tamper(self):
  p=self.root/'phase5a_runner/src/core5a.py';p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaisesRegex(ValueError,'live source changed'):mod.check(self.root)
if __name__=='__main__':unittest.main()
