"""Verify and aggregate opportunity probabilities, calibration and selected outcomes."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
from volatility_selector import boot
FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];SEEDS=[11,23,37];MODELS=['volatility','nonlinear','moe']

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',default='runs/opportunity_v2');p.add_argument('--out');p.add_argument('--allow-incomplete',action='store_true');a=p.parse_args();root=Path(a.root);out=Path(a.out) if a.out else root/'analysis';out.mkdir(parents=True,exist_ok=True);rows=[];daily=[];cal=[];folds_done=[]
 for fold in FOLDS:
  for seed in SEEDS:
   if a.allow_incomplete and not all((root/f'{fold}_{seed}_{name}_selection.json').exists() for name in MODELS):continue
   frames={};sels={}
   for name in MODELS:
    tag=f'{fold}_{seed}_{name}';sels[name]=json.loads((root/(tag+'_selection.json')).read_text());frames[name]=pd.read_parquet(root/(tag+'_forecasts.parquet'))
   ref=frames['volatility'];t=ref.t.to_numpy('int64');truth=ref.label.to_numpy('int64');worst=ref.worst_net.to_numpy(float);zbase=pd.DataFrame({'date':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d'),'n':1});group_daily=[]
   for name in MODELS:
    f=frames[name];assert np.array_equal(f.t.to_numpy(),t) and np.array_equal(f.label.to_numpy(),truth) and np.array_equal(f.worst_net.to_numpy(),worst);prob=f[['p_target','p_loss','p_timeout']].to_numpy(float);assert np.isfinite(prob).all() and np.allclose(prob.sum(1),1,atol=1e-5) and np.isfinite(worst).all();brier=np.sum((prob-np.eye(3)[truth])**2,axis=1);target_brier=(prob[:,0]-(truth==0))**2;assert np.isclose(brier.mean(),sels[name]['evaluation_multiclass_brier'],rtol=1e-6) and np.isclose(target_brier.mean(),sels[name]['evaluation_target_brier'],rtol=1e-6)
    selected=prob[:,0]>=sels[name]['threshold'];rows.append({'fold':fold,'seed':seed,'model':name,'population':len(t),'selected':int(selected.sum()),'signal_rate':float(selected.mean()),'target_first_selected':float((truth[selected]==0).mean()) if selected.any() else None,'downside_selected':float(worst[selected].mean()) if selected.any() else None,'multiclass_brier':float(brier.mean()),'target_brier':float(target_brier.mean()),'threshold':sels[name]['threshold']})
    zbase[name+'_brier']=brier;zbase[name+'_target_brier']=target_brier;sel=pd.DataFrame({'date':zbase.date,'resolved':selected.astype('int64'),'hits':(selected&(truth==0)).astype('int64'),'downside':np.where(selected,worst,0)}).groupby('date').sum().reset_index();sel['group']=name;sel['fold']=fold;sel['seed']=seed;group_daily.append(sel)
    bins=np.clip(np.searchsorted([.05,.1,.2,.3,.5,.75],prob[:,0]),0,6)
    for i in range(7):
     q=bins==i
     if q.any():cal.append({'fold':fold,'seed':seed,'model':name,'bin':i,'n':int(q.sum()),'sum_probability':float(prob[q,0].sum()),'target_count':int((truth[q]==0).sum())})
   b=zbase.groupby('date').sum().reset_index();b['fold']=fold;b['seed']=seed
   for c in ('brier','target_brier'):
    b['moe_minus_nonlinear_'+c]=b['moe_'+c]-b['nonlinear_'+c];b['moe_minus_volatility_'+c]=b['moe_'+c]-b['volatility_'+c]
   b.to_parquet(out/f'{fold}_{seed}_brier_daily.parquet',index=False);daily+=group_daily;folds_done.append((fold,seed));print('verified opportunity',fold,seed,flush=True)
 if not rows:raise ValueError('no completed groups')
 dd=pd.concat(daily,ignore_index=True);dd.to_csv(out/'selection_daily.csv',index=False);df=pd.DataFrame(rows);df.to_csv(out/'fold_seed_metrics.csv',index=False);c=pd.DataFrame(cal);cc=c.groupby(['model','bin']).agg(n=('n','sum'),sum_probability=('sum_probability','sum'),target_count=('target_count','sum')).reset_index();cc['mean_probability']=cc.sum_probability/cc.n;cc['observed_frequency']=cc.target_count/cc.n;cc.to_csv(out/'calibration.csv',index=False)
 summary=[]
 for name,g in df.groupby('model'):
  n=g.population.sum();selected=g.selected.sum();summary.append({'model':name,'population_per_seed':float(n/3),'selected_per_seed':float(selected/3),'signal_rate':float(selected/n),'multiclass_brier':float((g.multiclass_brier*g.population).sum()/n),'target_brier':float((g.target_brier*g.population).sum()/n),'target_first_selected':float((g.target_first_selected*g.selected).sum()/selected),'downside_selected':float((g.downside_selected*g.selected).sum()/selected)})
 paired=[]
 for aa,bb in [('moe','volatility'),('nonlinear','volatility'),('moe','nonlinear')]:
  x=next(v for v in summary if v['model']==aa);y=next(v for v in summary if v['model']==bb)
  for col,key in [('hits','target_first_selected'),('downside','downside_selected')]:paired.append({'a':aa,'b':bb,'metric':key,'difference':x[key]-y[key],'ci_7day':boot(dd,aa,bb,col)})
 bd=pd.concat([pd.read_parquet(out/f'{fold}_{seed}_brier_daily.parquet') for fold,seed in folds_done],ignore_index=True);brier_pairs=[]
 for col in [x for x in bd.columns if x.startswith('moe_minus_')]:brier_pairs.append({'comparison':col,'difference':float(bd[col].sum()/bd.n.sum()),'ci_7day':interval(bd,col)})
 labels=pd.read_csv(root/'label_counts.csv') if (root/'label_counts.csv').exists() else None;reason_counts=labels.groupby('reason')['count'].sum().astype(int).to_dict() if labels is not None else None
 grid=pd.read_parquet(root/'grid_labels.parquet',columns=['t','reason']);grid_t=grid.t.to_numpy('int64');eval_reason_counts={}
 for start,stop in zip(FOLDS,['2025-10-01','2026-01-01','2026-04-01','2026-07-01']):
  lo=pd.Timestamp(start,tz='UTC').value//1000;hi=pd.Timestamp(stop,tz='UTC').value//1000;sel=(grid_t>=lo)&(grid_t+31*30_000_000<hi);eval_reason_counts[start]=grid.loc[sel,'reason'].value_counts().astype(int).to_dict()
 result={'groups':summary,'paired_selection':paired,'paired_brier':brier_pairs,'fold_seed':rows,'calibration':cc.to_dict(orient='records'),'label_reason_counts_all_prejuly_grid':reason_counts,'evaluation_grid_reason_counts_before_feature_filters':eval_reason_counts,'note':'Three-way sampled triggers, not actual fills; 0.001 BTC, 5 bps each side, entry first next grid snapshot, +20bp target, -25bp stop sensitivity, 15m timeout from sampled entry; absent depth/gaps and deadline ties unresolved; full labels use conservative 31-bar split purge'};(out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({'groups':summary,'paired_selection':paired,'paired_brier':brier_pairs,'label_counts':reason_counts},indent=2),flush=True)
if __name__=='__main__':main()
