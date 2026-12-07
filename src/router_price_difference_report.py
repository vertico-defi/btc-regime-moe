"""Inference-only routing-benefit stratification with paired daily block intervals."""
import json,subprocess
from pathlib import Path
import numpy as np,pandas as pd
from midpoint_horizons import FOLDS
OUT=Path('runs/router_price_difference');path=Path('reports/router-price-difference-thresholds.json');assert subprocess.check_output(['git','show','HEAD:'+str(path)])==path.read_bytes(),'commit frozen thresholds before reading forecast outcomes';cfg=json.loads(path.read_text());features=pd.read_parquet(OUT/'features.parquet');assert features.t.is_unique;lookup=features.set_index('t');daily=[];rows=[];names=['low','middle','high']
for fold,_ in FOLDS:
 cut=next(x for x in cfg['thresholds_training_only'] if x['fold']==fold);prior_t=None
 for seed in (11,23,37):
  f=pd.read_parquet(f'runs/full_experts/{fold}_{seed}_moe_forecasts.parquet',columns=['t','actual_change','prediction_change','constant_prediction','generalist_prediction','specialist_weight']);t=f.t.to_numpy('int64');assert len(t)==cut['evaluation_origins']
  if prior_t is not None:assert np.array_equal(t,prior_t)
  prior_t=t;v=lookup.reindex(t);assert v.eligible.fillna(False).all() and np.isfinite(v.difference_bps).all();bins=np.searchsorted(cut['training_tercile_bps'],v.difference_bps.to_numpy(),side='right');y=f.actual_change.to_numpy();loss=np.abs(y-f.prediction_change.to_numpy());base=np.abs(y-f.constant_prediction.to_numpy());g=np.abs(y-f.generalist_prediction.to_numpy());z=pd.DataFrame({'date':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d'),'group':bins,'weight':f.specialist_weight.to_numpy(),'moe_minus_constant':loss-base,'moe_minus_generalist':loss-g});a=z.groupby(['date','group']).agg(n=('weight','size'),weight=('weight','sum'),moe_minus_constant=('moe_minus_constant','sum'),moe_minus_generalist=('moe_minus_generalist','sum')).reset_index();a['fold']=fold;a['seed']=seed;daily.append(a)
d=pd.concat(daily,ignore_index=True);d.to_csv(OUT/'daily.csv',index=False)
def contrast(frame,draws=5000,block=7):
 a=frame.groupby(['date','group']).agg(n=('n','sum'),delta=('moe_minus_constant','sum')).unstack('group',fill_value=0).sort_index();n0=a['n'][0].to_numpy();n2=a['n'][2].to_numpy();v0=a['delta'][0].to_numpy();v2=a['delta'][2].to_numpy();rng=np.random.default_rng(42);blocks=int(np.ceil(len(a)/block));idx=((rng.integers(0,len(a),size=(draws,blocks))[:,:,None]+np.arange(block))%len(a)).reshape(draws,-1)[:,:len(a)];den0=n0[idx].sum(1);den2=n2[idx].sum(1);assert (den0>0).all() and (den2>0).all();dist=v0[idx].sum(1)/den0-v2[idx].sum(1)/den2;return [float(x) for x in np.quantile(dist,[.025,.975])]
for fold,g in list(d.groupby('fold'))+[('pooled',d)]:
 detail=[]
 for b in range(3):
  q=g[g.group==b];n=int(q.n.sum());detail.append({'group':names[b],'origins':n//3,'mean_specialist_weight':float(q.weight.sum()/n),'moe_minus_constant_usdt':float(q.moe_minus_constant.sum()/n),'moe_minus_generalist_usdt':float(q.moe_minus_generalist.sum()/n)})
 benefit_difference=detail[0]['moe_minus_constant_usdt']-detail[2]['moe_minus_constant_usdt'];rows.append({'fold':fold,'groups':detail,'high_minus_low_benefit_usdt':benefit_difference,'paired_7day_ci_usdt':contrast(g)})
r={'question':'does routing benefit increase with absolute Gate–OKX difference?','rows':rows,'thresholds_commit':'ef9cb7c','bootstrap':'seven-day circular blocks of daily high/low loss sums and counts jointly; seeds grouped within dates'};Path('reports/router-price-difference-results.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2),flush=True)
lines=['# Routing benefit by absolute Gate–OKX midpoint difference','','See the [preregistered protocol](router-price-difference-protocol.md) and [training-only thresholds](router-price-difference-thresholds.json). Negative MAE differences favor the learned MoE; counts are distinct decision times, with seeds combined.','','| Fold | Group | Origins | Specialist weight | MoE − constant MAE | MoE − generalist MAE |','|---|---|---:|---:|---:|---:|']
for r in rows:
 for x in r['groups']:lines.append(f"| {r['fold']} | {x['group']} | {x['origins']:,} | {100*x['mean_specialist_weight']:.2f}% | {x['moe_minus_constant_usdt']:+.5f} | {x['moe_minus_generalist_usdt']:+.5f} |")
lines+=['','Positive high-minus-low values mean routing benefit increases in the high-difference group. Paired 95% intervals resample seven-day blocks of the same dates for both groups.','','| Fold | High − low benefit, USDT | 95% interval |','|---|---:|---:|']
for r in rows:
 lo,hi=r['paired_7day_ci_usdt'];lines.append(f"| {r['fold']} | {r['high_minus_low_benefit_usdt']:+.5f} | [{lo:+.5f}, {hi:+.5f}] |")
Path('reports/router-price-difference-results.md').write_text('\n'.join(lines)+'\n')
