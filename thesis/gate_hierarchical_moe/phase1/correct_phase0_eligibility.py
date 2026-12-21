"""Correct 30-return lookback eligibility without changing the saved scan."""
import csv,os
import numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent;x=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64')
src=P/'data/phase0.csv';dst=P/'data/phase0_corrected.csv';tmp=dst.with_suffix('.tmp');day=-1;prefix=None;begin=0;rows=0
with src.open(newline='') as f,tmp.open('w',newline='') as g:
 r=csv.DictReader(f);w=csv.DictWriter(g,fieldnames=r.fieldnames);w.writeheader()
 for row in r:
  i=(int(row['decision_utc_ms'])-1625097600000)//100;d=i//864000
  if d!=day:
   day=d;begin=max(0,d*864000-18000);stop=min(len(x),(d+1)*864000);v=np.asarray(x[begin:stop]);prefix=np.r_[0,np.cumsum(~np.isfinite(v)|(v<=0),dtype=np.int64)]
  row['eligible_at_t']=str(int(i>=18000 and prefix[i-begin+1]-prefix[i-18000-begin]==0));w.writerow(row);rows+=1
os.replace(tmp,dst);print('CORRECTED_ROWS',rows,flush=True)
