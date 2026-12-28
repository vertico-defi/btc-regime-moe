"""Synthetic open-position crash recovery and safe drain integration."""
import sqlite3,sys,types,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import production_journal as pj
from production_cohort_journal import CohortJournal
from cohort_engine import CohortEngine
from active_processor import ActiveProcessor,ROSTER
from test_production_integration import Model,quote
class Tests(unittest.TestCase):
 def test_model_fault_persists_then_blocks_clean_close(self):
  class Engine:
   faulted=False;cohorts={}
   def tick(self,*args,**kwargs):self.faulted=True;return {'error_type':'SyntheticFault'},[]
   def snapshot(self):return {'synthetic':True}
  class Journal:
   def __init__(self):self.calls=[]
   def record_cohort(self,*args):self.calls.append(args)
  p=ActiveProcessor.__new__(ActiveProcessor);p.engine=Engine();p.journal=Journal();p.draining=False;p.failed=False
  with self.assertRaises(RuntimeError):p.tick(100,None,lambda:100,True)
  self.assertEqual(len(p.journal.calls),1);self.assertTrue(p.failed);p.begin_drain()
  with self.assertRaises(ValueError):p.close_clean()
 def test_restart_with_exposure_then_drain_to_flat(self):
  root=ROOT/'tmp/synthetic'/('active_processor_'+uuid.uuid4().hex);root.mkdir(parents=True);(root/'SYNTHETIC_ONLY.txt').write_text('Synthetic account fixture; no real portfolio evidence.\n');folder=root/'production/run';signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  with patch.object(pj,'ROOT',root):
   j=CohortJournal(folder,signature,'production');ref=CohortEngine(Model(),[0]*3,[1]*3);ref.arm('five',ROSTER);j.record_arm(ref.snapshot(),plan);j.start_session();last=1900100
   for t in range(100,last+100,100):
    q=quote(t);a,e=ref.tick(t,q,lambda:t);final=t==last;j.record_cohort(t,q,a,e,ref.snapshot() if final else None,final)
   self.assertTrue(all(a.position==1 for a in ref.cohorts['five']['accounts'].values()));j.close()
   j=CohortJournal(folder,signature,'production');worker=ActiveProcessor(j,Model(),[0]*3,[1]*3);worker.begin_drain()
   with self.assertRaises(ValueError):worker.close_clean()
   for t in range(last+100,2520100,100):
    q=quote(t);a,e=ref.tick(t,q,lambda:t,allow_new=False);b,f=worker.tick(t,q,lambda:t,True);self.assertEqual(a,b);self.assertEqual(e,f)
    if worker.flat():break
   self.assertTrue(worker.flat());self.assertEqual(ref.snapshot(),worker.engine.snapshot());worker.close_clean()
  db=sqlite3.connect(folder/'paper.sqlite3')
  try:self.assertEqual(db.execute('SELECT count(*) FROM sessions WHERE clean=1').fetchone()[0],1)
  finally:db.close()
if __name__=='__main__':unittest.main()
