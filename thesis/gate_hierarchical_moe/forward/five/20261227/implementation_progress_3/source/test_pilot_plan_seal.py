"""Exercise draft, seal and mutation rejection entirely in a synthetic fixture."""
import json,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import pilot_entry_five as entry
import seal_pilot_plan as seal
import verify_pilot_plan as verify
class Tests(unittest.TestCase):
 def test_draft_seal_and_changed_evidence_rejection(self):
  base=ROOT/'tmp/synthetic'/('five_plan_test_'+uuid.uuid4().hex);base.mkdir(parents=True);(base/'pilot').mkdir();(base/'PROTOCOL.md').write_text('synthetic protocol\n')
  for name in entry.RECEIPTS:(base/name).write_text('{}\n')
  (base/'five_stress_receipt.json').write_text(json.dumps({'decisions':1000,'bad_decisions':0,'p99_ms':1,'max_ms':2}))
  (base/'five_realtime_receipt.json').write_text(json.dumps({'late_slots':0,'actions':[{}, {}, {}]}))
  (base/'sample_parity_receipt.json').write_text(json.dumps({'origins':96}))
  (base/'targeted_cases_receipt.json').write_text(json.dumps({'common_clock_gap_boundaries':1,'l1_extreme_selections':96}))
  report={'status':'pilot_preflight_pass_pending_independent_review','checks':{'fixture_only':True},'reasons':{},'drain_bytes':3,'synthetic_own_operating_allowance_bytes':4,'unexplained_24h_allowance_bytes':5,'legacy_24h_allowance_bytes':6,'free_bytes':100,'reserve_bytes':20}
  with patch.object(seal,'ROOT',base),patch.object(seal,'evaluate',return_value=report):seal.main()
  folder=next((base/'pilot').iterdir())
  with patch.object(verify,'ROOT',base),patch.object(verify,'evaluate',return_value=report),patch.object(entry,'ROOT',base),patch.object(sys,'argv',['verify',str(folder)]):verify.main()
  with patch.object(entry,'ROOT',base),patch.object(entry,'evaluate',return_value=report):
   self.assertEqual(entry.check_plan(folder)['status'],'independently_verified_isolated_pilot_plan')
   (base/'targeted_cases_receipt.json').write_text('{"changed":true}\n')
   with self.assertRaisesRegex(ValueError,'evidence changed'):entry.check_plan(folder)
if __name__=='__main__':unittest.main()
