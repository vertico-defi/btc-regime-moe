import sys,tempfile
from pathlib import Path
import pandas as pd,numpy as np
sys.path.insert(0,'src')
from forward_engine import Engine
from study import STEP

def test_component_restart():
 d=pd.read_parquet('runs/study/prepared/2024-10.parquet').iloc[1000:1450].reset_index(drop=True);v='runs/study/midpoint_336_cross_moe_best.pt';l='runs/router/2026-04-01_ablation.pt'
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/'ledger.sqlite';e=Engine(path,v,l);saved=[]
  for _,r in d.iterrows():
   t=int(r.t)
   if not (r.gvalid and r.ovalid):e.gap();continue
   if e.bar(t,r,t*1000+1):saved.append(t)
  assert saved;target=saved[0];assert e.outcome(target,100.,(target+2*STEP)*1000+1);e.ledger.close()
  # Replay identical validated bars after restart: duplicate forecasts are idempotent.
  e=Engine(path,v,l)
  for _,r in d.iterrows():
   t=int(r.t)
   if not (r.gvalid and r.ovalid):e.gap();continue
   assert not e.bar(t,r,t*1000+1)
  assert e.ledger.db.execute('select count(*) from forecasts').fetchone()[0]==len(saved);assert e.ledger.db.execute('select count(*) from outcomes').fetchone()[0]==1;e.gap();assert not e.bar(int(d.t.iloc[-1])+STEP,d.iloc[-1],(int(d.t.iloc[-1])+STEP)*1000+1);e.ledger.close()
 print('bar component: forecasts persisted, replay idempotent, gap requires warmup')
if __name__=='__main__':test_component_restart()
