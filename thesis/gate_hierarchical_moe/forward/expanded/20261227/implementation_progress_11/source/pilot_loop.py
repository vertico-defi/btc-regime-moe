"""Isolated pilot loop. No production launcher or order endpoint is provided.

Callers must first authenticate the roster and every protocol prerequisite.
This module alone does not establish those prerequisites or certify a pilot.
"""
import asyncio,json,os,time
from pathlib import Path
from book import Tape
from journal import Journal
from live_risk import LiveRisk
from paper_core import Engine
from public_client import collect,close_reader,now_ms
import storage_monitor

def append_event(folder,name,row):
 if name not in ('operational_health.jsonl','feed_events.jsonl','process_events.jsonl'):raise ValueError('invalid event stream')
 path=Path(folder)/name;fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a') as f:f.write(json.dumps(row,sort_keys=True,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())

async def operational_monitor(probe,risk,state,stop,folder):
 """Probe only permitted process and panel metadata, outside the clock loop."""
 while not stop.is_set():
  try:
   sample=await asyncio.to_thread(probe.read)
   panel=json.loads((probe.live/'paper_state/panel.json').read_text())
   counters=(panel['missed'],panel['reconnects']);state.update(risk.update(time.monotonic(),sample,counters));state['updated_monotonic']=time.monotonic()
   await asyncio.to_thread(append_event,folder,'operational_health.jsonl',{'utc_ms':now_ms(),'sample':sample,'legacy_missed':counters[0],'legacy_reconnects':counters[1],'allow_new':state['allow_new'],'draining':state['draining'],'alerts':state['alerts']})
  except Exception as exc:
   risk.draining=True;risk.healthy=0;state.update(allow_new=False,draining=True,alerts=['operational_probe_'+type(exc).__name__])
  try:await asyncio.wait_for(stop.wait(),timeout=2)
  except TimeoutError:pass

async def storage_sampling(folder,risk,state,stop):
 while not stop.is_set():
  try:
   row=await asyncio.to_thread(storage_monitor.sample,folder);await asyncio.to_thread(storage_monitor.append,folder,row)
  except Exception as exc:
   risk.draining=True;risk.healthy=0;state.update(allow_new=False,draining=True,alerts=['storage_sample_'+type(exc).__name__]);return
  try:await asyncio.wait_for(stop.wait(),timeout=60)
  except TimeoutError:pass

async def run_pilot(folder,signature,models,roster,mean,std,probe,connect,stop,max_seconds,drain_bytes):
 """Run only an isolated pilot. The caller owns verification and signal setup."""
 if max_seconds<=0 or type(drain_bytes) is not int or drain_bytes<0:raise ValueError('bounded pilot duration and drain allowance required')
 journal=Journal(Path(folder),signature,'pilot');tape=Tape();risk=LiveRisk();risk_state={'allow_new':False,'draining':False,'alerts':['initializing'],'updated_monotonic':time.monotonic()};collector_stop=asyncio.Event();monitor_stop=asyncio.Event();active={};stats={'accepted':0,'reconnects':0};reader=monitor=storage=None;engine=None;normal=False;identity=None
 try:
  engine=Engine(models,roster,mean,std,restored=journal.restored);session_id=journal.start_session();fields=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();identity={'pid':os.getpid(),'start_ticks':int(fields[19]),'session_id':session_id};append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'start',**identity});reader=asyncio.create_task(collect(tape,connect,collector_stop,active,stats,lambda row:append_event(folder,'feed_events.jsonl',row)));monitor=asyncio.create_task(operational_monitor(probe,risk,risk_state,monitor_stop,Path(folder)));storage=asyncio.create_task(storage_sampling(Path(folder),risk,risk_state,monitor_stop));deadline=time.monotonic()+max_seconds;target=(now_ms()//100+1)*100;drain_started=None
  if engine.last is not None and target<=engine.last:raise ValueError('clock moved backward across restart')
  while True:
   await asyncio.sleep(max(0,(target-now_ms())/1000));t=now_ms()//100*100
   if t<target-100:raise ValueError('clock moved backward')
   if t<target:continue
   if reader.done():reader.result();raise RuntimeError('public reader stopped unexpectedly')
   if monitor.done():risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['operational_monitor_stopped'])
   if time.monotonic()-risk_state['updated_monotonic']>4:risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['operational_monitor_stale'])
   drain=stop.is_set() or time.monotonic()>=deadline or risk_state['draining'] or engine.faulted
   if drain and drain_started is None:drain_started=time.monotonic()
   quote=tape.at(t);action,events=engine.tick(t,quote,now_ms,allow_new=risk_state['allow_new'] and not drain)
   flush=bool(action or events or t%500==0);journal.record(t,quote,action,events,engine.snapshot() if flush else None,flush)
   if drain:
    open_or_pending=any(a.position or a.pending_side or a.pending_reason for a in engine.accounts.values())
    if not open_or_pending:normal=True;break
    if time.monotonic()-drain_started>660:break
   target=t+100
  if engine.last is not None:journal.flush(engine.snapshot())
  journal.end_session(normal)
  monitor_stop.set();await storage;storage_result={'measurement_sufficient':False,'margin_24h':False,'reason':'insufficient or invalid storage samples'}
  try:
   samples=[json.loads(line) for line in (Path(folder)/'storage.jsonl').read_text().splitlines()];storage_result=storage_monitor.project(samples,drain_bytes)
  except (OSError,ValueError,TypeError,KeyError):pass
  stats.update(duplicates=tape.duplicates,rejected=tape.rejected)
  return {'status':'pilot_drained' if normal else 'pilot_incomplete_open_or_gap','last_timestamp_ms':engine.last,'decisions':engine.decisions,'faulted':engine.faulted,'missed':engine.missed,'feed':stats,'risk':risk_state,'storage_projection':storage_result}
 finally:
  monitor_stop.set()
  try:
   if reader is not None:await close_reader(reader,collector_stop,active)
   if monitor is not None:await monitor
   if storage is not None:await storage
  finally:
   try:
    if identity is not None:append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'loop_exit','normal_drain':normal,**identity})
   finally:journal.close()
