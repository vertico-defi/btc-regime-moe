"""Synthetic transition races and crash-recovery decisions; no side effects."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from handover_decision import decide,FACTS
class Tests(unittest.TestCase):
 def setUp(self):self.f={k:True for k in FACTS};self.f.update(legacy_inactive=False,successor_enrolled=False,final_checked=False,final_verified=False)
 def test_publisher_and_timing_must_pass_before_stop(self):
  self.assertEqual(decide('waiting',self.f)['action'],'persist_stop_intent')
  for k in ('pilot_verified','publisher_resolved','standby_ready','safe_window','rollback_tested','source_verified','capacity_ok'):
   f=dict(self.f);f[k]=False;self.assertEqual(decide('waiting',f)['action'],'wait');self.assertEqual(decide('stop_intent',f)['action'],'cancel_stale_stop_intent')
 def test_crash_reconciliation_never_duplicates(self):
  f=dict(self.f,legacy_active=False,legacy_inactive=True);self.assertEqual(decide('stop_intent',f)['action'],'verify_final_checkpoint');f.update(final_checked=True,final_verified=True);self.assertEqual(decide('stop_intent',f)['action'],'final_checkpoint_verified');self.assertEqual(decide('retired',f)['action'],'persist_enroll_intent');self.assertEqual(decide('enroll_intent',f)['action'],'request_single_successor_enrollment')
  f.update(successor_enrolled=True,successor_absent=False);self.assertEqual(decide('enroll_intent',f)['action'],'verify_successor');self.assertEqual(decide('active',f)['action'],'monitor_successor');self.assertEqual(decide('rollback_required',f)['action'],'protect_successor_never_start_legacy')
 def test_ambiguous_or_failed_stop_never_enrolls(self):
  f=dict(self.f,legacy_active=False,legacy_inactive=True,final_checked=True,final_verified=False);self.assertEqual(decide('stop_intent',f)['state'],'rollback_required');f['legacy_active']=True;self.assertEqual(decide('retired',f)['action'],'wait_for_unambiguous_identity')
if __name__=='__main__':unittest.main()
