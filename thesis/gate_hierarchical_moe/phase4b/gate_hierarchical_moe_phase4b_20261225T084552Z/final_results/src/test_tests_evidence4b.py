"""Synthetic test-evidence inventory and tamper checks; no subprocess recursion."""
import json,tempfile,unittest
from pathlib import Path
import tests_evidence4b as te
import receipt4b
class TestEvidence(unittest.TestCase):
 def test_binding_and_tamper(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();src=root/'phase4b_runner/src';src.mkdir(parents=True);(src/'test_example.py').write_text('pass\n');(root/'phase4b_runner/launch.sh').write_text('safe\n');(root/'logs').mkdir();log=root/'logs/tests_unit.log';log.write_text('Ran 1 test in 0s\nOK\n')
   files,launch=te.inventory(root);path=root/'receipts/tests/TESTS_VERIFIED.json';path.parent.mkdir(parents=True)
   rec={'schema':te.SCHEMA,'status':'pass','scope':'synthetic-only tests','tests':1,'skipped':0,'code_sha256':files,'launcher_sha256':launch,'source_inventory_sha256':te._identity(files,launch),'log':'logs/tests_unit.log','log_sha256':receipt4b.sha(log)}
   path.write_text(json.dumps(rec));self.assertEqual(te.verify(root)['tests'],1)
   (src/'test_example.py').write_text('changed')
   with self.assertRaises(ValueError):te.verify(root)
 def test_guard_required(self):
  with tempfile.TemporaryDirectory() as t:
   with self.assertRaises(RuntimeError):te.run(Path(t),lambda:False)
if __name__=='__main__':unittest.main()
