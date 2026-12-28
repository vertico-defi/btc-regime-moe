"""Offline synthetic checks; no network, live journal, or service actions."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import readiness as r
class Tests(unittest.TestCase):
 def test_public_copy_and_staleness_flags(self):
  page=b'<h1>Live strategy monitor</h1><p>Current public paper positions</p>';script=b"'Fresh' 'Delayed' 'Stale' 180000 600000 Source observation Last inference";v=r.website(page,script);self.assertTrue(v['age_and_timestamp_code_present']);self.assertEqual(len(v['present_tense_live_claims']),2);self.assertFalse(v['independently_reviewed_historical'])
 def test_no_keyword_match_never_certifies_public_copy(self):
  v=r.website(b'<h1>Archive</h1>',b"'Fresh' 'Delayed' 'Stale' 180000 600000 Source observation Last inference");self.assertFalse(v['independently_reviewed_historical'])
 def test_live_readiness_rejects_missing_authority_and_unverified_controller(self):
  preflight={'legacy_writer_identity_confirmed':True,'legacy_checkpoint_aggregate':{'flat_no_pending':True},'standby_ready':True};prereq={'checks':{'pilot_independent_recovery':True,'unchanged_capacity_and_source_preflight':True}};site={'independently_reviewed_historical':False};pending={'status':'done_at_observation'};controller={};out=r.evaluate(preflight,prereq,site,pending,controller,True);self.assertEqual(out['status'],'not_ready_for_live_handover');self.assertIn('production lease, worker and controller integration remains unverified',out['blockers']);self.assertIn('public display requires separately authorized historical-copy review',out['blockers']);self.assertIn('one-time live-action authorization has not been supplied',out['blockers'])
 def test_missing_pilot_and_unresolved_publisher_block(self):
  out=r.evaluate({}, {'checks':{}},{},{}, {},False);self.assertIn('accepted pilot recovery evidence is not verified',out['blockers']);self.assertIn('publisher work is in flight or unresolved at observation',out['blockers'])
if __name__=='__main__':unittest.main()
