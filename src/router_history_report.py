"""Aggregate matched router comparisons with seven-day daily-block intervals."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
from midpoint_horizons import FOLDS
ROOT=Path('runs/router_history');groups=[]
for fold,_ in FOLDS:
 for seed in (11,23,37):
  h=pd.read_parquet(ROOT/f'{fold}_{seed}_history_forecasts.parquet');c=pd.read_parquet(ROOT/f'{fold}_{seed}_control_forecasts.parquet');assert all(np.array_equal(h[k].to_numpy(),c[k].to_numpy()) for k in ('t','actual_change','original_prediction','single_prediction'));y=h.actual_change.to_numpy();z=pd.DataFrame({'date':pd.to_datetime(h.t,unit='us',utc=True).dt.strftime('%Y-%m-%d'),'persistence':abs(y),'history':abs(y-h.prediction_change.to_numpy()),'control':abs(y-c.prediction_change.to_numpy()),'original':abs(y-h.original_prediction.to_numpy()),'single':abs(y-h.single_prediction.to_numpy())});z['primary']=z.history-z.control;z['vs_original']=z.history-z.original;z['vs_single']=z.history-z.single;g=z.groupby('date').agg(n=('history','size'),**{k:(k,'sum') for k in ('persistence','history','control','original','single','primary','vs_original','vs_single')}).reset_index();g['fold']=fold;g['seed']=seed;groups.append(g)
d=pd.concat(groups,ignore_index=True);d.to_csv(ROOT/'daily.csv',index=False);rows=[]
for fold,g in list(d.groupby('fold'))+[('pooled',d)]:
 n=int(g.n.sum());mae={k:float(g[k].sum()/n) for k in ('persistence','history','control','original','single')};r={'fold':fold,'origins':n//3,'dates':int(g.date.nunique()),'mae_usdt':mae}
 for k in ('primary','vs_original','vs_single'):r[k]={'difference_usdt':float(g[k].sum()/n),'paired_7day_ci_usdt':interval(g,k)}
 rows.append(r)
result={'rows':rows,'primary':'history minus control','bootstrap':'daily paired loss sums, seven-day blocks, seeds grouped by dates'};Path('reports/router-history-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'phase':'analysis_complete','rows':rows}),flush=True)
lines=['# Frozen-expert router history study','','See the [registered protocol](router-history-protocol.md). Lower MAE is better; all comparisons use identical origins and the frozen experts evaluated on the real ordered history. Error differences are USDT, with paired seven-day intervals.','','| Fold | Origins | Persistence | Original router | Control router | History router | Single temporal | History − control [95%] | History − single [95%] |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
for r in rows:
 m=r['mae_usdt'];p=r['primary'];s=r['vs_single'];pl,ph=p['paired_7day_ci_usdt'];sl,sh=s['paired_7day_ci_usdt'];lines.append(f"| {r['fold']} | {r['origins']:,} | {m['persistence']:.4f} | {m['original']:.4f} | {m['control']:.4f} | {m['history']:.4f} | {m['single']:.4f} | {p['difference_usdt']:+.4f} [{pl:+.4f}, {ph:+.4f}] | {s['difference_usdt']:+.4f} [{sl:+.4f}, {sh:+.4f}] |")
lines+=['','[Aggregate JSON](router-history-results.json) includes the direct history-versus-original-router intervals. Per-origin records, caches and checkpoints remain local.'];Path('reports/router-history-results.md').write_text('\n'.join(lines)+'\n')
