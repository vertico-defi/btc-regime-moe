"""Bounded real-data check of the replay midpoint and decimal readers."""
import json,os,time
import numpy as np
from inputs4a import ROOT
from grid4a import Grid
from decimal4a import DecimalMidpoint
from feature_stage4a import atomic,sha

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('historical grid check requires guard')
 started=time.monotonic();lo=1672531200000;end=lo+86400000
 path=ROOT/'l1_projection/2023-01.json';receipt=json.loads((ROOT/'l1_projection/2023-01.receipt.json').read_text())
 if sha(path)!=receipt['projection_sha256']:raise ValueError('projection digest mismatch')
 grid=Grid().read(lo,end);rows=json.loads(path.read_bytes());valid=[];matches=0
 for row in rows:
  t=row['utc_ms']
  if t<lo:continue
  if t>=end:break
  book=row['row'];v=float(grid[(t-lo)//100]);good=bool(book and book['valid'] and not book['duplicate'])
  if good:
   mid=(float(book['book'][0])+float(book['book'][2]))/2
   if v!=mid:raise ValueError('grid mismatch at valid minute')
   matches+=1;valid.append(t)
  elif not np.isnan(v):raise ValueError('grid mismatch at unavailable minute')
 if len(valid)<32:raise ValueError('insufficient sample support')
 ref=DecimalMidpoint();errors=[]
 for i in np.linspace(0,len(valid)-1,32,dtype=int):
  t=valid[i];exact=float(ref.midpoint(t));value=float(grid[(t-lo)//100]);errors.append(abs(exact-value))
  if errors[-1]>1e-10:raise ValueError('decimal/grid midpoint mismatch')
 result={'status':'pass','scope':'one day historical price-reader pilot; no account or model fitting','minute_matches':matches,'decimal_checks':len(errors),'decimal_max_abs_error':max(errors),'seconds':round(time.monotonic()-started,3)}
 atomic('grid_reader_pilot.json',result);print(json.dumps(result),flush=True);return result
