"""Independent ledger, boundary, source and Aug-5 checks from saved replays."""
from pathlib import Path
import sys,json,hashlib,zipfile,datetime as dt
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe_phase1b_20261219';A=P.parent/'gate_hierarchical_moe';sys.path.insert(0,str(A));from decimal_midpoint import DecimalMidpoint
R=P/'results';grid=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');base=16250976000;metrics=pd.read_csv(B/'review/metrics.csv');daily=pd.read_csv(B/'review/daily_returns.csv');daily_index=daily.set_index(['fold','seed','budget','arm','replay','date'])['daily_return'];assert daily_index.index.is_unique;start=int(dt.datetime(2024,8,5,tzinfo=dt.timezone.utc).timestamp()*10);end=start+864000;rows=[];orders=[];hours=[];issues=[];paths={};day_records=[];unique_slots={};entries={};entry_summary=[];cached_group=None;cached_times=None;cached_trend=None
with zipfile.ZipFile(B/'phase1b_review.zip') as z: manifest={x['path']:x for x in json.loads(z.read('MANIFEST.json'))}
def filehash(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def values(trades,slot):
 closed=sum(t['pnl'] for t in trades if t['exit_slot']<slot);opened=[t for t in trades if t['entry_slot']<slot<=t['exit_slot']];assert len(opened)<=1;price=grid[slot-base];stale=False
 if opened:
  if not np.isfinite(price):
   j=slot-1
   while j>=base and not np.isfinite(grid[j-base]):j-=1
   if j<base:return None,True
   price=grid[j-base];stale=True
  t=opened[0];return 1+closed+t['side']*t['entry_equity']/t['entry_price']*(float(price)-t['entry_price']),stale
 return 1+closed,not np.isfinite(price)
for p in sorted((B/'runs').glob('fold*_seed*/budget*/*_replay.json')):
 rel=str(p.relative_to(B));item=manifest.get(rel);assert item and filehash(p)==item['sha256'],rel;r=json.loads(p.read_text());assert r['complete'];trades=r['trades'];events=r['events'];opens=sum(e[1]=='entry' for e in events);closes=sum(e[1] in ('exit','gap_close') for e in events);assert opens==closes==len(trades);assert r['turnover']==opens+closes;ledger=1+sum(t['pnl'] for t in trades);assert abs(ledger-r['equity'])<1e-8;eq={int(k):float(v) for k,v in r['utc_boundary_equity'].items()};valid={int(k):v for k,v in r['utc_boundary_valid'].items()};bad=0;recovered=0
 for day,mark in eq.items():
  if not valid[day]:
   slot=day*864000;v,_=values(trades,slot)
   if v is None or any(t['entry_slot']<slot<=t['exit_slot'] for t in trades) or abs(v-mark)>1e-8:bad+=1
   else:recovered+=1
 m=metrics[(metrics.fold==r['fold'])&(metrics.seed==r['seed'])&(metrics.budget==r['budget'])&(metrics.arm==r['arm'])&(metrics.replay==r['mode'])];assert len(m)==1;m=m.iloc[0];assert abs(m.gross_return-r['gross_compounded'])<1e-9 and abs(m.max_drawdown-r['maximum_drawdown'])<1e-9 and m.turnover==r['turnover']
 total=sum(r['occupancy_slots'].values());occ=r['occupancy_slots'];assert abs(m.long_pct-100*occ.get('1',0)/total)<1e-8 and abs(m.flat_pct-100*occ.get('0',0)/total)<1e-8 and abs(m.short_pct-100*occ.get('-1',0)/total)<1e-8
 daykeys=sorted(eq)
 for a,b in zip(daykeys,daykeys[1:]):
  if b!=a+1:continue
  date=str(dt.date(1970,1,1)+dt.timedelta(days=a));q=daily_index.loc[(r['fold'],r['seed'],r['budget'],r['arm'],r['mode'],date)];assert abs(float(q)-(eq[b]/eq[a]-1))<1e-8
 rows.append(dict(fold=r['fold'],seed=r['seed'],budget=r['budget'],arm=r['arm'],replay=r['mode'],entries=opens,exits=closes,turnover=r['turnover'],terminal_equity=r['equity'],ledger_difference=ledger-r['equity'],bad_cash_boundaries=bad,flat_cash_boundaries=recovered,hit=sum(t['reason']=='hit' for t in trades),timeout=sum(t['reason']=='timeout' for t in trades),gap=sum(t['reason']=='gap' for t in trades)))
 group=(r['fold'],r['seed'],r['budget'])
 if group!=cached_group:
  pp=np.load(B/f"runs/fold{group[0]}_seed{group[1]}/budget{group[2]}/shared_predictions.npz");cached_times=pp['timestamp'];cached_trend=pp['trend'];cached_group=group
 en=[e for e in events if e[1]=='entry'];et=np.array([e[0]*100-100 for e in en],dtype=np.int64);ix=np.searchsorted(cached_times,et);assert (ix<len(cached_times)).all() and np.array_equal(cached_times[ix],et);side=np.array([e[2] for e in en]);trend_sign=np.sign(cached_trend[ix]-.5);entry_summary.append(dict(fold=group[0],seed=group[1],budget=group[2],arm=r['arm'],replay=r['mode'],entries=len(en),trend_same=int((side*trend_sign>0).sum()),trend_opposite=int((side*trend_sign<0).sum()),trend_neutral=int((trend_sign==0).sum())));entries[(group,r['arm'],r['mode'])]={e[0]:e[2] for e in en}

 if bad:issues.append('unresolved_cash_boundary '+rel)
 if r['fold']==2 and r['budget']==50 and r['mode']=='calibrated':
  v0,st0=values(trades,start);v1,st1=values(trades,end);assert v0 is not None and v1 is not None;day_records.append(dict(seed=r['seed'],arm=r['arm'],start_equity=v0,end_equity=v1,daily_return=v1/v0-1,start_stale=st0,end_stale=st1))
  for event in events:
   if start<=event[0]<end:orders.append(dict(seed=r['seed'],arm=r['arm'],slot=event[0],utc=dt.datetime.fromtimestamp(event[0]/10,dt.timezone.utc).isoformat(),kind=event[1],side=event[2] if len(event)>2 else None,price=event[3] if len(event)>3 else None,reason=event[4] if len(event)>4 else None))
  for t in trades:
   if start<=t['entry_slot']<end or start<=t['exit_slot']<end:
    for k in ('entry_slot','exit_slot'):
     slot=t[k];actual=float(grid[slot-base]);expected=t['entry_price' if k=='entry_slot' else 'exit_price'];assert np.isfinite(actual) and abs(actual-expected)<1e-8;unique_slots[slot]=actual
  for hour in range(24):
   a=start+hour*36000;b=a+36000;ea,sa=values(trades,a);eb,sb=values(trades,b);hours.append(dict(seed=r['seed'],arm=r['arm'],hour_utc=hour,start_equity=ea,end_equity=eb,return_fraction=eb/ea-1 if ea is not None and eb is not None and ea>0 else None,start_stale=sa,end_stale=sb))
 print('ACCOUNTING',r['budget'],r['fold'],r['seed'],r['arm'],r['mode'],flush=True)
assert len(rows)==144 and len(day_records)==12
pairs=[]
for group,arm,mode in entries:
 if not arm.endswith('_real'):continue
 other=arm.replace('_real','_neutral');x=entries[(group,arm,mode)];y=entries[(group,other,mode)];both=x.keys()&y.keys();pairs.append(dict(fold=group[0],seed=group[1],budget=group[2],architecture=arm.replace('_real',''),replay=mode,real_entries=len(x),neutral_entries=len(y),same_time=len(both),same_side=sum(x[t]==y[t] for t in both),opposite_side=sum(x[t]!=y[t] for t in both),real_only=len(x.keys()-y.keys()),neutral_only=len(y.keys()-x.keys())))
pd.DataFrame(entry_summary).to_csv(R/'entry_relative_trend.csv',index=False);pd.DataFrame(pairs).to_csv(R/'entry_overlap.csv',index=False)
pd.DataFrame(rows).to_csv(R/'account_reconciliation.csv',index=False);pd.DataFrame(orders).to_csv(R/'aug05_orders.csv',index=False);pd.DataFrame(hours).to_csv(R/'aug05_hourly.csv',index=False);pd.DataFrame(day_records).to_csv(R/'aug05_daily.csv',index=False)
sl=grid[start-base:end-base];bad=np.flatnonzero(~np.isfinite(sl)|(sl<=0));groups=np.split(bad,np.where(np.diff(bad)>1)[0]+1) if len(bad) else [];gaps=[{'start_utc':dt.datetime.fromtimestamp((start+int(g[0]))/10,dt.timezone.utc).isoformat(),'end_exclusive_utc':dt.datetime.fromtimestamp((start+int(g[-1])+1)/10,dt.timezone.utc).isoformat(),'slots':len(g)} for g in groups if len(g)];(R/'aug05_grid_gaps.json').write_text(json.dumps({'grid_slots':len(sl),'invalid_slots':len(bad),'gaps':gaps,'note':'cache invalidates stale and duplicate rows but does not preserve their individual reason'},indent=2));print('AUG05_SOURCE_SLOTS',len(unique_slots),flush=True)
source=DecimalMidpoint(max_groups=4);verified=[]
for j,(slot,mid) in enumerate(sorted(unique_slots.items())):
 exact=source.midpoint(slot*100);error=abs(float(exact)-mid);assert error<1e-8,(slot,error);verified.append({'utc_ms':slot*100,'error_usdt':error})
 if j%100==0:print('AUG05_DECIMAL_SOURCE',j,'/',len(unique_slots),flush=True)
(R/'aug05_source_verification.json').write_text(json.dumps({'unique_entry_exit_slots':len(verified),'max_midpoint_difference_usdt':max((x['error_usdt'] for x in verified),default=0),'note':'all unique entry and exit prices checked against Gate source Decimal rows, not every intervening quote'},indent=2));(R/'accounting_issues.json').write_text(json.dumps(issues,indent=2));print('ACCOUNTING_COMPLETE',len(rows),'issues',len(issues),flush=True)
