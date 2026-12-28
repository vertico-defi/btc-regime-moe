"""Temporary-service handover into the connected worker with synthetic ticks."""
import asyncio,json,sqlite3,sys,time,types,unittest,uuid,zlib
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import guard4b,service_identity,production_journal as pj,active_worker as worker,standby_transition_worker as transition,production_lifecycle
from original_writer_lease import OriginalWriterLease
from ownership_lock_fixture import FixtureLock
from production_lifecycle import RetirementEvidence,LifecycleCore
from production_cohort_journal import CohortJournal
from standby_recorder import StandbyRecorder,ROSTER
from test_standby_recorder import Model,quote
import test_production_lifecycle as fixtures

class Tests(unittest.IsolatedAsyncioTestCase):
 async def test_real_fixture_service_to_three_connected_synthetic_decisions(self):
  asyncio.get_running_loop().slow_callback_duration=10;f=fixtures.Tests();f.setUp();root=f.root;folder=root/'production/run';f.lease.close();oldlock=FixtureLock(root/'writer.lock');f.service.create();newlease=None
  signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000};model=Model();stop=asyncio.Event();request=asyncio.get_running_loop().create_future();sample={'service_state':'active','monitor_count':1,'alerts':[],'warnings':[]};clock=[1860000];real_sleep=asyncio.sleep;calls={'collect':0,'close':0};life_box=[]
  panels=folder/'panels';panels.mkdir(mode=0o700,parents=True);generation=panels/uuid.uuid4().hex;generation.mkdir(mode=0o700)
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
  def heartbeat(path,pid,ticks,identity):
   try:
    p=json.loads(path.read_text());ident=identity(pid)
    return bool(ident and ident['ticks']==ticks and p.get('scope')=='PAPER ACTIVE' and p.get('running') is True and p.get('writer_pid')==pid and 0<=clock[0]-p['last_slot_ms']<=3000)
   except (OSError,ValueError,TypeError,KeyError):return False
  class FixtureLifecycle(LifecycleCore):scope='synthetic_fixture_only'
  def inactive():
   state=service_identity.unit_state(f.service.unit);service_identity.check_inactive(state,f.service.unit,False,None);return True
  class Tape:
   duplicates=rejected=0
   def at(self,t):
    nonlocal newlease,oldlock
    if t>=1860500 and not request.done():
     f.service.stop();oldlock.close();oldlock=None
     newlease=OriginalWriterLease(root/'writer.lock',inactive,lambda lease:lease.assert_owner() and inactive())
     observe=lambda:service_identity.observe_retired(f.service.unit,root,f.args,newlease,require_disabled=False)
     evidence=RetirementEvidence(newlease,f.dbpath,f.receipt,f.digest,f.interim,f.sources,observe);life=FixtureLifecycle(evidence,generation/'panel.json',guard4b.identity);life_box.append(life)
     sample.update(service_state='inactive',monitor_count=0,alerts=['paper_process_unconfirmed','missing_or_stale_panel_stat']);request.set_result(life)
    if model.calls>=3:stop.set()
    return quote(t)
  try:
   with patch.object(pj,'ROOT',root):
    journal=CohortJournal(folder,signature,'production');prior=journal.start_session();recorder=StandbyRecorder(journal,[0]*3,[1]*3)
    for t in range(100,1860100,100):recorder.tick(t,quote(t))
    journal.end_session(True);journal.close()
    with patch.object(asyncio,'to_thread',inline),patch.object(asyncio,'sleep',advance),patch.object(transition,'Tape',Tape),patch.object(transition,'collect',collect),patch.object(transition,'close_reader',close_reader),patch.object(transition,'operational_monitor',old_monitor),patch.object(transition,'protected_reserve',return_value=0),patch.object(transition,'now_ms',side_effect=now),patch.object(worker,'operational_monitor',new_monitor),patch.object(worker,'close_reader',close_reader),patch.object(worker,'protected_reserve',return_value=0),patch.object(worker,'now_ms',side_effect=now),patch.object(worker,'collect',side_effect=AssertionError('second reader')),patch.object(production_lifecycle,'heartbeat',side_effect=heartbeat):
     result=await asyncio.wait_for(transition.run_transition(folder,signature,model,[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,stop,1,request,plan),timeout=30)
   self.assertEqual(result['status'],'active_paper_clean_drain');self.assertEqual(calls,{'collect':1,'close':1});self.assertTrue(life_box[0].seen);self.assertEqual(model.calls,3);self.assertTrue(newlease.assert_owner());self.assertTrue(inactive())
   db=sqlite3.connect(folder/'paper.sqlite3')
   try:
    sessions=db.execute('SELECT id,clean FROM sessions').fetchall();self.assertEqual(len(sessions),2);self.assertTrue(all(x[1]==1 for x in sessions));self.assertIn(prior,[x[0] for x in sessions]);actions=[json.loads(zlib.decompress(x[0])) for x in db.execute('SELECT payload FROM decisions ORDER BY t')];self.assertEqual(len(actions),3);self.assertTrue(all(x['on_time'] and len(x['predictions'])==5 for x in actions))
   finally:db.close()
   with self.assertRaises(BlockingIOError):FixtureLock(root/'writer.lock')
  finally:
   if oldlock:oldlock.close()
   if newlease:newlease.close()
   f.tearDown()
if __name__=='__main__':unittest.main()
