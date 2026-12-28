"""Recompute final original-cohort metrics from a private captured snapshot.

This component neither reads live services nor certifies retirement, provenance,
fine-grid drawdown, rendered documents or final acceptance.
"""
import hashlib,json,math,statistics
from datetime import datetime,timezone
from decimal import Decimal
from final_snapshot_reconcile import ARMS,KEYS

def analyze(snapshot_raw,manifest_raw):
 if not isinstance(snapshot_raw,bytes) or not isinstance(manifest_raw,bytes):raise ValueError('raw capture bytes required')
 snap=json.loads(snapshot_raw);manifest=json.loads(manifest_raw)
 if manifest.get('status')!='private_final_snapshot_partial_verification_only' or manifest.get('files',{}).get('final_snapshot.json')!=hashlib.sha256(snapshot_raw).hexdigest() or snap.get('kind')!='final_after_retirement':raise ValueError('unbound final snapshot')
 sig=snap['signature'];cp=snap['checkpoint'];rows=snap['rows'];marks=snap['midnight_marks'];events=snap['events'];keys={r.get('account') for r in rows}
 if len(rows)!=18 or keys!=KEYS or set(cp.get('accounts',{}))!=KEYS or not isinstance(events,list) or not isinstance(marks,list):raise ValueError('roster or capture schema differs')
 bykey={r['account']:r for r in rows};firsts={r.get('first_decision_utc') for r in rows}
 if len(firsts)!=1:raise ValueError('inconsistent first decision')
 first=next(iter(firsts));origin=round(datetime.fromisoformat(first).timestamp()*1000) if first else cp['t'];cash={k:float(sig['start']) for k in KEYS};held={};entries={k:0 for k in KEYS};exits={k:0 for k in KEYS};daily=[];previous=None;position=0;last_event=-1
 def through(t):
  nonlocal position,last_event
  while position<len(events) and events[position][0]<=t:
   et,key,raw=events[position];event=json.loads(raw)
   if type(et) is not int or et<last_event or key not in KEYS or event.get('key')!=key or event.get('t')!=et:raise ValueError('event identity or order differs')
   last_event=et;kind=event.get('event')
   if kind=='entry':
    if key in held:raise ValueError('duplicate entry')
    price=float(event['price']);qty=float(event['qty'])
    if not math.isfinite(price) or price<=0 or not math.isfinite(qty) or qty==0:raise ValueError('invalid entry')
    held[key]=(price,qty);entries[key]+=1
   elif kind=='exit':
    if key not in held:raise ValueError('exit without entry')
    price,qty=held.pop(key);exit_price=float(event['price']);cash[key]+=qty*(exit_price-price);exits[key]+=1
    if not math.isfinite(exit_price) or exit_price<=0 or not math.isclose(cash[key],float(event['equity']),rel_tol=1e-10,abs_tol=1e-10):raise ValueError('exit accounting differs')
   position+=1
 last_mark=-1
 for t,book in marks:
  if type(t) is not int or t%86400000 or t<=last_mark or t>cp['t']:raise ValueError('invalid midnight chronology')
  last_mark=t;through(t)
  if t<origin:continue
  if book is not None and (not isinstance(book,(tuple,list)) or len(book)!=2):raise ValueError('invalid midnight mark schema')
  utc=datetime.fromtimestamp(t/1000,timezone.utc).isoformat();valid=book is not None and None not in book
  if valid:
   bid,ask=map(Decimal,book)
   if not bid.is_finite() or not ask.is_finite() or not 0<bid<ask:raise ValueError('invalid midnight mark')
   mid=float((bid+ask)/2);current={k:cash[k]+(held[k][1]*(mid-held[k][0]) if k in held else 0) for k in KEYS}
  else:current=None
  for k in sorted(KEYS):daily.append({'utc':utc,'account':k,'return':current[k]/previous[k]-1 if current is not None and previous is not None else None,'status':'valid' if current is not None and previous is not None else 'missing_midnight_mark' if current is None else 'no_previous_valid_midnight'})
  previous=current
 through(cp['t'])
 if position!=len(events):raise ValueError('event after final cutoff')
 for key in sorted(KEYS):
  row=bykey[key];state=cp['accounts'][key];returns=[d['return'] for d in daily if d['account']==key and d['status']=='valid']
  if state['position']!=0 or state['pending_side'] or state['pending_reason'] or state['gap_ms'] or state['halted'] or key in held:raise ValueError('final account is not flat and current')
  if entries[key]!=exits[key] or exits[key]!=row['trades'] or row['turnover']!=2*exits[key] or not math.isclose(cash[key],row['cash'],rel_tol=1e-10,abs_tol=1e-10) or row['cash']!=state['cash'] or row['equity']!=row['cash']:raise ValueError('account event or cash reconciliation failed')
  if not math.isclose(row['gross_return'],row['equity']/state['start']-1,rel_tol=1e-12,abs_tol=1e-14) or row['max_drawdown']!=state['max_drawdown'] or len(returns)!=row['daily_n']:raise ValueError('account metric mismatch')
  sd=statistics.stdev(returns) if len(returns)>1 else 0;sharpe=math.sqrt(365)*statistics.mean(returns)/sd if sd else None
  recorded=row['annualized_sharpe']
  if (sharpe is None)!=(recorded is None) or (sharpe is not None and not math.isclose(sharpe,recorded,rel_tol=1e-12,abs_tol=1e-12)):raise ValueError('daily Sharpe mismatch')
 groups=[]
 for method in ARMS:
  group=[r for r in rows if r['account'].split('.')[0]==method]
  if len(group)!=3:raise ValueError('invalid seed group')
  groups.append({'method':method,'seeds':3,'mean_equity':statistics.mean(r['equity'] for r in group),'mean_return_pct':100*statistics.mean(r['gross_return'] for r in group),'return_min_pct':100*min(r['gross_return'] for r in group),'return_max_pct':100*max(r['gross_return'] for r in group),'mean_drawdown_pct':100*statistics.mean(r['max_drawdown'] for r in group),'mean_turnover':statistics.mean(r['turnover'] for r in group),'mean_trades':statistics.mean(r['trades'] for r in group),'daily_sharpe_status':'per-account; suppress fewer than 30 observations'})
 return {'status':'partial_final_metrics_only','cutoff_ms':cp['t'],'first_decision_utc':first,'accounts':rows,'groups':groups,'daily_returns':daily,'limitations':['Does not independently reconstruct fine-grid drawdown.','Does not verify retirement, provenance, report rendering or final acceptance.']}
