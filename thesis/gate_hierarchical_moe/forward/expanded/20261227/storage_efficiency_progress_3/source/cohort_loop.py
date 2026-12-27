"""One-clock cohort worker. Production remains gated by ScopedCohortJournal."""
import asyncio,json,os,shutil,time
from pathlib import Path
from book import Tape
from cohort_engine import CohortEngine
from live_risk import LiveRisk
from pilot_loop import append_event,operational_monitor,storage_sampling
from public_client import collect,close_reader,now_ms
from scoped_cohort_journal import ScopedCohortJournal
from storage_monitor import protected_reserve,append as append_storage,safe_folder

def panel(folder,value):
 path=Path(folder)/'panel.json';tmp=path.with_name('panel.'+str(os.getpid())+'.tmp');fd=os.open(tmp,os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,path)

async def compact_storage_sampling(folder,risk,state,stop):
 def sample():
  folder_safe=safe_folder(folder);total=0
  for name in ('compact.sqlite3','compact.sqlite3-wal','compact.sqlite3-shm'):
   path=folder_safe/name
   if path.is_symlink():raise ValueError('unsafe synthetic storage file')
   if path.is_file():total+=path.stat().st_size
  return {'wall_ms':now_ms(),'free_bytes':shutil.disk_usage(folder_safe).free,'pilot_database_bytes':total}
 while not stop.is_set():
  try:row=await asyncio.to_thread(sample);await asyncio.to_thread(append_storage,folder,row)
  except Exception as exc:risk.draining=True;risk.healthy=0;state.update(allow_new=False,draining=True,alerts=['storage_sample_'+type(exc).__name__]);return
  try:await asyncio.wait_for(stop.wait(),timeout=60)
  except TimeoutError:pass

async def run_cohorts(folder,signature,scope,initial_plan,models,mean,std,probe,connect,stop,max_seconds=None,drain_bytes=None,synthetic_compact=False):
 if scope not in ('production','synthetic') or (scope=='production' and max_seconds is not None) or (scope=='synthetic' and (max_seconds is None or max_seconds<=0)):raise ValueError('invalid cohort worker scope')
 if type(synthetic_compact) is not bool or (scope!='synthetic' and synthetic_compact):raise ValueError('compact adapter is restricted to synthetic fixtures')
 if scope=='production' and (type(drain_bytes) is not int or drain_bytes<=0):raise ValueError('production requires a positive disk drain allowance')
 if drain_bytes is None:drain_bytes=0
 if type(drain_bytes) is not int or drain_bytes<0:raise ValueError('invalid disk drain allowance')
 folder=Path(folder)
 if synthetic_compact:
  from synthetic_compact_adapter import SyntheticCompactAdapter
  journal=SyntheticCompactAdapter(folder,signature,scope,initial_plan['roster'])
 else:journal=ScopedCohortJournal(folder,signature,scope)
 tape=Tape();risk=LiveRisk();risk_state={'allow_new':False,'draining':False,'alerts':['initializing'],'updated_monotonic':time.monotonic()};collector_stop=asyncio.Event();monitor_stop=asyncio.Event();stats={'accepted':0,'reconnects':0};active={};reader=monitor=storage=None;engine=None;identity=None;normal=False
 try:
  engine=CohortEngine(models,mean,std,restored=journal.restored_cohorts);cid=initial_plan['cohort_id']
  if journal.restored_cohorts is None:engine.arm(cid,initial_plan['roster']);journal.record_arm(engine.snapshot(),initial_plan)
  elif cid not in engine.pending and cid not in engine.cohorts:raise ValueError('initial cohort missing from checkpoint')
  session=journal.start_session();fields=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();identity={'pid':os.getpid(),'start_ticks':int(fields[19]),'session_id':session};append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'start','scope':scope,**identity})
  reader=asyncio.create_task(collect(tape,connect,collector_stop,active,stats,lambda row:append_event(folder,'feed_events.jsonl',row)));monitor=asyncio.create_task(operational_monitor(probe,risk,risk_state,monitor_stop,folder));storage=asyncio.create_task((compact_storage_sampling if synthetic_compact else storage_sampling)(folder,risk,risk_state,monitor_stop));deadline=None if max_seconds is None else time.monotonic()+max_seconds;target=(now_ms()//100+1)*100;drain_started=None;next_disk=0.
  if engine.last is not None and target<=engine.last:raise ValueError('clock moved backward across restart')
  while True:
   await asyncio.sleep(max(0,(target-now_ms())/1000));t=now_ms()//100*100
   if t<target-100:raise ValueError('clock moved backward')
   if t<target:continue
   if reader.done():reader.result();raise RuntimeError('public reader stopped unexpectedly')
   if monitor.done():risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['operational_monitor_stopped'])
   if time.monotonic()-risk_state['updated_monotonic']>4:risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['operational_monitor_stale'])
   if time.monotonic()>=next_disk:
    next_disk=time.monotonic()+1
    try:
     if shutil.disk_usage(folder).free<protected_reserve()+drain_bytes:risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['disk_drain_allowance_reached'])
    except (OSError,ValueError,TypeError,KeyError):risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['disk_guard_unavailable'])
   drain=stop.is_set() or (deadline is not None and time.monotonic()>=deadline) or risk_state['draining'] or engine.faulted
   if drain and drain_started is None:drain_started=time.monotonic()
   quote=tape.at(t);action,events=engine.tick(t,quote,now_ms,allow_new=risk_state['allow_new'] and not drain);flush=bool(action or events or t%500==0);snapshot=engine.snapshot() if ((t%60000==59900 or t%86400000==0) if synthetic_compact else flush) else None;journal.record_cohort(t,quote,action,events,snapshot,flush)
   if (synthetic_compact and journal.store.pending_since_commit==0) or (not synthetic_compact and flush):
    panel(folder,{'scope':'PRODUCTION PAPER' if scope=='production' else 'SYNTHETIC ONLY','writer_pid':os.getpid(),'running':True,'last_slot_ms':t,'cohorts':{k:{'t0':v['t0'],'accounts':len(v['accounts'])} for k,v in engine.cohorts.items()},'pending_cohorts':list(engine.pending),'missed':engine.missed,'decisions':engine.decisions,'faulted':engine.faulted,'accepted_messages':stats['accepted'],'reconnects':stats['reconnects'],'duplicates':tape.duplicates,'rejected':tape.rejected,'risk':risk_state})
   if drain:
    exposed=any(a.position or a.pending_side or a.pending_reason for c in engine.cohorts.values() for a in c['accounts'].values())
    if not exposed:normal=True;break
    if time.monotonic()-drain_started>660:break
   target=t+100
  if engine.last is not None:journal.flush_cohort(engine.snapshot())
  journal.end_session(normal);stats.update(duplicates=tape.duplicates,rejected=tape.rejected)
  panel(folder,{'scope':'PRODUCTION PAPER' if scope=='production' else 'SYNTHETIC ONLY','writer_pid':os.getpid(),'running':False,'last_slot_ms':engine.last,'missed':engine.missed,'decisions':engine.decisions,'faulted':engine.faulted,'risk':risk_state,'normal_drain':normal})
  return {'status':scope+'_drained' if normal else scope+'_incomplete_open_or_gap','last_timestamp_ms':engine.last,'decisions':engine.decisions,'missed':engine.missed,'feed':stats,'faulted':engine.faulted}
 finally:
  monitor_stop.set()
  try:
   if reader is not None:await close_reader(reader,collector_stop,active)
   if monitor is not None:await monitor
   if storage is not None:await storage
  finally:
   try:
    if identity is not None:append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'loop_exit','normal_drain':normal,'scope':scope,**identity})
   finally:journal.close()
