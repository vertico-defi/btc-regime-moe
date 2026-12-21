"""Resolve ambiguous threshold rows using original decimal order-book prices."""
import csv,datetime,json,math
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
import numpy as np,pyarrow as pa,pyarrow.parquet as pq
P=Path(__file__).resolve().parent;ROOT=P.parents[1];cache=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64')
from decimal_midpoint import DecimalMidpoint
raw=DecimalMidpoint()
def midpoint(t):
 m=raw.midpoint(t)
 saved=float(cache[(t-1625097600000)//100]);assert math.isfinite(saved) and abs(saved-float(m))<1e-8,(t,saved,m)
 return m
rows=[]
with (P/'data/phase0_precision_ambiguous.csv').open() as f:
 for row in csv.DictReader(f):
  t=int(row['decision_utc_ms']);first=int(row['hit_utc_ms']);anchor=midpoint(t+100);out=-1;trigger=None;reason='gap_or_end'
  for tt in range(first,t+600101,100):
   idx=(tt-1625097600000)//100;v=float(cache[idx]);
   if not math.isfinite(v) or v<=0:break
   up=v*200-float(anchor)*201;down=v*200-float(anchor)*199;tol=400*np.finfo(float).eps*max(v,float(anchor))
   if abs(up)<=tol or abs(down)<=tol:
    m=midpoint(tt);u=m*200-anchor*201;d=m*200-anchor*199
   else:u=up;d=down
   if u>=0:out=1;trigger=tt;reason='exact_first_hit';break
   if d<=0:out=2;trigger=tt;reason='exact_first_hit';break
  else:out=0;reason='complete_no_hit'
  rows.append(dict(decision_utc_ms=t,anchor=str(anchor),original_ambiguity_utc_ms=first,resolved_outcome=out,resolved_hit_utc_ms=trigger,resolution=reason))
output=P/'data/phase0_precision_resolved.json';output.write_text(json.dumps(rows,indent=2));print('RESOLVED',len(rows),'unresolved',sum(r['resolved_outcome']<0 for r in rows),flush=True)
