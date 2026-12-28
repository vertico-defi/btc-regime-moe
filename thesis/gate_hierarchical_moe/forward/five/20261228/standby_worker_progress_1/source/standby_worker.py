"""Data-only standby worker core; no launcher, arming or order endpoints.

An external authenticated supervisor must validate pilot, publisher, source,
resource and service prerequisites before calling this coroutine.
"""
import asyncio,json,os,shutil,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
from book import Tape
from public_client import collect,close_reader,now_ms
from live_risk import LiveRisk
from production_cohort_journal import CohortJournal
from standby_recorder import StandbyRecorder
from pilot_loop import append_event,operational_monitor
from storage_monitor import protected_reserve
from cohort_loop import panel
async def run_standby(folder,signature,models,mean,std,probe,connect,stop,drain_bytes,*,max_seconds=None):
 if type(drain_bytes) is not int or drain_bytes<=0 or (max_seconds is not None and (type(max_seconds) not in (int,float) or max_seconds<=0)):raise ValueError('invalid standby duration or drain allowance')
 folder=Path(folder);journal=CohortJournal(folder,signature,'production');tape=Tape();risk=LiveRisk();risk_state={'allow_new':False,'draining':False,'alerts':['initializing'],'updated_monotonic':time.monotonic()};collector_stop=asyncio.Event();monitor_stop=asyncio.Event();active={};stats={'accepted':0,'reconnects':0};reader=monitor=None;recorder=None;normal=False
 try:
  if journal.restored_cohorts is None:journal.start_session();recorder=StandbyRecorder(journal,mean,std)
  else:recorder=StandbyRecorder.resume(journal,mean,std,models)
  fields=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();identity={'pid':os.getpid(),'start_ticks':int(fields[19]),'session_id':journal.session_id};append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'start','scope':'standby',**identity})
  reader=asyncio.create_task(collect(tape,connect,collector_stop,active,stats,lambda row:append_event(folder,'feed_events.jsonl',row)));monitor=asyncio.create_task(operational_monitor(probe,risk,risk_state,monitor_stop,folder));deadline=None if max_seconds is None else time.monotonic()+max_seconds;target=(now_ms()//100+1)*100;next_disk=0.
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
   target=t+100
  if journal.db.in_transaction:journal.flush_cohort(recorder.snapshot())
  journal.end_session(normal);panel(folder,{'scope':'DATA-ONLY STANDBY','writer_pid':os.getpid(),'running':False,'last_slot_ms':journal.last,'ready':False,'missed':recorder.clock.missed,'risk':risk_state,'accounts':0})
  return {'status':'standby_stopped' if normal else 'standby_guard_stopped','accepted_messages':stats['accepted'],'missed':recorder.clock.missed,'accounts':0,'last_slot_ms':journal.last}
 finally:
  monitor_stop.set()
  try:
   if reader is not None:await close_reader(reader,collector_stop,active)
   if monitor is not None:await monitor
  finally:
   try:
    if 'identity' in locals():append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'loop_exit','normal_drain':normal,'scope':'standby',**identity})
   finally:journal.close()
