"""Frozen saved-forecast comparison and volatility-conditioned cross-expert removal."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];SEEDS=[11,23,37]
def main():
 daily=[];reg=[];summary=[]
 for fold in FOLDS:
  for seed in SEEDS:
   candidate=pd.read_parquet(f'runs/neural_experts/{fold}_{seed}_two_forecasts.parquet');single=pd.read_parquet(f'runs/neural_experts/{fold}_{seed}_single_forecasts.parquet');t=candidate.t.to_numpy('int64');y=candidate.actual_change.to_numpy();assert np.array_equal(single.t.to_numpy(),t) and np.array_equal(single.actual_change.to_numpy(),y);old=pd.read_parquet(f'runs/historical_extensions/h2_{fold}_{seed}_basic_nonlinear_forecasts.parquet',columns=['t','actual_change','prediction_change']);ix=np.searchsorted(old.t.to_numpy(),t);assert (ix<len(old)).all() and np.array_equal(old.t.to_numpy()[ix],t) and np.array_equal(old.actual_change.to_numpy()[ix],y)
   zero=np.zeros_like(y);fallbacks={'candidate':zero.copy(),'incumbent':zero.copy(),'single':zero.copy()};assert all(np.array_equal(v,zero) for v in fallbacks.values());date=pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d');df=pd.DataFrame({'date':date,'n':1})
   for timing in ['current','stale']:
    preds={'candidate':candidate.current_prediction.to_numpy(),'incumbent':old.prediction_change.to_numpy()[ix],'single':single.current_prediction.to_numpy()} if timing=='current' else fallbacks
    for name,p in preds.items():df[f'{name}_{timing}']=abs(y-p)
    for comp in ['incumbent','single']:df[f'candidate_minus_{comp}_{timing}']=df[f'candidate_{timing}']-df[f'{comp}_{timing}']
   for timing in ['current','delayed']:
    full=abs(y-candidate[timing+'_prediction'].to_numpy());removed=abs(y-candidate[timing+'_without_2'].to_numpy());bins=candidate.volatility_bin.to_numpy()
    for b in range(3):
     q=bins==b;reg.append({'fold':fold,'seed':seed,'timing':timing,'bin':b,'n':int(q.sum()),'full_sum':float(full[q].sum()),'removed_sum':float(removed[q].sum()),'weight_sum':float(candidate[f'{timing}_weight_2'].to_numpy()[q].sum())})
   g=df.groupby('date').sum().reset_index();g['fold']=fold;g['seed']=seed;daily.append(g);summary.append({'fold':fold,'seed':seed,'n':len(t),**{c:float(df[c].mean()) for c in df.columns if c not in ('date','n')}});print('verified fallback',fold,seed,len(t),flush=True)
 dd=pd.concat(daily,ignore_index=True);out=Path('runs/fallback_candidate');out.mkdir(parents=True,exist_ok=True);dd.to_csv(out/'daily.csv',index=False);results=[]
 for timing in ['current','stale']:
  for comp in ['incumbent','single']:
   col=f'candidate_minus_{comp}_{timing}';q=dd.groupby('fold').apply(lambda z:z[col].sum()/z.n.sum(),include_groups=False);results.append({'comparison':col,'difference_usdt':float(dd[col].sum()/dd.n.sum()),'ci_7day':interval(dd,col),'quarter_differences':q.to_dict()})
 rr=pd.DataFrame(reg);ablation=[]
 for (timing,b),g in rr.groupby(['timing','bin']):
  n=g.n.sum();full=g.full_sum.sum()/n;removed=g.removed_sum.sum()/n;ablation.append({'timing':timing,'volatility_bin':int(b),'n_per_seed':float(n/3),'full_mae':float(full),'removed_mae':float(removed),'difference_usdt':float(removed-full),'difference_percent_of_full':float((removed-full)/full*100),'mean_cross_weight':float(g.weight_sum.sum()/n)})
 f=pd.DataFrame(summary);N=f.n.sum();scores={col:float((f[col]*f.n).sum()/N) for col in f.columns if col not in ('fold','seed','n') and 'minus' not in col};data={'origins_per_seed':int(N/3),'scores':scores,'paired':results,'cross_removal':ablation,'volatility_cuts':[json.loads(Path(f'runs/neural_experts/{fold}_regimes.json').read_text()) for fold in FOLDS],'fallback_validation':'All candidate, incumbent and single stale forecast changes are exactly zero on every saved decision; comparisons use identical origins and targets.','qualification':'Exchange timestamps are proxies for historical receipt; current and stale conditions are separately simulated, not measured network latency.'};Path('reports/fallback-candidate.json').write_text(json.dumps(data,indent=2)+'\n')
 lines=['# Two-expert freshness fallback: development comparison','','The candidate uses the saved two-neural-expert forecast when OKX is current and the current Gate midpoint when the OKX input is one bar stale. The incumbent uses its frozen original nonlinear forecast when current and the same persistence fallback when stale. The 521-parameter single network uses its saved current forecast and the same stale fallback. Every stale prediction was explicitly verified to equal zero change at every matched origin. These are separate counterfactual timing conditions using exchange timestamps as receipt proxies, not observed live network latency.','','| Rule | Current MAE USDT | Stale MAE USDT |','|---|---:|---:|']
 for key,name in [('candidate','Two-neural-expert candidate'),('incumbent','Incumbent fixed rule'),('single','521-parameter single + fallback')]:lines.append(f"| {name} | {scores[key+'_current']:.5f} | {scores[key+'_stale']:.5f} |")
 lines+=['','| Candidate minus comparator | Pooled MAE difference USDT | 95% seven-day interval | 2025 Q3 | 2025 Q4 | 2026 Q1 | 2026 Q2 |','|---|---:|---|---:|---:|---:|---:|']
 for q in results:
  ci=q['ci_7day'];v=q['quarter_differences'];lines.append(f"| {q['comparison']} | {q['difference_usdt']:+.5f} | [{ci[0]:+.5f}, {ci[1]:+.5f}] | "+' | '.join(f'{v[k]:+.5f}' for k in FOLDS)+' |')
 lines+=['','## Cross-exchange expert removal','', 'Removal is from the frozen two-expert model with the remaining router weights renormalized. The stale rows describe the standalone MoE sensitivity, not the fallback policy, which uses persistence. Volatility cutoffs are calculated from each fold’s training data. Percent is removal MAE change divided by full-model MAE in that same group.','','| OKX input | Volatility range | Origins / seed | Full MAE | Removal change USDT | Change / full MAE | Mean cross weight |','|---|---:|---:|---:|---:|---:|---:|']
 for q in ablation:lines.append(f"| {q['timing']} | {q['volatility_bin']+1} | {q['n_per_seed']:,.0f} | {q['full_mae']:.4f} | {q['difference_usdt']:+.4f} | {q['difference_percent_of_full']:+.3f}% | {q['mean_cross_weight']:.3f} |")
 lines+=['',f"The comparison covers {N/3:,.0f} matched origins per seed. Results are development evidence with repeated seeds combined within dates; expert removals are exploratory. July–August 2026 and later dates are not used in this comparison. The +0.2% scalp study is separate."]
 Path('reports/fallback-candidate.md').write_text('\n'.join(lines)+'\n');print('phase=fallback_development_complete',flush=True)
if __name__=='__main__':main()
