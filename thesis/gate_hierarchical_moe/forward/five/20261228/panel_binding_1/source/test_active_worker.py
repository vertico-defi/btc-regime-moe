"""Synthetic active-loop drain and failure checks; no feed or service."""
import asyncio,sqlite3,sys,tempfile,types,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import active_worker as w
import production_journal as pj
from production_cohort_journal import CohortJournal
from cohort_engine import CohortEngine
from test_production_integration import Model,ROSTER
async def inline(fn,*args):return fn(*args)
def ready():
 sample={'service_state':'inactive','monitor_count':0,'alerts':['paper_process_unconfirmed','missing_or_stale_panel_stat'],'warnings':[]}
 ownership={'phase':'after_retirement','retirement_verified':True,'ownership_verified':True,'successor_heartbeat_fresh':True}
 return types.SimpleNamespace(read=lambda:sample),types.SimpleNamespace(scope='synthetic_fixture_only',observe=lambda x:ownership,assert_owner=lambda:True)
def fixture_folder():
 p=w.ROOT/'tmp/synthetic'/('active_worker_fixture_'+uuid.uuid4().hex);p.mkdir(parents=True);return p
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
  async def monitor(probe,risk,state,stop,folder,lifecycle):await stop.wait()
  async def close_reader(task,stop,active):stop.set();await task
  async def run(folder):
   stop=asyncio.Event();stop.set();probe,lifecycle=ready()
   with patch.object(w.asyncio,'to_thread',inline),patch.object(w,'CohortJournal',Journal),patch.object(w,'ActiveProcessor',Processor),patch.object(w,'Tape',Tape),patch.object(w,'collect',collect),patch.object(w,'operational_monitor',monitor),patch.object(w,'close_reader',close_reader),patch.object(w,'protected_reserve',return_value=0),patch.object(w,'append_event',side_effect=lambda f,n,e:events.append(e)),patch.object(w,'panel',side_effect=lambda f,v:panels.append(v)):
    return await w.run_active(folder,{},None,None,None,probe,None,stop,1,lifecycle=lifecycle)
  td=fixture_folder()
  if fail_close:
   with self.assertRaisesRegex(RuntimeError,'synthetic close failure'):await run(td)
  else:self.assertEqual((await run(td))['status'],'active_paper_clean_drain')
  self.assertEqual(instances[0].calls,[(True,False)]);self.assertTrue(instances[0].j.closed);self.assertEqual(events[-1]['normal_drain'],not fail_close)
  if fail_close:self.assertFalse(any(x.get('normal_drain') for x in panels))
 async def test_flat_graceful_stop_disables_admission(self):await self.exercise(False)
 async def test_close_failure_never_claims_clean_exit(self):await self.exercise(True)
 async def test_actual_journal_restore_persist_and_clean_drain(self):
  root=w.ROOT/'tmp/synthetic'/('active_loop_'+uuid.uuid4().hex);root.mkdir(parents=True);folder=root/'production/run';signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  async def collect(tape,connect,stop,active,stats,sink):await stop.wait()
  async def monitor(probe,risk,state,stop,folder,lifecycle):await stop.wait()
  async def close_reader(task,stop,active):stop.set();await task
  with patch.object(pj,'ROOT',root):
   j=CohortJournal(folder,signature,'production');engine=CohortEngine(Model(),[0]*3,[1]*3);engine.arm('five',ROSTER);j.record_arm(engine.snapshot(),plan);j.close()
   stop=asyncio.Event();stop.set();probe,lifecycle=ready()
   with patch.object(w.asyncio,'to_thread',inline),patch.object(w,'collect',collect),patch.object(w,'operational_monitor',monitor),patch.object(w,'close_reader',close_reader),patch.object(w,'protected_reserve',return_value=0):
    result=await w.run_active(folder,signature,Model(),[0]*3,[1]*3,probe,None,stop,1,lifecycle=lifecycle)
   self.assertEqual(result['status'],'active_paper_clean_drain');db=sqlite3.connect(folder/'paper.sqlite3')
   try:self.assertEqual(db.execute('SELECT count(*) FROM sessions WHERE clean=1').fetchone()[0],1);self.assertEqual(db.execute('SELECT count(*) FROM ticks').fetchone()[0],1)
   finally:db.close()
 async def test_pre_retirement_cannot_open_journal(self):
  probe,lifecycle=ready();lifecycle.observe=lambda s:{'phase':'before_retirement','retirement_verified':False,'ownership_verified':False,'successor_heartbeat_fresh':True};folder=fixture_folder()
  with patch.object(w.asyncio,'to_thread',inline),patch.object(w,'CohortJournal') as journal:
   with self.assertRaisesRegex(ValueError,'preflight failed'):await w.run_active(folder,{},None,None,None,probe,None,asyncio.Event(),1,lifecycle=lifecycle)
   journal.assert_not_called()
 async def test_missing_exclusive_ownership_cannot_open_journal(self):
  probe,lifecycle=ready();lifecycle.assert_owner=lambda:False;folder=fixture_folder()
  with patch.object(w.asyncio,'to_thread',inline),patch.object(w,'CohortJournal') as journal:
   with self.assertRaisesRegex(ValueError,'exclusive ownership'):await w.run_active(folder,{},None,None,None,probe,None,asyncio.Event(),1,lifecycle=lifecycle)
   journal.assert_not_called()
 async def test_nonfixture_path_cannot_open_journal(self):
  probe,lifecycle=ready()
  with patch.object(w,'CohortJournal') as journal:
   with self.assertRaisesRegex(ValueError,'only isolated synthetic'):await w.run_active('/tmp/not-a-fixture',{},None,None,None,probe,None,asyncio.Event(),1,lifecycle=lifecycle)
   journal.assert_not_called()
 async def test_unbound_or_nonprivate_generation_cannot_open_journal(self):
  folder=fixture_folder();panels=folder/'panels';panels.mkdir(mode=0o700);generation=panels/'candidate';generation.mkdir(mode=0o700);probe,lifecycle=ready();lifecycle.panel=panels/'different'/'panel.json'
  with patch.object(w,'CohortJournal') as journal:
   with self.assertRaisesRegex(ValueError,'does not match authenticated lifecycle'):await w.run_active(folder,{},None,None,None,probe,None,asyncio.Event(),1,lifecycle=lifecycle,panel_folder=generation)
   lifecycle.panel=generation/'panel.json';generation.chmod(0o755)
   with self.assertRaisesRegex(ValueError,'unbound active panel generation'):await w.run_active(folder,{},None,None,None,probe,None,asyncio.Event(),1,lifecycle=lifecycle,panel_folder=generation)
   journal.assert_not_called()
 async def test_default_panel_must_match_authenticated_lifecycle(self):
  folder=fixture_folder();probe,lifecycle=ready();lifecycle.panel=folder/'unrelated.json'
  with patch.object(w,'CohortJournal') as journal:
   with self.assertRaisesRegex(ValueError,'does not match authenticated lifecycle'):await w.run_active(folder,{},None,None,None,probe,None,asyncio.Event(),1,lifecycle=lifecycle)
   journal.assert_not_called()
 async def test_production_scope_is_not_enabled_without_controller(self):
  probe,lifecycle=ready();lifecycle.scope='production_unenabled';folder=fixture_folder()
  with patch.object(w,'CohortJournal') as journal:
   with self.assertRaisesRegex(ValueError,'only isolated synthetic'):await w.run_active(folder,{},None,None,None,probe,None,asyncio.Event(),1,lifecycle=lifecycle)
   journal.assert_not_called()
 async def test_ownership_loss_stops_before_account_tick(self):
  probe,lifecycle=ready();calls=iter((True,False));lifecycle.assert_owner=lambda:next(calls);events=[];processors=[]
  class Journal:
   def __init__(self,*args):self.last=None;self.session_id='synthetic'
   def close(self):pass
  class Processor:
   def __init__(self,*args):self.ticked=False;self.aborted=False;processors.append(self)
   def tick(self,*args,**kwargs):self.ticked=True
   def abort(self):self.aborted=True
  async def collect(tape,connect,stop,active,stats,sink):await stop.wait()
  async def monitor(probe,risk,state,stop,folder,lifecycle):await stop.wait()
  async def close_reader(task,stop,active):stop.set();await task
  td=fixture_folder()
  with patch.object(w.asyncio,'to_thread',inline),patch.object(w,'CohortJournal',Journal),patch.object(w,'ActiveProcessor',Processor),patch.object(w,'collect',collect),patch.object(w,'operational_monitor',monitor),patch.object(w,'close_reader',close_reader),patch.object(w,'protected_reserve',return_value=0),patch.object(w,'append_event',side_effect=lambda f,n,e:events.append(e)):
   with self.assertRaisesRegex(RuntimeError,'ownership lost'):await w.run_active(td,{},None,None,None,probe,None,asyncio.Event(),1,lifecycle=lifecycle)
  self.assertFalse(processors[0].ticked);self.assertTrue(processors[0].aborted);self.assertFalse(events[-1]['normal_drain'])
if __name__=='__main__':unittest.main()
