"""Hash only authorized pre-2026 midpoint partitions in bounded chunks."""
import hashlib,json,time,calendar,datetime as dt,os
from pathlib import Path
P=Path(__file__).resolve().parent;source=P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat';base=dt.datetime(2021,7,1,tzinfo=dt.timezone.utc);out={};start=time.monotonic()
with source.open('rb') as f:
 for y in range(2021,2026):
  for m in range(7 if y==2021 else 1,13):
   size=calendar.monthrange(y,m)[1]*86400*10*8;h=hashlib.sha256();left=size
   while left:
    block=f.read(min(left,4194304))
    if not block:raise EOFError('midpoint archive truncated')
    h.update(block);left-=len(block);time.sleep(.025)
   out[f'{y:04d}-{m:02d}']={'bytes':size,'sha256':h.hexdigest()};print('HASHED_MONTH',f'{y:04d}-{m:02d}','elapsed_s',round(time.monotonic()-start,1),flush=True)
target=P/'data/midpoint_hashes.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps({'source':str(source.resolve()),'months':out},indent=2));os.replace(tmp,target);print('HASHES_COMPLETE',len(out),flush=True)
