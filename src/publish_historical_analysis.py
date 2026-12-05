"""Create public aggregate report and figures from verified local study outputs."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
 root=Path('runs/historical_report');out=Path('reports');figdir=out/'figures';figdir.mkdir(exist_ok=True,parents=True)
 verify=json.loads((root/'completion_verification.json').read_text());assert verify['combinations']==216
 m=pd.read_csv(root/'extension_metrics.csv');paired=json.loads((root/'paired_ablation_summary.json').read_text());signals=json.loads((root/'strong_signals.json').read_text());daily=pd.read_csv(root/'extension_daily.csv');metrics=[]
 for (h,feature,name),g in m.groupby(['horizon_seconds','features','model']):
  n=g.n.sum();metrics.append({'horizon_seconds':int(h),'features':feature,'model':name,'population_per_seed':int(n//3),'persistence_mae':float((g.persistence_mae*g.n).sum()/n),'mae':float((g.mae*g.n).sum()/n),'delayed_mae':float((g.delayed_mae*g.n).sum()/n)})
 uncertainty=[]
 for (h,feature,name),g in daily.groupby(['horizon_seconds','features','model']):
  g=g.copy();g['delayed_vs_persistence']=g.delay-g.persistence
  for label,col in [('current_vs_persistence','delta'),('delayed_vs_persistence','delayed_vs_persistence')]:
   q=g.groupby('fold').apply(lambda z:z[col].sum()/z.n.sum(),include_groups=False);uncertainty.append({'horizon_seconds':int(h),'features':feature,'model':name,'comparison':label,'difference_usdt':float(g[col].sum()/g.n.sum()),'ci_7day':interval(g,col),'quarters_model_better':int((q<0).sum()),'quarters_persistence_better':int((q>0).sum())})
 (out/'historical-verified-results.json').write_text(json.dumps({'verification':verify,'metrics':metrics,'paired_ablation':paired,'versus_persistence':uncertainty,'strong_signals':signals},indent=2)+'\n')
 def get(h,f,n):return next(z for z in metrics if z['horizon_seconds']==h and z['features']==f and z['model']==n)
 def cmp(h,name):return next(z for z in paired if z['horizon_seconds']==h and z['comparison']==name)
 lines=['# Verified Gate/OKX historical forecasting development','', 'All 216 horizon, feature, model, quarter and seed combinations were checked. Within each horizon and quarter, decision timestamps and realized targets match exactly across all models, both feature sets, and seeds; saved MAEs were recomputed from per-origin local forecasts. July–August 2026 was excluded. Values below are pooled across four evaluation quarters and averaged across three correlated seed runs.','', '## Forecast MAE','', '| Horizon | Inputs | Persistence | Linear | Single network | Dynamic MoE | MoE − network |','|---:|---|---:|---:|---:|---:|---:|']
 for h in (60,300,900):
  for f in ('basic','depth'):
   a,b,c=[get(h,f,n) for n in ('linear','nonlinear','moe')];lines.append(f"| {h}s | {f} | {a['persistence_mae']:.5f} | {a['mae']:.5f} | {b['mae']:.5f} | {c['mae']:.5f} | {c['mae']-b['mae']:+.5f} |")
 lines+=['','## Corrected one-bar delayed OKX MAE','','| Horizon | Inputs | Persistence | Linear | Single network | Dynamic MoE | MoE − network |','|---:|---|---:|---:|---:|---:|---:|']
 for h in (60,300,900):
  for f in ('basic','depth'):
   a,b,c=[get(h,f,n) for n in ('linear','nonlinear','moe')];lines.append(f"| {h}s | {f} | {a['persistence_mae']:.5f} | {a['delayed_mae']:.5f} | {b['delayed_mae']:.5f} | {c['delayed_mae']:.5f} | {c['delayed_mae']-b['delayed_mae']:+.5f} |")
 lines+=['','## MoE versus single network, paired','', 'Negative values favor the MoE; intervals resample seven-day blocks of daily paired losses, combining seeds within dates. Quarter counts compare seed-averaged paired losses.','', '| Horizon | Inputs | Timing | MoE − network | 95% interval | Quarters favoring MoE / network |','|---:|---|---|---:|---|---:|']
 for h in (60,300,900):
  for f in ('basic','depth'):
   for timing in ('current','delay'):
    x=cmp(h,f+'_'+timing+'_moe_minus_nonlinear');lines.append(f"| {h}s | {f} | {timing} | {x['difference_usdt']:+.5f} | [{x['ci_7day'][0]:+.5f}, {x['ci_7day'][1]:+.5f}] | {x['quarters_negative']} / {x['quarters_positive']} |")
 lines+=['','## Depth effect','', 'Negative means depth reduced MAE; the last column compares the depth effect for MoE against the effect for the single network.','', '| Horizon | Network depth − basic | MoE depth − basic | MoE extra depth effect (95% interval) |','|---:|---:|---:|---|']
 for h in (60,300,900):
  a=cmp(h,'current_depth_minus_basic_nonlinear');b=cmp(h,'current_depth_minus_basic_moe');c=cmp(h,'current_depth_extra_moe_vs_nonlinear');lines.append(f"| {h}s | {a['difference_usdt']:+.5f} | {b['difference_usdt']:+.5f} | {c['difference_usdt']:+.5f} [{c['ci_7day'][0]:+.5f}, {c['ci_7day'][1]:+.5f}] |")
 lines+=['','## Strongest predicted rises','', 'The strongest bin is above the 95th percentile of each model’s inner-validation predictions; evaluation frequency may differ from 5%. Counts are average per seed across all four quarters. Hit means at least one sampled 30-second exit quote reaches +0.2% net; terminal return uses only the preset horizon quote. Coverage for hits requires at least one usable sampled exit; terminal coverage can be lower.','', '| Horizon | Inputs | Model | Signals / seed | Quote coverage | Sampled hit | All-origin base hit | Lift, pp | Terminal net return | All-origin terminal |','|---:|---|---|---:|---:|---:|---:|---:|---:|---:|']
 for z in signals:
  if z['model'] not in ('moe','nonlinear'):continue
  lines.append(f"| {z['horizon_seconds']}s | {z['features']} | {z['model']} | {z['strong_signals_per_seed_mean']:,.0f} | {z['strong_quote_coverage']:.2%} | {z['sampled_hit_rate']:.3%} | {z['base_sampled_hit_rate']:.3%} | {z['lift_percentage_points']:+.3f} | {z['mean_terminal_net_return']:.3%} | {z['base_mean_terminal_net_return']:.3%} |")
 lines+=['','Assumptions: 0.001 BTC, displayed top-quote size available on both sides, 5 bps on entry and exit, instantaneous hypothetical fills, no queue, latency, market impact or slippage. Signals overlap and are not independent trades. A sampled best bid is a hindsight window mark, not a known executable exit or proof of a fill; 30-second snapshots cannot resolve intrabar first passage. Missing usable quote cases are excluded from hit-rate denominators and reported in the JSON; terminal coverage can differ. The corrected delay uses the preceding archived OKX observation, with price difference and book age recomputed at the current decision. Historical exchange timestamps are assumed immediately available; actual network receipt times are not known.','', 'The 20-epoch ceiling binds for some selections, so convergence is not established. These folds and model choices are development evidence, not fresh confirmation. The nested seven-day intervals do not remove model-selection or execution uncertainty. Full pooled metrics, intervals, quarter counts and signal coverage are in `historical-verified-results.json`; raw feeds and individual forecasts remain local.']
 (out/'historical-verified-report.md').write_text('\n'.join(lines)+'\n')
 fig,axs=plt.subplots(1,2,figsize=(13,4),sharey=True)
 for ax,f in zip(axs,('basic','depth')):
  for timing,dx,marker in [('current',-.08,'o'),('delay',.08,'s')]:
   vals=[cmp(h,f+'_'+timing+'_moe_minus_nonlinear') for h in (60,300,900)];y=np.array([v['difference_usdt'] for v in vals]);low=np.array([v['ci_7day'][0] for v in vals]);high=np.array([v['ci_7day'][1] for v in vals]);ax.errorbar(np.arange(3)+dx,y,yerr=[y-low,high-y],fmt=marker+'-',capsize=3,label=timing)
  ax.axhline(0,color='black',lw=.8);ax.set_xticks(range(3),['60s','5m','15m']);ax.set_title(f);ax.set_ylabel('MoE − network MAE (USDT)');ax.legend()
 fig.tight_layout();fig.savefig(figdir/'historical_moe_vs_network.png',dpi=150);plt.close(fig)
 fig,axs=plt.subplots(1,2,figsize=(13,4),sharey=True)
 for ax,f in zip(axs,('basic','depth')):
  for name in ('nonlinear','moe'):
   rows=[next(z for z in signals if z['horizon_seconds']==h and z['features']==f and z['model']==name) for h in (60,300,900)];ax.plot([0,1,2],[100*z['sampled_hit_rate'] for z in rows],marker='o',label=name+' strongest');
  ax.plot([0,1,2],[100*next(z for z in signals if z['horizon_seconds']==h and z['features']==f and z['model']=='moe')['base_sampled_hit_rate'] for h in (60,300,900)],marker='.',color='black',label='all origins');ax.set_title(f);ax.set_xticks(range(3),['60s','5m','15m']);ax.set_ylabel('Sampled +0.2% net quote-mark rate (%)');ax.legend()
 fig.tight_layout();fig.savefig(figdir/'historical_signal_rates.png',dpi=150);plt.close(fig);print('public aggregate report and figures generated')
if __name__=='__main__':main()
