"""Chronological forecasting experiment; raw and per-origin artifacts stay local."""
import argparse, hashlib, json, os, random, subprocess
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.linear_model import Ridge
from audit import levels

STEP=30_000_000
GATE_COLS=['bar_close','book_timestamp','book_available_at','book_age_ns','book_quality','trade_quality','trade_count','volume_btc','close','bid_price','ask_price','bid_qty','ask_qty']
OKX_COLS=['bar_close_utc','book_exchange_ts_ms','book_age_ms','book_status','trade_archive_status','trade_count','volume_btc']+[f'{s}_{v}_{i:02d}' for s in ('bid','ask') for v in ('px','qty_btc') for i in range(1,21)]

def prep(gpath,opath,labels,output,day=None):
 g=pd.read_parquet(gpath,columns=GATE_COLS); o=pd.read_parquet(opath,columns=OKX_COLS)
 if day:
  start=pd.Timestamp(day,tz='UTC');g=g[(g.bar_close>start)&(g.bar_close<=start+pd.Timedelta(days=1))].copy()
 b,ask,bq,aq=[levels(g[c]) for c in ('bid_price','ask_price','bid_qty','ask_qty')]; close=pd.to_datetime(g.bar_close,utc=True)
 good=np.logical_and.reduce([np.isfinite(b).all(1),np.isfinite(ask).all(1),np.isfinite(bq).all(1),np.isfinite(aq).all(1),(b>0).all(1),(ask>0).all(1),(bq>0).all(1),(aq>0).all(1),(np.diff(b,axis=1)<0).all(1),(np.diff(ask,axis=1)>0).all(1),b[:,0]<ask[:,0],g.book_quality.eq('valid').to_numpy(),g.book_timestamp.lt(close).to_numpy(),g.book_available_at.lt(close).to_numpy(),(g.book_age_ns>0).to_numpy(),(g.book_age_ns<=30e9).to_numpy(),g.trade_quality.isin(['observed','verified_zero']).to_numpy()])
 gt=pd.DataFrame({'t':close.astype('int64').to_numpy()//1000,'gvalid':good,'mid':(b[:,0]+ask[:,0])/2,'gspread':ask[:,0]-b[:,0],'gimb':(bq[:,0]-aq[:,0])/(bq[:,0]+aq[:,0]+1e-10),'gcount':np.log1p(g.trade_count),'gvolume':np.log1p(g.volume_btc),'gage':g.book_age_ns/1e9,'gbook_us':pd.to_datetime(g.book_available_at,utc=True).astype('int64').to_numpy()//1000})
 ob=np.column_stack([o[f'bid_px_{i:02d}'].to_numpy() for i in range(1,21)]);oa=np.column_stack([o[f'ask_px_{i:02d}'].to_numpy() for i in range(1,21)]);oq=np.column_stack([o[f'{s}_qty_btc_{i:02d}'].to_numpy() for s in ('bid','ask') for i in range(1,21)]);ot=pd.to_datetime(o.bar_close_utc,utc=True);age=o.book_age_ms.to_numpy(); ts=o.book_exchange_ts_ms.to_numpy()
 valid=np.logical_and.reduce([np.isfinite(ob).all(1),np.isfinite(oa).all(1),np.isfinite(oq).all(1),(ob>0).all(1),(oa>0).all(1),(oq>0).all(1),(np.diff(ob,axis=1)<0).all(1),(np.diff(oa,axis=1)>0).all(1),ob[:,0]<oa[:,0],o.book_status.eq('valid_20').to_numpy(),np.isfinite(ts),ts<ot.astype('int64').to_numpy()/1e6,(age>0),(age<=30000),o.trade_archive_status.notna().to_numpy()])
 ok=pd.DataFrame({'t':ot.astype('int64').to_numpy()//1000,'ovalid':valid,'omid':(ob[:,0]+oa[:,0])/2,'ospread':oa[:,0]-ob[:,0],'oimb':(oq[:,0]-oq[:,20])/(oq[:,0]+oq[:,20]+1e-10),'ocount':np.log1p(o.trade_count),'ovolume':np.log1p(o.volume_btc),'oage':age/1000,'obook_us':ts*1000})
 d=gt.merge(ok,on='t',how='inner',validate='one_to_one'); lab=pd.read_parquet(labels); lab=lab.rename(columns={'decision_us':'t'});d=d.merge(lab,on='t',how='left',validate='one_to_one');output.parent.mkdir(parents=True,exist_ok=True);d.to_parquet(output,index=False)

def load(a,out):
 root=Path(a.root); gate=root/'data/gate/spot/BTC-USDT/monthly';okx=root/'data/okx/spot/BTC-USDT'; label=Path(a.labels); paths=[]
 for g in sorted(gate.glob('20??-??.parquet')):
  m=g.stem.replace('-','');o=okx/g.name;l=label/(m+'.parquet'); report=label/(m+'.json')
  if not (a.start<=g.stem<=a.end and o.exists() and l.exists() and report.exists()):continue
  dest=out/'prepared'/f'{g.stem}.parquet';paths.append((g,o,l,dest,None))
 if a.end>='2026-08':
  for o in sorted((okx/'.staging').glob('2026-08-*.parquet')):
   g=gate/'2026-08.parquet';l=label/'202608.parquet';dest=out/'prepared'/o.name
   if g.exists() and l.exists():paths.append((g,o,l,dest,o.stem))
 if not paths:raise ValueError('no validated partitions')
 for g,o,l,dest,day in paths:
  if not dest.exists(): print('prepare',day or g.stem,flush=True);prep(g,o,l,dest,day)
  else:print('reuse',dest.name,flush=True)
 d=pd.concat([pd.read_parquet(x[3]) for x in paths],ignore_index=True).sort_values('t').drop_duplicates('t').reset_index(drop=True)
 # Rejoin labels globally so midnight belongs to the following trade month.
 label_columns=['previous_us','previous_id','previous_price','previous_ambiguous','next_us','next_id','next_price','next_ambiguous'];d=d.drop(columns=label_columns); labels=pd.concat([pd.read_parquet(f) for f in sorted(set(x[2] for x in paths))],ignore_index=True).rename(columns={'decision_us':'t'});d=d.merge(labels,on='t',how='left',validate='one_to_one',sort=False)
 return d,paths

class MoE(nn.Module):
 def __init__(self,n,ng,cross):
  super().__init__();self.ng=ng;self.cross=cross;self.g=nn.Linear(ng,1);self.x=nn.Linear(n,1) if cross else None;self.router=nn.Sequential(nn.Linear(n if cross else ng,12),nn.Tanh(),nn.Linear(12,3 if cross else 2))
 def forward(self,x):
  z=[torch.zeros_like(x[:,:1]),self.g(x[:,:self.ng])];
  if self.cross:z.append(self.x(x))
  return (torch.cat(z,1)*self.router(x if self.cross else x[:,:self.ng]).softmax(1)).sum(1)

def metric(y,p,base):
 err=np.abs(y-p).mean(); ref=np.abs(y-base).mean();return {'n':len(y),'mae_usdt':float(err),'persistence_mae_usdt':float(ref),'skill_vs_persistence':float(1-err/ref) if ref else None}

def features(d,look):
 t=d.t.to_numpy('int64');valid=d.gvalid.fillna(False).to_numpy()&d.ovalid.fillna(False).to_numpy(); seg=np.cumsum(np.r_[True,(np.diff(t)!=STEP)|~valid[1:]|~valid[:-1]])
 def roll(v,func='mean'):
  s=pd.Series(v).groupby(seg).rolling(look,min_periods=look);return getattr(s,func)().reset_index(level=0,drop=True).to_numpy()
 gm=d.mid.to_numpy();om=d.omid.to_numpy();ret=np.r_[np.nan,np.diff(gm)];oret=np.r_[np.nan,np.diff(om)]; ret[np.r_[True,seg[1:]!=seg[:-1]]]=np.nan;oret[np.r_[True,seg[1:]!=seg[:-1]]]=np.nan
 g=np.column_stack([d.gspread,d.gimb,d.gcount,d.gvolume,d.gage,ret,roll(ret),roll(ret,'std')]);o=np.column_stack([om-gm,d.ospread,d.oimb,d.ocount,d.ovolume,d.oage,oret,roll(oret)])
 return np.column_stack([g,o]).astype('float32'),valid

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',default='..');p.add_argument('--labels',default='runs/full/trades_v2');p.add_argument('--out',default='runs/study');p.add_argument('--start',default='2024-10');p.add_argument('--end',default='2026-08');p.add_argument('--validation-start',default='2026-03-01');p.add_argument('--test-start',default='2026-07-01');p.add_argument('--epochs',type=int,default=3);p.add_argument('--resume',action='store_true');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(2);np.random.seed(42);random.seed(42);torch.manual_seed(42)
 print('phase=data_validation',flush=True);d,paths=load(a,out); t=d.t.to_numpy('int64');
 if (np.diff(t)<=0).any():raise ValueError('nonunique or unsorted time')
 # Strictly exclude the documented anomalous trade interval pending source reconciliation.
 anomalous=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000)
 future=d[['t','mid','gvalid']].copy();future.t-=2*STEP;future.columns=['t','ymid','fvalid'];d=d.merge(future,on='t',how='left',validate='one_to_one');
 v=pd.Timestamp(a.validation_start,tz='UTC').value//1000;q=pd.Timestamp(a.test_start,tz='UTC').value//1000
 if v>=q:raise ValueError('validation must precede final test')
 print('phase=training rows='+str(len(d)),flush=True); results=[]; forecasts=[];choices={}; models={}; manifest=hashlib.sha256(json.dumps([(x[0].name,x[0].stat().st_size,x[1].name,x[1].stat().st_size,x[2].name,x[2].stat().st_size) for x in paths],sort_keys=True).encode()).hexdigest()
 try:commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 except Exception:commit='unknown'
 for target in ['execution','midpoint']:
  base=d.previous_price.to_numpy(float) if target=='execution' else d.mid.to_numpy(float); actual=d.next_price.to_numpy(float) if target=='execution' else d.ymid.to_numpy(float);endtime=d.next_us.to_numpy(dtype='float64',na_value=np.nan) if target=='execution' else t+2*STEP
  eligibility=(~anomalous)&np.isfinite(base)&np.isfinite(actual)&np.isfinite(endtime)&(endtime>t)
  # Every available Gate grid state through target time must be valid and contiguous.
  safe_end=np.where(np.isfinite(endtime),endtime,t).astype('int64');end_ix=np.searchsorted(t,safe_end,side='right')-1;end_ix=np.clip(end_ix,0,len(t)-1);idx=np.arange(len(t));bad=np.r_[0,np.cumsum((~d.gvalid.fillna(False).to_numpy(bool)) | np.r_[False,np.diff(t)!=STEP])];path_ok=(end_ix>=idx)&((t[end_ix]-t)==(end_ix-idx)*STEP)&((bad[end_ix+1]-bad[idx+1])==0)&(safe_end<=t[-1]);eligibility &= path_ok
  if target=='execution':eligibility &= (~d.previous_ambiguous.fillna(True).to_numpy(bool))&(~d.next_ambiguous.fillna(True).to_numpy(bool))
  else:eligibility &= d.fvalid.eq(True).to_numpy()
  # identical origins for all models and both contexts, with prior valid OKX row for delay.
  xlong,valid=features(d,336);xshort,_=features(d,48);delay=np.r_[False,valid[:-1] & (np.diff(t)==STEP)];previous_context=np.r_[False,np.isfinite(xlong[:-1,8:]).all(1)&np.isfinite(xshort[:-1,8:]).all(1)];eligible=eligibility&valid&delay&previous_context&np.isfinite(xlong).all(1)&np.isfinite(xshort).all(1)
  counts=pd.DataFrame({'month':pd.to_datetime(t[eligible],unit='us',utc=True).strftime('%Y-%m')}).value_counts().sort_index();counts.to_csv(out/(target+'_eligible_months.csv'),header=['origins'])
  train=eligible&(t<v)&(endtime<v);val=eligible&(t>=v)&(t<q)&(endtime<q);test=eligible&(t>=q)
  print(json.dumps({'target':target,'train':int(train.sum()),'validation':int(val.sum()),'test':int(test.sum())}),flush=True)
  if min(train.sum(),val.sum(),test.sum())<100:raise ValueError('not enough eligible examples in each split')
  y=(actual-base).astype('float32'); candidates=[]
  for look,x in [(48,xshort),(336,xlong)]:
   mean=x[train].mean(0);std=x[train].std(0);std[std<1e-6]=1;xz=np.clip((x-mean)/std,-20,20);xt=torch.tensor(xz);yt=torch.tensor(y);ti=np.flatnonzero(train);vi=np.flatnonzero(val)
   for name,cross in [('gate_moe',False),('cross_moe',True)]:
    model=MoE(x.shape[1],8,cross);optim=torch.optim.Adam(model.parameters(),lr=.002);best=float('inf');first_epoch=0;latest=out/f'{target}_{look}_{name}_latest.pt'
    if a.resume and latest.exists():
     old=torch.load(latest,map_location='cpu',weights_only=False)
     if old['manifest_hash']!=manifest or old['config']['validation_start']!=a.validation_start or old['config']['test_start']!=a.test_start: raise ValueError('checkpoint data or split mismatch')
     model.load_state_dict(old['model']);optim.load_state_dict(old['optimizer']);first_epoch=old['epoch'];best=old['best'];torch.set_rng_state(old['torch_rng']);np.random.set_state(old['numpy_rng']);random.setstate(old['python_rng'])
    for epoch in range(first_epoch,a.epochs):
     model.train();perm=np.random.permutation(ti)
     for ix in np.array_split(perm,max(1,int(np.ceil(len(perm)/8192)))):
      optim.zero_grad(); loss=(model(xt[ix])-yt[ix]).abs().mean();loss.backward();optim.step()
     model.eval()
     with torch.no_grad():score=(model(xt[vi])-yt[vi]).abs().mean().item()
     improved=score<best;best=min(best,score);ck={'best':best,'model':model.state_dict(),'optimizer':optim.state_dict(),'epoch':epoch+1,'mean':mean,'std':std,'target':target,'lookback':look,'cross':cross,'manifest_hash':manifest,'config':vars(a),'git_commit':commit,'torch_rng':torch.get_rng_state(),'numpy_rng':np.random.get_state(),'python_rng':random.getstate()};torch.save(ck,out/f'{target}_{look}_{name}_latest.pt')
     if improved:torch.save(ck,out/f'{target}_{look}_{name}_best.pt')
     print(json.dumps({'target':target,'lookback':look,'model':name,'epoch':epoch+1,'validation_mae':score}),flush=True)
    model.load_state_dict(torch.load(out/f'{target}_{look}_{name}_best.pt',weights_only=False)['model']);model.eval()
    candidates.append((best,look,name,model,mean,std))
   for name,n in [('gate_linear',8),('cross_linear',x.shape[1])]:
    model=Ridge(alpha=100.0).fit(xz[train,:n],y[train]);torch.save({'model':model,'mean':mean,'std':std,'target':target,'lookback':look,'manifest_hash':manifest,'config':vars(a),'git_commit':commit},out/f'{target}_{look}_{name}.pt'); pred=model.predict(xz[val,:n]);score=float(np.mean(abs(pred-y[val])));candidates.append((score,look,name,model,mean,std))
  # Pick settings by validation; select lookback for each method separately.
  for name in ['gate_linear','cross_linear','gate_moe','cross_moe']:
   score,look,_,model,mean,std=min((c for c in candidates if c[2]==name),key=lambda c:c[0]);choices[target+'_'+name]={'lookback':look,'validation_mae':score};x=xshort if look==48 else xlong;z=np.clip((x-mean)/std,-20,20);idx=np.flatnonzero(test)
   if 'linear' in name:pred=model.predict(z[idx,:8] if name=='gate_linear' else z[idx]);
   else:
    with torch.no_grad():pred=model(torch.tensor(z[idx])).numpy()
   yhat=base[idx]+pred;row={'target':target,'model':name,'lookback':look,**metric(actual[idx],yhat,base[idx])};results.append(row)
   forecasts.append(pd.DataFrame({'t':t[idx],'target':target,'model':name,'base':base[idx],'actual':actual[idx],'prediction':yhat,'book_available_us':d.gbook_us.to_numpy()[idx],'previous_trade_us':d.previous_us.to_numpy()[idx],'next_trade_us':d.next_us.to_numpy()[idx]}))
   if name=='cross_moe':
    delayed=x.copy();delayed[:,8:]=np.roll(x[:,8:],1,axis=0);dz=np.clip((delayed-mean)/std,-20,20)
    with torch.no_grad():pred_delay=model(torch.tensor(dz[idx])).numpy()
    results.append({'target':target,'model':'cross_moe_30s_delay','lookback':look,**metric(actual[idx],base[idx]+pred_delay,base[idx])})
  print('evaluated '+target,flush=True)
 (out/'results.json').write_text(json.dumps({'results':results,'selection':choices,'data_manifest_hash':manifest,'commit':commit,'limitations':'Single validation window; 30s delay uses previous archived OKX snapshot. No measured receipt times. Models selected independently by validation MAE.'},indent=2));f=pd.concat(forecasts);f.to_parquet(out/'forecasts.parquet',index=False)
 os.environ.setdefault('MPLCONFIGDIR','/tmp/btc-regime-moe-mpl');import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 for target in ['execution','midpoint']:
  fig,ax=plt.subplots(figsize=(12,4));sub=f[(f.target==target)&(f.model=='cross_moe')].head(500);ax.plot(pd.to_datetime(sub.t,unit='us',utc=True),sub.actual,label='actual',lw=.8);ax.plot(pd.to_datetime(sub.t,unit='us',utc=True),sub.prediction,label='forecast',lw=.8);ax.legend();ax.set_title(target+' held-out forecast');fig.tight_layout();fig.savefig(out/(target+'_overlay.png'));plt.close(fig)
 print('phase=complete',flush=True)
if __name__=='__main__':main()
