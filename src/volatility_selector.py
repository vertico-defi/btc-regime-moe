"""Compare 15-minute signal selection to pre-decision Gate volatility."""
import argparse,json
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd
from study import load,features,STEP
from midpoint_analysis import fold_mask
from historical_targets import midpoint_target,split_masks,conservative_net_long

def boot(df,group_a,group_b,col,block=7,draws=5000):
 a=df[df.group==group_a].groupby('date').agg(n=('resolved','sum'),v=(col,'sum'));b=df[df.group==group_b].groupby('date').agg(n=('resolved','sum'),v=(col,'sum'));dates=sorted(set(a.index)|set(b.index));a=a.reindex(dates,fill_value=0);b=b.reindex(dates,fill_value=0);rng=np.random.default_rng(42);n=len(dates);starts=rng.integers(0,n,size=(draws,int(np.ceil(n/block))));idx=((starts[:,:,None]+np.arange(block))%n).reshape(draws,-1)[:,:n];an=a.n.to_numpy()[idx].sum(1);bn=b.n.to_numpy()[idx].sum(1);keep=(an>0)&(bn>0);v=a.v.to_numpy()[idx][keep].sum(1)/an[keep]-b.v.to_numpy()[idx][keep].sum(1)/bn[keep];return [float(x) for x in np.quantile(v,[.025,.975])]

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/volatility_selector');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));depth=pd.concat([pd.read_parquet(Path('runs/historical_depth')/p[0].name) for p in paths],ignore_index=True);d=d.merge(depth,on='t',how='left',validate='one_to_one',sort=False);t=d.t.to_numpy('int64');x,v=features(d,336);mask,_=fold_mask(d,x,v);dep=d[[f'{venue}_depth{i}' for venue in ('gate','okx') for i in range(3)]].to_numpy('float32');prev=np.r_[False,np.isfinite(x[:-1,8:]).all(1)&np.isfinite(dep[:-1,3:]).all(1)];_,ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),30);eligible=mask&np.isfinite(dep).all(1)&prev&ok;bid=d.gate_bid.to_numpy(float);ask=d.gate_ask.to_numpy(float);bq=d.gate_bid_qty.to_numpy(float);aq=d.gate_ask_qty.to_numpy(float);folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')];daily=[];rows=[]
 for start,stop in folds:
  inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');_,va,ev=split_masks(t,t+30*STEP,eligible,inner,start,stop);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);vcut=float(np.quantile(x[vv,7],.95));print(json.dumps({'fold':start,'evaluation':len(ee),'volatility_threshold':vcut}),flush=True)
  maxret=np.full(len(ee),-np.inf);minret=np.full(len(ee),np.inf);full=np.ones(len(ee),bool);terminal=np.full(len(ee),np.nan)
  for k in range(1,31):
   jj=np.minimum(ee+k,len(t)-1);net,usable=conservative_net_long(ask[ee],bid[jj],aq[ee],bq[jj]);usable &=t[jj]==t[ee]+k*STEP;full &=usable;maxret=np.maximum(maxret,np.where(usable,net,-np.inf));minret=np.minimum(minret,np.where(usable,net,np.inf));
   if k==30:terminal=net
  hit=maxret>=.002;down=np.minimum(minret,0);dates=pd.to_datetime(t[ee],unit='us',utc=True).strftime('%Y-%m-%d')
  for seed in (11,23,37):
   masks={'all':np.ones(len(ee),bool),'volatility':x[ee,7]>=vcut}
   for name in ('nonlinear','moe'):
    tag=f'h30_{start}_{seed}_basic_{name}';sel=json.loads(Path('runs/historical_extensions',tag+'_selection.json').read_text());f=pd.read_parquet(Path('runs/historical_extensions',tag+'_forecasts.parquet'));assert np.array_equal(f.t.to_numpy(),t[ee]);masks[name]=f.prediction_change.to_numpy()>=sel['validation_signal_thresholds_usdt'][-1]
   for group,choose in masks.items():
    good=choose&full&np.isfinite(terminal);n=int(choose.sum());valid=int(good.sum());row={'fold':start,'seed':seed,'group':group,'population':len(ee),'selected':n,'full_path':valid,'missing_path':n-valid,'signal_rate':n/len(ee),'coverage':valid/n if n else None,'hit_rate':float(hit[good].mean()) if valid else None,'mean_downside':float(down[good].mean()) if valid else None,'mean_terminal':float(terminal[good].mean()) if valid else None,'volatility_cut':vcut};rows.append(row)
    z=pd.DataFrame({'date':dates,'selected':choose.astype('int64'),'resolved':good.astype('int64'),'hits':(hit&good).astype('int64'),'downside':np.where(good,down,0),'terminal':np.where(good,terminal,0)});g=z.groupby('date').sum().reset_index();g['fold']=start;g['seed']=seed;g['group']=group;daily.append(g)
 dd=pd.concat(daily,ignore_index=True);dd.to_csv(out/'daily.csv',index=False);results=[]
 for group,g in dd.groupby('group'):
  res=g.resolved.sum();results.append({'group':group,'selected_per_seed':float(g.selected.sum()/3),'resolved_per_seed':float(res/3),'missing_per_seed':float((g.selected.sum()-res)/3),'coverage':float(res/g.selected.sum()),'hit_rate':float(g.hits.sum()/res),'mean_downside':float(g.downside.sum()/res),'mean_terminal':float(g.terminal.sum()/res)})
 paired=[]
 for aa,bb in [('moe','volatility'),('nonlinear','volatility'),('moe','nonlinear')]:
  ga=next(z for z in results if z['group']==aa);gb=next(z for z in results if z['group']==bb)
  for col,key in [('hits','hit_rate'),('downside','mean_downside'),('terminal','mean_terminal')]:paired.append({'a':aa,'b':bb,'metric':key,'difference':ga[key]-gb[key],'ci_7day':boot(dd,aa,bb,col)})
 (out/'results.json').write_text(json.dumps({'groups':results,'paired':paired,'folds':rows,'rules':'15min; top 5% inner-validation predicted change or pre-decision 336-bar Gate return volatility; require all 30 sampled exits and entry to display 0.001 BTC; 5bps per side; instantaneous quote marks, overlapping signals; downside is minimum observed net return clipped at zero'},indent=2));print(json.dumps({'groups':results,'paired':paired},indent=2),flush=True)
if __name__=='__main__':main()
