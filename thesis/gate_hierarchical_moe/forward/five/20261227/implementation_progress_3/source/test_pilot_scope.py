"""Synthetic validation that the isolated pilot cannot enroll production."""
import asyncio,json,sys,time,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.append(str(ROOT.parent/'gate_moe_forward_expanded/src'))
from pilot_cohort_journal import PilotCohortJournal
from cohort_loop import run_cohorts
ROSTER=['VOL','NET','FIX','GATE','REG']
class Socket:
 def __init__(self):self.uid=0;self.closed=False
 async def __aenter__(self):return self
 async def __aexit__(self,*args):self.closed=True
 async def send(self,value):pass
 async def recv(self):
  await asyncio.sleep(.02);self.uid+=1;t=time.time_ns()//1000000-1
  return json.dumps({'channel':'spot.order_book','event':'update','result':{'s':'BTC_USDT','l':'5','t':t,'lastUpdateId':self.uid,'bids':[['100','1']],'asks':[['102','2']]}})
class Probe:
 def __init__(self,live):self.live=live
 def read(self):return {'alerts':[],'warnings':[]}
class Models:
 def infer(self,row):raise AssertionError('short mock feed must not warm')
class Tests(unittest.TestCase):
 def test_production_scope_is_unavailable(self):
  with self.assertRaises(ValueError):
   asyncio.run(run_cohorts(ROOT/'pilot'/'no_create',{},'production',{},None,None,None,None,None,None,max_seconds=1,drain_bytes=1))
 def test_unregistered_roster_rejected(self):
  with self.assertRaises(ValueError):PilotCohortJournal(ROOT/'pilot'/'no_create',{'roster':['VOL']},'pilot')
 def test_unbounded_pilot_rejected(self):
  with self.assertRaises(ValueError):
   asyncio.run(run_cohorts(ROOT/'pilot'/'no_create',{},'pilot',{},None,None,None,None,None,None,max_seconds=None,drain_bytes=1))
 def test_pilot_needs_drain_allowance(self):
  with self.assertRaises(ValueError):
   asyncio.run(run_cohorts(ROOT/'pilot'/'no_create',{},'pilot',{},None,None,None,None,None,None,max_seconds=1,drain_bytes=0))
 def test_mock_feed_shutdown_and_restart(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True);name=uuid.uuid4().hex;folder=base/('five_mock_'+name);fake=base/('fake_legacy_'+name);(fake/'paper_state').mkdir(parents=True);(fake/'paper_state/panel.json').write_text('{"missed":0,"reconnects":0}')
  plan={'cohort_id':'five','roster':ROSTER,'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  for _ in range(2):
   sock=Socket();result=asyncio.run(run_cohorts(folder,{'roster':ROSTER},'synthetic',plan,Models(),[0]*3,[1]*3,Probe(fake),lambda *a,**kw:sock,asyncio.Event(),max_seconds=.7,drain_bytes=1));self.assertEqual(result['status'],'synthetic_drained');self.assertTrue(sock.closed);self.assertGreater(result['feed']['accepted'],0)
  import sqlite3
  db=sqlite3.connect(folder/'paper.sqlite3')
  try:self.assertEqual(db.execute('SELECT count(*) FROM sessions WHERE clean=1').fetchone()[0],2)
  finally:db.close()
if __name__=='__main__':unittest.main()
