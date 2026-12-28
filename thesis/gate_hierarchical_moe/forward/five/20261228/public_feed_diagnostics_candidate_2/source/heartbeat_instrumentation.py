"""Candidate metadata wrapper for protocol ping/pong timings; no feed access."""
import asyncio,math,time
class HeartbeatObserver:
 def __init__(self,ws,emit):self.ws=ws;self.emit=emit;self.original=None;self.tasks=set();self.failure=None
 def install(self):
  if self.original is not None:raise ValueError('heartbeat observer already installed')
  self.original=self.ws.ping
  async def ping(*args,**kwargs):
   started=time.monotonic();waiter=await self.original(*args,**kwargs)
   self.emit({'event':'protocol_ping_sent','utc_ms':time.time_ns()//1000000})
   async def observe():
    try:
     latency=await asyncio.shield(waiter)
    except asyncio.CancelledError:raise
    except Exception as exc:
     try:self.emit({'event':'protocol_pong_failed','utc_ms':time.time_ns()//1000000,'error_type':type(exc).__name__})
     except Exception as nested:self.failure=nested
    else:
     try:self.emit({'event':'protocol_pong_received','utc_ms':time.time_ns()//1000000,'elapsed_ms':round((time.monotonic()-started)*1000,3),'reported_latency_ms':round(float(latency)*1000,3) if type(latency) in (int,float) and math.isfinite(latency) else None})
     except Exception as exc:self.failure=exc
   task=asyncio.create_task(observe());self.tasks.add(task);task.add_done_callback(self.tasks.discard)
   return waiter
  self.ws.ping=ping
 def check(self):
  if self.failure is not None:raise self.failure
 async def close(self):
  if self.original is not None:self.ws.ping=self.original
  for task in tuple(self.tasks):task.cancel()
  await asyncio.gather(*tuple(self.tasks),return_exceptions=True)
  self.check()
