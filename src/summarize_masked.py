"""Score the fixed fallback and masked MoE against saved identical-origin fits."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];SEEDS=[11,23,37]
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',default='runs/masked_stress');p.add_argument('--out',default='runs/masked_stress/analysis');a=p.parse_args();root=Path(a.root);out=Path(a.out);out.mkdir(parents=True,exist_ok=True);daily=[];rows=[]
 for fold in FOLDS:
  for seed in SEEDS:
   data={}
   for name,base in [('masked',root),('unchanged',Path('runs/stale_stress')),('gate_only',Path('runs/stale_stress'))]:
    n={'masked':'masked_moe','unchanged':'moe','gate_only':'gate_only'}[name];data[name]=pd.read_parquet(base/f'{fold}_{seed}_{n}_forecasts.parquet')
   orig=pd.read_parquet(f'runs/historical_extensions/h2_{fold}_{seed}_basic_nonlinear_forecasts.parquet');t=orig.t.to_numpy('int64');y=orig.actual_change.to_numpy();z=pd.DataFrame({'date':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d'),'n':1,'persistence_current':abs(y),'persistence_delayed':abs(y),'fixed_current':abs(y-orig.prediction_change.to_numpy()),'fixed_delayed':abs(y)})
   for name,f in data.items():
    assert np.array_equal(f.t.to_numpy(),t) and np.array_equal(f.actual_change.to_numpy(),y),name
    for timing in ('current','delayed'):z[name+'_'+timing]=abs(y-f[timing+'_prediction'].to_numpy())
   g=z.groupby('date').sum().reset_index();g['fold']=fold;g['seed']=seed
   for timing in ('current','delayed'):
    for comp in ('fixed','unchanged','gate_only','persistence'):g[f'{timing}_masked_minus_{comp}']=g['masked_'+timing]-g[comp+'_'+timing]
   daily.append(g);rows.append({'fold':fold,'seed':seed,'n':len(t),**{c:float(z[c].mean()) for c in z.columns if c not in ('date','n')}});print('verified',fold,seed,flush=True)
 d=pd.concat(daily,ignore_index=True);d.to_csv(out/'daily.csv',index=False);result=[]
 for col in d.columns:
  if 'masked_minus' not in col:continue
  q=d.groupby('fold').apply(lambda g:g[col].sum()/g.n.sum(),include_groups=False);result.append({'comparison':col,'difference_usdt':float(d[col].sum()/d.n.sum()),'ci_7day':interval(d,col),'quarters_negative':int((q<0).sum()),'quarters_positive':int((q>0).sum())})
 r=pd.DataFrame(rows);n=r.n.sum();scores={col:float((r[col]*r.n).sum()/n) for col in r.columns if col not in ('fold','seed','n')};summary={'n_per_seed':int(n/3),'scores':scores,'paired':result,'fold_seed':rows,'fixed_rule':'saved original nonlinear when OKX current; persistence when one-bar stale'};(out/'results.json').write_text(json.dumps(summary,indent=2));print(json.dumps({'n_per_seed':summary['n_per_seed'],'scores':scores,'paired':result},indent=2),flush=True)
if __name__=='__main__':main()
