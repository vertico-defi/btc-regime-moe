"""Synthetic public-feed diagnostics; no network or market data."""
import asyncio,sys,types,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'gate_moe_forward_expanded/src'))
import public_feed_diagnostics as d
import public_client_diagnostic_candidate as client
class Tests(unittest.TestCase):
 def test_close_reason_cause_and_timing(self):
  exc=RuntimeError('not logged');exc.rcvd=types.SimpleNamespace(code=1006,reason='remote closed');exc.sent=types.SimpleNamespace(code=1011,reason='heartbeat timeout');exc.__cause__=OSError(104,'reset')
  m=d.exception_metadata(exc,'receive');self.assertEqual(m['received_close'],{'code':1006,'reason':'remote closed'});self.assertEqual(m['sent_close']['code'],1011);self.assertEqual(m['underlying_errno'],104)
  self.assertEqual(d.timing(10,9,8,9.9,.2),{'seconds_since_last_valid':1,'seconds_since_last_message':2,'event_loop_delay_ms':100.0,'websocket_reported_ping_latency_ms':200.0})
 def test_sensitive_or_unbounded_reason_is_not_logged(self):
  self.assertTrue(d.safe_reason('token=secret').startswith('[omitted'));self.assertTrue(d.safe_reason('x'*161).startswith('[omitted'))
class Client(unittest.IsolatedAsyncioTestCase):
 async def test_validation_failure_records_phase_and_reconnect(self):
  stop=asyncio.Event();events=[];stats={'accepted':0,'reconnects':0};active={}
  class Socket:
   latency=.01
   async def send(self,x):pass
   async def recv(self):return '{"event":"update"}'
  class Context:
   async def __aenter__(self):return Socket()
   async def __aexit__(self,*args):return False
  class Tape:
   def accept(self,msg,t):raise ValueError('synthetic invalid snapshot')
   def invalidate(self,t):self.invalidated=True
  tape=Tape()
  def sink(e):
   events.append(e)
   if e['event']=='reconnect':stop.set()
  await client.collect(tape,lambda *a,**k:Context(),stop,active,stats,sink)
  self.assertEqual(stats['reconnects'],1);self.assertTrue(tape.invalidated);self.assertEqual(events[-1]['phase'],'snapshot_validation');self.assertEqual(events[-1]['error_type'],'ValueError');self.assertEqual(active,{})
if __name__=='__main__':unittest.main()
