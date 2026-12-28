"""Synthetic pending-cohort recovery must never be treated as empty standby."""
import asyncio,json,sqlite3,sys,time,types,unittest,uuid,zlib
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import guard4b,production_journal as pj,standby_transition_worker as transition,active_worker as worker,production_lifecycle
from production_cohort_journal import CohortJournal
from cohort_engine import CohortEngine
from standby_recorder import StandbyRecorder,ROSTER
from active_processor import ActiveProcessor
from test_standby_recorder import Model,quote
from transition_recovery import classify,inspect
import test_production_lifecycle as lifecycle_fixture

class Tests(unittest.IsolatedAsyncioTestCase):
 async def test_pending_arm_recovers_to_single_five_account_cohort(self):
  asyncio.get_running_loop().slow_callback_duration=10;fixture=lifecycle_fixture.Tests();fixture.setUp();root=fixture.root;folder=root/'production/run';signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  clock=[1920000];real_sleep=asyncio.sleep;model=Model();stop=asyncio.Event();sample={'service_state':'inactive','monitor_count':0,'alerts':['paper_process_unconfirmed','missing_or_stale_panel_stat'],'warnings':[]}
  def now():return clock[0]
  async def advance(seconds):clock[0]+=round(seconds*1000);await real_sleep(0)
  async def inline(fn,*args):return fn(*args)
  async def reader(tape,connect,event,active,stats,sink):await event.wait()
  async def close_reader(task,event,active):event.set();await task
  async def monitor(probe,risk,state,event,path,lifecycle):
   while not event.is_set():
    filtered,fatal=worker.filter_sample(probe.read(),lifecycle.observe(sample))
    if fatal:raise ValueError('synthetic lifecycle unhealthy')
    state.update(risk.update(time.monotonic(),filtered,(0,0)));state['updated_monotonic']=time.monotonic()
    if state['allow_new']:await event.wait();return
    await real_sleep(0)
  def heartbeat(path,pid,ticks,identity):
   try:
    p=json.loads(path.read_text());ident=identity(pid)
    return bool(ident and ident['ticks']==ticks and p.get('scope')=='PAPER ACTIVE' and p.get('running') is True and p.get('writer_pid')==pid and 0<=clock[0]-p['last_slot_ms']<=3000)
   except (OSError,ValueError,TypeError,KeyError):return False
  class FixtureLifecycle(production_lifecycle.LifecycleCore):scope='synthetic_fixture_only'
  class Tape:
   duplicates=rejected=0
   def at(self,t):
    if model.calls>=1:stop.set()
    return quote(t)
  try:
   with patch.object(pj,'ROOT',root):
    j=CohortJournal(folder,signature,'production');first=j.start_session();standby=StandbyRecorder(j,[0]*3,[1]*3);engine=CohortEngine(Model(),[0]*3,[1]*3)
    for t in range(100,1860100,100):standby.tick(t,quote(t))
    standby.attach(engine,plan);before=ActiveProcessor.adopt_armed(j,engine)
    for t in range(1860100,1920100,100):before.tick(t,quote(t),lambda:t,False)
    j.close();self.assertEqual(inspect(folder,signature)['status'],'successor_pending_recovery')
    life=FixtureLifecycle(fixture.evidence,folder/'panel.json',guard4b.identity);request=asyncio.get_running_loop().create_future();request.set_result(life)
    with patch.object(asyncio,'to_thread',inline),patch.object(asyncio,'sleep',advance),patch.object(worker,'Tape',Tape),patch.object(worker,'collect',reader),patch.object(worker,'close_reader',close_reader),patch.object(worker,'operational_monitor',monitor),patch.object(worker,'protected_reserve',return_value=0),patch.object(worker,'now_ms',side_effect=now),patch.object(production_lifecycle,'heartbeat',side_effect=heartbeat):
     result=await asyncio.wait_for(transition.run_transition(folder,signature,model,[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,stop,1,request,plan),timeout=30)
    self.assertEqual(result['status'],'active_paper_clean_drain');self.assertEqual(model.calls,1);self.assertEqual(inspect(folder,signature)['status'],'successor_active_recovery')
    db=sqlite3.connect(folder/'paper.sqlite3')
    try:
     sessions=db.execute('SELECT id,previous_checkpoint,clean FROM sessions').fetchall();self.assertEqual(len(sessions),2);self.assertEqual(next(x for x in sessions if x[0]==first)[2],None);second=next(x for x in sessions if x[0]!=first);self.assertEqual(second[1:],(1920000,1))
     actions=[json.loads(zlib.decompress(x[0])) for x in db.execute('SELECT payload FROM decisions ORDER BY t')];self.assertEqual(len(actions),2);self.assertFalse(actions[0]['on_time']);self.assertEqual(actions[0]['enrolled'],[]);self.assertTrue(actions[1]['on_time']);self.assertFalse(actions[1]['state_reset']);self.assertEqual(actions[1]['enrolled'],['five']);self.assertEqual(len(actions[1]['predictions']),5)
    finally:db.close()
  finally:fixture.tearDown()
 async def test_pending_arm_requires_lifecycle_before_any_new_session(self):
  asyncio.get_running_loop().slow_callback_duration=10
  root=ROOT/'tmp/synthetic'/('pending_recovery_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);folder=root/'production/run';signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  async def inline(fn,*args):return fn(*args)
  with patch.object(pj,'ROOT',root):
   journal=CohortJournal(folder,signature,'production');session=journal.start_session();standby=StandbyRecorder(journal,[0]*3,[1]*3);engine=CohortEngine(Model(),[0]*3,[1]*3)
   for t in range(100,1860100,100):standby.tick(t,quote(t))
   self.assertEqual(inspect(folder,signature)['status'],'standby_candidate');standby.attach(engine,plan);journal.close()
   self.assertEqual(inspect(folder,signature)['status'],'successor_pending_recovery')
   with self.assertRaisesRegex(ValueError,'generation mismatch'):inspect(folder,{'schema':'five_production_v1','roster':list(ROSTER),'different':True})
   request=asyncio.get_running_loop().create_future();sample={'service_state':'inactive','monitor_count':0,'alerts':[],'warnings':[]}
   with patch.object(asyncio,'to_thread',inline),patch.object(transition,'collect',side_effect=AssertionError('recovery must not start a feed')):
    with self.assertRaisesRegex(ValueError,'lifecycle is required for recovery'):await transition.run_transition(folder,signature,Model(),[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,asyncio.Event(),1,request,plan)
   db=sqlite3.connect(folder/'paper.sqlite3')
   try:self.assertEqual(db.execute('SELECT id,clean FROM sessions').fetchall(),[(session,None)]);self.assertEqual(db.execute('SELECT count(*) FROM decisions').fetchone()[0],0)
   finally:db.close()
 def test_ambiguous_or_faulted_checkpoint_is_rejected(self):
  base={'timestamp_ms':60000,'missed':0,'decisions':0,'faulted':False,'pending':{},'cohorts':{}}
  self.assertEqual(classify(base,60000),'standby_candidate')
  with self.assertRaises(ValueError):classify({**base,'faulted':True},60000)
  with self.assertRaises(ValueError):classify({**base,'pending':{'five':list(ROSTER)},'cohorts':{'five':{}}},60000)
  with self.assertRaises(ValueError):classify({**base,'decisions':1},60000)

if __name__=='__main__':unittest.main()
