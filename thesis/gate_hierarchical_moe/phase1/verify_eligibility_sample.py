import csv
import numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent;x=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');n=0
with (P/'data/phase0_corrected.csv').open() as f:
 for num,row in enumerate(csv.DictReader(f)):
  if num%997:continue
  i=(int(row['decision_utc_ms'])-1625097600000)//100;v=x[max(0,i-18000):i+1];expect=i>=18000 and np.all(np.isfinite(v)&(v>0));assert bool(int(row['eligible_at_t']))==expect;n+=1
print('ELIGIBILITY_BRUTE_FORCE_PASS',n)
