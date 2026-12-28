"""Exercise actual fixture service, held lease and adopted active worker together."""
import asyncio,hashlib,json,subprocess,sys,time,types,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import guard4b,production_journal as pj,active_worker as worker
from systemd_service_fixture import FixtureService
from cooperative_lease_fixture import Lease
from production_lifecycle import LifecycleCore
from test_production_lifecycle import build_evidence
from production_cohort_journal import CohortJournal
from standby_recorder import StandbyRecorder,ROSTER
from cohort_engine import CohortEngine
from active_processor import ActiveProcessor
from test_standby_recorder import Model,quote

class Tests(unittest.IsolatedAsyncioTestCase):
 async def test_stopped_fixture_service_to_same_session_active_heartbeat(self):
  asyncio.get_running_loop().slow_callback_duration=10
  root=ROOT/'tmp/synthetic'/('service_adoption_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);lockpath=root/'writer.lock';lockpath.write_text('synthetic only\n');events=root/'writer_events.jsonl';folder=root/'production/run';service=FixtureService();lease=None
  collector_stop=asyncio.Event();old_monitor_stop=asyncio.Event()
  async def reader_loop():await collector_stop.wait()
  async def old_monitor_loop():await old_monitor_stop.wait()
  async def close_reader(task,stop,active):stop.set();await task
  class Tape:
   duplicates=rejected=0
   def at(self,t):return quote(t)
  reader=asyncio.create_task(reader_loop());old_monitor=asyncio.create_task(old_monitor_loop());journal=None;watcher=None
  signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  sample={'service_state':'inactive','monitor_count':0,'alerts':['paper_process_unconfirmed','missing_or_stale_panel_stat'],'warnings':[]}
  def actual_state():
   p=subprocess.run(['systemctl','--user','show',service.unit,'-p','LoadState','-p','ActiveState','-p','MainPID'],capture_output=True,text=True,timeout=5)
   data=dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
   if data.get('ActiveState')=='inactive' and data.get('MainPID','0')=='0':return {'service_state':'inactive','monitor_count':0}
   if data.get('ActiveState')=='active' and int(data.get('MainPID','0'))>0:return {'service_state':'active','monitor_count':1}
   raise ValueError('fixture service identity unconfirmed')
  try:
   p=subprocess.run(['systemd-run','--user','--quiet','--unit',service.unit,'--description',service.description,'--property=Restart=no','--property=Nice=15','--property=IOSchedulingClass=idle','--property=RuntimeMaxSec=60','--working-directory='+str(root),sys.executable,'-I','-B',str(HERE/'synthetic_lock_writer.py'),str(root)],capture_output=True,text=True,timeout=10)
   if p.returncode:raise RuntimeError('fixture writer launch failed: '+p.stderr[-300:])
   service.created=True
   for _ in range(100):
    rows=[json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    if rows:break
    await asyncio.sleep(.05)
   self.assertEqual(rows[-1]['status'],'acquired');self.assertEqual(actual_state()['service_state'],'active')
   with patch.object(pj,'ROOT',root):
    journal=CohortJournal(folder,signature,'production');session=journal.start_session();standby=StandbyRecorder(journal,[0]*3,[1]*3);model=Model();engine=CohortEngine(model,[0]*3,[1]*3)
    for t in range(100,1860100,100):standby.tick(t,quote(t))
    self.assertTrue(standby.clock.ready());self.assertEqual(actual_state()['service_state'],'active')
    service.stop();self.assertEqual(actual_state()['service_state'],'inactive')
    rows=[json.loads(line) for line in events.read_text().splitlines()];self.assertEqual(rows[-1]['status'],'stopped')
    st=lockpath.stat();receipt={'scope':'synthetic_only','status':'retirement_verified','lock_device':st.st_dev,'lock_inode':st.st_ino};raw=json.dumps(receipt,sort_keys=True).encode();(root/'retirement.json').write_bytes(raw);digest=hashlib.sha256(raw).hexdigest()
    lease=Lease(lockpath,lambda:hashlib.sha256((root/'retirement.json').read_bytes()).hexdigest()==digest,actual_state)
    evidence=build_evidence(root,service,lease,(str(HERE/'synthetic_lock_writer.py'),str(root)))['evidence']
    class FixtureLifecycle(LifecycleCore):scope='synthetic_fixture_only'
    life=FixtureLifecycle(evidence,folder/'panel.json',guard4b.identity);self.assertTrue(life.assert_owner())
    old_monitor_stop.set();await old_monitor
    adoption=await worker.prepare_standby_adoption(folder,standby,engine,plan,Tape(),reader,collector_stop,{}, {'accepted':1,'reconnects':0},old_monitor,types.SimpleNamespace(read=lambda:sample),life);stop=asyncio.Event()
    async def observe_heartbeat():
     for _ in range(100):
      await asyncio.sleep(.05)
      if (await asyncio.to_thread(life.observe,sample))['successor_heartbeat_fresh']:stop.set();return
     raise RuntimeError('actual synthetic active heartbeat not observed')
    watcher=asyncio.create_task(observe_heartbeat())
    with patch.object(worker,'close_reader',close_reader),patch.object(worker,'protected_reserve',return_value=0),patch.object(worker,'collect',side_effect=AssertionError('a second feed must not start')):
     result=await worker.run_active(folder,signature,model,[0]*3,[1]*3,types.SimpleNamespace(read=lambda:sample),None,stop,1,lifecycle=life,adoption=adoption,max_seconds=8)
    await watcher;self.assertEqual(result['status'],'active_paper_clean_drain');self.assertTrue(life.seen);self.assertTrue(reader.done());self.assertTrue(lease.assert_owner());self.assertEqual(actual_state()['service_state'],'inactive')
    import sqlite3
    db=sqlite3.connect(folder/'paper.sqlite3')
    try:self.assertEqual(db.execute('SELECT id,clean FROM sessions').fetchall(),[(session,1)])
    finally:db.close()
  finally:
   if watcher and not watcher.done():watcher.cancel();await asyncio.gather(watcher,return_exceptions=True)
   if not reader.done():collector_stop.set();await reader
   if not old_monitor.done():old_monitor_stop.set();await old_monitor
   if journal:
    try:journal.close()
    except Exception:pass
   if lease:lease.close()
   if service.created:service.stop()

if __name__=='__main__':unittest.main()
