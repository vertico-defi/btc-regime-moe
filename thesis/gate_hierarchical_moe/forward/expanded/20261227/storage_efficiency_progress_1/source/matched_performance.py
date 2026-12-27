"""Matched-date aggregates from the expansion's own completed daily marks.

This module never accesses the original paper service. It reports only days
whose complete 100-ms quote grid and both adjacent midnight marks are present.
"""
import json, math, statistics
DAY=86400000
SLOTS=864000

def daily_returns(db):
 days={int(d):(int(n),int(v or 0)) for d,n,v in db.execute('SELECT CAST(t/86400000 AS INTEGER),count(*),sum(CASE WHEN bid IS NOT NULL AND ask IS NOT NULL THEN 1 ELSE 0 END) FROM ticks GROUP BY CAST(t/86400000 AS INTEGER)')}
 marks={}
 for t,key,equity,valid in db.execute('SELECT t,account,equity,quote_valid FROM daily_marks ORDER BY account,t'):
  marks.setdefault(key,[]).append((t,equity,valid))
 out={}
 for key,rows in marks.items():
  series={}
  for (t,a,qa),(u,b,qb) in zip(rows,rows[1:]):
   if t%DAY or u!=t+DAY or not qa or not qb or a is None or b is None or a<=0 or days.get(t//DAY)!=(SLOTS,SLOTS):continue
   if not math.isfinite(a) or not math.isfinite(b) or b<=0:continue
   change=b/a-1
   if not math.isfinite(change):raise ValueError('nonfinite daily return')
   series[t//DAY]=change
  out[key]=series
 return out

def _summary(values):
 if not values:return {'days':0,'gross_return':None,'sharpe':None,'fewer_than_30_returns':True}
 gross=math.prod(1+x for x in values)-1
 sd=statistics.stdev(values) if len(values)>1 else None
 return {'days':len(values),'gross_return':gross,'sharpe':statistics.mean(values)/sd*math.sqrt(365) if sd and sd>0 else None,'fewer_than_30_returns':len(values)<30}

def paired(series,cohorts):
 """Produce only registered same-cohort preset pairs; never infer aliases."""
 result=[]
 specs=[('6A P versus G','6A.P.p20.e{seed}','6A.G.p20.e{seed}'),('6A H versus G','6A.H.p20.e{seed}','6A.G.p20.e{seed}'),('6A S versus G','6A.S.p20.e{seed}','6A.G.p20.e{seed}'),('3A N versus A','REFERENCE.N.e{seed}','REFERENCE.A.e{seed}')]
 for cid,c in sorted(cohorts.items()):
  roster=set(c['roster'])
  for label,left,right in specs:
   for seed in (42,43,44):
    a,b=left.format(seed=seed),right.format(seed=seed)
    if a not in roster or b not in roster:continue
    aid=json.dumps([cid,a],ensure_ascii=True,separators=(',',':'));bid=json.dumps([cid,b],ensure_ascii=True,separators=(',',':'))
    x,y=series.get(aid,{}),series.get(bid,{})
    common=sorted(x.keys() & y.keys());av=[x[d] for d in common];bv=[y[d] for d in common]
    result.append({'cohort':cid,'comparison':label,'seed':seed,'left_policy':a,'right_policy':b,'left':_summary(av),'right':_summary(bv),'mean_daily_difference':statistics.mean([p-q for p,q in zip(av,bv)]) if common else None,'unmatched_left_days':len(x.keys()-y.keys()),'unmatched_right_days':len(y.keys()-x.keys())})
 return result

def seed_dispersion(pairs,series):
 """Compare seed means only over dates common to all paired accounts."""
 groups={}
 for row in pairs:
  groups.setdefault((row['cohort'],row['comparison']),[]).append(row)
 out=[]
 for (cohort,comparison),rows in sorted(groups.items()):
  if len({r['seed'] for r in rows})!=len(rows):raise ValueError('duplicate seed in matched comparison')
  accounts=[]
  for row in rows:
   keys=[json.dumps([cohort,row[k]],ensure_ascii=True,separators=(',',':')) for k in ('left_policy','right_policy')];accounts.append([series.get(k,{}) for k in keys])
  common=set.intersection(*(set(s) for pair in accounts for s in pair)) if accounts else set()
  x=[statistics.mean([left[d]-right[d] for d in sorted(common)]) for left,right in accounts] if common else []
  out.append({'cohort':cohort,'comparison':comparison,'seed_count':len(rows),'common_days':len(common),'mean_of_seed_daily_differences':statistics.mean(x) if x else None,'sample_sd_of_seed_daily_differences':statistics.stdev(x) if len(x)>1 else None})
 return out
