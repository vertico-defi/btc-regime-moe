"""Paired ablations and sampled opportunity analysis from saved local forecasts."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path('runs/historical_extensions');OUT=Path('runs/historical_report');FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];SEEDS=[11,23,37]

def main():
 pair=[]
 for h in (2,10,30):
  for fold in FOLDS:
   for seed in SEEDS:
    frames={}
    for feature in ('basic','depth'):
     for name in ('linear','nonlinear','moe'):
      f=pd.read_parquet(ROOT/f'h{h}_{fold}_{seed}_{feature}_{name}_forecasts.parquet',columns=['t','actual_change','prediction_change','delay_prediction_change']);frames[feature,name]=f
    t=frames['basic','linear'].t.to_numpy();a=frames['basic','linear'].actual_change.to_numpy();z=pd.DataFrame({'date':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d')});loss={}
    for key,f in frames.items():
     assert np.array_equal(t,f.t.to_numpy()) and np.array_equal(a,f.actual_change.to_numpy());loss[key[0],key[1],'current']=abs(a-f.prediction_change.to_numpy());loss[key[0],key[1],'delay']=abs(a-f.delay_prediction_change.to_numpy())
    z['n']=1
    for feature in ('basic','depth'):
     for timing in ('current','delay'):
      z[f'{feature}_{timing}_moe_minus_nonlinear']=loss[feature,'moe',timing]-loss[feature,'nonlinear',timing]
    for name in ('linear','nonlinear','moe'):
     for timing in ('current','delay'):z[f'{timing}_depth_minus_basic_{name}']=loss['depth',name,timing]-loss['basic',name,timing]
    for timing in ('current','delay'):z[f'{timing}_depth_extra_moe_vs_nonlinear']=z[f'{timing}_depth_minus_basic_moe']-z[f'{timing}_depth_minus_basic_nonlinear']
    g=z.groupby('date').sum().reset_index();g['horizon']=h*30;g['fold']=fold;g['seed']=seed;pair.append(g)
  print('paired horizon',h*30,flush=True)
 daily=pd.concat(pair,ignore_index=True);daily.to_csv(OUT/'paired_ablation_daily.csv',index=False);results=[]
 cols=[x for x in daily.columns if x not in ('date','n','horizon','fold','seed')]
 for (h),df in daily.groupby('horizon'):
  for col in cols:
   q=df.groupby('fold').apply(lambda g:g[col].sum()/g.n.sum(),include_groups=False);results.append({'horizon_seconds':int(h),'comparison':col,'difference_usdt':float(df[col].sum()/df.n.sum()),'ci_7day':interval(df,col),'quarters_negative':int((q<0).sum()),'quarters_positive':int((q>0).sum()),'quarter_differences':q.to_dict()})
 (OUT/'paired_ablation_summary.json').write_text(json.dumps(results,indent=2));signal=json.loads((OUT/'signal_sampled.json').read_text())['signals'];s=pd.DataFrame(signal);out=[]
 for (h,feature,name),g in s.groupby(['horizon_seconds','features','model']):
  best=g[g['bin']==4];all_signal=g.signals.sum();all_usable=g.sampled_quote_usable.sum();strong_usable=best.sampled_quote_usable.sum();base=g.sampled_hit_0_2pct_count.sum()/all_usable;hit=best.sampled_hit_0_2pct_count.sum()/strong_usable;term=best.terminal_resolved.sum();out.append({'horizon_seconds':int(h),'features':feature,'model':name,'population_per_seed':int(all_signal//3),'strong_signals_per_seed_mean':float(best.signals.sum()/3),'strong_quote_coverage':float(strong_usable/best.signals.sum()),'base_quote_coverage':float(all_usable/all_signal),'sampled_hit_rate':float(hit),'base_sampled_hit_rate':float(base),'lift_percentage_points':float((hit-base)*100),'terminal_coverage':float(term/best.signals.sum()),'mean_terminal_net_return':float((best.mean_terminal_net_return.fillna(0)*best.terminal_resolved).sum()/term),'base_terminal_coverage':float(g.terminal_resolved.sum()/all_signal),'base_mean_terminal_net_return':float((g.mean_terminal_net_return.fillna(0)*g.terminal_resolved).sum()/g.terminal_resolved.sum()),'unresolved_strong_per_seed_mean':float(best.unresolved_no_usable_quote.sum()/3)})
 (OUT/'strong_signals.json').write_text(json.dumps(out,indent=2));print('analysis complete',flush=True)
if __name__=='__main__':main()
