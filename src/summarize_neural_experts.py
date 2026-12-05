"""Matched paired MAE and inference-time expert-removal analyses."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
from study import MoE
FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];SEEDS=[11,23,37];NAMES={'two':['persistence','gate','cross'],'four':['persistence','gate_1','gate_2','cross_1','cross_2']}
def region_ci(frame):
 a=frame.groupby('date')[['n','delta']].sum().reindex(pd.date_range('2025-07-01','2026-06-30').strftime('%Y-%m-%d'),fill_value=0);n=a.n.to_numpy();d=a.delta.to_numpy();rng=np.random.default_rng(42);idx=((rng.integers(0,len(n),size=(3000,int(np.ceil(len(n)/7))))[:,:,None]+np.arange(7))%len(n)).reshape(3000,-1)[:,:len(n)];den=n[idx].sum(1);v=d[idx].sum(1);v=v[den>0]/den[den>0];return np.quantile(v,[.025,.975]).tolist() if len(v) else None

def main():
 assert sum(p.numel() for p in MoE(18,9,True).parameters())==296
 root=Path('runs/neural_experts');daily=[];reg=[];rows=[]
 for fold in FOLDS:
  for seed in SEEDS:
   data={name:pd.read_parquet(root/f'{fold}_{seed}_{name}_forecasts.parquet') for name in ['two','four','single']};ref=pd.read_parquet(f'runs/trade_direction/{fold}_{seed}_direction_moe_forecasts.parquet');t=ref.t.to_numpy('int64');y=ref.actual_change.to_numpy();date=pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d');df=pd.DataFrame({'date':date,'n':1,'persistence':abs(y)})
   old=pd.read_parquet(f'runs/historical_extensions/h2_{fold}_{seed}_basic_nonlinear_forecasts.parquet',columns=['t','prediction_change']);ii=np.searchsorted(old.t.to_numpy(),t);assert np.array_equal(old.t.to_numpy()[ii],t);df['fixed_current']=abs(y-old.prediction_change.to_numpy()[ii]);df['fixed_delayed']=abs(y)
   for timing in ['current','delayed']:df['linear_experts_'+timing]=abs(y-ref[timing+'_prediction'].to_numpy())
   for name,f in data.items():
    assert np.array_equal(f.t.to_numpy(),t) and np.array_equal(f.actual_change.to_numpy(),y) and np.array_equal(f.spread_bin.to_numpy(),data['two'].spread_bin.to_numpy()) and np.array_equal(f.volatility_bin.to_numpy(),data['two'].volatility_bin.to_numpy())
    for timing in ['current','delayed']:
     e=abs(y-f[timing+'_prediction'].to_numpy());df[name+'_'+timing]=e
     if name in NAMES:
      sb=f.spread_bin.to_numpy();vb=f.volatility_bin.to_numpy()
      for i,label in enumerate(NAMES[name]):
       delta=abs(y-f[f'{timing}_without_{i}'].to_numpy())-e;w=f[f'{timing}_weight_{i}'].to_numpy();assert np.isfinite(delta).all() and np.isfinite(w).all()
       for dim,code in [('spread',sb),('volatility',vb),('joint',sb*3+vb)]:
        x=pd.DataFrame({'date':date,'bin':code,'n':1,'weight':w,'delta':delta}).groupby(['date','bin']).sum().reset_index();x['model']=name;x['timing']=timing;x['expert']=label;x['dimension']=dim;x['fold']=fold;x['seed']=seed;reg.append(x)
   for timing in ['current','delayed']:
    df[f'two_minus_linear_{timing}']=df[f'two_{timing}']-df[f'linear_experts_{timing}'];df[f'four_minus_two_{timing}']=df[f'four_{timing}']-df[f'two_{timing}'];df[f'four_minus_single_{timing}']=df[f'four_{timing}']-df[f'single_{timing}']
   g=df.groupby('date').sum().reset_index();g['fold']=fold;g['seed']=seed;daily.append(g);rows.append({'fold':fold,'seed':seed,'n':len(t),**{c:float(df[c].mean()) for c in df.columns if c not in ('date','n')}});print('verified neural experts',fold,seed,len(t),flush=True)
 dd=pd.concat(daily,ignore_index=True);rd=pd.concat(reg,ignore_index=True);dd.to_csv(root/'comparison_daily.csv',index=False);rd.to_csv(root/'regime_daily.csv',index=False);paired=[]
 for timing in ['current','delayed']:
  for diff in ['two_minus_linear','four_minus_two','four_minus_single']:
   col=f'{diff}_{timing}';q=dd.groupby('fold').apply(lambda z:z[col].sum()/z.n.sum(),include_groups=False);paired.append({'comparison':col,'difference_usdt':float(dd[col].sum()/dd.n.sum()),'ci_7day':interval(dd,col),'quarter_differences':q.to_dict()})
 r=pd.DataFrame(rows);n=r.n.sum();scores={col:float((r[col]*r.n).sum()/n) for col in r.columns if col not in ('fold','seed','n') and 'minus' not in col};regimes=[]
 for (model,timing,expert,dim,bin_),g in rd.groupby(['model','timing','expert','dimension','bin']):
  count=int(g.n.sum());regimes.append({'model':model,'timing':timing,'expert':expert,'dimension':dim,'bin':int(bin_),'origins_per_seed':count/3,'mean_weight':float(g.weight.sum()/count),'removal_mae_minus_full':float(g.delta.sum()/count),'ci_7day':region_ci(g),'quarter':{k:{'origins_per_seed':float(z.n.sum()/3),'mean_weight':float(z.weight.sum()/z.n.sum()),'removal_mae_minus_full':float(z.delta.sum()/z.n.sum())} for k,z in g.groupby('fold')}})
 cuts=[json.loads((root/f'{fold}_regimes.json').read_text()) for fold in FOLDS];observed=set(map(tuple,rd[['fold','dimension','bin']].drop_duplicates().to_numpy()));empty=[{'fold':fold,'dimension':dim,'bin':b} for fold in FOLDS for dim,count in [('spread',3),('volatility',3),('joint',9)] for b in range(count) if (fold,dim,b) not in observed];result={'n_origins_per_seed':n/3,'parameter_counts':{'linear_experts':296,'two':517,'four':523,'single':521},'scores':scores,'paired':paired,'regime_cuts':cuts,'empty_cells':empty,'regimes':regimes,'fold_seed':rows,'warning':'Regimes and ablations are exploratory, outcomes and seeds are temporally dependent, and many expert-regime comparisons are made. Removal renormalizes the router, without retraining. Train on current OKX, stale test uses frozen models and previous OKX observations.'};Path('reports/neural-experts.json').write_text(json.dumps(result,indent=2)+'\n')
 lines=['# Capacity-controlled neural experts','', 'The architectures and pre-evaluation regime rules are specified in [the protocol](neural-experts-protocol.md). Each comparison uses the same 18 inputs, training, validation and evaluation origins, four chronological folds, three seeds, validation budget and target. Counts include biases. The linear-expert MoE is reused from the prior experiment. Current-trained checkpoints are evaluated both with current OKX and with the preceding OKX bar; exchange timestamps proxy receipt times. July–August 2026 and later dates are excluded.','', '| Model | Parameters | Current OKX MAE USDT | Stale OKX MAE USDT |','|---|---:|---:|---:|']
 for label,p,c,s in [('Persistence','—','persistence','persistence'),('Fixed rule','—','fixed_current','fixed_delayed'),('Linear-expert MoE','296','linear_experts_current','linear_experts_delayed'),('Two neural experts + persistence','517','two_current','two_delayed'),('Four neural experts + persistence','523','four_current','four_delayed'),('Single network','521','single_current','single_delayed')]:lines.append(f'| {label} | {p} | {scores[c]:.5f} | {scores[s]:.5f} |')
 lines+=['','## Paired model comparisons','', 'Negative values favor the first model. Intervals use seven-day paired calendar blocks with seeds combined within each day.','','| Comparison | MAE difference USDT | 95% interval | 2025 Q3 | 2025 Q4 | 2026 Q1 | 2026 Q2 |','|---|---:|---|---:|---:|---:|---:|']
 for q in paired:
  ci=q['ci_7day'];v=q['quarter_differences'];lines.append(f"| {q['comparison']} | {q['difference_usdt']:+.5f} | [{ci[0]:+.5f}, {ci[1]:+.5f}] | "+' | '.join(f'{v[k]:+.5f}' for k in FOLDS)+' |')
 lines+=['','## Router weights and expert removal','', 'Spread is the Gate quoted spread in USDT; volatility is the trailing standard deviation of 336 consecutive 30-second Gate midpoint changes in USDT. Their tercile boundaries are fitted only to each fold’s training data. Left-sided ties can create empty spread ranges. A positive removal difference means MAE increased when that expert was removed and the remaining router weights were renormalized. This is a frozen-mixture intervention, not an independently retrained expert. In the four-expert model, same-venue expert indices can permute across seeds and folds; index-level averages are descriptive and do not establish a stable expert identity. The table shows marginal spread and volatility ranges; the companion JSON contains joint spread/volatility cells, per-quarter statistics, training cutoffs and seven-day intervals.','','| Model | Feed | Range | Expert removed | Origins / seed | Mean weight | Removal MAE change USDT |','|---|---|---|---|---:|---:|---:|']
 for q in regimes:
  if q['dimension'] not in ('volatility','spread'):continue
  lines.append(f"| {q['model']} | {q['timing']} | {q['dimension']} {q['bin']+1} | {q['expert']} | {q['origins_per_seed']:,.0f} | {q['mean_weight']:.3f} | {q['removal_mae_minus_full']:+.5f} |")
 lines+=['',f"Empty cells by fold and dimension (zero-based bin indices; joint index is spread × 3 + volatility): {json.dumps(empty,sort_keys=True)}",'',f"Evaluation covers {n/3:,.0f} matched origins per seed. The ablations are exploratory, include many comparisons and do not establish expert causation or fresh confirmation. Per-origin records and checkpoints remain local."]
 Path('reports/neural-experts.md').write_text('\n'.join(lines)+'\n');print('phase=neural_expert_aggregate_complete',flush=True)
if __name__=='__main__':main()
