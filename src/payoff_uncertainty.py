"""Seven-day paired calendar-block uncertainty for the fixed sampled entry rule."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from payoff_train import FOLDS

def main():
 labs=pd.read_parquet('runs/no_stop/sampled_labels.parquet',columns=['t','status','pnl_usdt']);rows=[]
 for fold,_ in FOLDS:
  for seed in [11,23,37]:
   for name in ['linear','nonlinear','moe']:
    f=pd.read_parquet(f'runs/payoff/{fold}_{seed}_{name}_forecasts.parquet');d=f.merge(labs,on='t',validate='one_to_one');d['date']=pd.to_datetime(d.t,unit='us',utc=True).dt.strftime('%Y-%m-%d');known=d.status.isin(['expiry','target_fill','target_slipped']);sel=d.predicted_pnl>0;d['n_known']=known.astype(int);d['n_sel']=(known&sel).astype(int);d['pnl']=d.pnl_usdt.where(known&sel,0);d=d.groupby('date')[['n_known','n_sel','pnl']].sum().reset_index();d['model']=name;d['seed']=seed;rows.append(d)
 days=pd.concat(rows).groupby(['model','date'])[['n_known','n_sel','pnl']].sum().reset_index();days.to_csv('runs/payoff/uncertainty_daily.csv',index=False);results=[];rng=np.random.default_rng(42)
 for name,g in days.groupby('model'):
  g=g.sort_values('date');n=len(g);starts=rng.integers(0,n,size=(5000,int(np.ceil(n/7))));idx=((starts[:,:,None]+np.arange(7))%n).reshape(5000,-1)[:,:n];p=g.pnl.to_numpy()[idx].sum(1);ns=g.n_sel.to_numpy()[idx].sum(1);nk=g.n_known.to_numpy()[idx].sum(1);vals=p[ns>0]/ns[ns>0];results.append({'model':name,'days':n,'days_with_resolved_signals':int((g.n_sel>0).sum()),'ci_mean_pnl_per_selected_7day':np.quantile(vals,[.025,.975]).tolist() if len(vals) else None,'ci_mean_pnl_per_eligible_7day':np.quantile(p/nk,[.025,.975]).tolist(),'bootstrap_draws_without_signal':int((ns==0).sum())})
 Path('reports/payoff-uncertainty.json').write_text(json.dumps({'method':'5000 circular seven-calendar-day block bootstrap replicates; sums seeds on identical days; development data only, no uncertainty adjustment for prior research selection','results':results},indent=2)+'\n');print('phase=payoff_uncertainty_complete',flush=True)
if __name__=='__main__':main()
