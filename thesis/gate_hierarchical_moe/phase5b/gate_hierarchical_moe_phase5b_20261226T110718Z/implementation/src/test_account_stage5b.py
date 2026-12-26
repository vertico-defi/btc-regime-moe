import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import account_stage5b as a,fit_stage5b as f
class Gate(unittest.TestCase):
 def test_fit_cannot_start_without_frozen_design(self):
  with tempfile.TemporaryDirectory() as td:
   unit=f.FitStages(Path(td).resolve(),lambda:True)
   with self.assertRaisesRegex(RuntimeError,'design freeze required'):unit.head(1,1)
 def test_annual_requires_matching_pilot_and_recovery(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/'pilot').mkdir();design='a'*64
   pilot=root/'pilot/INTEGRATED_VERIFIED.json';recovery=root/'pilot/RECOVERY_VERIFIED.json'
   pilot.write_text(json.dumps({'status':'pass_real_integrated_pilot','design_sha256':design,'policy_count':14}));recovery.write_text(json.dumps({'status':'pass_real_recovery','design_sha256':design}))
   expected={'expert_fits':18,'allocation_fits':6,'calibrations':36,'new_annual_accounts':108,'inherited_annual_accounts':18,'annual_accounts':126,'linked_accounts':42,'daily_returns':46032,'contrasts':11,'intervals':33}
   storage=root/'pilot/STORAGE_BUDGET.json';storage.write_text(json.dumps({'status':'pass_pilot_measured_storage_budget','design_sha256':design}))
   conf={'status':'frozen_complete','design_sha256':design,'inventory':expected,'screen':'p20','costs':0,'reserved_start_ms':1767225600000,'pilot_sha256':f.bytes_sha(pilot),'recovery_sha256':f.bytes_sha(recovery),'storage_budget_sha256':f.bytes_sha(storage)}
   (root/'CONFIG_FROZEN.json').write_text(json.dumps(conf));self.assertEqual(len(a.production_config(root,design)),64)
   recovery.write_text('{}')
   with self.assertRaisesRegex(ValueError,'pilot and recovery'):a.production_config(root,design)
if __name__=='__main__':unittest.main()
