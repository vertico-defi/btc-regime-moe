"""Verify binary no-stop forecasts and report sampled and native evidence separately."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];SEEDS=[11,23,37];MODELS=['volatility','nonlinear','moe'];KNOWN=['target_fill','target_slipped','expiry']

def paired_ratio(df,a,b,value,draws=5000,block=7):
 ag=df[df.group==a].groupby('date').agg(n=('resolved','sum'),v=(value,'sum'));bg=df[df.group==b].groupby('date').agg(n=('resolved','sum'),v=(value,'sum'));dates=sorted(set(ag.index)|set(bg.index));ag=ag.reindex(dates,fill_value=0);bg=bg.reindex(dates,fill_value=0);n=len(dates);rng=np.random.default_rng(42);starts=rng.integers(0,n,size=(draws,int(np.ceil(n/block))));idx=((starts[:,:,None]+np.arange(block))%n).reshape(draws,-1)[:,:n];an=ag.n.to_numpy()[idx].sum(1);bn=bg.n.to_numpy()[idx].sum(1);mask=(an>0)&(bn>0);v=ag.v.to_numpy()[idx][mask].sum(1)/an[mask]-bg.v.to_numpy()[idx][mask].sum(1)/bn[mask];return [float(z) for z in np.quantile(v,[.025,.975])]

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',default='runs/no_stop');p.add_argument('--out');p.add_argument('--allow-incomplete',action='store_true');a=p.parse_args();root=Path(a.root);out=Path(a.out) if a.out else root/'analysis';out.mkdir(parents=True,exist_ok=True);rows=[];brier_daily=[];signal_daily=[];cal=[];timeouts=[];native_rows=[]
 native=pd.read_parquet('runs/no_stop/native_selected_matches.parquet');sample=pd.read_parquet(root/'sampled_labels.parquet');cross=native.merge(sample[['t','status']],on='t',how='left',suffixes=('_native','_sampled'),validate='one_to_one');cross_tab=pd.crosstab(cross.status_native,cross.status_sampled).to_dict();
 for fold in FOLDS:
  for seed in SEEDS:
   if a.allow_incomplete and not all((root/f'{fold}_{seed}_{name}_selection.json').exists() for name in MODELS):continue
   frames={};sels={}
   for name in MODELS:
    tag=f'{fold}_{seed}_{name}';sels[name]=json.loads((root/(tag+'_selection.json')).read_text());frames[name]=pd.read_parquet(root/(tag+'_forecasts.parquet'))
   ref=frames['volatility'];t=ref.t.to_numpy('int64');status=ref.status.to_numpy();pnl=ref.pnl_usdt.to_numpy(float);known=np.isin(status,KNOWN);truth=(status=='target_fill');date=pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m-%d');df=pd.DataFrame({'date':date,'n':known.astype('int64')});groups=[]
   for name,f in frames.items():
    assert np.array_equal(f.t.to_numpy(),t) and np.array_equal(f.status.to_numpy(),status) and np.allclose(f.pnl_usdt.to_numpy(float),pnl,equal_nan=True);prob=f.p_target_fill.to_numpy(float);assert np.isfinite(prob).all() and (prob>=0).all() and (prob<=1).all();brier=np.where(known,(prob-truth)**2,0);assert np.isclose(brier.sum()/known.sum(),sels[name]['evaluation_brier_known'],rtol=1e-6)
    selected=prob>=sels[name]['threshold'];resolved=selected&known;exp=resolved&(status=='expiry');losses=pnl[exp & (pnl<0)];r={'fold':fold,'seed':seed,'model':name,'population':len(t),'known':int(known.sum()),'selected':int(selected.sum()),'selected_known':int(resolved.sum()),'selected_unknown':int((selected&~known).sum()),'target_fills':int((resolved&truth).sum()),'selected_expiries':int(exp.sum()),'timeout_losses':int(len(losses)),'signal_rate':float(selected.mean()),'coverage':float(resolved.sum()/selected.sum()) if selected.any() else None,'brier_known':float(brier.sum()/known.sum()),'target_fill_rate_known':float(truth[resolved].mean()) if resolved.any() else None,'mean_pnl_usdt_known':float(pnl[resolved].mean()) if resolved.any() else None,'timeout_loss_quantiles_bps':(np.quantile(losses/1000*10000,[.05,.25,.5,.75,.95]).tolist() if len(losses) else None)};rows.append(r);timeouts.extend({'model':name,'fold':fold,'seed':seed,'pnl_usdt':float(v)} for v in losses)
    df[name+'_brier']=brier;sel=pd.DataFrame({'date':date,'selected':selected.astype('int64'),'resolved':resolved.astype('int64'),'hits':(resolved&truth).astype('int64'),'pnl':np.where(resolved,pnl,0)}).groupby('date').sum().reset_index();sel['group']=name;sel['fold']=fold;sel['seed']=seed;groups.append(sel)
    bins=np.clip(np.searchsorted([.05,.1,.2,.3,.5,.75],prob[known]),0,6);a_prob=prob[known];a_truth=truth[known]
    for i in range(7):
     q=bins==i
     if q.any():cal.append({'fold':fold,'seed':seed,'model':name,'bin':i,'n':int(q.sum()),'sum_probability':float(a_prob[q].sum()),'target_count':int(a_truth[q].sum())})
    # Native account decisions are a selected subset, assessed only as a separate audit.
    loc=native.merge(f[['t','p_target_fill']],on='t',how='inner',validate='one_to_one');loc=loc[loc.status.isin(KNOWN)]
    if len(loc):native_rows.append({'fold':fold,'seed':seed,'model':name,'n':len(loc),'brier_sum':float(((loc.p_target_fill-(loc.status=='target_fill').astype(int))**2).sum()),'target_fills':int((loc.status=='target_fill').sum())})
   g=df.groupby('date').sum().reset_index();g['fold']=fold;g['seed']=seed
   for comp in ('volatility','nonlinear'):g['moe_minus_'+comp]=g.moe_brier-g[comp+'_brier']
   brier_daily.append(g);signal_daily+=groups;print('verified no-stop',fold,seed,flush=True)
 if not rows:raise ValueError('no completed groups')
 dd=pd.concat(signal_daily,ignore_index=True);bd=pd.concat(brier_daily,ignore_index=True);dd.to_csv(out/'signal_daily.csv',index=False);bd.to_csv(out/'brier_daily.csv',index=False);frame=pd.DataFrame(rows);frame.to_csv(out/'fold_seed_metrics.csv',index=False);c=pd.DataFrame(cal).groupby(['model','bin']).agg(n=('n','sum'),sum_probability=('sum_probability','sum'),target_count=('target_count','sum')).reset_index();c['mean_probability']=c.sum_probability/c.n;c['observed_frequency']=c.target_count/c.n;tf=pd.DataFrame(timeouts);summary=[]
 for name,g in frame.groupby('model'):
  population=g.population.sum();known=g.known.sum();sel=g.selected.sum();resolved=g.selected_known.sum();exp=g.selected_expiries.sum();loss=tf[tf.model==name].pnl_usdt.to_numpy(float) if len(tf) else np.array([]);summary.append({'model':name,'population_per_seed':float(population/3),'known_per_seed':float(known/3),'brier_known':float((g.brier_known*g.known).sum()/known),'selected_per_seed':float(sel/3),'signal_rate':float(sel/population),'selected_known_per_seed':float(resolved/3),'selected_unknown_per_seed':float(g.selected_unknown.sum()/3),'coverage':float(resolved/sel),'target_fill_rate_known':float(g.target_fills.sum()/resolved),'mean_pnl_usdt_known':float((g.mean_pnl_usdt_known*g.selected_known).sum()/resolved),'expiry_per_seed':float(exp/3),'expiry_loss_fraction':float(g.timeout_losses.sum()/exp) if exp else None,'timeout_loss_quantiles_bps':np.quantile(loss/1000*10000,[.05,.25,.5,.75,.95]).tolist() if len(loss) else None})
 paired=[]
 for aa,bb in [('moe','volatility'),('moe','nonlinear')]:
  x=next(v for v in summary if v['model']==aa);y=next(v for v in summary if v['model']==bb)
  for col,key in [('hits','target_fill_rate_known'),('pnl','mean_pnl_usdt_known')]:paired.append({'a':aa,'b':bb,'metric':key,'difference':x[key]-y[key],'ci_7day':paired_ratio(dd,aa,bb,col)})
 brier_pairs=[]
 for col in ('moe_minus_volatility','moe_minus_nonlinear'):brier_pairs.append({'comparison':col,'difference':float(bd[col].sum()/bd.n.sum()),'ci_7day':interval(bd,col)})
 native_stats=[]
 if native_rows:
  for name,g in pd.DataFrame(native_rows).groupby('model'):
   native_stats.append({'model':name,'seed_repeated_n':int(g.n.sum()),'brier':float(g.brier_sum.sum()/g.n.sum()),'target_fills':int(g.target_fills.sum())})
 result={'groups':summary,'paired_selection':paired,'paired_brier':brier_pairs,'fold_seed':rows,'calibration':c.to_dict(orient='records'),'native_account_grid_matches':len(native),'native_sampled_confusion':cross_tab,'native_validation_subset':native_stats,'warning':'sampled 30s proxy assumes 1000 USDT gross, 5bps per side and next-grid entry/exit after 500ms; continuous first-passage, latency and sequence gaps cannot be reconstructed; original native account subset is sequentially selected and not representative'};(out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({'groups':summary,'paired_selection':paired,'paired_brier':brier_pairs,'native':native_stats,'native_confusion':cross_tab},indent=2),flush=True)
if __name__=='__main__':main()
