"""Exercise the connected fixture loop with one clock, journal and reader."""
import asyncio,json,sqlite3,sys,time,types,unittest,uuid,zlib
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import guard4b,production_journal as pj,active_worker as worker,standby_transition_worker as transition,production_lifecycle
from production_cohort_journal import CohortJournal
from standby_recorder import StandbyRecorder,ROSTER
from test_standby_recorder import Model,quote
import test_production_lifecycle as lifecycle_fixture

class Tests(unittest.IsolatedAsyncioTestCase):
 async def test_standby_loop_handover_preserves_reader_and_journal(self):
  asyncio.get_running_loop().slow_callback_duration=10;fixture=lifecycle_fixture.Tests();fixture.setUp();root=fixture.root;folder=root/'production/run'
  signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000};model=Model();stop=asyncio.Event();request=asyncio.get_running_loop().create_future();sample={'service_state':'active','monitor_count':1,'alerts':[],'warnings':[]};clock=[1860000];real_sleep=asyncio.sleep;calls={'collect':0,'close':0}
  def now():return clock[0]
  async def advance(seconds):clock[0]+=round(seconds*1000);await real_sleep(0)
  async def inline(fn,*args):return fn(*args)
  async def collect(tape,connect,event,active,stats,sink):calls['collect']+=1;await event.wait()
  async def close_reader(task,event,active):calls['close']+=1;event.set();await task
  async def old_monitor(probe,risk,state,event,path):state.update(allow_new=False,draining=False,alerts=[],updated_monotonic=time.monotonic());await event.wait()
  async def new_monitor(probe,risk,state,event,path,lifecycle):
   while not event.is_set():
    filtered,fatal=worker.filter_sample(probe.read(),lifecycle.observe(sample))
    if fatal:raise ValueError('synthetic lifecycle unhealthy')
    state.update(risk.update(time.monotonic(),filtered,(0,0)));state['updated_monotonic']=time.monotonic()
    if state['allow_new']:await event.wait();return
    await real_sleep(0)
  def synthetic_heartbeat(path,pid,ticks,identity):
   try:
    p=json.loads(path.read_text());ident=identity(pid)
    return bool(ident and ident['ticks']==ticks and p.get('scope')=='PAPER ACTIVE' and p.get('running') is True and p.get('writer_pid')==pid and 0<=clock[0]-p['last_slot_ms']<=3000)
   except (OSError,ValueError,TypeError,KeyError):return False
  def synthetic_standby(path,pid,ticks):
   try:
    p=json.loads(path.read_text());return p.get('scope')=='DATA-ONLY STANDBY' and p.get('running') is True and p.get('writer_pid')==pid and p.get('ready') is True and p.get('accounts')==0 and 0<=clock[0]-p['last_slot_ms']<=3000
   except (OSError,ValueError,TypeError,KeyError):return False
  class FixtureLifecycle(production_lifecycle.LifecycleCore):scope='synthetic_fixture_only'
  panels=folder/'panels';panels.mkdir(mode=0o700,parents=True);generation=panels/uuid.uuid4().hex;generation.mkdir(mode=0o700)
  life=FixtureLifecycle(fixture.evidence,generation/'panel.json',guard4b.identity)
  class Tape:
   duplicates=rejected=0
   def at(self,t):
    if t>=1860500 and not request.done():sample.update(service_state='inactive',monitor_count=0,alerts=['paper_process_unconfirmed','missing_or_stale_panel_stat']);request.set_result(life)
    if model.calls>=3:stop.set()
    return quote(t)
  try:
   with patch.object(pj,'ROOT',root):
    journal=CohortJournal(folder,signature,'production');first=journal.start_session();recorder=StandbyRecorder(journal,[0]*3,[1]*3)
    for t in range(100,1860100,100):recorder.tick(t,quote(t))
    journal.end_session(True);journal.close()
    with patch.object(asyncio,'to_thread',inline),patch.object(asyncio,'sleep',advance),patch.object(transition,'Tape',Tape),patch.object(transition,'collect',collect),patch.object(transition,'close_reader',close_reader),patch.object(transition,'operational_monitor',old_monitor),patch.object(transition,'protected_reserve',return_value=0),patch.object(transition,'now_ms',side_effect=now),patch.object(worker,'operational_monitor',new_monitor),patch.object(worker,'close_reader',close_reader),patch.object(worker,'protected_reserve',return_value=0),patch.object(worker,'now_ms',side_effect=now),patch.object(worker,'collect',side_effect=AssertionError('a second reader must not start')),patch.object(production_lifecycle,'heartbeat',side_effect=synthetic_heartbeat):
     result=await asyncio.wait_for(transition.run_transition(folder,signature,model,[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,stop,1,request,plan),timeout=30)
    self.assertEqual(result['status'],'active_paper_clean_drain');self.assertEqual(calls,{'collect':1,'close':1});self.assertTrue(life.seen);self.assertEqual(model.calls,3)
    db=sqlite3.connect(folder/'paper.sqlite3')
    try:
     sessions=db.execute('SELECT id,previous_checkpoint,first_slot,clean FROM sessions').fetchall();self.assertEqual(len(sessions),2);second=next(x for x in sessions if x[0]!=first);self.assertEqual(second[1],1860000);self.assertEqual(second[3],1)
     actions=[json.loads(zlib.decompress(x[0])) for x in db.execute('SELECT payload FROM decisions ORDER BY t')];self.assertEqual(len(actions),3);self.assertTrue(all(x['on_time'] and len(x['predictions'])==5 for x in actions))
    finally:db.close()
    events=[json.loads(line) for line in (folder/'process_events.jsonl').read_text().splitlines()];self.assertEqual([x['event'] for x in events],['start','standby_to_active','loop_exit']);self.assertEqual(events[0]['session_id'],events[-1]['session_id'])
    pending_request=asyncio.get_running_loop().create_future()
    with patch.object(asyncio,'to_thread',inline):
     with self.assertRaisesRegex(ValueError,'lifecycle is required for recovery'):await transition.run_transition(folder,signature,Model(),[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,asyncio.Event(),1,pending_request,plan)
    old_panel=(generation/'panel.json').read_bytes();standby_panel=(folder/'panel.json').read_bytes()
    stale=FixtureLifecycle(fixture.evidence,generation/'panel.json',guard4b.identity);stale_request=asyncio.get_running_loop().create_future();stale_request.set_result(stale)
    with patch.object(asyncio,'to_thread',inline),patch.object(production_lifecycle,'heartbeat',side_effect=synthetic_heartbeat):
     with self.assertRaisesRegex(ValueError,'preflight failed'):await transition.run_transition(folder,signature,Model(),[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,asyncio.Event(),1,stale_request,plan)
    db=sqlite3.connect(folder/'paper.sqlite3')
    try:self.assertEqual(db.execute('SELECT count(*) FROM sessions').fetchone()[0],2)
    finally:db.close()
    generation2=panels/uuid.uuid4().hex;generation2.mkdir(mode=0o700);resumed=Model();stop2=asyncio.Event();life2=FixtureLifecycle(fixture.evidence,generation2/'panel.json',guard4b.identity);request2=asyncio.get_running_loop().create_future();request2.set_result(life2)
    class RecoveryTape:
     duplicates=rejected=0
     def at(self,t):
      if resumed.calls>=1:stop2.set()
      return quote(t)
    with patch.object(asyncio,'to_thread',inline),patch.object(asyncio,'sleep',advance),patch.object(worker,'Tape',RecoveryTape),patch.object(worker,'collect',collect),patch.object(worker,'close_reader',close_reader),patch.object(worker,'operational_monitor',new_monitor),patch.object(worker,'protected_reserve',return_value=0),patch.object(worker,'now_ms',side_effect=now),patch.object(production_lifecycle,'heartbeat',side_effect=synthetic_heartbeat):
     recovered=await asyncio.wait_for(transition.run_transition(folder,signature,resumed,[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,stop2,1,request2,plan),timeout=30)
    self.assertEqual(recovered['status'],'active_paper_clean_drain');self.assertEqual(calls,{'collect':2,'close':2});self.assertEqual(resumed.calls,1);self.assertEqual((generation/'panel.json').read_bytes(),old_panel);self.assertEqual((folder/'panel.json').read_bytes(),standby_panel);self.assertTrue((generation2/'panel.json').is_file())
    db=sqlite3.connect(folder/'paper.sqlite3')
    try:
     sessions=db.execute('SELECT id,previous_checkpoint,clean FROM sessions').fetchall();self.assertEqual(len(sessions),3);self.assertTrue(all(x[2]==1 for x in sessions));actions=[json.loads(zlib.decompress(x[0])) for x in db.execute('SELECT payload FROM decisions ORDER BY t')];self.assertEqual(len(actions),4);self.assertTrue(actions[-1]['on_time']);self.assertFalse(actions[-1]['state_reset'])
    finally:db.close()
  finally:fixture.tearDown()

if __name__=='__main__':unittest.main()
