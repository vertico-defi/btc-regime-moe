"""Synthetic on-disk standby-to-armed integration; no feed or live service."""
import sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import production_journal as pj
from production_cohort_journal import CohortJournal
from standby_recorder import StandbyRecorder,ROSTER
from cohort_engine import CohortEngine
from regime import Filter
class Model:
 def __init__(self):self.hmm=Filter(np.full(6,1/6),np.full((6,6),1/6),np.zeros((6,2)),np.ones((6,2)),np.zeros(2),np.ones(2));self.calls=0
 def infer(self,row):
  self.calls+=1;q,reset=self.hmm.update(int(row['timestamp_ms']),row['hmm_emission']);return {'state':q.tolist(),'state_reset':reset,'predictions':{k:{'call':0} for k in ROSTER}}
def quote(t):return {'exchange_ms':t,'receive_ms':t,'id':str(t),'bid':'99','bid_size':'1','ask':'101','ask_size':'1','mid':'100'}
class Tests(unittest.TestCase):
 def test_standby_is_recorded_without_models_then_arms_five(self):
  root=ROOT/'tmp/synthetic'/('standby_recorder_'+uuid.uuid4().hex);root.mkdir(parents=True);(root/'SYNTHETIC_ONLY.txt').write_text('Synthetic fixture; no real portfolio evidence.\n');folder=root/'production/run';sig={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  with patch.object(pj,'ROOT',root):
   j=CohortJournal(folder,sig,'production');j.start_session();s=StandbyRecorder(j,[0]*3,[1]*3);model=Model();engine=CohortEngine(model,[0]*3,[1]*3)
   try:
    for t in range(100,1860100,100):s.tick(t,quote(t))
    self.assertTrue(s.clock.ready());self.assertEqual(model.calls,0);self.assertEqual(j.db.execute('SELECT count(*) FROM decisions').fetchone()[0],0);self.assertEqual(len(engine.cohorts),0);j.close()
    j=CohortJournal(folder,sig,'production');model=Model();s=StandbyRecorder.resume(j,[0]*3,[1]*3,model);engine=CohortEngine(model,[0]*3,[1]*3);self.assertTrue(s.clock.ready());self.assertEqual(s.clock.clock.last,1860000);self.assertIsNone(model.hmm.t)
    s.attach(engine,plan);self.assertEqual(engine.pending,{'five':list(ROSTER)});self.assertIsNone(model.hmm.t)
    for t in range(1860100,1920100,100):
     q=quote(t);action,events=engine.tick(t,q,lambda:t);final=t==1920000;j.record_cohort(t,q,action,events,engine.snapshot() if final else None,final)
    self.assertEqual(model.calls,1);self.assertEqual(len(engine.cohorts['five']['accounts']),5);self.assertTrue(all(a.start==10000 for a in engine.cohorts['five']['accounts'].values()));j.end_session(True)
   finally:j.close()
if __name__=='__main__':unittest.main()
