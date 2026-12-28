"""Connect actual standby journal adoption to the active worker in isolation."""
import asyncio,json,sqlite3,sys,types,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import active_worker as worker
import production_journal as pj
from production_cohort_journal import CohortJournal
from cohort_engine import CohortEngine
from standby_recorder import StandbyRecorder,ROSTER
from active_processor import ActiveProcessor
from test_standby_recorder import Model,quote

class Tests(unittest.IsolatedAsyncioTestCase):
 async def test_adopted_worker_executes_three_joint_decisions_on_one_clock(self):
  asyncio.get_running_loop().slow_callback_duration=10
  root=ROOT/'tmp/synthetic'/('adoption_decisions_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);folder=root/'production/run'
  signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  collector_stop=asyncio.Event();reader=asyncio.create_task(collector_stop.wait());monitor=asyncio.create_task(asyncio.sleep(0));await monitor;stop=asyncio.Event();model=Model()
  clock=[1860000];real_sleep=asyncio.sleep
  def now():return clock[0]
  async def advance(seconds):clock[0]+=round(seconds*1000);await real_sleep(0)
  async def inline(fn,*args):return fn(*args)
  async def close_reader(task,event,active):event.set();await task
  sample={'service_state':'inactive','monitor_count':0,'alerts':['paper_process_unconfirmed','missing_or_stale_panel_stat'],'warnings':[]}
  life=types.SimpleNamespace(scope='synthetic_fixture_only',observe=lambda s:{'phase':'after_retirement','retirement_verified':True,'ownership_verified':True,'successor_heartbeat_fresh':True},assert_owner=lambda:True)
  async def healthy_monitor(probe,risk,state,event,path,lifecycle):
   import time
   filtered,fatal=worker.filter_sample(probe.read(),lifecycle.observe(sample))
   if fatal:raise ValueError('synthetic lifecycle is unhealthy')
   for _ in range(3):state.update(risk.update(time.monotonic(),filtered,(0,0)))
   state['updated_monotonic']=time.monotonic();await event.wait()
  class Tape:
   duplicates=rejected=0
   def at(self,t):
    if model.calls>=3:stop.set()
    return quote(t)
  with patch.object(pj,'ROOT',root):
   j=CohortJournal(folder,signature,'production');session=j.start_session();standby=StandbyRecorder(j,[0]*3,[1]*3);engine=CohortEngine(model,[0]*3,[1]*3)
   try:
    for t in range(100,1860100,100):standby.tick(t,quote(t))
    with patch.object(worker.asyncio,'to_thread',inline):adoption=await worker.prepare_standby_adoption(folder,standby,engine,plan,Tape(),reader,collector_stop,{}, {'accepted':1,'reconnects':0},monitor,types.SimpleNamespace(read=lambda:sample),life)
    with patch.object(worker.asyncio,'to_thread',inline),patch.object(worker.asyncio,'sleep',advance),patch.object(worker,'operational_monitor',healthy_monitor),patch.object(worker,'close_reader',close_reader),patch.object(worker,'protected_reserve',return_value=0),patch.object(worker,'now_ms',side_effect=now),patch.object(worker,'collect',side_effect=AssertionError('a second feed must not start')):
     result=await worker.run_active(folder,signature,model,[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,stop,1,lifecycle=life,adoption=adoption)
    self.assertEqual(result['status'],'active_paper_clean_drain');self.assertEqual(model.calls,3);self.assertEqual(len(engine.cohorts['five']['accounts']),5);self.assertEqual(engine.missed,0)
    import zlib
    db=sqlite3.connect(folder/'paper.sqlite3')
    try:
     actions=[json.loads(zlib.decompress(row[0])) for row in db.execute('SELECT payload FROM decisions ORDER BY t')]
     self.assertEqual(len(actions),3);self.assertTrue(all(a['on_time'] and len(a['predictions'])==5 for a in actions));self.assertEqual([a['timestamp_ms'] for a in actions],[1920000,1980000,2040000]);self.assertEqual(db.execute('SELECT id,clean FROM sessions').fetchall(),[(session,1)])
     first_final=db.execute('SELECT final_checkpoint FROM sessions WHERE id=?',(session,)).fetchone()[0]
    finally:db.close()
    resumed_model=Model();resumed_stop=asyncio.Event()
    class ResumedTape:
     duplicates=rejected=0
     def at(self,t):
      if resumed_model.calls>=1:resumed_stop.set()
      return quote(t)
    async def resumed_reader(tape,connect,event,active,stats,sink):await event.wait()
    with patch.object(worker.asyncio,'to_thread',inline),patch.object(worker.asyncio,'sleep',advance),patch.object(worker,'operational_monitor',healthy_monitor),patch.object(worker,'close_reader',close_reader),patch.object(worker,'protected_reserve',return_value=0),patch.object(worker,'now_ms',side_effect=now),patch.object(worker,'collect',resumed_reader),patch.object(worker,'Tape',ResumedTape):
     resumed=await worker.run_active(folder,signature,resumed_model,[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,resumed_stop,1,lifecycle=life)
    self.assertEqual(resumed['status'],'active_paper_clean_drain');self.assertEqual(resumed_model.calls,1)
    db=sqlite3.connect(folder/'paper.sqlite3')
    try:
     actions=[json.loads(zlib.decompress(row[0])) for row in db.execute('SELECT payload FROM decisions ORDER BY t')]
     self.assertEqual(len(actions),4);self.assertEqual(actions[-1]['timestamp_ms'],2100000);self.assertTrue(actions[-1]['on_time']);self.assertFalse(actions[-1]['state_reset'])
     sessions=db.execute('SELECT id,previous_checkpoint,first_slot,clean FROM sessions').fetchall();self.assertEqual(len(sessions),2)
     second=next(row for row in sessions if row[0]!=session);self.assertEqual(second[1],first_final);self.assertGreater(second[2],first_final);self.assertEqual(second[3],1)
    finally:db.close()
   finally:
    if not reader.done():collector_stop.set();await reader
    try:j.close()
    except Exception:pass
 async def test_ownership_loss_after_arm_leaves_only_recoverable_pending_state(self):
  asyncio.get_running_loop().slow_callback_duration=10
  root=ROOT/'tmp/synthetic'/('adoption_owner_loss_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);folder=root/'production/run'
  signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  stop=asyncio.Event();reader=asyncio.create_task(stop.wait());monitor=asyncio.create_task(asyncio.sleep(0));await monitor
  class Tape:
   def at(self,t):return quote(t)
  async def inline(fn,*args):return fn(*args)
  sample={'service_state':'inactive','monitor_count':0,'alerts':['paper_process_unconfirmed','missing_or_stale_panel_stat'],'warnings':[]}
  checks=iter((True,False));life=types.SimpleNamespace(scope='synthetic_fixture_only',observe=lambda s:{'phase':'after_retirement','retirement_verified':True,'ownership_verified':True,'successor_heartbeat_fresh':True},assert_owner=lambda:next(checks))
  with patch.object(pj,'ROOT',root):
   j=CohortJournal(folder,signature,'production');j.start_session();standby=StandbyRecorder(j,[0]*3,[1]*3);engine=CohortEngine(Model(),[0]*3,[1]*3)
   try:
    for t in range(100,1860100,100):standby.tick(t,quote(t))
    with patch.object(worker.asyncio,'to_thread',inline):
     with self.assertRaisesRegex(RuntimeError,'ownership lost after standby arm'):
      await worker.prepare_standby_adoption(folder,standby,engine,plan,Tape(),reader,stop,{}, {'accepted':1,'reconnects':0},monitor,types.SimpleNamespace(read=lambda:sample),life)
    self.assertEqual(j.restored_cohorts['pending'],{'five':list(ROSTER)});self.assertEqual(j.restored_cohorts['cohorts'],{});self.assertEqual(j.db.execute('SELECT count(*) FROM decisions').fetchone()[0],0);self.assertFalse(reader.done())
   finally:j.close();stop.set();await reader
 async def test_same_journal_session_and_reader_are_transferred_once(self):
  asyncio.get_running_loop().slow_callback_duration=10
  root=ROOT/'tmp/synthetic'/('active_worker_adoption_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);folder=root/'production/run'
  signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  collector_stop=asyncio.Event();old_monitor_stop=asyncio.Event()
  async def reader_loop():await collector_stop.wait()
  async def old_monitor_loop():await old_monitor_stop.wait()
  async def new_monitor(probe,risk,state,stop,path,lifecycle):await stop.wait()
  async def close_reader(task,stop,active):stop.set();await task
  async def inline(fn,*args):return fn(*args)
  class Tape:
   duplicates=rejected=0
   def at(self,t):return quote(t)
  reader=asyncio.create_task(reader_loop());old_monitor=asyncio.create_task(old_monitor_loop());tape=Tape();model=Model()
  sample={'service_state':'inactive','monitor_count':0,'alerts':['paper_process_unconfirmed','missing_or_stale_panel_stat'],'warnings':[]}
  lifecycle=types.SimpleNamespace(scope='synthetic_fixture_only',observe=lambda s:{'phase':'after_retirement','retirement_verified':True,'ownership_verified':True,'successor_heartbeat_fresh':True},assert_owner=lambda:True)
  clock=[1860000]
  def now():clock[0]+=100;return clock[0]
  with patch.object(pj,'ROOT',root):
   journal=CohortJournal(folder,signature,'production');session=journal.start_session();standby=StandbyRecorder(journal,[0]*3,[1]*3);engine=CohortEngine(model,[0]*3,[1]*3)
   try:
    for t in range(100,1860100,100):standby.tick(t,quote(t))
    probe=types.SimpleNamespace(read=lambda:sample);stats={'accepted':7,'reconnects':0}
    with self.assertRaisesRegex(ValueError,'monitor has not stopped'):await worker.prepare_standby_adoption(folder,standby,engine,plan,tape,reader,collector_stop,{},stats,old_monitor,probe,lifecycle)
    self.assertEqual(engine.pending,{});self.assertFalse(reader.done());self.assertEqual(journal.session_id,session)
    old_monitor_stop.set();await old_monitor;stop=asyncio.Event();stop.set()
    bad=types.SimpleNamespace(scope='synthetic_fixture_only',observe=lifecycle.observe,assert_owner=lambda:False)
    with patch.object(worker.asyncio,'to_thread',inline):
     with self.assertRaisesRegex(ValueError,'exclusive ownership'):await worker.prepare_standby_adoption(folder,standby,engine,plan,tape,reader,collector_stop,{},stats,old_monitor,probe,bad)
    self.assertEqual(engine.pending,{})
    with patch.object(worker.asyncio,'to_thread',inline):adoption=await worker.prepare_standby_adoption(folder,standby,engine,plan,tape,reader,collector_stop,{},stats,old_monitor,probe,lifecycle)
    with patch.object(worker.asyncio,'to_thread',inline),patch.object(worker,'operational_monitor',new_monitor),patch.object(worker,'close_reader',close_reader),patch.object(worker,'protected_reserve',return_value=0),patch.object(worker,'now_ms',side_effect=now),patch.object(worker,'collect',side_effect=AssertionError('a second feed must not start')):
     result=await worker.run_active(folder,signature,model,[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,stop,1,lifecycle=lifecycle,adoption=adoption)
    self.assertEqual(result['status'],'active_paper_clean_drain');self.assertTrue(adoption.claimed);self.assertTrue(reader.done())
    with self.assertRaisesRegex(ValueError,'previously claimed'):adoption.claim(folder,signature,model,lifecycle)
    events=[json.loads(line) for line in (folder/'process_events.jsonl').read_text().splitlines()]
    self.assertEqual([x['event'] for x in events],['standby_to_active','loop_exit']);self.assertTrue(events[-1]['normal_drain'])
    db=sqlite3.connect(folder/'paper.sqlite3')
    try:self.assertEqual(db.execute('SELECT count(*) FROM sessions').fetchone()[0],1);self.assertEqual(db.execute('SELECT id,clean FROM sessions').fetchone(),(session,1))
    finally:db.close()
   finally:
    if not reader.done():collector_stop.set();await reader
    if not old_monitor.done():old_monitor_stop.set();await old_monitor
    try:journal.close()
    except Exception:pass

if __name__=='__main__':unittest.main()
