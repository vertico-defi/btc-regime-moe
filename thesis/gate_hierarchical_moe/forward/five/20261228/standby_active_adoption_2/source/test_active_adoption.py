"""Synthetic single-clock standby-to-active adoption, no live handover."""
import sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import production_journal as pj
from production_cohort_journal import CohortJournal
from cohort_engine import CohortEngine
from standby_recorder import StandbyRecorder,ROSTER
from active_processor import ActiveProcessor
from test_standby_recorder import Model,quote
class Tests(unittest.TestCase):
 def test_armed_standby_transfers_without_restarting_clock_or_filter(self):
  root=ROOT/'tmp/synthetic'/('active_adoption_'+uuid.uuid4().hex);root.mkdir(parents=True);(root/'SYNTHETIC_ONLY.txt').write_text('Synthetic fixture; no real handover.\n');folder=root/'production/run';sig={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  with patch.object(pj,'ROOT',root):
   j=CohortJournal(folder,sig,'production');j.start_session();s=StandbyRecorder(j,[0]*3,[1]*3);model=Model();engine=CohortEngine(model,[0]*3,[1]*3)
   try:
    with self.assertRaises(ValueError):ActiveProcessor.adopt_armed(j,engine)
    for t in range(100,1860100,100):s.tick(t,quote(t))
    s.attach(engine,plan);p=ActiveProcessor.adopt_armed(j,engine);self.assertIsNone(model.hmm.t);action=None
    for t in range(1860100,1920100,100):action,_=p.tick(t,quote(t),lambda:t,True)
    self.assertIsNotNone(action);self.assertTrue(action['state_reset']);self.assertTrue(action['on_time']);self.assertEqual(len(engine.cohorts['five']['accounts']),5);p.begin_drain();p.close_clean()
   except BaseException:
    try:j.close()
    except Exception:pass
    raise
if __name__=='__main__':unittest.main()
