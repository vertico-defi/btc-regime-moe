"""Synthetic active-loop drain and failure checks; no feed or service."""
import asyncio,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import active_worker as w
class Tests(unittest.IsolatedAsyncioTestCase):
 async def exercise(self,fail_close):
  events=[];panels=[];instances=[]
  class Journal:
   def __init__(self,*args):self.last=None;self.session_id='synthetic';self.closed=False
   def close(self):self.closed=True
  class Processor:
   def __init__(self,j,*args):self.j=j;self.engine=types.SimpleNamespace(cohorts={},missed=0,decisions=0,faulted=False);self.drain=False;self.calls=[];instances.append(self)
   def begin_drain(self):self.drain=True
   def tick(self,t,q,wall,allow_new):self.calls.append((self.drain,allow_new))
   def flat(self):return True
   def close_clean(self):
    if fail_close:raise RuntimeError('synthetic close failure')
    self.j.close()
   def abort(self):self.j.close()
  class Tape:
   duplicates=rejected=0
   def at(self,t):return None
  async def collect(tape,connect,stop,active,stats,sink):await stop.wait()
  async def monitor(probe,risk,state,stop,folder):await stop.wait()
  async def close_reader(task,stop,active):stop.set();await task
  async def run(folder):
   stop=asyncio.Event();stop.set()
   with patch.object(w,'CohortJournal',Journal),patch.object(w,'ActiveProcessor',Processor),patch.object(w,'Tape',Tape),patch.object(w,'collect',collect),patch.object(w,'operational_monitor',monitor),patch.object(w,'close_reader',close_reader),patch.object(w,'protected_reserve',return_value=0),patch.object(w,'append_event',side_effect=lambda f,n,e:events.append(e)),patch.object(w,'panel',side_effect=lambda f,v:panels.append(v)):
    return await w.run_active(folder,{},None,None,None,None,None,stop,1)
  with tempfile.TemporaryDirectory() as td:
   if fail_close:
    with self.assertRaisesRegex(RuntimeError,'synthetic close failure'):await run(Path(td))
   else:self.assertEqual((await run(Path(td)))['status'],'active_paper_clean_drain')
  self.assertEqual(instances[0].calls,[(True,False)]);self.assertTrue(instances[0].j.closed);self.assertEqual(events[-1]['normal_drain'],not fail_close)
  if fail_close:self.assertFalse(any(x.get('normal_drain') for x in panels))
 async def test_flat_graceful_stop_disables_admission(self):await self.exercise(False)
 async def test_close_failure_never_claims_clean_exit(self):await self.exercise(True)
if __name__=='__main__':unittest.main()
