"""Synthetic journal, clock, account and filter crash-recovery integration."""
import sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import production_journal as pj
from production_cohort_journal import CohortJournal
from production_recovery import restore
from cohort_engine import CohortEngine
from regime import Filter
ROSTER=('VOL','NET','FIX','GATE','REG')
class Model:
 def __init__(self):self.hmm=Filter(np.full(6,1/6),np.full((6,6),1/6),np.zeros((6,2)),np.ones((6,2)),np.zeros(2),np.ones(2))
 def infer(self,row):
  q,reset=self.hmm.update(int(row['timestamp_ms']),row['hmm_emission']);pred={k:{'call':1,'breakout':.8,'direction':.7,'threshold':.15,'reason':'LONG','experts':[.7]*4,'weights':[.25]*4} for k in ROSTER};return {'predictions':pred,'state':q.tolist(),'state_reset':reset}
def quote(t):return {'exchange_ms':t,'receive_ms':t,'id':str(t),'bid':'99','bid_size':'1','ask':'101','ask_size':'1','mid':'100'}
class Tests(unittest.TestCase):
 def test_committed_restart_matches_uninterrupted_decisions_and_accounts(self):
  root=ROOT/'tmp/synthetic'/('integrated_recovery_'+uuid.uuid4().hex);root.mkdir(parents=True);(root/'SYNTHETIC_ONLY.txt').write_text('Synthetic fixture; no real portfolio evidence.\n');folder=root/'production/run';signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  with patch.object(pj,'ROOT',root):
   j=CohortJournal(folder,signature,'production');ref=CohortEngine(Model(),[0]*3,[1]*3);ref.arm('five',ROSTER);j.record_arm(ref.snapshot(),plan);j.start_session();last=1900100
   for t in range(100,last+100,100):
    q=quote(t);action,events=ref.tick(t,q,lambda:t);final=t==last;j.record_cohort(t,q,action,events,ref.snapshot() if final else None,final)
   self.assertEqual(len(ref.cohorts['five']['accounts']),5);self.assertTrue(all(a.position==1 for a in ref.cohorts['five']['accounts'].values()));j.close()
   j=CohortJournal(folder,signature,'production');resumed=CohortEngine(Model(),[0]*3,[1]*3,restored=j.restored_cohorts);result=restore(resumed,j,[0]*3,[1]*3);self.assertTrue(result['filter_restored']);j.start_session()
   try:
    for t in range(last+100,1920100,100):
     q=quote(t);a,e=ref.tick(t,q,lambda:t);b,f=resumed.tick(t,q,lambda:t);self.assertEqual(a,b);self.assertEqual(e,f);self.assertEqual(ref.snapshot(),resumed.snapshot());final=t==1920000;j.record_cohort(t,q,b,f,resumed.snapshot() if final else None,final)
    self.assertEqual(j.last,1920000);j.end_session(True)
   finally:j.close()
if __name__=='__main__':unittest.main()
