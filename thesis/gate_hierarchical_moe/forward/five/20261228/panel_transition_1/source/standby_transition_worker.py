"""Connected standby-to-active loop, restricted to isolated fixtures.

No live launcher, service control, publisher resolution or transition
authorization is provided. Production scope remains deliberately disabled.
"""
import asyncio,os,shutil,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.append(str(ROOT.parent/'gate_moe_forward_expanded/src'))
from active_worker import prepare_standby_adoption,run_active
from production_cohort_journal import CohortJournal
from standby_recorder import StandbyRecorder
from book import Tape
from public_client import collect,close_reader,now_ms
from pilot_loop import append_event,operational_monitor
from live_risk import LiveRisk
from cohort_loop import panel
from storage_monitor import protected_reserve
from transition_recovery import inspect as inspect_recovery

async def run_transition(folder,signature,models,mean,std,probe,connect,stop,drain_bytes,request,plan,*,max_seconds=None):
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if base not in folder.parents or folder.resolve()!=folder or folder.is_symlink():raise ValueError('only isolated synthetic transition is currently verified')
 if type(drain_bytes) is not int or drain_bytes<=0 or not isinstance(request,asyncio.Future) or (max_seconds is not None and (type(max_seconds) not in (int,float) or max_seconds<=0)):raise ValueError('invalid transition inputs')
 sample=await asyncio.to_thread(probe.read)
 if (folder/'paper.sqlite3').exists():
  phase=inspect_recovery(folder,signature)['status']
  if phase in ('successor_pending_recovery','successor_active_recovery'):
   if not request.done():raise ValueError('authenticated successor lifecycle is required for recovery')
   lifecycle=request.result();panel_path=Path(lifecycle.panel).absolute()
   return await run_active(folder,signature,models,mean,std,probe,connect,stop,drain_bytes,lifecycle=lifecycle,max_seconds=max_seconds,panel_folder=panel_path.parent)
 if not isinstance(sample,dict) or not isinstance(sample.get('alerts'),list) or not isinstance(sample.get('warnings'),list) or sample['alerts'] or sample['warnings'] or sample.get('service_state')!='active' or type(sample.get('monitor_count')) is not int or sample['monitor_count']!=1:raise ValueError('pre-retirement guard is not healthy')
 journal=CohortJournal(folder,signature,'production');reader=monitor=None;collector_stop=asyncio.Event();monitor_stop=asyncio.Event();active={};stats={'accepted':0,'reconnects':0};adoption=None;transferred=False;normal=False
 try:
  if journal.restored_cohorts is None:journal.start_session();recorder=StandbyRecorder(journal,mean,std)
  else:recorder=StandbyRecorder.resume(journal,mean,std,models)
  tape=Tape();risk=LiveRisk();risk_state={'allow_new':False,'draining':False,'alerts':['initializing'],'updated_monotonic':time.monotonic()}
  fields=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();identity={'pid':os.getpid(),'start_ticks':int(fields[19]),'session_id':journal.session_id};append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'start','scope':'standby',**identity})
  reader=asyncio.create_task(collect(tape,connect,collector_stop,active,stats,lambda row:append_event(folder,'feed_events.jsonl',row)))
  monitor=asyncio.create_task(operational_monitor(probe,risk,risk_state,monitor_stop,folder));target=(now_ms()//100+1)*100;deadline=None if max_seconds is None else time.monotonic()+max_seconds;next_disk=0.
  if journal.last is not None and target<=journal.last:raise ValueError('clock moved backward across standby restart')
  while True:
   await asyncio.sleep(max(0,(target-now_ms())/1000));t=now_ms()//100*100
   if t<target-100:raise ValueError('clock moved backward')
   if t<target:continue
   if reader.done():reader.result();raise RuntimeError('standby reader stopped unexpectedly')
   if monitor.done() or time.monotonic()-risk_state['updated_monotonic']>4:risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['operational_monitor_unavailable'])
   if time.monotonic()>=next_disk:
    next_disk=time.monotonic()+1
    if shutil.disk_usage(folder).free<protected_reserve()+drain_bytes:risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['disk_drain_allowance_reached'])
   status=recorder.tick(t,tape.at(t))
   if t%500==0:panel(folder,{'scope':'DATA-ONLY STANDBY','writer_pid':os.getpid(),'running':True,'last_slot_ms':t,'ready':status['ready'],'missed':status['missed'],'accepted_messages':stats['accepted'],'reconnects':stats['reconnects'],'duplicates':tape.duplicates,'rejected':tape.rejected,'risk':risk_state,'accounts':0})
   if stop.is_set() or (deadline is not None and time.monotonic()>=deadline) or risk_state['draining']:
    normal=not risk_state['draining'];break
   if request.done():
    lifecycle=request.result()
    if not recorder.clock.ready():raise ValueError('standby clock is not ready for handover')
    monitor_stop.set();await monitor
    from cohort_engine import CohortEngine
    engine=CohortEngine(models,mean,std)
    adoption=await prepare_standby_adoption(folder,recorder,engine,plan,tape,reader,collector_stop,active,stats,monitor,probe,lifecycle)
    remaining=None if deadline is None else deadline-time.monotonic()
    if remaining is not None and remaining<=0:raise ValueError('transition duration expired')
    panel_path=Path(lifecycle.panel).absolute()
    try:return await run_active(folder,signature,models,mean,std,probe,connect,stop,drain_bytes,lifecycle=lifecycle,adoption=adoption,max_seconds=remaining,panel_folder=panel_path.parent)
    finally:transferred=adoption.claimed
   target=t+100
  if journal.db.in_transaction:journal.flush_cohort(recorder.snapshot())
  journal.end_session(normal);panel(folder,{'scope':'DATA-ONLY STANDBY','writer_pid':os.getpid(),'running':False,'last_slot_ms':journal.last,'ready':False,'missed':recorder.clock.missed,'risk':risk_state,'accounts':0})
  return {'status':'standby_stopped' if normal else 'standby_guard_stopped','accounts':0}
 finally:
  if not transferred:
   monitor_stop.set()
   try:
    if reader is not None:await close_reader(reader,collector_stop,active)
    if monitor is not None:await monitor
   finally:
    try:
     if 'identity' in locals():append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'loop_exit','normal_drain':normal,'scope':'standby',**identity})
    finally:journal.close()
