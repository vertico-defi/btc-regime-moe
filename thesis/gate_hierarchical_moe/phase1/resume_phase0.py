"""Resume the sequential scan after truncating an uncommitted trailing line."""
import os,subprocess
from pathlib import Path
P=Path(__file__).resolve().parent;f=P/'data/phase0.csv';start=0
if f.exists() and f.stat().st_size:
 with f.open('r+b') as out:
  out.seek(0,2);end=out.tell();p=end-1
  while p>=0:
   out.seek(p)
   if out.read(1)==b'\n':break
   p-=1
  out.truncate(p+1);out.seek(0); lines=out.readlines()
  if len(lines)>1:
   ts=int(lines[-1].split(b',',1)[0]);start=(ts-1625097600000)//100+600
print('RESUME_GRID',start,flush=True)
subprocess.run([str(P/'phase0'),str(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat'),str(f),str(start)],check=True)
