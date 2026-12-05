"""Evaluate frozen zero-threshold payoff rules and frozen probability selectors."""
import json
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from payoff_train import FOLDS
SEEDS=[11,23,37];NAMES=['always_enter','always_abstain','payoff_linear','payoff_nonlinear','payoff_moe','prob_volatility','prob_nonlinear','prob_moe'];KNOWN=['target_fill','target_slipped','expiry'];BINS=[-np.inf,-4,-2,-1,-.5,0,.5,1,2,4,np.inf]
def main():
 root=Path('runs/payoff');native_root=Path('runs/native_signal_compare');labs=pd.read_parquet('runs/no_stop/sampled_labels.parquet');native=pd.concat([pd.read_parquet(p,columns=['t','native_status','native_pnl']) for p in sorted(native_root.glob('202*.parquet'))],ignore_index=True);assert len(native)==25918 and native.t.is_unique;native['native_day']=pd.to_datetime(native.t,unit='us',utc=True).dt.strftime('%Y-%m-%d');rows=[];bins=[]
 for start,stop in FOLDS:
  for seed in SEEDS:
   frames={};pf={}
   for name in ['linear','nonlinear','moe']:frames[name]=pd.read_parquet(root/f'{start}_{seed}_{name}_forecasts.parquet')
   t=frames['linear'].t.to_numpy('int64');assert all(np.array_equal(z.t.to_numpy('int64'),t) for z in frames.values());d=frames['linear'][['t']].merge(labs[['t','status','pnl_usdt']],on='t',validate='one_to_one');assert np.array_equal(d.t.to_numpy(),t)
   for name in frames:d['payoff_'+name]=frames[name].predicted_pnl.to_numpy()
   for name in ['volatility','nonlinear','moe']:
    q=pd.read_parquet(f'runs/no_stop/{start}_{seed}_{name}_forecasts.parquet',columns=['t','p_target_fill']);assert np.array_equal(q.t.to_numpy(),t);threshold=json.loads(Path(f'runs/no_stop/{start}_{seed}_{name}_selection.json').read_text())['threshold'];d['prob_'+name]=q.p_target_fill.to_numpy()>=threshold
   d=d.merge(native,on='t',how='left',validate='one_to_one');d['date']=pd.to_datetime(d.t,unit='us',utc=True).dt.strftime('%Y-%m-%d');native_available=d.native_status.notna();sample_known=d.status.isin(KNOWN);native_known=d.native_status.isin(KNOWN)
   for scope,available,known,status_col,pnl_col in [('sampled',np.ones(len(d),bool),sample_known,'status','pnl_usdt'),('native',native_available,native_known,'native_status','native_pnl'),('native_common',native_available,native_known&sample_known,'native_status','native_pnl'),('sampled_common',native_available,native_known&sample_known,'status','pnl_usdt')]:
    z=d[available].copy();k=np.asarray(known)[np.asarray(available)];n=len(z)
    if n==0:continue
    pnl=z[pnl_col].to_numpy(float);status=z[status_col].to_numpy();daily=z['date'].to_numpy()
    for name in NAMES:
     signal=np.ones(n,bool) if name=='always_enter' else np.zeros(n,bool) if name=='always_abstain' else (z[name].to_numpy()>0 if name.startswith('payoff_') else z[name].to_numpy(bool));resolved=k&signal
     r={'scope':scope,'fold':start,'seed':seed,'model':name,'population':n,'known':int(k.sum()),'signals':int(signal.sum()),'selected_known':int(resolved.sum()),'selected_unknown':int((signal&~k).sum()),'sum_pnl':float(pnl[resolved].sum()),'timeout_sum_pnl':float(pnl[resolved&(status=='expiry')].sum()),'target_sum_pnl':float(pnl[resolved&(status=='target_fill')].sum()),'slipped_sum_pnl':float(pnl[resolved&(status=='target_slipped')].sum()),'timeout_count':int((resolved&(status=='expiry')).sum())};rows.append(r)
     if name.startswith('payoff_'):
      pred=z[name].to_numpy(float);assert np.isfinite(pred).all();b=np.searchsorted(BINS,pred,side='right')-1
      for j in range(len(BINS)-1):
       q=k&(b==j)
       if q.any():bins.append({'scope':scope,'fold':start,'seed':seed,'model':name,'bin':j,'count':int(q.sum()),'prediction_sum':float(pred[q].sum()),'pnl_sum':float(pnl[q].sum()),'timeout_sum':float(pnl[q&(status=='expiry')].sum())})
   print('scored',start,seed,flush=True)
 frame=pd.DataFrame(rows);cal=pd.DataFrame(bins);summary=[]
 for (scope,name),g in frame.groupby(['scope','model'],sort=True):
  pop=int(g.population.sum());known=int(g.known.sum());sel=int(g.signals.sum());resolved=int(g.selected_known.sum());v={'scope':scope,'model':name,'eligible_per_seed':pop/3,'known_per_seed':known/3,'signals_per_seed':sel/3,'signal_rate':sel/pop,'selected_known_per_seed':resolved/3,'selected_unknown_per_seed':int(g.selected_unknown.sum())/3,'selected_coverage':resolved/sel if sel else None,'mean_pnl_per_selected':float(g.sum_pnl.sum()/resolved) if resolved else None,'mean_pnl_per_eligible':float(g.sum_pnl.sum()/known) if known else None,'timeout_contribution_per_selected':float(g.timeout_sum_pnl.sum()/resolved) if resolved else None,'target_contribution_per_selected':float(g.target_sum_pnl.sum()/resolved) if resolved else None,'slipped_contribution_per_selected':float(g.slipped_sum_pnl.sum()/resolved) if resolved else None,'selected_timeout_fraction':float(g.timeout_count.sum()/resolved) if resolved else None};summary.append(v)
 cc=[]
 if len(cal):
  for (scope,name,b),g in cal.groupby(['scope','model','bin']):
   n=g['count'].sum();cc.append({'scope':scope,'model':name,'bin':int(b),'count_per_seed':float(n/3),'mean_prediction':float(g.prediction_sum.sum()/n),'mean_realized':float(g.pnl_sum.sum()/n),'timeout_contribution':float(g.timeout_sum.sum()/n)})
 res={'rule':'enter iff predicted net P&L > 0 USDT; fees included in label','note':'P&L per eligible decision uses resolved outcomes as denominator and zero for abstentions. Unknown outcomes are excluded from that denominator and their counts are shown. Seed runs repeat decision times. Native outcomes are nine preselected development dates, not confirmation; common scopes restrict to both outcomes resolved.','summary':summary,'calibration':cc,'fold_seed':rows};Path('reports/payoff-study.json').write_text(json.dumps(res,indent=2)+'\n');print('phase=payoff_aggregate_complete',flush=True)
 lines=['# Expected net payoff study','','Primary rule fixed before evaluation: enter only if predicted net P&L exceeds zero. Predictions use 16 historical inputs, training-only scaling, sampled outcomes including fees, the same four chronological development folds, three seeds, MSE and the same learning-rate and early-stopping budget. Timeout, slipped, and target outcomes all train the models. Sampled inputs do not resolve native first passage or 500 ms fills. A conservative 62-bar exit purge excludes labels crossing split boundaries. July–August 2026 and later dates are excluded.','','Per-eligible P&L assigns zero to abstentions and uses resolved-outcome decisions as its denominator; selected coverage reports missing outcomes. Values average seeds by pooling repeated origins. Native and common scopes use nine prespecified development dates, not fresh confirmation.','','| Scope | Rule | Eligible / seed | Entries / seed | Entry rate | Entry coverage | P&L / selected | P&L / eligible | Timeout contribution / selected |','|---|---|---:|---:|---:|---:|---:|---:|---:|']
 def fmt(v):return '—' if v is None else f'{v:+.4f}'
 for scope in ['sampled','native','native_common','sampled_common']:
  for name in NAMES:
   q=next(x for x in summary if x['scope']==scope and x['model']==name);coverage='—' if q['selected_coverage'] is None else f"{q['selected_coverage']:.2%}";lines.append(f"| {scope} | {name} | {q['eligible_per_seed']:,.0f} | {q['signals_per_seed']:,.1f} | {q['signal_rate']:.2%} | {coverage} | {fmt(q['mean_pnl_per_selected'])} | {fmt(q['mean_pnl_per_eligible'])} | {fmt(q['timeout_contribution_per_selected'])} |")
 lines+=['','Calibration plots group predictions into fixed USDT ranges; the mean predicted and realized P&L in each populated bin are reported in the companion JSON. Outcomes near each other in time and repeated seeds are dependent. Forecasts are overlapping hypothetical positions, not one-account P&L. Frozen probability thresholds were fitted on earlier validation dates and their results are evaluated on the same origin sets.','', 'The native and sampled comparison uses the common subset with both outcomes known; the native-only scope also includes valid native outcomes with unknown sampled labels. Fresh confirmation dates remain untouched.'];Path('reports/payoff-study.md').write_text('\n'.join(lines)+'\n');Path('reports/figures').mkdir(parents=True,exist_ok=True)
 fig,axes=plt.subplots(1,2,figsize=(11,4.5))
 for ax,scope in zip(axes,['sampled','native']):
  for name in ['payoff_linear','payoff_nonlinear','payoff_moe']:
   q=[v for v in cc if v['scope']==scope and v['model']==name];ax.plot([v['mean_prediction'] for v in q],[v['mean_realized'] for v in q],marker='o',label=name)
  ax.axhline(0,color='gray',lw=.8);ax.axvline(0,color='gray',lw=.8);ax.set(title=scope,xlabel='Mean predicted P&L (USDT)',ylabel='Mean realized P&L (USDT)');ax.legend(fontsize=8)
 fig.tight_layout();fig.savefig('reports/figures/payoff_calibration.png',dpi=150);plt.close(fig)
if __name__=='__main__':main()
