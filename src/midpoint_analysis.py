"""Frozen held-out analysis and expanding development folds; original run is read-only."""
import json, os, random, hashlib
from pathlib import Path
from argparse import Namespace
import numpy as np
import pandas as pd
import torch
from scipy.optimize import minimize_scalar
from study import load, features, MoE, STEP

OUT=Path('runs/round2'); OUT.mkdir(parents=True,exist_ok=True)
os.environ.setdefault('MPLCONFIGDIR','/tmp/btc-regime-moe-mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def score(y,p): return float(np.mean(np.abs(y-p)))
def fold_mask(d,x,valid):
 t=d.t.to_numpy('int64'); base=d.mid.to_numpy(float); future=d[['t','mid','gvalid']].copy();future.t-=2*STEP;future.columns=['t','ymid','fvalid'];m=d[['t']].merge(future,on='t',how='left',validate='one_to_one');actual=m.ymid.to_numpy(float);et=t+2*STEP
 anomaly=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000)
 end=np.searchsorted(t,et,side='right')-1;end=np.clip(end,0,len(t)-1);idx=np.arange(len(t));bad=np.r_[0,np.cumsum((~d.gvalid.fillna(False).to_numpy(bool))|np.r_[False,np.diff(t)!=STEP])];path=(end>=idx)&((t[end]-t)==(end-idx)*STEP)&((bad[end+1]-bad[idx+1])==0)&(et<=t[-1]);prev=np.r_[False,valid[:-1]&(np.diff(t)==STEP)];px=np.r_[False,np.isfinite(x[:-1,8:]).all(1)]
 return (~anomaly)&np.isfinite(base)&np.isfinite(actual)&m.fvalid.eq(True).to_numpy()&path&valid&prev&px&np.isfinite(x).all(1),actual

def main():
 torch.set_num_threads(2);np.random.seed(123);random.seed(123);torch.manual_seed(123)
 orig=Path('runs/study');d,_=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-08'),orig);t=d.t.to_numpy('int64');x,valid=features(d,336)
 ck=torch.load(orig/'midpoint_336_cross_moe_best.pt',map_location='cpu',weights_only=False);model=MoE(16,8,True);model.load_state_dict(ck['model']);model.eval()
 rec=pd.read_parquet(orig/'forecasts.parquet');rec=rec[(rec.target=='midpoint')&(rec.model=='cross_moe')].sort_values('t').copy();idx=pd.Index(t).get_indexer(rec.t);assert (idx>0).all() and (t[idx]-t[idx-1]==STEP).all() and valid[idx-1].all()
 def predict(z):
  z=np.clip((z-ck['mean'])/ck['std'],-20,20)
  with torch.no_grad():return model(torch.tensor(z)).numpy()+rec.base.to_numpy()
 original=predict(x[idx]);assert np.array_equal(original,rec.prediction.to_numpy())
 previous=x[idx].copy();previous[:,8:]=x[idx-1,8:];old_delay=predict(previous)
 corrected=previous.copy();corrected[:,8]=d.omid.to_numpy()[idx-1]-d.mid.to_numpy()[idx];corrected[:,13]=(t[idx]-d.obook_us.to_numpy()[idx-1])/1_000_000
 assert np.isfinite(corrected).all() and (corrected[:,13]>0).all();new_delay=predict(corrected)
 rec['old_delay']=old_delay;rec['corrected_delay']=new_delay;rec['date']=pd.to_datetime(rec.t,unit='us',utc=True).dt.strftime('%Y-%m-%d');rec['persistence_loss']=abs(rec.actual-rec.base);rec['moe_loss']=abs(rec.actual-rec.prediction)
 daily=rec.groupby('date').agg(n=('actual','size'),persistence_mae=('persistence_loss','mean'),moe_mae=('moe_loss','mean'),persistence_sum=('persistence_loss','sum'),moe_sum=('moe_loss','sum'));daily['advantage']=daily.persistence_mae-daily.moe_mae;daily.to_csv(OUT/'daily_mae.csv')
 # Cluster bootstrap: sample complete UTC days; ratio of total losses to total observations.
 rng=np.random.default_rng(42);n=daily.n.to_numpy();delta=(daily.persistence_sum-daily.moe_sum).to_numpy();draw=rng.integers(0,len(n),size=(10000,len(n)));boot=delta[draw].sum(1)/n[draw].sum(1);ci=np.quantile(boot,[.025,.975]);real=rec.actual.to_numpy();base=rec.base.to_numpy();p=score(real,base)
 summary={'n':len(rec),'days':len(daily),'moe_win_days':int((daily.advantage>0).sum()),'persistence_win_days':int((daily.advantage<0).sum()),'tied_days':int((daily.advantage==0).sum()),'paired_advantage_usdt':float(delta.sum()/n.sum()),'day_cluster_bootstrap_95_ci_usdt':ci.tolist(),'bootstrap_replicates':10000,'persistence_mae':p,'original_moe_mae':score(real,original),'original_delay_mae':score(real,old_delay),'corrected_delay_mae':score(real,new_delay),'checkpoint_sha256':hashlib.sha256((orig/'midpoint_336_cross_moe_best.pt').read_bytes()).hexdigest()}
 # Predicted and realized changes sampled uniformly for a readable view, not aggregated.
 step=max(1,len(rec)//5000);sample=rec.iloc[::step];fig,ax=plt.subplots(figsize=(13,4));dt=pd.to_datetime(sample.t,unit='us',utc=True);ax.plot(dt,sample.actual-sample.base,label='Realized change',lw=.6,alpha=.7);ax.plot(dt,sample.prediction-sample.base,label='Predicted change',lw=.8);ax.axhline(0,color='black',lw=.8,label='Persistence');ax.legend();ax.set_ylabel('Change in USDT');ax.set_title('Held-out midpoint change (uniformly sampled origins)');fig.tight_layout();fig.savefig(OUT/'midpoint_changes.png',dpi=150);plt.close(fig)
 fig,ax=plt.subplots(figsize=(13,4));ax.bar(pd.to_datetime(daily.index),daily.advantage,color=np.where(daily.advantage>=0,'#1a8b72','#cc6550'));ax.axhline(0,color='black',lw=.8);ax.set_ylabel('Persistence MAE − MoE MAE (USDT)');ax.set_title('Daily held-out advantage');fig.tight_layout();fig.savefig(OUT/'daily_advantage.png',dpi=150);plt.close(fig)
 # Expanding training sets; all validation ends before the already-used July holdout.
 mask,actual=fold_mask(d,x,valid);y=(actual-d.mid.to_numpy(float)).astype('float32');folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')]; results=[]
 for start,stop in folds:
  lo=pd.Timestamp(start,tz='UTC').value//1000;hi=pd.Timestamp(stop,tz='UTC').value//1000;tr=mask&(t<lo)&(t+2*STEP<lo);va=mask&(t>=lo)&(t<hi)&(t+2*STEP<hi);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);print(json.dumps({'phase':'development','fold':start,'train':len(ii),'validation':len(vv)}),flush=True)
  delta=x[:,8].astype('float64'); yy=y.astype('float64');dx=delta[ii];dy=yy[ii]
  def loss(beta):res=dy-beta*dx;return np.mean(abs(res-np.median(res)))
  fit=minimize_scalar(loss,bounds=(-100,100),method='bounded',options={'xatol':1e-5});assert fit.success and abs(fit.x)<99;intercept=float(np.median(dy-fit.x*dx));simple=intercept+fit.x*delta[vv]
  mean=x[ii].mean(0);std=x[ii].std(0);std[std<1e-6]=1;z=np.clip((x-mean)/std,-20,20);xt=torch.tensor(z);yt=torch.tensor(y);net=MoE(16,8,True);opt=torch.optim.Adam(net.parameters(),lr=.002)
  # Fixed architecture and training schedule; no use of July holdout.
  for epoch in range(3):
   net.train();order=np.random.permutation(ii)
   for batch in np.array_split(order,max(1,int(np.ceil(len(order)/8192)))):
    opt.zero_grad();l=(net(xt[batch])-yt[batch]).abs().mean();l.backward();opt.step()
  net.eval()
  with torch.no_grad():pred=net(xt[vv]).numpy()
  row={'validation_start':start,'validation_end_exclusive':stop,'train_n':len(ii),'n':len(vv),'persistence_mae':score(y[vv],np.zeros(len(vv))),'difference_only_mae':score(y[vv],simple),'moe_mae':score(y[vv],pred),'difference_coefficient':float(fit.x),'difference_intercept':intercept};results.append(row);torch.save({'model':net.state_dict(),'optimizer':opt.state_dict(),'mean':mean,'std':std,'epoch':3,'fold':row,'torch_rng':torch.get_rng_state(),'numpy_rng':np.random.get_state()},OUT/('fold_'+start+'.pt'));print(json.dumps(row),flush=True)
 summary['folds']=results;(OUT/'results.json').write_text(json.dumps(summary,indent=2));rec[['t','base','actual','prediction','old_delay','corrected_delay']].to_parquet(OUT/'delay_forecasts.parquet',index=False);print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':main()
