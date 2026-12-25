import json,tempfile,unittest
from pathlib import Path
import receipt4b
from stageplan import Step
from cross_keys import Key

class Receipts(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve();(self.root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n');(self.root/'data').mkdir();(self.root/'data/out.json').write_text('{"actual": 1}\n');self.step=Step('gate',Key(1,42,43,'X1','A'));self.check=lambda s,p,r:self.assertEqual(json.loads((r/'data/out.json').read_text()),{'actual':1})
 def test_valid_idempotent_and_dependencies(self):
  dep={'authenticate':'b'*64};kwargs=dict(artifacts=['data/out.json'],metadata={'fold':1},scientific_check=self.check)
  self.assertIsNone(receipt4b.read_verified(self.root,self.step,dep,scientific_check=self.check))
  d=receipt4b.commit(self.root,self.step,dep,**kwargs)
  self.assertEqual(d,receipt4b.commit(self.root,self.step,dep,**kwargs))
  self.assertEqual(d,receipt4b.read_verified(self.root,self.step,dep,scientific_check=self.check))
  with self.assertRaises(ValueError):receipt4b.read_verified(self.root,self.step,{},scientific_check=self.check)
 def test_corruption_and_replacement(self):
  receipt4b.commit(self.root,self.step,{},artifacts=['data/out.json'],metadata={},scientific_check=self.check)
  (self.root/'data/out.json').write_text('{}')
  with self.assertRaises(ValueError):receipt4b.read_verified(self.root,self.step,{},scientific_check=self.check)
  with self.assertRaises(AssertionError):receipt4b.commit(self.root,self.step,{},artifacts=['data/out.json'],metadata={},scientific_check=self.check)
 def test_scientific_check_mandatory(self):
  with self.assertRaises(ValueError):receipt4b.commit(self.root,self.step,{},artifacts=[],metadata={},scientific_check=self.check)
  with self.assertRaises(TypeError):receipt4b.read_verified(self.root,self.step,{},scientific_check=None)
 def test_synthetic_scope_is_not_production(self):
  (self.root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n')
  receipt4b.commit(self.root,self.step,{},artifacts=['data/out.json'],metadata={},scientific_check=self.check)
  path=self.root/'receipts/stages'/self.step.op/(self.step.key.name+'.json')
  obj=json.loads(path.read_text());self.assertEqual(obj['scope'],'synthetic')
  (self.root/'SYNTHETIC_ONLY').unlink()
  with self.assertRaises(ValueError):receipt4b.read_verified(self.root,self.step,{},scientific_check=self.check)
 def test_dangling_receipt_is_not_missing_work(self):
  p=self.root/'receipts/stages'/self.step.op/(self.step.key.name+'.json');p.parent.mkdir(parents=True);p.symlink_to(self.root/'does-not-exist')
  with self.assertRaises(ValueError):receipt4b.read_verified(self.root,self.step,{},scientific_check=self.check)
 def test_unsafe_paths(self):
  (self.root/'data/link').symlink_to(self.root/'data/out.json')
  with self.assertRaises(ValueError):receipt4b.commit(self.root,self.step,{},artifacts=['data/link'],metadata={},scientific_check=self.check)
  with self.assertRaises(ValueError):receipt4b.commit(self.root,self.step,{},artifacts=['../out'],metadata={},scientific_check=self.check)
if __name__=='__main__':unittest.main()
