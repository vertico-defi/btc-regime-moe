"""Aggregate matched temporal forecasts, paired by origin and grouped by day."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
from midpoint_horizons import FOLDS
from temporal_moe_models import counts
root=Path('runs/temporal_moe');models=['original','matched_latest','temporal_moe','single_temporal'];groups=[]
for fold,_ in FOLDS:
 for seed in (11,23,37):
  frames={m:pd.read_parquet(root/f'{fold}_{seed}_{m}_forecasts.parquet') for m in models};a=frames['original'];t=a.t.to_numpy();y=a.actual_change.to_numpy();z={'date':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d'),'persistence':abs(y)}
  for m,f in frames.items():assert np.array_equal(t,f.t.to_numpy()) and np.array_equal(y,f.actual_change.to_numpy());z[m]=abs(y-f.prediction_change.to_numpy())
  z=pd.DataFrame(z);z['primary']=z.temporal_moe-z.matched_latest;z['secondary']=z.temporal_moe-z.single_temporal;z['original_delta']=z.temporal_moe-z.original;g=z.groupby('date').agg(n=('persistence','size'),**{k:(k,'sum') for k in ['persistence']+models+['primary','secondary','original_delta']}).reset_index();g['fold']=fold;g['seed']=seed;groups.append(g)
d=pd.concat(groups,ignore_index=True);d.to_csv(root/'daily.csv',index=False);results=[]
for fold,g in list(d.groupby('fold'))+[('pooled',d)]:
 n=int(g.n.sum());maes={k:float(g[k].sum()/n) for k in ['persistence']+models};r={'fold':fold,'origins':n//3,'dates':int(g.date.nunique()),'mae_usdt':maes,'skill_pct':{k:100*(1-maes[k]/maes['persistence']) for k in models}}
 for k in ('primary','secondary','original_delta'):r[k]={'delta_usdt':float(g[k].sum()/n),'paired_7day_ci_usdt':interval(g,k)}
 results.append(r)
result={'parameters':counts(),'rows':results,'primary':'temporal_moe minus matched_latest','bootstrap':'daily paired loss sums, seven-day circular blocks, seeds grouped by dates'};Path('reports/temporal-moe-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'phase':'analysis_complete','result':result}),flush=True)
lines=['# 60-second midpoint: temporal expert comparison','','See the [registered protocol](temporal-moe-protocol.md). Errors are USDT; negative paired differences favor the temporal MoE. All models use identical origins within each fold.','', '| Fold | Origins | Persistence | Original | Matched latest | Temporal MoE | Single temporal | Primary Δ [95%] |','|---|---:|---:|---:|---:|---:|---:|---:|']
for r in results:
 m=r['mae_usdt'];p=r['primary'];lo,hi=p['paired_7day_ci_usdt'];lines.append(f"| {r['fold']} | {r['origins']:,} | {m['persistence']:.4f} | {m['original']:.4f} | {m['matched_latest']:.4f} | {m['temporal_moe']:.4f} | {m['single_temporal']:.4f} | {p['delta_usdt']:+.4f} [{lo:+.4f}, {hi:+.4f}] |")
lines+=['','The [machine-readable aggregate](temporal-moe-results.json) includes skill versus persistence and paired temporal-versus-single and temporal-versus-original intervals. Raw forecasts and checkpoints remain local.'];Path('reports/temporal-moe-results.md').write_text('\n'.join(lines)+'\n')
