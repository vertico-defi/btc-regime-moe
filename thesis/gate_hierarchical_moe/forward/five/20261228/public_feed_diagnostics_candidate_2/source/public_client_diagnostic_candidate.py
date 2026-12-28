"""Unlaunched public-feed client candidate with connection metadata logging.

No account, order or private endpoints. This is not used by the running pilot.
It requires independent integration and source binding before any live use.
"""
import asyncio,json,time
from public_client import URL,SUB,EventLogError,now_ms,close_reader
from public_feed_diagnostics import exception_metadata,timing
from heartbeat_instrumentation import HeartbeatObserver

async def collect(tape,connect,stop,active,stats,event_sink=None):
 def emit(event):
  if event_sink is not None:
   try:event_sink(event)
   except Exception as exc:raise EventLogError('public feed event log failed') from exc
 delay=1;last_valid=last_message=None
 while not stop.is_set():
  heartbeat=None;observer=None;phase='connect'
  try:
   async with connect(URL,open_timeout=15,close_timeout=3,ping_interval=15,ping_timeout=15,max_queue=128) as ws:
    active['socket']=ws
    if stop.is_set():return
    observer=HeartbeatObserver(ws,emit);observer.install()
    phase='subscribe';await ws.send(json.dumps({**SUB,'time':int(time.time())},separators=(',',':')));emit({'utc_ms':now_ms(),'event':'subscribed','protocol_ping_interval_s':15,'protocol_ping_timeout_s':15})
    async def diagnostics():
     expected=time.monotonic()+1;last_report=time.monotonic();max_delay=0.
     while True:
      await asyncio.sleep(max(0,expected-time.monotonic()));observer.check();now=time.monotonic();max_delay=max(max_delay,max(0.,now-expected));expected=now+1
      if now-last_report>=15:
       report=timing(now,last_valid,last_message,now-max_delay,getattr(ws,'latency',None));emit({'utc_ms':now_ms(),'event':'heartbeat_metadata',**report});last_report=now;max_delay=0.
    heartbeat=asyncio.create_task(diagnostics())
    while not stop.is_set():
     if heartbeat.done():heartbeat.result();raise RuntimeError('diagnostic heartbeat stopped')
     phase='receive'
     async with asyncio.timeout(6):raw=await ws.recv()
     if stop.is_set():return
     last_message=time.monotonic();received=(time.time_ns()+999999)//1000000;phase='json_decode';msg=json.loads(raw)
     if not isinstance(msg,dict):raise ValueError('malformed public message')
     phase='snapshot_validation'
     if tape.accept(msg,received):stats['accepted']+=1;delay=1;last_valid=time.monotonic()
  except asyncio.CancelledError:raise
  except EventLogError:raise
  except Exception as exc:
   if stop.is_set():return
   stats['reconnects']+=1;stats['last_error']=type(exc).__name__;now=time.monotonic();emit({'utc_ms':now_ms(),'event':'reconnect',**exception_metadata(exc,phase),**timing(now,last_valid,last_message,now,None)});tape.invalidate(now_ms())
   try:await asyncio.wait_for(stop.wait(),timeout=delay)
   except TimeoutError:pass
   delay=min(delay*2,30)
  finally:
   try:
    if heartbeat is not None:
     heartbeat.cancel()
     try:await heartbeat
     except asyncio.CancelledError:pass
   finally:
    try:
     if observer is not None:await observer.close()
    finally:active.clear()
