import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from journal import Journal
from paper_core import Engine

ROOT=Path(__file__).resolve().parents[1]
class Models:
 def infer(self,row):return {'state':[1,0,0,0,0,0],'state_reset':False,'predictions':{'a':{'call':1},'b':{'call':-1}}}
def quote(t):return {'bid':'100','ask':'102','bid_size':'1','ask_size':'2','mid':'101','exchange_ms':t,'receive_ms':t,'id':t}

class Recovery(unittest.TestCase):
 def setUp(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True);self.tmp=tempfile.TemporaryDirectory(dir=base);self.folder=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def warmed(self):
  e=Engine(Models(),['a','b'],[0]*3,[1]*3)
  for t in range(0,1800100,100):action,events=e.tick(t,quote(t),lambda:t)
  return e,action,events
 def test_rolled_back_entry_is_never_filled_after_missed_slot(self):
  e,action,events=self.warmed();j=Journal(self.folder,{'id':'case1'},'synthetic');j.record(1800000,quote(1800000),action,events,e.snapshot(),True)
  a,events=e.tick(1800100,quote(1800100),lambda:1800100);self.assertEqual(sum(v['event']=='entry' for v in events),2)
  j.record(1800100,quote(1800100),a,events,None);j.close()
  j=Journal(self.folder,{'id':'case1'},'synthetic');restored=Engine(Models(),['a','b'],[0]*3,[1]*3,restored=j.restored)
  action,events=restored.tick(1800300,quote(1800300),lambda:1800300);self.assertIsNone(action);self.assertEqual([x['event'] for x in events],['cancel_entry','cancel_entry']);self.assertTrue(all(x.position==0 for x in restored.accounts.values()));self.assertEqual(restored.clock.streak,1)
  j.record(1800300,quote(1800300),action,events,restored.snapshot(),True);self.assertEqual(j.db.execute("SELECT count(*) FROM events WHERE t=1800100").fetchone()[0],0);j.close()
 def test_committed_positions_exit_on_first_valid_recovery_mark(self):
  e,action,events=self.warmed();j=Journal(self.folder,{'id':'case2'},'synthetic');j.record(1800000,quote(1800000),action,events,e.snapshot(),True)
  action,events=e.tick(1800100,quote(1800100),lambda:1800100);j.record(1800100,quote(1800100),action,events,e.snapshot(),True);j.close()
  j=Journal(self.folder,{'id':'case2'},'synthetic');restored=Engine(Models(),['a','b'],[0]*3,[1]*3,restored=j.restored);action,events=restored.tick(1800400,quote(1800400),lambda:1800400)
  self.assertIsNone(action);self.assertEqual([x['event'] for x in events],['gap_start','exit','gap_start','exit']);self.assertEqual([x['reason'] for x in events if x['event']=='exit'],['gap','gap']);self.assertTrue(all(x.position==0 for x in restored.accounts.values()))
  j.record(1800400,quote(1800400),action,events,restored.snapshot(),True);j.close()

if __name__=='__main__':unittest.main()
