"""Verify same-origin horizon predictions and aggregate daily paired uncertainty."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from midpoint_horizons import HORIZONS,FOLDS
from historical_report import interval
root=Path('runs/midpoint_horizons');groups=[]
for h in HORIZONS:
 for fold,_ in FOLDS:
  for seed in (11,23,37):
   a=pd.read_parquet(root/f'h{h}_{fold}_{seed}_two_forecasts.parquet');b=pd.read_parquet(root/f'h{h}_{fold}_{seed}_single_forecasts.parquet');assert np.array_equal(a.t,b.t) and np.array_equal(a.actual_change,b.actual_change);y=a.actual_change.to_numpy();z=pd.DataFrame({'date':pd.to_datetime(a.t,unit='us',utc=True).dt.strftime('%Y-%m-%d'),'persistence':abs(y),'moe':abs(y-a.prediction_change.to_numpy()),'single':abs(y-b.prediction_change.to_numpy())});z['moe_minus_persistence']=z.moe-z.persistence;z['single_minus_persistence']=z.single-z.persistence;z['moe_minus_single']=z.moe-z.single;g=z.groupby('date').agg(n=('moe','size'),**{k:(k,'sum') for k in ('persistence','moe','single','moe_minus_persistence','single_minus_persistence','moe_minus_single')}).reset_index();g['horizon']=h;g['fold']=fold;g['seed']=seed;groups.append(g)
d=pd.concat(groups,ignore_index=True);d.to_csv(root/'daily.csv',index=False);common=set.intersection(*(set(d.loc[d.horizon==h,'date']) for h in HORIZONS));rows=[]
for group,frame in [('all',d),('common_dates',d[d.date.isin(common)])]:
 for h,g in frame.groupby('horizon'):
  n=g.n.sum();p=g.persistence.sum()/n;m=g.moe.sum()/n;s=g.single.sum()/n;rows.append({'population':group,'horizon_seconds':int(h),'origins':int(n//3),'dates':int(g.date.nunique()),'persistence_mae':float(p),'moe_mae':float(m),'moe_skill_pct':float(100*(1-m/p)),'moe_minus_persistence_7day_ci_usdt':interval(g,'moe_minus_persistence'),'single_mae':float(s),'single_skill_pct':float(100*(1-s/p)),'single_minus_persistence_7day_ci_usdt':interval(g,'single_minus_persistence'),'moe_minus_single_7day_ci_usdt':interval(g,'moe_minus_single')})
r={'rows':rows,'common_dates':len(common),'bootstrap':'seven-day circular blocks of daily paired loss sums; seeds grouped within dates'};Path('reports/midpoint-horizons-results.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'phase':'analysis_complete','result':r}),flush=True)
lines=['# Direct Gate midpoint forecasts by horizon','','Development only; persisted midpoint is the baseline. Inputs, decision grid, chronological folds, seeds and tuning budget follow [the protocol](midpoint-horizons-protocol.md). The uncertainty intervals are paired seven-day calendar-block intervals on MAE differences in USDT; repeated seeds are grouped within dates.','', '| Horizon | Eligible decisions | Dates | Persistence MAE | MoE MAE | MoE skill | MoE − persistence 95% interval | Single MAE | Single skill | Single − persistence 95% interval |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for row in rows:
 if row['population']!='all':continue
 lo,hi=row['moe_minus_persistence_7day_ci_usdt'];sl,sh=row['single_minus_persistence_7day_ci_usdt'];lines.append(f"| {row['horizon_seconds']}s | {row['origins']:,} | {row['dates']} | {row['persistence_mae']:.4f} | {row['moe_mae']:.4f} | {row['moe_skill_pct']:+.3f}% | [{lo:+.4f}, {hi:+.4f}] | {row['single_mae']:.4f} | {row['single_skill_pct']:+.3f}% | [{sl:+.4f}, {sh:+.4f}] |")
lines+=['| 5s / 15s | pending | — | — | — | — | — | — | — | — |','','The fine-resolution Gate data currently available do not span the training and validation periods of the four folds. They cannot establish 5s or 15s model results. Full training, validation and evaluation counts are in [the coverage inventory](midpoint-horizons-coverage.json).','','## Common-date comparison','',f'All supported horizons share {len(common)} evaluation dates. These are date-matched results; the intraday decision times can still differ.','','| Horizon | Eligible decisions | Persistence MAE | MoE MAE | MoE skill | Single MAE | Single skill |','|---|---:|---:|---:|---:|---:|---:|']
for row in rows:
 if row['population']=='common_dates':lines.append(f"| {row['horizon_seconds']}s | {row['origins']:,} | {row['persistence_mae']:.4f} | {row['moe_mae']:.4f} | {row['moe_skill_pct']:+.3f}% | {row['single_mae']:.4f} | {row['single_skill_pct']:+.3f}% |")
lines+=['','See [the machine-readable results](midpoint-horizons-results.json) for all paired intervals, including MoE versus single network. Raw per-origin forecasts and checkpoints remain local.']
Path('reports/midpoint-horizons-results.md').write_text('\n'.join(lines)+'\n')
