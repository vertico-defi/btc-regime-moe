"""Aggregate completed historical runs; per-origin ledgers remain local."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd,torch

FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];SEEDS=[11,23,37];MODELS=['linear','nonlinear','moe']
def interval(frame,col,seed=42,block=7,draws=5000):
 # Seven-day circular blocks of daily paired loss sums preserve within-week dependence.
 a=frame.groupby('date').agg(n=('n','sum'),delta=(col,'sum')).sort_index();n=a.n.to_numpy();d=a.delta.to_numpy();rng=np.random.default_rng(seed);blocks=int(np.ceil(len(n)/block));start=rng.integers(0,len(n),size=(draws,blocks));ix=((start[:,:,None]+np.arange(block))%len(n)).reshape(draws,-1)[:,:len(n)];v=d[ix].sum(1)/n[ix].sum(1);return [float(z) for z in np.quantile(v,[.025,.975])]

def baseline(root,out):
 results=[];daily=[];stops=[]
 for fold in FOLDS:
  for seed in SEEDS:
   frames={}
   for name in MODELS:
    tag=f'{fold}_{seed}_{name}';sel=root/(tag+'_selection.json');fp=root/(tag+'_forecasts.parquet')
    if not sel.exists() or not fp.exists():raise FileNotFoundError(f'not complete: {tag}')
    s=json.loads(sel.read_text());stops.append(s);frames[name]=pd.read_parquet(fp)
   reference=frames['linear'];t=reference.t.to_numpy();actual=reference.actual_change.to_numpy();loss={'persistence':np.abs(actual)}
   for name in MODELS:
    f=frames[name];assert np.array_equal(f.t.to_numpy(),t) and np.array_equal(f.actual_change.to_numpy(),actual);loss[name]=abs(actual-f.prediction_change.to_numpy())
   z=pd.DataFrame({'date':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d'),**loss});g=z.groupby('date').agg(n=('persistence','size'),**{k:(k,'sum') for k in loss}).reset_index();g['fold']=fold;g['seed']=seed
   for name in MODELS:g['delta_'+name]=g[name]-g.persistence
   for name in ('linear','nonlinear'):g['moe_minus_'+name]=g.moe-g[name]
   daily.append(g);results.append({'fold':fold,'seed':seed,'n':len(t),**{k:float(v.mean()) for k,v in loss.items()}})
 dd=pd.concat(daily,ignore_index=True);pd.DataFrame(results).to_csv(out/'baseline_seed_metrics.csv',index=False);dd.to_csv(out/'baseline_daily.csv',index=False);pd.DataFrame(stops).to_csv(out/'baseline_stops.csv',index=False)
 s={'seed_metrics':results,'selected_settings':stops,'pooled_moe_minus_linear_usdt':float(dd.moe_minus_linear.sum()/dd.n.sum()),'pooled_moe_minus_linear_7day_ci_usdt':interval(dd,'moe_minus_linear'),'pooled_moe_minus_nonlinear_usdt':float(dd.moe_minus_nonlinear.sum()/dd.n.sum()),'pooled_moe_minus_nonlinear_7day_ci_usdt':interval(dd,'moe_minus_nonlinear')};(out/'baseline_summary.json').write_text(json.dumps(s,indent=2));print(json.dumps({k:v for k,v in s.items() if k.startswith('pooled')},indent=2))

def extensions(root,out):
 selections=sorted(root.glob('h*_*_selection.json'))
 if len(selections)!=216:raise ValueError(f'expected 216 selections, found {len(selections)}')
 rows=[];daily=[];signals=[]
 for p in selections:
  s=json.loads(p.read_text());f=pd.read_parquet(root/(p.name.replace('_selection.json','_forecasts.parquet')));assert len(f)==s['n'];actual=f.actual_change.to_numpy();loss_p=abs(actual);loss=abs(actual-f.prediction_change.to_numpy());loss_d=abs(actual-f.delay_prediction_change.to_numpy());z=pd.DataFrame({'date':pd.to_datetime(f.t,unit='us',utc=True).dt.strftime('%Y-%m-%d'),'persistence':loss_p,'model':loss,'delay':loss_d});g=z.groupby('date').agg(n=('persistence','size'),persistence=('persistence','sum'),model_loss=('model','sum'),delay=('delay','sum')).reset_index();g['delta']=g.model_loss-g.persistence;g['delay_delta']=g.delay-g.model_loss
  for k in ('horizon_seconds','fold','seed','features','model'):g[k]=s[k]
  daily.append(g);rows.append({**s,'skill_vs_persistence':1-s['mae']/s['persistence_mae']})
  cuts=s['validation_signal_thresholds_usdt'];bins=np.searchsorted(cuts,f.prediction_change.to_numpy(),side='right');nr=f.net_return_at_horizon.to_numpy(float)
  for k in range(5):
   mask=bins==k;obs=mask&np.isfinite(nr);signals.append({**{x:s[x] for x in ('horizon_seconds','fold','seed','features','model')},'bin':k,'origins':int(mask.sum()),'resolved':int(obs.sum()),'mean_net_return':float(np.mean(nr[obs])) if obs.any() else None,'net_target_fraction':float(np.mean(nr[obs]>=.002)) if obs.any() else None})
 dd=pd.concat(daily,ignore_index=True);pd.DataFrame(rows).to_csv(out/'extension_metrics.csv',index=False);pd.DataFrame(signals).to_csv(out/'signal_bins.csv',index=False);dd.to_csv(out/'extension_daily.csv',index=False);summary=[]
 for keys,g in dd.groupby(['horizon_seconds','features','model']):
  n=g.n.sum();summary.append({'horizon_seconds':int(keys[0]),'features':keys[1],'model':keys[2],'n_seed_origins':int(n),'persistence_mae':float(g.persistence.sum()/n),'model_mae':float(g.model_loss.sum()/n),'delay_mae':float(g.delay.sum()/n),'skill_vs_persistence':float(1-g.model_loss.sum()/g.persistence.sum()),'model_minus_persistence_7day_ci_usdt':interval(g,'delta'),'delay_minus_model_7day_ci_usdt':interval(g,'delay_delta')})
 (out/'extension_summary.json').write_text(json.dumps(summary,indent=2))
 # Depth versus basic is paired at each origin and seed, before daily block resampling.
 pairs=[]
 for h in (2,10,30):
  for fold in FOLDS:
   for seed in SEEDS:
    for name in MODELS:
     stem=f'h{h}_{fold}_{seed}_';basic=pd.read_parquet(root/(stem+'basic_'+name+'_forecasts.parquet'));deep=pd.read_parquet(root/(stem+'depth_'+name+'_forecasts.parquet'));assert np.array_equal(basic.t.to_numpy(),deep.t.to_numpy()) and np.array_equal(basic.actual_change.to_numpy(),deep.actual_change.to_numpy());delta=abs(deep.actual_change-deep.prediction_change)-abs(basic.actual_change-basic.prediction_change);z=pd.DataFrame({'date':pd.to_datetime(basic.t,unit='us',utc=True).dt.strftime('%Y-%m-%d'),'delta':delta});g=z.groupby('date').agg(n=('delta','size'),delta=('delta','sum')).reset_index();g['horizon_seconds']=h*30;g['fold']=fold;g['seed']=seed;g['model']=name;pairs.append(g)
 pair=pd.concat(pairs,ignore_index=True);pair.to_csv(out/'depth_paired_daily.csv',index=False);depth_summary=[]
 for keys,g in pair.groupby(['horizon_seconds','model']):depth_summary.append({'horizon_seconds':int(keys[0]),'model':keys[1],'depth_minus_basic_mae_usdt':float(g.delta.sum()/g.n.sum()),'depth_minus_basic_7day_ci_usdt':interval(g,'delta')})
 (out/'depth_paired_summary.json').write_text(json.dumps(depth_summary,indent=2));print('extension aggregate complete')

def main():
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['baseline','extensions']);p.add_argument('--root');p.add_argument('--out',default='runs/historical_report');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 (baseline if a.stage=='baseline' else extensions)(Path(a.root or ('runs/historical_baseline' if a.stage=='baseline' else 'runs/historical_extensions')),out)
if __name__=='__main__':main()
