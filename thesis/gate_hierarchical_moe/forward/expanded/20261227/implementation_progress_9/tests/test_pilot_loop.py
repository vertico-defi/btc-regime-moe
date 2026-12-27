import asyncio,json,sqlite3,sys,tempfile,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from pilot_loop import run_pilot
ROOT=Path(__file__).resolve().parents[1]

class Socket:
 def __init__(self):self.uid=0;self.closed=False
 async def __aenter__(self):return self
 async def __aexit__(self,*args):self.closed=True
 async def send(self,s):self.subscription=json.loads(s)
 async def recv(self):
  await asyncio.sleep(.02);self.uid+=1;t=time.time_ns()//1000000-1
  return json.dumps({'channel':'spot.order_book','event':'update','result':{'s':'BTC_USDT','l':'5','t':t,'lastUpdateId':self.uid,'bids':[['100','1']],'asks':[['102','2']]}})
class Probe:
 def __init__(self,live):self.live=live
 def read(self):return {'alerts':[],'warnings':[]}
class Models:
 def infer(self,row):raise AssertionError('short synthetic run must not become warm')

class PilotTest(unittest.IsolatedAsyncioTestCase):
 async def test_short_mocked_pilot_cleanly_stops_own_reader(self):
  base=ROOT/'pilot';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'journal';fake=Path(d)/'fake';(fake/'paper_state').mkdir(parents=True);(fake/'paper_state/panel.json').write_text('{"missed":0,"reconnects":0}')
   sock=Socket();result=await run_pilot(folder,{'id':'synthetic-mock'},Models(),['a'],[0]*3,[1]*3,Probe(fake),lambda *a,**kw:sock,asyncio.Event(),.4,1024)
   self.assertEqual(result['status'],'pilot_drained');self.assertTrue(sock.closed);self.assertGreater(result['feed']['accepted'],0);self.assertEqual(result['decisions'],0)
   self.assertTrue((folder/'operational_health.jsonl').is_file());self.assertTrue((folder/'storage.jsonl').is_file());self.assertTrue((folder/'feed_events.jsonl').is_file());self.assertTrue((folder/'process_events.jsonl').is_file())
   self.assertEqual(sock.subscription['payload'],['BTC_USDT','5','100ms'])
   db=sqlite3.connect(folder/'paper.sqlite3')
   try:
    row=db.execute('SELECT first_slot,final_checkpoint,clean FROM sessions').fetchone();self.assertIsNotNone(row[0]);self.assertEqual(row[1],result['last_timestamp_ms']);self.assertEqual(row[2],1)
   finally:db.close()

if __name__=='__main__':unittest.main()
