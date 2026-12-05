"""Paired direction-feature MAE, including difference in differences."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];SEEDS=[11,23,37]
def main():
 root=Path('runs/trade_direction');daily=[];rows=[]
 for fold in FOLDS:
  for seed in SEEDS:
   data={}
   for feat in ['base','direction']:
    for model in ['nonlinear','moe']:data[feat+'_'+model]=pd.read_parquet(root/f'{fold}_{seed}_{feat}_{model}_forecasts.parquet')
   ref=data['base_nonlinear'];t=ref.t.to_numpy('int64');y=ref.actual_change.to_numpy();df=pd.DataFrame({'date':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d'),'n':1,'persistence':abs(y)})
   old=pd.read_parquet(f'runs/historical_extensions/h2_{fold}_{seed}_basic_nonlinear_forecasts.parquet',columns=['t','actual_change','prediction_change']);ix=np.searchsorted(old.t.to_numpy(),t);assert (ix<len(old)).all() and np.array_equal(old.t.to_numpy()[ix],t) and np.array_equal(old.actual_change.to_numpy()[ix],y);df['fixed_current']=abs(y-old.prediction_change.to_numpy()[ix]);df['fixed_delayed']=abs(y)
   for name,f in data.items():
    assert np.array_equal(f.t.to_numpy(),t) and np.array_equal(f.actual_change.to_numpy(),y)
    for timing in ['current','delayed']:df[name+'_'+timing]=abs(y-f[timing+'_prediction'].to_numpy())
   for timing in ['current','delayed']:
    for model in ['nonlinear','moe']:df[f'{model}_{timing}_direction_minus_base']=df[f'direction_{model}_{timing}']-df[f'base_{model}_{timing}']
    df[f'{timing}_moe_minus_nonlinear_added_effect']=df[f'moe_{timing}_direction_minus_base']-df[f'nonlinear_{timing}_direction_minus_base']
   g=df.groupby('date').sum().reset_index();g['fold']=fold;g['seed']=seed;daily.append(g);rows.append({'fold':fold,'seed':seed,'n':len(t),**{c:float(df[c].mean()) for c in df.columns if c not in ('date','n')}});print('verified direction',fold,seed,len(t),flush=True)
 dd=pd.concat(daily,ignore_index=True);dd.to_csv(root/'daily_results.csv',index=False);results=[]
 for col in dd.columns:
  if 'minus' not in col:continue
  q=dd.groupby('fold').apply(lambda z:z[col].sum()/z.n.sum(),include_groups=False);results.append({'comparison':col,'difference_usdt':float(dd[col].sum()/dd.n.sum()),'ci_7day':interval(dd,col),'quarter_differences':q.to_dict()})
 r=pd.DataFrame(rows);n=r.n.sum();scores={col:float((r[col]*r.n).sum()/n) for col in r.columns if col not in ('fold','seed','n')};qual=[json.loads(p.read_text()) for p in sorted(root.glob('20??-??.json'))];summary={'n_origins_per_seed':n/3,'scores':scores,'paired':results,'fold_seed':rows,'monthly_quality':qual,'timing':'Gate and OKX use exchange timestamps as proxy for historical receipt; all trades in [decision-30s,decision) strictly precede decision. Delayed condition uses prior completed OKX bar for all OKX features including trade imbalance and computes OKX/Gate difference and age at current decision. No live network latency is inferred.','matched_training':'Both models and feature sets retrained on the same origin mask; prior published nonlinear supplies fixed rule. Invalid/conflicting/mismatched directional tape remains missing, not zero.'};Path('reports/trade-direction.json').write_text(json.dumps(summary,indent=2)+'\n')
 lines=['# Trade direction and 60-second Gate midpoint forecast','','Buyer-initiated minus seller-initiated BTC volume, divided by total BTC volume, is computed for each venue in the last completed 30-second bar. Verified no-trade bars are zero; missing or conflicting tape and mismatches with validated trade counts/volume are excluded. Both feature sets and architectures are retrained on identical eligible training, validation and evaluation origins. They are trained on current OKX observations; the one-bar-stale case is a frozen-checkpoint sensitivity test. The previous nonlinear forecast is reused for the frozen fixed rule: original nonlinear on current OKX, persistence on stale OKX. All models use four chronological development quarters, three seeds, 20 epochs maximum, two learning rates, MAE objective and earlier inner-validation selection. July–August 2026 and later dates are excluded.','',summary['timing'],'','| Model | Current OKX MAE USDT | One-bar-stale OKX MAE USDT |','|---|---:|---:|']
 for label,current,delayed in [('Persistence','persistence','persistence'),('Fixed rule','fixed_current','fixed_delayed'),('Single network, baseline','base_nonlinear_current','base_nonlinear_delayed'),('Single network, plus trade direction','direction_nonlinear_current','direction_nonlinear_delayed'),('MoE, baseline','base_moe_current','base_moe_delayed'),('MoE, plus trade direction','direction_moe_current','direction_moe_delayed')]:lines.append(f'| {label} | {scores[current]:.5f} | {scores[delayed]:.5f} |')
 lines+=['','## Paired differences','', 'Negative direction-minus-baseline means lower MAE with trade direction. A negative difference in added effect means trade direction helps the MoE more than the single network. Seven-day intervals resample paired daily sums; seeds share origin dates.','','| Comparison | MAE difference USDT | 95% seven-day interval | 2025 Q3 | 2025 Q4 | 2026 Q1 | 2026 Q2 |','|---|---:|---|---:|---:|---:|---:|']
 for x in results:
  v=x['quarter_differences'];ci=x['ci_7day'];lines.append(f"| {x['comparison']} | {x['difference_usdt']:+.5f} | [{ci[0]:+.5f}, {ci[1]:+.5f}] | "+' | '.join(f"{v[k]:+.5f}" for k in FOLDS)+' |')
 lines+=['',f"Evaluation includes {n/3:,.0f} origins per seed. The companion JSON records monthly coverage and fold/seed results. Raw trades and per-origin predictions remain local. Historical archive side conventions: [Gate historical CSV](https://www.gate.com/help/annlist/others/21688/Gate.io-Makes-all-Historical-Data-Downloads-Available-Transactions-Depth-Contract-Snapshots-for-Quantitative-Backtesting) records 1 sell and 2 buy; [Gate public trades](https://www.gate.com/docs/developers/apiv4/ws/en/) identifies public side as taker side. [OKX public trade documentation](https://app.okx.com/docs-v5/en/#order-book-trading-market-data-get-trades) identifies side as the taker side and spot size as base currency."]
 Path('reports/trade-direction.md').write_text('\n'.join(lines)+'\n');print('phase=direction_aggregate_complete',flush=True)
if __name__=='__main__':main()
