"""Inference-only convex-hull hindsight analysis of saved full-expert forecasts."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
from midpoint_horizons import FOLDS
ROOT=Path('runs/full_experts');OUT=Path('runs/full_experts_hindsight');OUT.mkdir(parents=True,exist_ok=True);daily=[];max_recomb=0.0
for fold,_ in FOLDS:
 prior=None
 for seed in (11,23,37):
  f=pd.read_parquet(ROOT/f'{fold}_{seed}_moe_forecasts.parquet');t=f.t.to_numpy('int64')
  if prior is not None:assert np.array_equal(t,prior)
  prior=t;y=f.actual_change.to_numpy('float64');g=f.generalist_prediction.to_numpy('float64');s=f.specialist_prediction.to_numpy('float64');p=f.prediction_change.to_numpy('float64');c=f.constant_prediction.to_numpy('float64');w=f.specialist_weight.to_numpy('float64');assert np.isfinite(np.column_stack([y,g,s,p,c,w])).all() and ((w>=0)&(w<=1)).all();err=np.max(np.abs(p-((1-w)*g+w*s)));max_recomb=max(max_recomb,float(err));assert err<=5e-5,(fold,seed,err);lo=np.minimum(g,s);hi=np.maximum(g,s);bound=np.maximum(np.maximum(lo-y,y-hi),0);assert np.all(bound<=np.minimum(np.abs(y-g),np.abs(y-s))+1e-10);z=pd.DataFrame({'date':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d'),'generalist':abs(y-g),'specialist':abs(y-s),'constant':abs(y-c),'router':abs(y-p),'bound':bound,'disagreement':abs(g-s),'bracket':((y>=lo)&(y<=hi)).astype(float)});z['available']=z.generalist-z.bound;z['captured']=z.generalist-z.router;z['headroom']=z.router-z.bound;z['router_minus_constant']=z.router-z.constant;gg=z.groupby('date').agg(n=('router','size'),**{k:(k,'sum') for k in ('generalist','specialist','constant','router','bound','disagreement','bracket','available','captured','headroom','router_minus_constant')}).reset_index();gg['fold']=fold;gg['seed']=seed;daily.append(gg)
d=pd.concat(daily,ignore_index=True);d.to_csv(OUT/'daily.csv',index=False);rows=[]
for fold,g in list(d.groupby('fold'))+[('pooled',d)]:
 n=int(g.n.sum());mae={k:float(g[k].sum()/n) for k in ('generalist','specialist','constant','router','bound')};r={'fold':fold,'origins':n//3,'dates':int(g.date.nunique()),'mae_usdt':mae,'mean_absolute_expert_disagreement_usdt':float(g.disagreement.sum()/n),'bracket_fraction':float(g.bracket.sum()/n)}
 for k in ('available','captured','headroom','router_minus_constant'):r[k]={'difference_usdt':float(g[k].sum()/n),'paired_7day_ci_usdt':interval(g,k)}
 r['captured_fraction_of_hindsight_room']=r['captured']['difference_usdt']/r['available']['difference_usdt'] if r['available']['difference_usdt'] else None;rows.append(r)
result={'rows':rows,'max_mixture_recombination_difference_usdt':max_recomb,'hindsight_bound':'realized change if between the two expert forecasts; otherwise the nearer expert forecast; not a realizable forecast','bootstrap':'daily paired loss sums, seven-day circular blocks, seeds grouped within dates'};Path('reports/full-experts-hindsight.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)
lines=['# Full-experts convex-blend hindsight bound','','Inference only on saved development forecasts. The bound chooses the realized change when it falls between the two predictions and otherwise chooses the nearer prediction. It uses the outcome and is not an achievable forecast. Paired 95% intervals use seven-day daily blocks, grouping seeds within dates.','','| Fold | Origins | Generalist | Specialist | Constant | Router | Hindsight bound | Disagreement | Bracket | Router − bound [95%] |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for r in rows:
 m=r['mae_usdt'];h=r['headroom'];lo,hi=h['paired_7day_ci_usdt'];lines.append(f"| {r['fold']} | {r['origins']:,} | {m['generalist']:.4f} | {m['specialist']:.4f} | {m['constant']:.4f} | {m['router']:.4f} | {m['bound']:.4f} | {r['mean_absolute_expert_disagreement_usdt']:.4f} | {100*r['bracket_fraction']:.2f}% | {h['difference_usdt']:+.4f} [{lo:+.4f}, {hi:+.4f}] |")
lines+=['','[Aggregate JSON](full-experts-hindsight.json) gives paired intervals for available room and captured improvement, as well as router versus constant. Forecasts remain local.'];Path('reports/full-experts-hindsight.md').write_text('\n'.join(lines)+'\n')
