"""Independently replay journal inputs into the first confirmed live forecast."""
import argparse,json,sqlite3,time
from types import SimpleNamespace
import numpy as np,torch
from rehearsal import Runner,STEP
from forward_book import OKXBook
from forward_engine import Engine

def main():
 p=argparse.ArgumentParser();p.add_argument('--db',default='runs/rehearsal/feed.sqlite3');p.add_argument('--out',default='runs/rehearsal/trace-verification.json');a=p.parse_args();db=sqlite3.connect('file:'+a.db+'?mode=ro',uri=True);row=db.execute('select p.decision_ns,p.confirmed_ns,p.payload,o.observed_ns,o.payload from predictions p join outcomes o using(decision_ns) where p.confirmed_ns is not null order by p.decision_ns limit 1').fetchone()
 if not row:raise SystemExit('no completed forecast')
 decision,confirmed,payload,observed,outcome=row;payload=json.loads(payload);outcome=json.loads(outcome);start=db.execute("select max(received_ns) from events where venue='system' and kind='restart' and received_ns<?",(decision,)).fetchone()[0]
 r=Runner.__new__(Runner);r.ok=OKXBook();r.gate=None;r.connected={'gate':False,'okx':False};r.subscribed={'gate':set(),'okx':set()};r.count={'gate':0,'okx':0};r.volume={'gate':0.,'okx':0.};r.bar_start=(start//STEP+1)*STEP;nxt=r.bar_start;eng=Engine('/tmp/rehearsal-trace-verification.sqlite','runs/study/midpoint_336_cross_moe_best.pt','runs/router/2026-04-01_ablation.pt');features=eng.features;bars=0;bad=0;events=0;maximum=0;last=0;x=None
 def tick(t):
  nonlocal bars,bad,x
  try:
   b=Runner.bar(r,t);x=features.add(b);bars+=1
  except Exception:features.reset();x=None;bad+=1
  r.count={'gate':0,'okx':0};r.volume={'gate':0.,'okx':0.}
 for ts,venue,kind,s in db.execute('select received_ns,venue,kind,payload from events where received_ns>=? and received_ns<? order by rowid',(start,decision)):
  if ts<last:raise ValueError('receipt timestamps not monotonic')
  last=ts
  while ts>=nxt:tick(nxt);nxt+=STEP
  events+=1;maximum=max(maximum,ts)
  if kind=='restart':continue
  if kind=='gap':r.connected[venue]=False;r.subscribed[venue].clear();features.reset();r.bar_start=nxt;r.ok.invalidate() if venue=='okx' else None;continue
  if kind=='connected':r.connected[venue]=False;r.subscribed[venue].clear();r.bar_start=nxt;continue
  if kind!='message':continue
  j=json.loads(s)
  if venue=='gate':
   if j.get('event')=='subscribe' and j.get('result',{}).get('status')=='success':r.subscribed[venue].add(j.get('channel'));r.connected[venue]={'spot.order_book','spot.trades'}<=r.subscribed[venue]
   if j.get('event')=='update':
    z=j['result'];ch=j.get('channel')
    if ch=='spot.order_book':r.gate={'bids':z['bids'],'asks':z['asks'],'exchange_ms':int(z['t']),'received_ns':ts}
    elif ch=='spot.trades':r.count[venue]+=1;r.volume[venue]+=float(z['amount'])
  elif venue=='okx':
   if j.get('event')=='subscribe':r.subscribed[venue].add(j.get('arg',{}).get('channel'));r.connected[venue]={'books','trades'}<=r.subscribed[venue]
   ch=j.get('arg',{}).get('channel')
   if ch=='books' and 'data' in j:
    for z in j['data']:r.ok.apply(j['action'],z,ts)
   elif ch=='trades' and 'data' in j:
    for z in j['data']:r.count[venue]+=int(z.get('count','1'));r.volume[venue]+=float(z['sz'])
 while nxt<=decision:tick(nxt);nxt+=STEP
 if x is None:raise ValueError('no valid replay feature vector')
 def scale(c):return torch.tensor(np.clip((x-c['mean'])/c['std'],-20,20).astype('float32')[None,:])
 with torch.no_grad():v=float(eng.model(scale(eng.v1)).item());l=float(eng.linear(scale(eng.linear_ck)).item())
 predicted={'v1':float(payload['persistence']+v),'linear':float(payload['persistence']+l)};error={k:abs(predicted[k]-payload[k]) for k in predicted};assert max(error.values())<1e-5;assert maximum<decision and payload['gate_received_ns']<decision and payload['okx_received_ns']<decision and confirmed<decision+2*STEP and outcome['book_received_ns']<outcome['horizon_ns']==decision+2*STEP
 result={'decision_ns':decision,'events_replayed':events,'max_receipt_ns':maximum,'valid_bars':bars,'invalid_bars':bad,'max_prediction_difference':max(error.values()),'saved':payload,'confirmed_ns':confirmed,'outcome':outcome,'outcome_recorded_ns':observed};open(a.out,'w').write(json.dumps(result,indent=2));print(json.dumps(result,indent=2));eng.ledger.close()
if __name__=='__main__':main()
