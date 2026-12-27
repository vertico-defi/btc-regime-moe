"""Read-only candidate production views; no service control or deployment."""
import hashlib,json,math,sqlite3,statistics,zlib
from decimal import Decimal
from pathlib import Path
from account import Account
ROOT=Path(__file__).resolve().parents[1];ROSTER=('VOL','NET','FIX','GATE','REG');DAY=86400000;SLOTS=864000
def account_id(policy):return json.dumps(['five',policy],ensure_ascii=True,separators=(',',':'))
def open_database(folder):
 p=Path(folder).absolute();base=ROOT/'production'
 if p.parent!=base or p.resolve()!=p or p.is_symlink() or base.is_symlink() or (p/'paper.sqlite3').is_symlink():raise ValueError('unsafe production journal')
 db=sqlite3.connect((p/'paper.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=3);db.execute('PRAGMA query_only=ON')
 try:
  raw=db.execute("SELECT v FROM meta WHERE k='signature'").fetchone();signature=json.loads(raw[0]) if raw else {}
  inner=signature.get('signature',{});marker=base/'generation.json'
  if marker.is_symlink() or not marker.is_file():raise ValueError('generation marker missing')
  expected={'folder':p.name,'signature_sha256':hashlib.sha256(json.dumps(inner,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()}
  if signature.get('scope')!='production' or inner.get('schema')!='five_production_v1' or tuple(inner.get('roster',()))!=ROSTER or json.loads(marker.read_text())!=expected:raise ValueError('journal scope, generation or roster mismatch')
  return db
 except BaseException:db.close();raise
def snapshot(folder):
 db=open_database(folder)
 try:
  db.execute('BEGIN');raw=db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone();last=db.execute('SELECT t,exchange_ms,receive_ms,bid,ask FROM ticks ORDER BY t DESC LIMIT 1').fetchone()
  if not raw or not last:raise ValueError('no committed checkpoint')
  state=json.loads(zlib.decompress(raw[0]))
  if state['timestamp_ms']!=last[0]:raise ValueError('checkpoint timestamp mismatch')
  cohort=state['cohort_index'].get('five');mid=None if None in last[3:] else str((Decimal(last[3])+Decimal(last[4]))/2);rows=[]
  for key in ROSTER:
   ident=account_id(key)
   if ident not in state['accounts']:continue
   account=Account.from_dict(state['accounts'][ident]);value=account.snapshot(mid);rows.append({'policy':key,**value})
  if rows and (len(rows)!=5 or not cohort or cohort['roster']!=list(ROSTER)):raise ValueError('incomplete account roster')
  latest=db.execute('SELECT t,payload FROM decisions ORDER BY t DESC LIMIT 1').fetchone();decision=json.loads(zlib.decompress(latest[1])) if latest else None
  return {'scope':'PRODUCTION PAPER ONLY','timestamp_ms':last[0],'exchange_ms':last[1],'receive_ms':last[2],'book_available':mid is not None,'t0_ms':None if not cohort else cohort['t0'],'accounts':rows,'missed':state['missed'],'faulted':state['faulted'],'decision':decision}
 finally:db.close()
def inspect(folder,policy):
 if policy not in ROSTER:raise ValueError('unknown policy')
 db=open_database(folder)
 try:
  db.execute('BEGIN');row=db.execute('SELECT t,payload FROM decisions ORDER BY t DESC LIMIT 1').fetchone()
  if not row:raise ValueError('no decisions')
  t,raw=row;a=json.loads(zlib.decompress(raw));pred=a.get('predictions',{}).get(policy)
  if pred is None:raise ValueError('policy not available at last decision')
  events=[json.loads(zlib.decompress(e[0])) for e in db.execute('SELECT payload FROM events WHERE account=? AND t IN (?,?) ORDER BY t,ordinal',(account_id(policy),t,t+100))]
  return {'timestamp_ms':t,'policy':policy,'features':a['features'],'state':a['state'],'heads':a.get('heads'),'economic_heads':a.get('economic_heads'),'prediction':pred,'on_time':a['on_time'],'risk_allowed':a['risk_allowed'],'events':events}
 finally:db.close()
def report(folder):
 db=open_database(folder)
 try:
  db.execute('BEGIN');days={int(day):(count,valid or 0) for day,count,valid in db.execute('SELECT CAST(t/86400000 AS INTEGER),count(*),sum(CASE WHEN bid IS NOT NULL AND ask IS NOT NULL THEN 1 ELSE 0 END) FROM ticks GROUP BY CAST(t/86400000 AS INTEGER)')};marks={}
  for t,key,equity,valid in db.execute('SELECT t,account,equity,quote_valid FROM daily_marks ORDER BY account,t'):marks.setdefault(key,[]).append((t,equity,valid))
  returns={}
  for policy in ROSTER:
   values={};items=marks.get(account_id(policy),[])
   for (t,a,qa),(u,b,qb) in zip(items,items[1:]):
    if t%DAY or u!=t+DAY or not qa or not qb or a is None or b is None or a<=0 or days.get(t//DAY)!=(SLOTS,SLOTS):continue
    value=b/a-1
    if not math.isfinite(value):raise ValueError('nonfinite daily return')
    values[t//DAY]=value
   returns[policy]=values
  matched=sorted(set(returns['GATE']) & set(returns['FIX']));differences=[returns['GATE'][day]-returns['FIX'][day] for day in matched]
  paired_decisions=0;disagreements=0;on_time_pairs=0
  for (payload,) in db.execute('SELECT payload FROM decisions ORDER BY t'):
   action=json.loads(zlib.decompress(payload));pred=action.get('predictions',{})
   if 'FIX' not in pred or 'GATE' not in pred:continue
   fixed,gate=pred['FIX'],pred['GATE']
   if fixed['breakout']!=gate['breakout'] or fixed['experts']!=gate['experts'] or fixed['threshold']!=gate['threshold']:raise ValueError('FIX/GATE shared inputs differ')
   paired_decisions+=1;disagreements+=int(fixed['call']!=gate['call']);on_time_pairs+=int(bool(action['on_time']))
  fill_times={}
  for t,key,payload in db.execute('SELECT t,account,payload FROM events WHERE account IN (?,?) ORDER BY t',(account_id('FIX'),account_id('GATE'))):
   event=json.loads(zlib.decompress(payload))
   if event['event']=='entry':fill_times.setdefault(t,set()).add(json.loads(key)[1])
  out={}
  for key,series in returns.items():
   values=list(series.values());sd=statistics.stdev(values) if len(values)>1 else None;out[key]={'complete_daily_returns':len(values),'annualized_sharpe':math.sqrt(365)*statistics.mean(values)/sd if len(values)>=30 and sd and sd>0 else None,'sharpe_status':'suppressed_fewer_than_30_returns' if len(values)<30 else 'undefined_zero_variance' if not sd else 'available'}
  return {'scope':'PRODUCTION PAPER ONLY','daily':out,'gate_minus_fix':{'matched_days':len(matched),'mean_daily_return_difference':statistics.mean(differences) if differences else None,'paired_decisions':paired_decisions,'on_time_paired_decisions':on_time_pairs,'raw_call_disagreements':disagreements,'simultaneous_entry_slots':sum(v=={'FIX','GATE'} for v in fill_times.values())},'limitations':['Only complete UTC dates with both valid midnight marks are compared.','Simultaneous entries are counted by slot; they are not necessarily in the same direction.','Gross paper returns omit execution costs.']}
 finally:db.close()
