"""Synthetic socket and journal lifecycle; never opens public network."""
import asyncio,json,sqlite3,sys,time,types,unittest,uuid,zlib
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import production_journal as pj
from standby_worker import run_standby
class Socket:
 def __init__(self):self.uid=0;self.closed=False
 async def __aenter__(self):return self
 async def __aexit__(self,*args):self.closed=True
 async def send(self,value):pass
 async def recv(self):
  await asyncio.sleep(.02);self.uid+=1;t=time.time_ns()//1000000-1
  return json.dumps({'channel':'spot.order_book','event':'update','result':{'s':'BTC_USDT','l':'5','t':t,'lastUpdateId':self.uid,'bids':[['99','1']],'asks':[['101','1']]}})
class Probe:
 def __init__(self,live):self.live=live
 def read(self):return {'alerts':[],'warnings':[]}
class Model:
 def __init__(self):self.hmm=types.SimpleNamespace(t=None,q=None)
 def infer(self,row):raise AssertionError('standby must not run a model')
class Tests(unittest.TestCase):
 def test_fake_feed_shutdown_restart_and_no_accounts(self):
  root=ROOT/'tmp/synthetic'/('standby_worker_'+uuid.uuid4().hex);root.mkdir(parents=True);(root/'SYNTHETIC_ONLY.txt').write_text('Synthetic socket and journal; no live feed.\n');folder=root/'production/run';fake=root/'legacy';(fake/'paper_state').mkdir(parents=True);(fake/'paper_state/panel.json').write_text('{"missed":0,"reconnects":0}');sig={'schema':'five_production_v1','roster':['VOL','NET','FIX','GATE','REG']}
  with patch.object(pj,'ROOT',root):
   for _ in range(2):
    sock=Socket();result=asyncio.run(run_standby(folder,sig,Model(),[0]*3,[1]*3,Probe(fake),lambda *a,**kw:sock,asyncio.Event(),1,max_seconds=.9));self.assertEqual(result['status'],'standby_stopped');self.assertEqual(result['accounts'],0);self.assertGreater(result['accepted_messages'],0);self.assertTrue(sock.closed)
  db=sqlite3.connect(folder/'paper.sqlite3')
  try:
   self.assertEqual(db.execute('SELECT count(*) FROM sessions WHERE clean=1').fetchone()[0],2);self.assertEqual(db.execute('SELECT count(*) FROM decisions').fetchone()[0],0);self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone()[0],0);checkpoint=json.loads(zlib.decompress(db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]));self.assertEqual(checkpoint['accounts'],{});self.assertEqual(checkpoint['cohort_index'],{})
  finally:db.close()
if __name__=='__main__':unittest.main()
