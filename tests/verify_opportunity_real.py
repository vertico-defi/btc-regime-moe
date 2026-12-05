"""Independent scalar checks of sampled opportunity labels on local bars."""
import sys
sys.path.insert(0,'src')
from pathlib import Path
import numpy as np,pandas as pd
from argparse import Namespace
from study import load,STEP

def main():
 d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));q=pd.concat([pd.read_parquet(Path('runs/historical_depth')/p[0].name) for p in paths],ignore_index=True);d=d.merge(q,on='t',how='left',validate='one_to_one',sort=False);l=pd.read_parquet('runs/opportunity_v2/grid_labels.parquet');assert np.array_equal(d.t.to_numpy('int64'),l.t.to_numpy('int64'));rng=np.random.default_rng(42);indices=rng.choice(len(d),size=200,replace=False)
 for i in indices:
  x=d.iloc[i];label=-1;event=0;reason='entry_missing';worst=float('inf');j=min(i+1,len(d)-1);e=d.iloc[j];entry_ok=e.t==x.t+STEP and bool(e.gvalid) and np.isfinite(e.gate_ask) and e.gate_ask>0 and e.gate_ask_qty>=.001 and np.isfinite(e.gbook_us) and e.gbook_us>=x.t+500_000 and e.gbook_us<e.t
  if entry_ok:
   reason='active'
   for k in range(1,32):
    z=d.iloc[min(i+k,len(d)-1)];good=z.t==x.t+k*STEP and bool(z.gvalid) and np.isfinite(z.gate_bid) and z.gate_bid>0 and z.gate_bid_qty>=.001 and np.isfinite(z.gbook_us) and z.gbook_us<z.t
    if not good:reason='path_missing_or_depth';break
    net=(z.gate_bid*(1-.0005)-e.gate_ask*(1+.0005))/e.gate_ask;worst=min(worst,net);tp=net>=.002;sl=net<=-.0025
    if k==31:
     if tp or sl:reason='barrier_timeout_tie'
     else:label=2;event=k;reason='timeout'
     break
    if tp or sl:label=0 if tp else 1;event=k;reason='profit_target' if tp else 'loss_limit';break
  saved=l.iloc[i];assert (int(saved.label),int(saved.event_step),saved.reason)==(label,event,reason),(i,saved.reason,reason)
  if np.isfinite(worst):assert np.isclose(saved.worst_net,min(worst,0),atol=1e-12)
  else:assert np.isnan(saved.worst_net)
 print('200 independent real-grid label checks passed')
if __name__=='__main__':main()
