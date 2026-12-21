"""Cross-budget common-forecast and daily-Sharpe reconciliations."""
from pathlib import Path
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe_phase1b_20261219';rows=[]
for fold in (1,2,3):
 for seed in (42,43,44):
  a=np.load(B/f'runs/fold{fold}_seed{seed}/budget50/shared_predictions.npz');b=np.load(B/f'runs/fold{fold}_seed{seed}/budget300/shared_predictions.npz')
  for key in ('timestamp','b','trend','reversion','context','observed','hit','up'):
   assert np.array_equal(a[key],b[key]);rows.append({'fold':fold,'seed':seed,'array':key,'exact_equal':True})
pd.DataFrame(rows).to_csv(P/'results/common_forecast_checks.csv',index=False)
d=pd.read_csv(B/'review/daily_returns.csv');m=pd.read_csv(B/'review/metrics.csv');out=[]
for r in m.itertuples():
 q=d[(d.fold==r.fold)&(d.seed==r.seed)&(d.budget==r.budget)&(d.arm==r.arm)&(d.replay==r.replay)].daily_return.to_numpy();assert len(q)>1 and np.isfinite(q).all();sd=q.std(ddof=1);s=np.sqrt(365)*q.mean()/sd if sd>0 else np.nan
 if np.isfinite(s) and np.isfinite(r.sharpe):assert abs(s-r.sharpe)<1e-10
 else:assert np.isnan(s) and np.isnan(r.sharpe)
 out.append({'fold':r.fold,'seed':r.seed,'budget':r.budget,'arm':r.arm,'replay':r.replay,'days':len(q),'calculated_sharpe':s,'reported_sharpe':r.sharpe})
assert len(out)==144;pd.DataFrame(out).to_csv(P/'results/sharpe_reconciliation.csv',index=False);print('COMMON_AND_SHARPE_PASS',len(rows),len(out),flush=True)
