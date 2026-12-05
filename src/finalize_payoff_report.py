"""Append exposure, dependence and one-position checks to aggregate payoff report."""
import glob,json
from pathlib import Path
import pandas as pd

def main():
 native=pd.concat([pd.read_parquet(p,columns=['t']) for p in glob.glob('runs/native_signal_compare/202*.parquet')]);unc=json.loads(Path('reports/payoff-uncertainty.json').read_text());account=json.loads(Path('reports/payoff-native-account.json').read_text());out=['','## Signal dependence and native one-position check','','Seeds are alternative fitted models, not independent samples. The table counts distinct decision times across seeds; sampled counts include any signal even when its outcome is unknown. The interval is a paired seven-day calendar-block bootstrap on the sampled development dates, pooling the three seeds. It does not account for previous research selection.','','| Model | Distinct sampled signal times | Distinct native signal times | Sampled days with resolved signals | Sampled mean P&L / selected: 95% block interval |','|---|---:|---:|---:|---|']
 for name in ['linear','nonlinear','moe']:
  parts=[]
  for p in glob.glob(f'runs/payoff/*_{name}_forecasts.parquet'):
   d=pd.read_parquet(p);parts.append(d.loc[d.predicted_pnl>0,['t']])
  d=pd.concat(parts);n=d.merge(native,on='t',validate='many_to_one');q=next(x for x in unc['results'] if x['model']==name);lo,hi=q['ci_mean_pnl_per_selected_7day'];out.append(f"| {name} | {d.t.nunique():,} | {n.t.nunique():,} | {q['days_with_resolved_signals']} | [{lo:+.3f}, {hi:+.3f}] |")
 out+=['','For each model and seed, the original one-position rule accepts the first signal strictly after the previous exit. The account is reset between the three noncontiguous periods, never between consecutive days. The native replay rechecked each saved status and P&L when extracting the exit timestamp. These are development diagnostics, not a forward account performance estimate.','','| Model | Seed | Signals | Account entries | Unresolved | Known P&L (USDT) |','|---|---:|---:|---:|---:|---:|']
 for name in ['linear','nonlinear','moe']:
  for seed in [11,23,37]:
   x=[r for r in account['results'] if r['model']==name and r['seed']==seed];out.append(f"| {name} | {seed} | {sum(r['signals'] for r in x)} | {sum(r['entries'] for r in x)} | {sum(r['unknown'] for r in x)} | {sum(r['known_pnl_usdt'] for r in x):+.3f} |")
 out+=['','All three sampled seven-day intervals include zero. The apparent native gains come from very few distinct times and previously inspected development dates; the one-position check does not establish a repeatable positive edge. Preserve abstention as the decision benchmark until a separately registered test on fresh dates has enough independent signal episodes.']
 with Path('reports/payoff-study.md').open('a') as f:f.write('\n'.join(out)+'\n')
 print('phase=payoff_report_complete',flush=True)
if __name__=='__main__':main()
