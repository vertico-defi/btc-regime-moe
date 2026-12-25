"""Dispatcher boundary tests only; this is not an end-to-end rehearsal."""
import hashlib,tempfile,unittest
from pathlib import Path
import stageplan
class FixtureDispatcher(unittest.TestCase):
 def test_no_recursive_rehearsal_and_production_unchanged(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();f=root/'tmp'/'case';f.mkdir(parents=True);(f/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n');saved={};ops=stageplan.OPS-{'rehearsal'}
   def run(step,prior):
    if step.op=='rehearsal':raise AssertionError('recursive rehearsal')
    saved[step.name]=hashlib.sha256(step.name.encode()).hexdigest()
   done=stageplan.execute_fixture(root,f,handlers={op:run for op in ops},check=lambda s,p:saved.get(s.name),guard=lambda:True,event=lambda s,x:None)
   self.assertEqual(len(done),len(stageplan.PLAN)-1);self.assertEqual(len(stageplan.PLAN),379);self.assertIn('rehearsal',stageplan.OPS)
   with self.assertRaises(ValueError):stageplan.execute(handlers={op:run for op in ops},check=lambda s,p:None,guard=lambda:True,event=lambda s,x:None)
 def test_isolation_and_marker(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();inside=root/'tmp'/'case';inside.mkdir(parents=True);outside=root/'other';outside.mkdir();options=dict(handlers={},check=lambda s,p:None,guard=lambda:True,event=lambda s,x:None)
   with self.assertRaisesRegex(ValueError,'marker'):stageplan.execute_fixture(root,inside,**options)
   (outside/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n')
   with self.assertRaisesRegex(ValueError,'private'):stageplan.execute_fixture(root,outside,**options)
if __name__=='__main__':unittest.main()
