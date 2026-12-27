import asyncio,json,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cohort_loop import run_cohorts
ROOT=Path(__file__).resolve().parents[1]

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
 def infer(self,row):raise AssertionError('short synthetic run must not become warm')

class CohortLoopTest(unittest.IsolatedAsyncioTestCase):
 async def test_mocked_worker_stays_synthetic_and_closes_reader(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'journal';fake=Path(d)/'fake';(fake/'paper_state').mkdir(parents=True);(fake/'paper_state/panel.json').write_text('{"missed":0,"reconnects":0}');sock=Socket();plan={'cohort_id':'one','roster':['a'],'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
   result=await run_cohorts(folder,{'id':'synthetic-loop'},'synthetic',plan,Models(),[0]*3,[1]*3,Probe(fake),lambda *a,**kw:sock,asyncio.Event(),.4)
   self.assertEqual(result['status'],'synthetic_drained');self.assertTrue(sock.closed);self.assertGreater(result['feed']['accepted'],0);self.assertEqual(json.loads((folder/'panel.json').read_text())['scope'],'SYNTHETIC ONLY')

 async def test_disk_allowance_drains_and_never_arms(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'journal';fake=Path(d)/'fake';(fake/'paper_state').mkdir(parents=True);(fake/'paper_state/panel.json').write_text('{"missed":0,"reconnects":0}');sock=Socket();plan={'cohort_id':'one','roster':['a'],'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
   with patch('cohort_loop.protected_reserve',return_value=10**30):result=await run_cohorts(folder,{'id':'synthetic-disk'},'synthetic',plan,Models(),[0]*3,[1]*3,Probe(fake),lambda *a,**kw:sock,asyncio.Event(),.4)
   panel=json.loads((folder/'panel.json').read_text());self.assertEqual(result['status'],'synthetic_drained');self.assertEqual(panel['risk']['alerts'],['disk_drain_allowance_reached']);self.assertEqual(result['decisions'],0);self.assertTrue(sock.closed)

 async def test_production_requires_disk_drain_allowance(self):
  with self.assertRaisesRegex(ValueError,'positive disk drain allowance'):
   await run_cohorts('/unused',{},'production',{},Models(),[],[],None,None,asyncio.Event())
 async def test_compact_adapter_mock_feed_stops_and_recovers(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'journal';fake=Path(d)/'fake';(fake/'paper_state').mkdir(parents=True);(fake/'paper_state/panel.json').write_text('{"missed":0,"reconnects":0}');plan={'cohort_id':'fixture','roster':['a'],'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
   for _ in range(2):
    sock=Socket();r=await run_cohorts(folder,{'id':'synthetic-compact-loop'},'synthetic',plan,Models(),[0]*3,[1]*3,Probe(fake),lambda *a,**kw:sock,asyncio.Event(),.4,synthetic_compact=True);self.assertEqual(r['status'],'synthetic_drained');self.assertTrue(sock.closed);self.assertGreater(r['feed']['accepted'],0)
   import sqlite3
   db=sqlite3.connect(folder/'compact.sqlite3')
   try:self.assertEqual(db.execute('SELECT count(*) FROM fixture_sessions WHERE clean=1').fetchone()[0],2)
   finally:db.close()
   samples=[json.loads(line) for line in (folder/'storage.jsonl').read_text().splitlines()];self.assertTrue(all(x['pilot_database_bytes']>0 for x in samples))
 async def test_compact_adapter_cannot_be_used_in_production(self):
  with self.assertRaisesRegex(ValueError,'restricted to synthetic'):
   await run_cohorts('/unused',{},'production',{},Models(),[],[],None,None,asyncio.Event(),drain_bytes=1,synthetic_compact=True)
 async def test_compact_panel_advances_during_a_committed_session(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'journal';fake=Path(d)/'fake';(fake/'paper_state').mkdir(parents=True);(fake/'paper_state/panel.json').write_text('{"missed":0,"reconnects":0}');sock=Socket();plan={'cohort_id':'fixture','roster':['a'],'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
   task=asyncio.create_task(run_cohorts(folder,{'id':'synthetic-panel'},'synthetic',plan,Models(),[0]*3,[1]*3,Probe(fake),lambda *a,**kw:sock,asyncio.Event(),2.5,synthetic_compact=True))
   try:
    deadline=time.monotonic()+2
    while not (folder/'panel.json').exists() and time.monotonic()<deadline:await asyncio.sleep(.05)
    panel=json.loads((folder/'panel.json').read_text());self.assertTrue(panel['running']);self.assertEqual(panel['scope'],'SYNTHETIC ONLY');self.assertIsInstance(panel['last_slot_ms'],int)
    self.assertEqual((await task)['status'],'synthetic_drained')
   finally:
    if not task.done():task.cancel()

if __name__=='__main__':unittest.main()
