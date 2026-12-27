"""Read-only initial pilot assessment; never declares transition readiness."""
import json,math,sqlite3,sys,uuid,zlib
from decimal import Decimal
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.append(str(ROOT.parent/'gate_moe_forward_expanded/src'))
from five_models import load,ROSTER
from features import Clock
from independent_oracle import predict as independent_predict
def same(a,b):
 if isinstance(a,dict):return isinstance(b,dict) and set(a)==set(b) and all(same(a[k],b[k]) for k in a)
 if isinstance(a,(list,tuple,np.ndarray)):return isinstance(b,(list,tuple,np.ndarray)) and len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
 if isinstance(a,(float,np.floating)):return isinstance(b,(float,int)) and math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-10)
 return a==b
def main():
 if len(sys.argv) not in (3,4) or (len(sys.argv)==4 and sys.argv[3]!='--synthetic'):raise ValueError('pilot folder and session identifier required')
 folder=Path(sys.argv[1]).absolute();sid=sys.argv[2];synthetic=len(sys.argv)==4;base=ROOT/'tmp/synthetic' if synthetic else ROOT/'pilot'
 if folder.parent!=base or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe pilot folder')
 path=folder/'paper.sqlite3';db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=5);db.execute('PRAGMA query_only=ON')
 try:
  db.execute('BEGIN');session=db.execute('SELECT first_slot,final_checkpoint,clean FROM sessions WHERE id=?',(sid,)).fetchone()
  if not session or session[2]!=1 or session[0] is None or session[1] is None:raise ValueError('pilot session was not cleanly closed')
  rows=[(t,json.loads(zlib.decompress(payload))) for t,payload in db.execute('SELECT t,payload FROM decisions WHERE t>=? AND t<=? ORDER BY t',(session[0],session[1]))]
  if not rows:raise ValueError('no pilot decisions')
  streak=0;last=None;best=0
  for t,a in rows:
   valid=a.get('on_time') is True and a.get('risk_allowed') is True and set(a.get('predictions',{}))==set(ROSTER) and t<=a.get('finished_ms',t+100)<t+100
   streak=(streak+1 if last is not None and t-last==60000 else 1) if valid else 0;last=t;best=max(best,streak)
  if best<3:raise ValueError('fewer than three consecutive on-time joint minutes')
  t,first=rows[0];book=db.execute('SELECT t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks WHERE t BETWEEN ? AND ? ORDER BY t',(t-1800000,t)).fetchall()
  if len(book)!=18001 or book[0][0]!=t-1800000 or book[-1][0]!=t:raise ValueError('first decision does not have a complete warm-up clock')
  model=load();mean,std=model.reference.head[42][:2];clock=Clock(mean,std);computed=None
  for i,(ts,exchange,receive,book_id,bid,bs,ask,az) in enumerate(book):
   if ts!=t-1800000+i*100 or None in (exchange,receive,book_id,bid,bs,ask,az) or not exchange<=receive<=ts or ts-exchange>2000:raise ValueError('invalid pilot warm-up quote or timestamp')
   q={'bid':bid,'bid_size':bs,'ask':ask,'ask_size':az,'mid':str((Decimal(bid)+Decimal(ask))/2),'exchange_ms':exchange,'receive_ms':receive,'id':book_id};computed=clock.tick(ts,q)
  if computed is None or not same(computed,first['features']):raise ValueError('first decision feature reconstruction mismatch')
  again=model.infer(computed)
  if not first.get('state_reset') or not again.get('state_reset') or not same(again['state'],first['state']):raise ValueError('fresh HMM prior mismatch')
  independent=independent_predict(model,computed)
  if any(abs(a-b)>1e-10 for a,b in zip(independent['posterior'],first['state'])):raise ValueError('independent initial HMM posterior mismatch')
  for key in ROSTER:
   actual=again['predictions'][key];saved=first['predictions'][key]
   if actual['call']!=saved['call'] or actual['reason']!=saved['reason'] or abs(actual['breakout']-saved['breakout'])>1e-6 or abs(actual['direction']-saved['direction'])>1e-12:raise ValueError('pilot first inference mismatch '+key)
   pb=independent['breakout'];pp=independent['directions'][key];expected=0 if pb<saved['threshold'] else 1 if pp>=.55 else -1 if pp<=.45 else 0;reason='BREAKOUT' if pb<saved['threshold'] else 'LONG' if pp>=.55 else 'SHORT' if pp<=.45 else 'DIRECTION'
   if abs(pb-saved['breakout'])>1e-6 or abs(pp-saved['direction'])>1e-12 or expected!=saved['call'] or reason!=saved['reason']:raise ValueError('independent scalar oracle mismatch '+key)
  if not same(independent['experts'],first['predictions']['FIX']['experts']) or not same(independent['weights'],first['predictions']['GATE']['weights']):raise ValueError('independent expert or gate weights mismatch')
  next_tick=db.execute('SELECT bid,ask FROM ticks WHERE t=?',(t+100,)).fetchone()
  if next_tick is None:raise ValueError('first decision next slot is missing')
  events=[(clock,json.loads(zlib.decompress(payload))) for clock,payload in db.execute('SELECT t,payload FROM events WHERE t IN (?,?) ORDER BY t,ordinal',(t,t+100))]
  intentions=first['prepared_entry_intents']['five']
  for key in ROSTER:
   intent=intentions[key];at_decision=[e for clock,e in events if clock==t and e.get('policy')==key and e['event']=='signal'];at_next=[e for clock,e in events if clock==t+100 and e.get('policy')==key and e['event'] in ('entry','cancel_entry')]
   if intent:
    if len(at_decision)!=1 or at_decision[0]['side']!=intent or len(at_next)!=1:raise ValueError('first intent/next-slot event mismatch '+key)
    event=at_next[0]
    if None in next_tick:
     if event['event']!='cancel_entry':raise ValueError('missing quote did not cancel entry')
    else:
     mid=float((Decimal(next_tick[0])+Decimal(next_tick[1]))/2)
     if event['event']!='entry' or event['side']!=intent or not math.isclose(event['price'],mid,rel_tol=0,abs_tol=1e-10):raise ValueError('next-slot fill mismatch '+key)
   elif at_decision or at_next:raise ValueError('unexpected first-batch entry event '+key)
  if db.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('pilot journal integrity failed')
 finally:db.close()
 result={'status':'pass_synthetic_data_reconstruction_only' if synthetic else 'pass_pilot_data_reconstruction_only','session':sid,'decision_count':len(rows),'longest_on_time_streak':best,'first_decision_ms':t,'warmup_slots':len(book),'first_next_slot_intents_checked':len(ROSTER),'independent_scalar_oracle_policies':len(ROSTER),'limitations':['The independent scalar calculation uses the same authenticated frozen parameter files.','No production or transition authorization is issued.']}
 dest=folder/('assessment_'+sid+('_synthetic_'+uuid.uuid4().hex if synthetic else '')+'.json')
 with dest.open('x') as f:json.dump(result,f,indent=2)
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
