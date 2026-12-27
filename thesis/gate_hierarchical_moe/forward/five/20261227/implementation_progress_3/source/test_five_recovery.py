"""Synthetic persistence, rollback, gap exit and exclusive-writer checks."""
import sys,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.append(str(ROOT.parent/'gate_moe_forward_expanded/src'))
from cohort_journal import CohortJournal
from cohort_engine import CohortEngine
ROSTER=('VOL','NET','FIX','GATE','REG')
class Models:
 def infer(self,row):return {'state':[1.,0,0,0,0,0],'state_reset':False,'predictions':{k:{'call':1} for k in ROSTER}}
class Clock:
 def __init__(self,ready):self.ready=ready
 def tick(self,t,quote):
  if self.ready:self.ready=False;return {'timestamp_ms':t}
  return None
def quote(t):return {'bid':'99','ask':'101','bid_size':'1','ask_size':'1','mid':'100','exchange_ms':t,'receive_ms':t,'id':t}
class Tests(unittest.TestCase):
 def test_exclusive_recovery_and_gap_exit(self):
  folder=ROOT/'tmp/synthetic'/('five_recovery_'+uuid.uuid4().hex);signature={'roster':list(ROSTER),'kind':'five_recovery_test'};j=CohortJournal(folder,signature,'synthetic');m=Models();e=CohortEngine(m,[0]*3,[1]*3);e.clock=Clock(True);e.arm('five',ROSTER);j.record_arm(e.snapshot(),{'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000});t=1672531200000
  try:
   with self.assertRaises((BlockingIOError,OSError)):CohortJournal(folder,signature,'synthetic')
   for clock in (t,t+100):
    q=quote(clock);action,events=e.tick(clock,q,lambda:clock);j.record_cohort(clock,q,action,events,e.snapshot(),True)
   saved=e.snapshot();self.assertEqual(sum(a['position']!=0 for a in saved['cohorts']['five']['accounts'].values()),5)
   q=quote(t+200);action,events=e.tick(t+200,q,lambda:t+200);j.record_cohort(t+200,q,action,events,None,False)
  finally:j.close()
  j=CohortJournal(folder,signature,'synthetic')
  try:
   self.assertEqual(j.restored_cohorts,saved);self.assertEqual(j.db.execute('SELECT max(t) FROM ticks').fetchone()[0],t+100)
   e=CohortEngine(m,[0]*3,[1]*3,restored=j.restored_cohorts);e.clock=Clock(False);q=quote(t+300);a,events=e.tick(t+300,q,lambda:t+300);self.assertEqual(sum(x['event']=='gap_start' for x in events),5);self.assertEqual(sum(x['event']=='exit' and x['reason']=='gap' for x in events),5);j.record_cohort(t+300,q,a,events,e.snapshot(),True);self.assertTrue(all(x['position']==0 for x in e.snapshot()['cohorts']['five']['accounts'].values()));self.assertEqual(j.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
  finally:j.close()
if __name__=='__main__':unittest.main()
