"""Build causal feature table on committed Phase-0 decision rows, atomically."""
from pathlib import Path
import hashlib, json, os, time
import numpy as np,pandas as pd
from features import feature_chunk
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat'
BASE=1625097600000

def main():
 p=ROOT/'data/phase0_corrected.csv'
 if not p.exists(): raise FileNotFoundError('corrected, completed Phase 0 required')
 m=np.memmap(SOURCE,mode='r',dtype='float64');dest=ROOT/'data/features.csv';temp=dest.with_suffix('.tmp');first=True;previous=-1;count=0;started=time.monotonic()
 for df in pd.read_csv(p,chunksize=25000):
  t=df.decision_utc_ms.to_numpy(dtype=np.int64)
  if len(t)==0 or t[0]<=previous or np.any(np.diff(t)!=60000) or np.any((t-BASE)%100):raise ValueError('invalid decision grid')
  slots=(t-BASE)//100;raw=feature_chunk(m,slots,df.eligible_at_t.to_numpy(dtype=bool))
  pd.DataFrame({'decision_utc_ms':t,'log_vol':raw[:,0],'trend':raw[:,1],'z':raw[:,2]}).to_csv(temp,mode='w' if first else 'a',index=False,header=first)
  first=False;previous=t[-1];count+=len(t)
  if count%250000==0:print('FEATURES',count,'rows','rows_per_s',round(count/(time.monotonic()-started),1),flush=True)
 os.replace(temp,dest);h=hashlib.sha256()
 with dest.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 (ROOT/'data/features_manifest.json').write_text(json.dumps({'rows':count,'sha256':h.hexdigest(),'source':str(SOURCE.resolve())},indent=2));print('FEATURES_COMPLETE',count,flush=True)
if __name__=='__main__':main()
