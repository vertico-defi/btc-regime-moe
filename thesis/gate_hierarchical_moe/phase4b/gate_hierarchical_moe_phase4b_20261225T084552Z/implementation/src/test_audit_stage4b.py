"""Synthetic byte-audit tests; no production science is run."""
import json,tempfile,unittest
from pathlib import Path
import audit_stage4b,receipt4b
from stageplan import Step
class Audit(unittest.TestCase):
 def test_validated_receipt_bound_without_scientific_rerun(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();(root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n');(root/'pilot').mkdir()
   for name in ('DESIGN_FROZEN.json','CONFIG_FROZEN.json','pilot/INTEGRATED_VERIFIED.json','data.json'):(root/name).write_text('{}\n')
   step=Step('authenticate');receipt4b.commit(root,step,{},artifacts=['data.json'],metadata={},scientific_check=lambda *args:None)
   rel='receipts/stages/authenticate.json';science={'status':'pass','counts':audit_stage4b.EXPECTED,'design_sha256':receipt4b.sha(root/'DESIGN_FROZEN.json'),'config_sha256':receipt4b.sha(root/'CONFIG_FROZEN.json'),'pilot_sha256':receipt4b.sha(root/'pilot/INTEGRATED_VERIFIED.json'),'files':{rel:receipt4b.sha(root/rel)}}
   (root/'SCIENCE_COMPLETE.json').write_text(json.dumps(science))
   self.assertEqual(audit_stage4b.check(root,step,{}),receipt4b.sha(root/rel))
   (root/'data.json').write_text('changed')
   with self.assertRaises(ValueError):audit_stage4b.check(root,step,{})
 def test_no_scientific_commit_fails_closed(self):
  with tempfile.TemporaryDirectory() as t:
   with self.assertRaises(ValueError):audit_stage4b.check(Path(t),Step('authenticate'),{})
if __name__=='__main__':unittest.main()
