"""Experimental receive-time rehearsal: never use this as January confirmation."""
import argparse,asyncio,json,sqlite3,time,math,fcntl
from pathlib import Path
import aiohttp,numpy as np,torch
from forward_book import OKXBook,BookGap
from forward_engine import Engine

GATE='wss://api.gateio.ws/ws/v4/';OKX='wss://ws.okx.com/ws/v5/public';STEP=30_000_000_000

class Runner:
 def __init__(self,path):
  path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);self.lock=open(str(path)+'.lock','a');fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB);self.db=sqlite3.connect(path);self.db.execute('pragma journal_mode=WAL');self.db.execute('pragma synchronous=FULL');self.db.executescript('create table if not exists events(received_ns integer,venue text,kind text,payload text);create table if not exists decisions(decision_ns integer primary key,status text,details text);create table if not exists predictions(decision_ns integer primary key,inserted_ns integer,confirmed_ns integer,payload text);create table if not exists outcomes(decision_ns integer primary key,observed_ns integer,payload text);create table if not exists unobservable(decision_ns integer primary key,marked_ns integer,reason text);');self.db.commit();self.engine=Engine(path.parent/'component-unused.sqlite','runs/study/midpoint_336_cross_moe_best.pt','runs/router/2026-04-01_ablation.pt');self.ok=OKXBook();self.gate=None;self.connected={'gate':False,'okx':False};self.subscribed={'gate':set(),'okx':set()};self.count={'gate':0,'okx':0};self.volume={'gate':0.,'okx':0.};self.started=time.time_ns();self.next=((self.started//STEP)+1)*STEP;self.clock_wall=self.started;self.clock_mono=time.monotonic_ns();self.bar_start=self.next
  # Reboots invalidate in-memory feature and book state; previously committed predictions remain.
  self.log(self.started,'system','restart',{'reason':'fresh book snapshots and warmup required'})
  # A missed horizon cannot be reconstructed from a stale post-restart book.
  self.db.execute("insert or ignore into unobservable select p.decision_ns,?,? from predictions p left join outcomes o using(decision_ns) where p.confirmed_ns is not null and o.decision_ns is null and p.decision_ns+?<=?",(self.started,'horizon passed while recorder was stopped or unprocessed',2*STEP,self.started));self.db.commit()
 def log(self,ts,venue,kind,payload):
  self.db.execute('insert into events values (?,?,?,?)',(ts,venue,kind,json.dumps(payload,separators=(',',':'))));self.db.commit()
 def gap(self,venue,ts,reason):
  self.connected[venue]=False;self.subscribed[venue].clear();self.bar_start=self.next;self.engine.gap();self.gate=None if venue=='gate' else self.gate
  if venue=='okx':self.ok.invalidate()
  self.log(ts,venue,'gap',{'reason':reason});print('gap',venue,reason,flush=True)
 def set_connected(self,venue,ts):self.connected[venue]=False;self.subscribed[venue].clear();self.bar_start=self.next;self.log(ts,venue,'connected',{})
 def event(self,venue,data,ts):
  self.advance(ts);self.log(ts,venue,'message',data)
  try:
   if venue=='gate' and data.get('event')=='subscribe' and data.get('result',{}).get('status')=='success':
    self.subscribed[venue].add(data.get('channel'));self.connected[venue]={'spot.order_book','spot.trades'}<=self.subscribed[venue]
   elif venue=='okx' and data.get('event')=='subscribe':
    self.subscribed[venue].add(data.get('arg',{}).get('channel'));self.connected[venue]={'books','trades'}<=self.subscribed[venue]
   if venue=='gate' and data.get('event')=='update':
    r=data['result'];ch=data.get('channel')
    if ch=='spot.order_book':self.gate={'bids':r['bids'],'asks':r['asks'],'exchange_ms':int(r['t']),'received_ns':ts}
    elif ch=='spot.trades':self.count['gate']+=1;self.volume['gate']+=float(r['amount'])
   elif venue=='okx' and data.get('arg',{}).get('channel')=='books' and 'data' in data:
    for r in data['data']:self.ok.apply(data['action'],r,ts)
   elif venue=='okx' and data.get('arg',{}).get('channel')=='trades' and 'data' in data:
    for r in data['data']:self.count['okx']+=int(r.get('count','1'));self.volume['okx']+=float(r['sz'])
  except (BookGap,KeyError,ValueError,TypeError) as e:self.gap(venue,ts,'parse/sequence '+str(e))
 def bar(self,t):
  if t<=self.bar_start:raise ValueError('partial startup bar')
  if not all(self.connected.values()) or self.gate is None:raise ValueError('feed disconnected or no snapshot')
  b=self.gate['bids'];a=self.gate['asks'];ob,oa=self.ok.top20();gb=np.asarray(b[:20],float);ga=np.asarray(a[:20],float);ob=np.asarray(ob,float);oa=np.asarray(oa,float)
  if min(len(gb),len(ga),len(ob),len(oa))<20 or not np.isfinite(gb).all() or not np.isfinite(ga).all() or (gb<=0).any() or (ga<=0).any() or not np.all(np.diff(gb[:,0])<0) or not np.all(np.diff(ga[:,0])>0) or gb[0,0]>=ga[0,0]:raise ValueError('invalid Gate depth')
  gt=self.gate['exchange_ms']*1_000_000;ot=self.ok.timestamp_ms*1_000_000
  if not (0<t-gt<=STEP and 0<t-ot<=STEP and self.gate['received_ns']<t and self.ok.received_ns<t):raise ValueError('book timestamp or age invalid')
  def imb(b,a):return (b[0,1]-a[0,1])/(b[0,1]+a[0,1]+1e-10)
  return {'mid':(gb[0,0]+ga[0,0])/2,'gspread':ga[0,0]-gb[0,0],'gimb':imb(gb,ga),'gcount':math.log1p(self.count['gate']),'gvolume':math.log1p(self.volume['gate']),'gage':(t-gt)/1e9,'omid':(ob[0,0]+oa[0,0])/2,'ospread':oa[0,0]-ob[0,0],'oimb':imb(ob,oa),'ocount':math.log1p(self.count['okx']),'ovolume':math.log1p(self.volume['okx']),'oage':(t-ot)/1e9,'gate_received_ns':self.gate['received_ns'],'okx_received_ns':self.ok.received_ns}
 def advance(self,now):
  wall_delta=now-self.clock_wall;mono_delta=time.monotonic_ns()-self.clock_mono
  if abs(wall_delta-mono_delta)>1_000_000_000:
   self.gap('gate',now,'clock discontinuity');self.gap('okx',now,'clock discontinuity');self.next=((now//STEP)+1)*STEP;self.bar_start=self.next
  self.clock_wall=now;self.clock_mono=time.monotonic_ns()
  while now>=self.next:
   t=self.next;self.next+=STEP
   try:
    if now-t>2_000_000_000:raise ValueError('late scheduler')
    r=self.bar(t);x=self.engine.features.add(r)
    if x is not None:
     def scale(c):return torch.tensor(np.clip((x-c['mean'])/c['std'],-20,20).astype('float32')[None,:])
     with torch.no_grad():v=float(self.engine.model(scale(self.engine.v1)).item());l=float(self.engine.linear(scale(self.engine.linear_ck)).item())
     payload={'v1':r['mid']+v,'linear':r['mid']+l,'persistence':r['mid'],'gate_received_ns':r['gate_received_ns'],'okx_received_ns':r['okx_received_ns']};before=time.time_ns()
     if before>=t+2_000_000_000:raise ValueError('prediction computation delayed')
     self.db.execute('insert or ignore into predictions values (?,?,NULL,?)',(t,before,json.dumps(payload)));self.db.commit();confirmed=time.time_ns()
     if confirmed>=t+60_000_000_000:raise ValueError('prediction commit too late')
     self.db.execute('update predictions set confirmed_ns=? where decision_ns=? and confirmed_ns is null',(confirmed,t));self.db.commit();print('forecast',t,payload,flush=True)
    old=t-2*STEP
    if self.db.execute('select 1 from predictions where decision_ns=? and confirmed_ns is not null',(old,)).fetchone():
     self.db.execute('insert or ignore into outcomes values (?,?,?)',(old,time.time_ns(),json.dumps({'midpoint':r['mid'],'book_received_ns':r['gate_received_ns'],'horizon_ns':t})));self.db.commit()
    status='forecast' if x is not None else 'warmup';self.db.execute('insert or ignore into decisions values (?,?,?)',(t,status,'{}'));self.db.commit()
   except (ValueError,BookGap) as e:
    self.engine.gap();self.db.execute('insert or ignore into decisions values (?,?,?)',(t,'skipped',json.dumps({'reason':str(e)})));self.db.execute("insert or ignore into unobservable select p.decision_ns,?,? from predictions p left join outcomes o using(decision_ns) where p.decision_ns=? and p.confirmed_ns is not null and o.decision_ns is null",(time.time_ns(),'horizon skipped: '+str(e),t-2*STEP));self.db.commit();print('skip',t,str(e),flush=True)
   self.count={'gate':0,'okx':0};self.volume={'gate':0.,'okx':0.}

async def stream(r,venue,url):
 while True:
  try:
   async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None,sock_connect=10)) as session:
    async with session.ws_connect(url,heartbeat=15,receive_timeout=40) as ws:
     r.set_connected(venue,time.time_ns())
     if venue=='gate':
      for ch,payload in [('spot.order_book',['BTC_USDT','20','100ms']),('spot.trades',['BTC_USDT'])]:await ws.send_json({'time':int(time.time()),'channel':ch,'event':'subscribe','payload':payload})
     else:await ws.send_json({'op':'subscribe','args':[{'channel':'books','instId':'BTC-USDT'},{'channel':'trades','instId':'BTC-USDT'}]})
     async for msg in ws:
      ts=time.time_ns()
      if msg.type==aiohttp.WSMsgType.TEXT:
       try:r.event(venue,json.loads(msg.data),ts)
       except json.JSONDecodeError:r.gap(venue,ts,'non-JSON message')
      elif msg.type in (aiohttp.WSMsgType.CLOSED,aiohttp.WSMsgType.ERROR):break
  except Exception as e:r.gap(venue,time.time_ns(),str(e))
  else:r.gap(venue,time.time_ns(),'connection closed')
  await asyncio.sleep(5)
async def ticker(r):
 while True:await asyncio.sleep(.1);r.advance(time.time_ns())
async def main():
 p=argparse.ArgumentParser();p.add_argument('--db',default='runs/rehearsal/feed.sqlite3');a=p.parse_args();torch.set_num_threads(2);r=Runner(a.db);print('REHEARSAL ONLY: restart resets warmup; January confirmation not active',flush=True);await asyncio.gather(stream(r,'gate',GATE),stream(r,'okx',OKX),ticker(r))
if __name__=='__main__':asyncio.run(main())
