"""Independent stratified brute-force verification of completed scan rows."""
import csv,math,sys
from pathlib import Path
import numpy as np
from label_reference import first_hit
P=Path(__file__).resolve().parent
path=P/'data/phase0.csv'
x=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64')
checks=0
with path.open() as f:
 for num,row in enumerate(csv.DictReader(f)):
  if num%997!=0:continue
  i=(int(row['decision_utc_ms'])-1625097600000)//100
  result=first_hit(x[i:min(i+6002,1421280000)]); expected={None:-1,'NEITHER':0,'UP':1,'DOWN':2}[result['outcome']]
  if int(row['outcome'])!=expected:raise AssertionError((i,row,result))
  if result['hit_slot'] is not None:assert int(row['hit_utc_ms'])==1625097600000+(i+result['hit_slot'])*100
  checks+=1
print('INDEPENDENT_REFERENCE_CHECKS',checks,flush=True)
