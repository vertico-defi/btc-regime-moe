"""Verify expected completed fits and identical decision/target populations."""
import json,sys
from pathlib import Path
import numpy as np,pandas as pd,torch
ROOT=Path('runs/historical_extensions');FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];MODELS=['linear','nonlinear','moe'];FEATURES=['basic','depth'];SEEDS=[11,23,37];H=[2,10,30]
def main():
 count=0;summary=[]
 for h in H:
  for fold in FOLDS:
   reference=None
   for seed in SEEDS:
    for feature in FEATURES:
     for name in MODELS:
      tag=f'h{h}_{fold}_{seed}_{feature}_{name}';sel=json.loads((ROOT/(tag+'_selection.json')).read_text());f=pd.read_parquet(ROOT/(tag+'_forecasts.parquet'));t=f.t.to_numpy('int64');actual=f.actual_change.to_numpy();pred=f.prediction_change.to_numpy();delay=f.delay_prediction_change.to_numpy();assert len(t)==sel['n'] and np.isfinite(actual).all() and np.isfinite(pred).all() and np.isfinite(delay).all() and (np.diff(t)>0).all()
      if reference is None:reference=(t,actual)
      else:assert np.array_equal(t,reference[0]) and np.array_equal(actual,reference[1]),tag
      for key,val in [('mae',np.mean(abs(actual-pred))),('delayed_mae',np.mean(abs(actual-delay))),('persistence_mae',np.mean(abs(actual)))]:assert np.isclose(sel[key],val,atol=1e-5,rtol=1e-6),(tag,key,sel[key],val)
      ck=ROOT/f"{tag}_{sel['lr']}_best.pt";latest=ROOT/f"{tag}_{sel['lr']}_latest.pt";assert ck.exists() and latest.exists();c=torch.load(ck,map_location='cpu',weights_only=False);assert c['best_epoch']==sel['selected_epoch'] and c['horizon_steps']==h and c['features']==feature and c['fold']==fold and c['seed']==seed and c['name']==name and 'optimizer' in c and 'numpy_rng' in c and 'torch_rng' in c
      count+=1
   summary.append({'horizon_seconds':h*30,'fold':fold,'identical_origins_per_model_seed':len(reference[0])});print(json.dumps(summary[-1]),flush=True)
 assert count==216;Path('runs/historical_report').mkdir(exist_ok=True,parents=True);Path('runs/historical_report/completion_verification.json').write_text(json.dumps({'combinations':count,'groups':summary,'method':'exact t and target equality across both feature sets, all models and seeds; recomputed MAEs; checkpoint structure'},indent=2));print('verified combinations',count,flush=True)
if __name__=='__main__':main()
