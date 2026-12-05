"""Paired seven-day-block comparisons of original and mixed-timing fits."""
import json,argparse
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];SEEDS=[11,23,37];MODELS=['gate_only','nonlinear','moe']

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',default='runs/stale_stress');p.add_argument('--out');p.add_argument('--allow-incomplete',action='store_true');a=p.parse_args();root=Path(a.root);out=Path(a.out) if a.out else root/'analysis';out.mkdir(parents=True,exist_ok=True);rows=[];daily=[]
 for fold in FOLDS:
  for seed in SEEDS:
   if a.allow_incomplete and not all((root/f'{fold}_{seed}_{name}_selection.json').exists() for name in MODELS):continue
   data={}
   for name in MODELS:
    tag=f'{fold}_{seed}_{name}';p=root/(tag+'_selection.json');q=root/(tag+'_forecasts.parquet')
    if not p.exists() or not q.exists():raise FileNotFoundError(tag)
    data['stress_'+name]=pd.read_parquet(q)
   for name in ('nonlinear','moe'):
    p=Path('runs/historical_extensions')/f'h2_{fold}_{seed}_basic_{name}_forecasts.parquet';d=pd.read_parquet(p,columns=['t','actual_change','prediction_change','delay_prediction_change']);data['original_'+name]=d.rename(columns={'prediction_change':'current_prediction','delay_prediction_change':'delayed_prediction'})
   t=data['stress_gate_only'].t.to_numpy();truth=data['stress_gate_only'].actual_change.to_numpy();date=pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d');df=pd.DataFrame({'date':date,'n':1,'persistence':abs(truth)})
   for name,f in data.items():
    assert np.array_equal(f.t.to_numpy(),t) and np.array_equal(f.actual_change.to_numpy(),truth),name
    for timing in ('current','delayed'):df[name+'_'+timing]=abs(truth-f[timing+'_prediction'].to_numpy())
   assert np.array_equal(data['stress_gate_only'].current_prediction.to_numpy(),data['stress_gate_only'].delayed_prediction.to_numpy())
   g=df.groupby('date').sum().reset_index();g['fold']=fold;g['seed']=seed
   for name in ('nonlinear','moe'):
    for timing in ('current','delayed'):
     g[f'{name}_{timing}_stress_minus_original']=g[f'stress_{name}_{timing}']-g[f'original_{name}_{timing}'];g[f'{name}_{timing}_stress_minus_gate']=g[f'stress_{name}_{timing}']-g[f'stress_gate_only_{timing}'];g[f'{name}_{timing}_original_minus_gate']=g[f'original_{name}_{timing}']-g[f'stress_gate_only_{timing}']
   for name in ('nonlinear','moe'):
    for training in ('stress','original'):g[f'{name}_{training}_delayed_minus_current']=g[f'{training}_{name}_delayed']-g[f'{training}_{name}_current']
   for timing in ('current','delayed'):
    g[f'{timing}_stress_moe_minus_nonlinear']=g[f'stress_moe_{timing}']-g[f'stress_nonlinear_{timing}'];g[f'{timing}_original_moe_minus_nonlinear']=g[f'original_moe_{timing}']-g[f'original_nonlinear_{timing}']
   daily.append(g);rows.append({'fold':fold,'seed':seed,'n':len(t),**{c:float(df[c].mean()) for c in df.columns if c not in ('date','n')}});print('verified',fold,seed,flush=True)
 if not daily:raise ValueError('no completed fold/seed groups')
 dd=pd.concat(daily,ignore_index=True);dd.to_csv(out/'daily.csv',index=False);results=[]
 for col in dd.columns:
  if 'minus' not in col:continue
  q=dd.groupby('fold').apply(lambda z:z[col].sum()/z.n.sum(),include_groups=False);results.append({'comparison':col,'difference_usdt':float(dd[col].sum()/dd.n.sum()),'ci_7day':interval(dd,col),'quarters_negative':int((q<0).sum()),'quarters_positive':int((q>0).sum()),'quarter_differences':q.to_dict()})
 r=pd.DataFrame(rows);n=r.n.sum();scores={col:float((r[col]*r.n).sum()/n) for col in r.columns if col not in ('fold','seed','n')};summary={'n_seed_origins':int(n),'scores':scores,'paired':results,'fold_seed':rows,'timing':'50/50 Bernoulli, shared per-fold/seed/epoch draws across new models and learning rates; timing indicator appended to mixed models; original checkpoints have 16 inputs and no indicator; validation uses fixed 50/50 draw'};(out/'results.json').write_text(json.dumps(summary,indent=2));print(json.dumps({'n_seed_origins':summary['n_seed_origins'],'scores':scores,'paired':results},indent=2),flush=True)
if __name__=='__main__':main()
