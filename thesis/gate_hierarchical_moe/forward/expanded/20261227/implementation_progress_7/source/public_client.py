"""One public Gate spot snapshot reader. No account or order endpoints."""
import asyncio,json,time

URL='wss://api.gateio.ws/ws/v4/'
SUB={'channel':'spot.order_book','event':'subscribe','payload':['BTC_USDT','5','100ms']}
class EventLogError(RuntimeError):pass

def now_ms():return time.time_ns()//1000000

async def collect(tape,connect,stop,active,stats,event_sink=None):
 def emit(event):
  if event_sink is not None:
   try:event_sink(event)
   except Exception as exc:raise EventLogError('public feed event log failed') from exc
 delay=1
 while not stop.is_set():
  try:
   async with connect(URL,open_timeout=15,close_timeout=3,ping_interval=15,ping_timeout=15,max_queue=128) as ws:
    active['socket']=ws
    if stop.is_set():return
    await ws.send(json.dumps({**SUB,'time':int(time.time())},separators=(',',':')));emit({'utc_ms':now_ms(),'event':'subscribed'})
    while not stop.is_set():
     async with asyncio.timeout(6):raw=await ws.recv()
     if stop.is_set():return
     received=(time.time_ns()+999999)//1000000
     msg=json.loads(raw)
     if not isinstance(msg,dict):raise ValueError('malformed public message')
     if tape.accept(msg,received):stats['accepted']+=1;delay=1
  except asyncio.CancelledError:raise
  except EventLogError:raise
  except Exception as exc:
   if stop.is_set():return
   stats['reconnects']+=1;stats['last_error']=type(exc).__name__;emit({'utc_ms':now_ms(),'event':'reconnect','error_type':type(exc).__name__});tape.invalidate(now_ms())
   try:await asyncio.wait_for(stop.wait(),timeout=delay)
   except TimeoutError:pass
   delay=min(delay*2,30)
  finally:active.clear()

async def close_reader(task,stop,active,grace=6):
 """Cancel and bound our own socket cleanup, including an unresponsive peer."""
 stop.set();task.cancel();done,_=await asyncio.wait({task},timeout=grace)
 if not done:
  transport=getattr(active.get('socket'),'transport',None)
  if transport is not None:transport.abort()
  task.cancel();done,_=await asyncio.wait({task},timeout=grace)
  if not done:raise RuntimeError('public socket did not close')
 if not task.cancelled():task.result()
