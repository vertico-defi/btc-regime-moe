import sqlite3,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from journal import Journal
from paper_core import Engine
from verify_pilot_replay import verify
ROOT=Path(__file__).resolve().parents[1]

class Models:
 def infer(self,row):return {'state':[1,0,0,0,0,0],'state_reset':False,'predictions':{'a':{'call':0},'b':{'call':0}}}
def quote(t):return {'bid':'100','ask':'102','bid_size':'1','ask_size':'2','mid':'101','exchange_ms':t,'receive_ms':t,'id':t}

class PilotReplayTest(unittest.TestCase):
 def test_three_minutes_are_replayed_and_corruption_is_detected(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d);e=Engine(Models(),['a','b'],[0]*3,[1]*3);j=Journal(folder,{'id':'synthetic-verifier'},'synthetic');j.start_session()
   for t in range(0,1920100,100):
    q=quote(t);action,events=e.tick(t,q,lambda:t);flush=bool(action or events or t%1000==0);j.record(t,q,action,events,e.snapshot() if flush else None,flush)
   j.flush(e.snapshot());j.end_session(True);j.close()
   result=verify(folder,(Models(),['a','b'],[0]*3,[1]*3));self.assertEqual(result['status'],'synthetic_journal_self_replay_only');self.assertEqual(result['on_time_batches'],3)
   db=sqlite3.connect(folder/'paper.sqlite3');db.execute("UPDATE ticks SET ask='99' WHERE t=0");db.commit();db.close()
   with self.assertRaises(ValueError):verify(folder,(Models(),['a','b'],[0]*3,[1]*3))

if __name__=='__main__':unittest.main()
